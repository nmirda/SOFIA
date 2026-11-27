#!/bin/bash
#SBATCH -J refsolv-smokegpu
#SBATCH -p gpu
#SBATCH --gres=gpu:v100-sxm2:1
#SBATCH -c 1
#SBATCH --mem=4G
#SBATCH -t 01:00:00
#SBATCH -o smokegpu-%j.out
source /projects/props/Narges/software/hoomd_mod_env.sh
PY=$(command -v python)
$PY -c "import hoomd; print(hoomd.version.version)" || { echo FAIL; exit 1; }
cd /projects/props/Narges/agent-benchmark/reference-solvent
mkdir -p smoke
$PY ref_solvent.py --kT 1.2e-3 --seed 11 --run_tau 1000 --device gpu --out smoke/gpu_dpdmorse.gsd
