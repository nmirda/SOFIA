#!/bin/bash
#SBATCH --job-name=refbd-Dtrunc
#SBATCH --partition=short
#SBATCH --time=24:00:00
#SBATCH --nodes=1 --ntasks=1 --cpus-per-task=4 --mem=64G
#SBATCH --output=/projects/props/Narges/agent-benchmark/reference-bd-arrest/anDtrunc-%j.out
#SBATCH --error=/projects/props/Narges/agent-benchmark/reference-bd-arrest/anDtrunc-%j.err
B=/projects/props/Narges/agent-benchmark/reference-bd-arrest
PY=/projects/props/Narges/software/postproc-venv/bin/python3
$PY $B/ref_D_trunc.py
echo ALL DONE
