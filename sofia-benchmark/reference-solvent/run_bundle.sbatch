#!/bin/bash
#SBATCH -p gpu
#SBATCH --gres=gpu:v100-sxm2:1
#SBATCH -c 1
#SBATCH --mem=8G
#SBATCH -t 08:00:00
#SBATCH -o logs/%x-%j.out
# usage: sbatch -J refsolv-bN run_bundle.sbatch bundle_N.txt
source /projects/props/Narges/software/hoomd_mod_env.sh
PY=$(command -v python)
$PY -c "import hoomd; print(hoomd.version.version)" || { echo FAIL; exit 1; }
cd /projects/props/Narges/agent-benchmark/reference-solvent
nvidia-smi --query-gpu=name --format=csv,noheader
for i in $(cat "$1"); do
  read tag kT N dt run write seed pair <<< "$(sed -n "${i}p" tasks.txt)"
  [ -s results/$tag.json ] && { echo "skip $tag"; continue; }
  echo "$(date +%T) start $i $tag"
  $PY ref_solvent.py --kT $kT --N $N --dt $dt --run_tau $run --write_tau $write --seed $seed --pair $pair --device gpu --out traj/$tag.gsd \
    && $PY msd_ref.py traj/$tag.gsd --kT $kT --dt $dt --out results/$tag.json
done
echo "$(date +%T) bundle done"
