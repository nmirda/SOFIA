#!/bin/bash
#SBATCH -J refsolv-smoke
#SBATCH -p short
#SBATCH -c 1
#SBATCH --mem=4G
#SBATCH -t 24:00:00
#SBATCH -o smoke-%j.out
source /projects/props/Narges/software/hoomd_mod_env.sh
PY=$(command -v python)
$PY -c "import hoomd; print(hoomd.version.version)" || { echo FAIL; exit 1; }
cd /projects/props/Narges/agent-benchmark/reference-solvent
mkdir -p smoke
lscpu | grep "Model name"
$PY ref_solvent.py --kT 1.2e-3 --seed 11 --run_tau 1000 --out smoke/cpu_dpdmorse.gsd
$PY ref_solvent.py --kT 1.2e-3 --seed 11 --run_tau 1000 --pair dpd --out smoke/cpu_dpd.gsd
