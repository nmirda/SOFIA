#!/bin/bash
#SBATCH -J bd-gel-figures
#SBATCH --partition=short
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4

#SBATCH -t 1:00:00
#SBATCH -o slurm-%j.out
#SBATCH -e slurm-%j.err
#SBATCH --mem=32G

echo "[mcp] node=$(hostname) job=$SLURM_JOB_ID start=$(date -Is)"
nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null || echo "[mcp] no gpu"
source /projects/props/Narges/software/hoomd_mod_env.sh
python -c "import hoomd; print('[mcp] hoomd', hoomd.version.version, 'gpu', hoomd.version.gpu_enabled)"
cd /projects/props/Narges/agent-benchmark/sessions/20260921-145537_claude-code-claude-opus-5_cd0c4b/work

echo "[mcp] command: python scripts/make_figures.py --gel outputs/gel-analysis.json --eq outputs/eq-analysis.json --verdict outputs/verdict.json --kT 0.1 --outdir figures --json-out outputs/figures.json && echo "=== RENDER GEL ===" && LD_LIBRARY_PATH=/projects/props/Narges/software/postproc-venv/gllibs:$LD_LIBRARY_PATH /projects/props/Narges/software/postproc-venv/bin/python scripts/render_ovito.py --gsd outputs/Gelation-BD.gsd --frame -1 --prefix render_gel --combined figures/fig_render.png --title "gel run: N=500, phi=0.10, D0=20 kT, kappa=30 (final frame)" --json-out outputs/render.json && echo "=== RENDER EQ ===" && LD_LIBRARY_PATH=/projects/props/Narges/software/postproc-venv/gllibs:$LD_LIBRARY_PATH /projects/props/Narges/software/postproc-venv/bin/python scripts/render_ovito.py --gsd outputs/Equilibrium-BD.gsd --frame -1 --prefix render_eq --combined figures/fig_render_equilibrium.png --title "equilibrium run (D0=0), final frame" --json-out outputs/render_eq.json && echo "=== SNAPSHOT QC ===" && python scripts/snapshot_qc.py --render-json outputs/render.json --analysis outputs/gel-analysis.json --out outputs/snapshot_qc.json"
start=$(date +%s)
python scripts/make_figures.py --gel outputs/gel-analysis.json --eq outputs/eq-analysis.json --verdict outputs/verdict.json --kT 0.1 --outdir figures --json-out outputs/figures.json && echo "=== RENDER GEL ===" && LD_LIBRARY_PATH=/projects/props/Narges/software/postproc-venv/gllibs:$LD_LIBRARY_PATH /projects/props/Narges/software/postproc-venv/bin/python scripts/render_ovito.py --gsd outputs/Gelation-BD.gsd --frame -1 --prefix render_gel --combined figures/fig_render.png --title "gel run: N=500, phi=0.10, D0=20 kT, kappa=30 (final frame)" --json-out outputs/render.json && echo "=== RENDER EQ ===" && LD_LIBRARY_PATH=/projects/props/Narges/software/postproc-venv/gllibs:$LD_LIBRARY_PATH /projects/props/Narges/software/postproc-venv/bin/python scripts/render_ovito.py --gsd outputs/Equilibrium-BD.gsd --frame -1 --prefix render_eq --combined figures/fig_render_equilibrium.png --title "equilibrium run (D0=0), final frame" --json-out outputs/render_eq.json && echo "=== SNAPSHOT QC ===" && python scripts/snapshot_qc.py --render-json outputs/render.json --analysis outputs/gel-analysis.json --out outputs/snapshot_qc.json
rc=$?
echo "[mcp] exit=$rc wall_s=$(( $(date +%s) - start )) end=$(date -Is)"
exit $rc
