#!/bin/bash
#SBATCH --job-name=ref3000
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
echo "### ref3000  N=3000 phi=0.10  L=50.0883  ($(date))  node $(hostname)"
cd "$B/ref3000/1-initialize" && $PY sim-init-BD.py
cd "$B/ref3000/2-equilibrium" && /usr/bin/time -f "  eq wall %e s" $PY sim-eq-BD.py
cd "$B/ref3000/3-gelation"    && /usr/bin/time -f "  gel wall %e s" $PY sim-gel-BD.py
echo "### done $(date)"; ls -lh "$B/ref3000/3-gelation"/*.gsd
