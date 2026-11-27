#!/bin/bash
#SBATCH --job-name=refbd-cont
#SBATCH --partition=gpu
#SBATCH --gres=gpu:v100-sxm2:1
#SBATCH --time=08:00:00
#SBATCH --nodes=1 --ntasks=1 --cpus-per-task=2 --mem=32G
#SBATCH --output=/projects/props/Narges/agent-benchmark/reference-bd-arrest/%x-%j.out
#SBATCH --error=/projects/props/Narges/agent-benchmark/reference-bd-arrest/%x-%j.err
set -u
REF=$1
B=/projects/props/Narges/agent-benchmark/reference-bd-arrest
source /projects/props/Narges/software/hoomd_mod_env.sh
PY=$(command -v python)
$PY -c "import hoomd; print('hoomd', hoomd.version.version)" || { echo "IMPORT FAILED"; exit 1; }
echo "### $REF continuation 1.01e8 -> 3.01e8  ($(date))  node $(hostname)"
cd "$B/$REF/3-gelation" && /usr/bin/time -f "  cont wall %e s" $PY sim-gel-BD-cont.py
echo "### done $(date)"; ls -lh "$B/$REF/3-gelation"/*.gsd
