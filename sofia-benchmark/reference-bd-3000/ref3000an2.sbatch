#!/bin/bash
#SBATCH --job-name=ref3000-an2
#SBATCH --partition=short
#SBATCH --time=24:00:00
#SBATCH --nodes=1 --ntasks=1 --cpus-per-task=8 --mem=128G
#SBATCH --output=/projects/props/Narges/agent-benchmark/reference-bd-3000/an2-%j.out
#SBATCH --error=/projects/props/Narges/agent-benchmark/reference-bd-3000/an2-%j.err
set -u
B=/projects/props/Narges/agent-benchmark/reference-bd-3000
G=$B/ref3000/3-gelation
PY=/projects/props/Narges/software/postproc-venv/bin/python3
echo "### N=3000 reference, both parts, to 2e8"
$PY "$B/ref_arrest_multi.py" --seed-dir "$B/ref3000" \
    --gel "$G/Gelation-BD.gsd,$G/Gelation-BD-part02.gsd" \
    --out "$B/arrest_ref3000_2e8.json"
echo ALL DONE
