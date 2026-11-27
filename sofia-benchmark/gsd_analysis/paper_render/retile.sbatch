#!/bin/bash
#SBATCH -J gsd-retile
#SBATCH -p short
#SBATCH -c 2
#SBATCH --mem=8G
#SBATCH -t 24:00:00
#SBATCH -o retile-%j.out
cd /projects/props/Narges/agent-benchmark/gsd_analysis/paper_render
LD_LIBRARY_PATH=/projects/props/Narges/software/postproc-venv/gllibs:$LD_LIBRARY_PATH /projects/props/Narges/software/postproc-venv/bin/python retile_cohort.py
