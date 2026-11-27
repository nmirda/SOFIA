#!/bin/bash
#SBATCH --job-name=bd-matched192
#SBATCH --partition=short
#SBATCH --time=24:00:00
#SBATCH --nodes=1 --ntasks=1 --cpus-per-task=2 --mem=16G
#SBATCH --output=/projects/props/Narges/agent-benchmark/reference-bd-arrest/matched192-%j.out
#SBATCH --error=/projects/props/Narges/agent-benchmark/reference-bd-arrest/matched192-%j.err
/projects/props/Narges/software/postproc-venv/bin/python3 /projects/props/Narges/agent-benchmark/reference-bd-arrest/matched192.py
