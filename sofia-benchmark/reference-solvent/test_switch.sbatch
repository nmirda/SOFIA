#!/bin/bash
#SBATCH -J refsolv-switchtest
#SBATCH -p short
#SBATCH -c 1
#SBATCH --mem=4G
#SBATCH -t 24:00:00
#SBATCH -o logs/switchtest-%j.out
source /projects/props/Narges/software/hoomd_mod_env.sh
PY=$(command -v python)
$PY -c "import hoomd; print(hoomd.version.version)" || { echo FAIL; exit 1; }
cd /projects/props/Narges/agent-benchmark/reference-solvent
for v in current zero_v_snapshot run0_first; do $PY test_switch.py $v; done
