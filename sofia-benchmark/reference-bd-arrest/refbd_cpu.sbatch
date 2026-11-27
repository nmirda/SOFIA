#!/bin/bash
#SBATCH --job-name=refbd
#SBATCH --partition=short
#SBATCH --time=24:00:00
#SBATCH --nodes=1 --ntasks=1 --cpus-per-task=1 --mem=16G
#SBATCH --output=/projects/props/Narges/agent-benchmark/reference-bd-arrest/%x-%j.out
#SBATCH --error=/projects/props/Narges/agent-benchmark/reference-bd-arrest/%x-%j.err
set -u
REF=$1
B=/projects/props/Narges/agent-benchmark/reference-bd-arrest
# 1 core only: this HOOMD is built without thread support, so extra cores do
# nothing but make the job queue longer. Measured 4115 TPS at 1, 4 and 8 threads.
source /projects/props/Narges/software/hoomd_mod_env.sh
PY=$(command -v python)
$PY -c "import hoomd; print('hoomd', hoomd.version.version)" || { echo "HOOMD IMPORT FAILED"; exit 1; }
echo "################ $REF  ($(date))  node $(hostname)  CPU"
cd "$B/$REF/1-initialize" && $PY sim-init-BD.py
echo "---- equilibrium (D0 = 0)"
cd "$B/$REF/2-equilibrium" && /usr/bin/time -f "  eq wall %e s" $PY sim-eq-BD.py
echo "---- gelation 1e8 steps (D0 = 20 kT)"
cd "$B/$REF/3-gelation" && /usr/bin/time -f "  gel wall %e s" $PY sim-gel-BD.py
echo "---- done $(date)"; ls -lh "$B/$REF/3-gelation"/*.gsd
