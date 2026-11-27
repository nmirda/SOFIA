#!/bin/bash
#SBATCH --job-name=refbd-an
#SBATCH --partition=short
#SBATCH --time=24:00:00
#SBATCH --nodes=1 --ntasks=1 --cpus-per-task=8 --mem=64G
#SBATCH --output=/projects/props/Narges/agent-benchmark/reference-bd-arrest/an-%x-%j.out
#SBATCH --error=/projects/props/Narges/agent-benchmark/reference-bd-arrest/an-%x-%j.err
set -u
B=/projects/props/Narges/agent-benchmark/reference-bd-arrest
PY=/projects/props/Narges/software/postproc-venv/bin/python3
for s in seed101 seed202 seed303; do
  echo "############ $s"
  $PY "$B/ref_arrest.py" --seed-dir "$B/$s" --out "$B/arrest_$s.json"
done
echo ALL DONE; ls -l $B/arrest_*.json
