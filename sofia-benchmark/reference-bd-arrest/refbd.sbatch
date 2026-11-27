#!/bin/bash
#SBATCH --job-name=refbd
#SBATCH --partition=gpu
#SBATCH --gres=gpu:v100-sxm2:1
#SBATCH --time=08:00:00
#SBATCH --nodes=1 --ntasks=1 --cpus-per-task=4 --mem=32G
#SBATCH --output=/projects/props/Narges/agent-benchmark/reference-bd-arrest/%x-%j.out
#SBATCH --error=/projects/props/Narges/agent-benchmark/reference-bd-arrest/%x-%j.err
set -u
REF=$1
B=/projects/props/Narges/agent-benchmark/reference-bd-arrest

# CUDA is NOT on the library path by default on every GPU node -- without this the
# hoomd import dies with "libcudart.so.12: cannot open shared object file".
source /projects/props/Narges/software/hoomd_mod_env.sh
PY=$(command -v python)
echo "python: $PY"
$PY -c "import hoomd; print('hoomd', hoomd.version.version, '| GPU devices:', hoomd.device.GPU.get_available_devices())" \
  || { echo "HOOMD IMPORT FAILED -- aborting"; exit 1; }

echo "################ $REF  ($(date))  node $(hostname)"
cd "$B/$REF/1-initialize" && $PY sim-init-BD.py
echo "---- equilibrium (D0 = 0)"
cd "$B/$REF/2-equilibrium" && /usr/bin/time -f "  eq wall %e s" $PY sim-eq-BD.py
echo "---- gelation 1e8 steps (D0 = 20 kT)"
cd "$B/$REF/3-gelation" && /usr/bin/time -f "  gel wall %e s" $PY sim-gel-BD.py
echo "---- done $(date)"; ls -lh "$B/$REF/3-gelation"/*.gsd
