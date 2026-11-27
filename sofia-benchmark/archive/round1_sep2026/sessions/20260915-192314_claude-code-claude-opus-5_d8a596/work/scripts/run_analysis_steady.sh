#!/bin/bash
# Supplementary diagnostic, not part of the catalog minimum.
#
# The headline MSD follows the catalog and averages over ALL time origins from
# frame 0. For the gel that folds the one-off aggregation transient -- particles
# falling into the network as it forms -- into the same average as the settled
# network's creep, which inflates both the MSD and its late-time slope. This
# repeats the MSD using only origins in the second half of each run, i.e. after
# the gel has percolated in all three directions (step 7.27e6) and the potential
# energy has flattened. The same treatment is applied to the equilibrium run so
# the ratio stays like-for-like.
#
# Run AFTER run_analysis.sh, so that all four MSD json files come from the same
# revision of analyze_msd.py.
set -euo pipefail

python analyze_msd.py --input_gsd Equilibrium.gsd --dt 0.001 --period 10000 --type A \
  --start_frame 250 --label "equilibrium run (2nd half)" \
  > msd_equilibrium_steady.json

python analyze_msd.py --input_gsd Gel.gsd --dt 0.001 --period 10000 --type A \
  --start_frame 250 --label "gel (2nd half, post-percolation)" \
  --control_msd_json msd_equilibrium_steady.json \
  > msd_gel_steady.json

python - <<'EOF'
import json
for f in ['msd_equilibrium.json', 'msd_gel.json',
          'msd_equilibrium_steady.json', 'msd_gel_steady.json']:
    d = json.load(open(f))
    print(f"{d['label']:<40} origins from frame {d.get('start_frame', 0):>3}  "
          f"slope {d['loglog_slope_late']:.3f}  {d['regime']:<13} "
          f"D_eff {d['D_eff_chord']:.3e}  msd_last {d['msd_last']:.3f}  "
          f"reduction {d.get('D_reduction_factor_vs_equilibrium', '-')}")
EOF
