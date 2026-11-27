#!/bin/bash
#SBATCH -J ref-an
#SBATCH -p short
#SBATCH -N 1 -n 4 --mem=24Gb -t 2:00:00
#SBATCH -o an-%j.out -e an-%j.err
set -u
source /etc/profile.d/modules.sh >/dev/null 2>&1
source /projects/props/Narges/software/hoomd_mod_env.sh >/dev/null 2>&1
cd /projects/props/Narges/agent-benchmark/reference
for S in 101 202 303; do
  echo "=== analysing seed ${S} ==="
  python structure_clusters_winding_percolation.py --input_gsd "seed${S}/Gel.gsd" --R 1 \
    --sample_frames 14 --label "ref_gel${S}" > "seed${S}/structure_gel.json"
  python structure_clusters_winding_percolation.py --input_gsd "seed${S}/Equilibrium.gsd" --R 1 \
    --sample_frames 6 --label "ref_eq${S}" > "seed${S}/structure_eq.json"
  python msd_unwrapped_all_origins.py --input_gsd "seed${S}/Gel.gsd" --dt 0.001 --period 20000 \
    --label "ref_gel${S}" > "seed${S}/msd_gel.json"
  python msd_unwrapped_all_origins.py --input_gsd "seed${S}/Equilibrium.gsd" --dt 0.001 --period 10000 \
    --label "ref_eq${S}" > "seed${S}/msd_eq.json"
done
echo ANALYSIS_DONE
