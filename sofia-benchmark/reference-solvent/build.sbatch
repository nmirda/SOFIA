#!/bin/bash
#SBATCH -J refsolv-build
#SBATCH -p short
#SBATCH -c 1
#SBATCH --mem=16G
#SBATCH -t 24:00:00
#SBATCH -o logs/build-%j.out
source /projects/props/Narges/software/hoomd_mod_env.sh
cd /projects/props/Narges/agent-benchmark/reference-solvent
python build_reference.py
