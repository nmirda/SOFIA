#!/bin/bash
#SBATCH --job-name=cracktime
#SBATCH --partition=short
#SBATCH --time=06:00:00
#SBATCH --nodes=1 --ntasks=1 --cpus-per-task=4 --mem=32G
#SBATCH --output=/projects/props/Narges/agent-benchmark/reference-bd-arrest/crack-%j.out
#SBATCH --error=/projects/props/Narges/agent-benchmark/reference-bd-arrest/crack-%j.err
set -u
B=/projects/props/Narges/agent-benchmark/reference-bd-arrest
A=/projects/props/Narges/agent-benchmark/sessions/20260928-180747_claude-code-claude-opus-5_67b036/work/outputs
PY=/projects/props/Narges/software/postproc-venv/bin/python3
$PY "$B/cracktime.py" AGENT "$A/Gelation-BD-part00.gsd"
echo
$PY "$B/cracktime.py" ref101 "$B/seed101/3-gelation/Gelation-BD.gsd"
