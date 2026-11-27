#!/bin/bash
#SBATCH --job-name=ref3000-an
#SBATCH --partition=short
#SBATCH --time=24:00:00
#SBATCH --nodes=1 --ntasks=1 --cpus-per-task=8 --mem=96G
#SBATCH --output=/projects/props/Narges/agent-benchmark/reference-bd-3000/an-%j.out
#SBATCH --error=/projects/props/Narges/agent-benchmark/reference-bd-3000/an-%j.err
set -u
B=/projects/props/Narges/agent-benchmark/reference-bd-3000
PY=/projects/props/Narges/software/postproc-venv/bin/python3
echo "### N=3000 reference arrest analysis"
$PY "$B/ref_arrest_ext.py" --seed-dir "$B/ref3000" --out "$B/arrest_ref3000.json"
echo ALL DONE
