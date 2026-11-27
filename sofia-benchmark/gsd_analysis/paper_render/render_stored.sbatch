#!/bin/bash
#SBATCH -J gsd-render-stored
#SBATCH -p short
#SBATCH -c 2
#SBATCH --mem=16G
#SBATCH -t 24:00:00
#SBATCH -o render-%j.out
cd /projects/props/Narges/agent-benchmark/gsd_analysis/paper_render
LD_LIBRARY_PATH=/projects/props/Narges/software/postproc-venv/gllibs:$LD_LIBRARY_PATH /projects/props/Narges/software/postproc-venv/bin/python render_cohort_stored.py
