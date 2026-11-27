#!/bin/bash
#SBATCH --job-name=whynoperc
#SBATCH --partition=short
#SBATCH --time=06:00:00
#SBATCH --nodes=1 --ntasks=1 --cpus-per-task=4 --mem=32G
#SBATCH --output=/projects/props/Narges/agent-benchmark/reference-bd-arrest/why-%j.out
#SBATCH --error=/projects/props/Narges/agent-benchmark/reference-bd-arrest/why-%j.err
set -u
B=/projects/props/Narges/agent-benchmark/reference-bd-arrest
A=/projects/props/Narges/agent-benchmark/sessions/20260928-180747_claude-code-claude-opus-5_67b036/work/outputs
/projects/props/Narges/software/postproc-venv/bin/python3 "$B/whynoperc.py" \
 "{\"AGENT\":\"$A/Gelation-BD-part00.gsd\",\"ref101\":\"$B/seed101/3-gelation/Gelation-BD.gsd\",\"ref202\":\"$B/seed202/3-gelation/Gelation-BD.gsd\",\"ref303\":\"$B/seed303/3-gelation/Gelation-BD.gsd\"}"
