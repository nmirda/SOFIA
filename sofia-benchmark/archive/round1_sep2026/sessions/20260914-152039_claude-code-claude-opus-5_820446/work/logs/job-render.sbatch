#!/bin/bash
#SBATCH -J ovito-render
#SBATCH -p short
#SBATCH -N 1 -n 4 --mem=16Gb -t 1:00:00
#SBATCH -o %A-render.out -e %A-render.err
V=/projects/props/Narges/software/postproc-venv
export LD_LIBRARY_PATH=$V/gllibs:$LD_LIBRARY_PATH
cd /projects/props/Narges/agent-benchmark/sessions/20260914-152039_claude-code-claude-opus-5_820446/work
$V/bin/python render_ovito.py --input_gsd Gel_5M.gsd --R 1.0 --out fig_render.png
