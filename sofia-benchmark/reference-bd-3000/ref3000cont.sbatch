#!/bin/bash
#SBATCH --job-name=ref3000-cont
#SBATCH --partition=gpu
#SBATCH --gres=gpu:v100-sxm2:1
#SBATCH --time=08:00:00
#SBATCH --nodes=1 --ntasks=1 --cpus-per-task=4 --mem=48G
#SBATCH --output=/projects/props/Narges/agent-benchmark/reference-bd-3000/%x-%j.out
#SBATCH --error=/projects/props/Narges/agent-benchmark/reference-bd-3000/%x-%j.err
set -u
B=/projects/props/Narges/agent-benchmark/reference-bd-3000
source /projects/props/Narges/software/hoomd_mod_env.sh
PY=$(command -v python)
$PY -c "import hoomd; print('hoomd', hoomd.version.version)" || { echo "IMPORT FAILED"; exit 1; }
echo "### ref3000 continuation 1e8 -> 2e8  ($(date))  node $(hostname)"
cd "$B/ref3000/3-gelation" && /usr/bin/time -f "  cont wall %e s" $PY sim-gel-BD-cont.py
echo "### done $(date)"; ls -lh "$B/ref3000/3-gelation"/*.gsd
