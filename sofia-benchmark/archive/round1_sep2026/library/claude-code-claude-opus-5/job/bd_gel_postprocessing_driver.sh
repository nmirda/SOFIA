#!/bin/bash
# Full post-processing for the bd-gel-phi010 run, in catalog order.
# Runs on BOTH the gel trajectory and the D0=0 equilibration (negative control).
#
# Submit this with submit_job, not run_shell: the login node SIGKILLs both the
# OVITO render and (intermittently) the MSD.
#
# Ordering matters: the equilibrium MSD must exist before the gel MSD, because
# the gel MSD reports D_ratio_vs_equilibrium against it.
set -euo pipefail

STEPS=5000000
PERIOD=10000
DT=0.001
KT=0.1
R=1.0
OVPY=/projects/props/Narges/software/postproc-venv/bin/python
OVLIB=/projects/props/Narges/software/postproc-venv/gllibs

echo "== preflight =="
python preflight.py --N 500 --R $R --phi 0.10 --kT $KT --D0_kT 20 --kappa 30 \
  --r_c 1.0 --f_contact 100 --dt $DT > preflight.json

echo "== gsd_health =="
python analyze_gsd_health.py --input_gsd Equilibrium.gsd --expected_steps $STEPS \
  --period $PERIOD --label "equilibrium run" > health_equilibrium.json
python analyze_gsd_health.py --input_gsd Gel.gsd --expected_steps $STEPS \
  --period $PERIOD --label "gel" > health_gel.json

echo "== log_analysis =="
python analyze_log.py --input_gsd Equilibrium.gsd --kT $KT --label "equilibrium run" \
  > log_equilibrium.json
python analyze_log.py --input_gsd Gel.gsd --kT $KT --label "gel" > log_gel.json

echo "== msd (equilibrium first: it is the baseline for the ratio) =="
python analyze_msd.py --input_gsd Equilibrium.gsd --dt $DT --period $PERIOD \
  --type A --label "equilibrium run" --plot_file msd_equilibrium.png \
  > msd_equilibrium.json
python analyze_msd.py --input_gsd Gel.gsd --dt $DT --period $PERIOD \
  --type A --label "gel" --plot_file msd_gel.png \
  --control_msd_json msd_equilibrium.json > msd_gel.json

echo "== structure =="
python analyze_structure.py --input_gsd Equilibrium.gsd --R $R --contact_gap 0.1 \
  --sample_frames 12 --label "equilibrium run" > structure_equilibrium.json
python analyze_structure.py --input_gsd Gel.gsd --R $R --contact_gap 0.1 \
  --sample_frames 12 --label "gel" > structure_gel.json

echo "== verdict =="
python verdict.py --health health_gel.json --log log_gel.json --msd msd_gel.json \
  --structure structure_gel.json --control_structure structure_equilibrium.json \
  --control_msd msd_equilibrium.json --control_log log_equilibrium.json \
  --R $R --label "bd-gel-phi010" > verdict.json

echo "== figures =="
python make_figures.py --gel_msd msd_gel.json --eq_msd msd_equilibrium.json \
  --gel_log log_gel.json --eq_log log_equilibrium.json \
  --gel_structure structure_gel.json --eq_structure structure_equilibrium.json \
  --verdict verdict.json --kT $KT --dt $DT --outdir . > figures.json

echo "== ovito_render (separate venv) =="
LD_LIBRARY_PATH=$OVLIB:${LD_LIBRARY_PATH:-} $OVPY render_ovito.py \
  --input_gsd Gel.gsd --frame -1 --R $R --out fig_render.png \
  --tmpdir render_tmp_gel --label "gel (D0 = 20 kT)" > render_gel.json
LD_LIBRARY_PATH=$OVLIB:${LD_LIBRARY_PATH:-} $OVPY render_ovito.py \
  --input_gsd Equilibrium.gsd --frame -1 --R $R --out render_equilibrium.png \
  --tmpdir render_tmp_eq --label "equilibrium run (D0 = 0)" > render_equilibrium.json

echo "== snapshot_qc (all five required figures, not just the render) =="
python snapshot_qc.py --render_json render_gel.json --images \
  fig_msd.png fig_thermo.png fig_structure.png fig_clusters.png fig_render.png \
  render_equilibrium.png > snapshot_qc.json

echo "== done =="
ls -1 fig_*.png
