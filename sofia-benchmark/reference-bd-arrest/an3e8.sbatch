#!/bin/bash
#SBATCH --job-name=refbd-an3e8
#SBATCH --partition=short
#SBATCH --time=24:00:00
#SBATCH --nodes=1 --ntasks=1 --cpus-per-task=4 --mem=64G
#SBATCH --output=/projects/props/Narges/agent-benchmark/reference-bd-arrest/an3e8-%j.out
#SBATCH --error=/projects/props/Narges/agent-benchmark/reference-bd-arrest/an3e8-%j.err
B=/projects/props/Narges/agent-benchmark/reference-bd-arrest
PY=/projects/props/Narges/software/postproc-venv/bin/python3
for s in seed101 seed202 seed303; do
  G=$B/$s/3-gelation
  echo "### $s"
  $PY $B/ref_arrest_3e8.py --seed-dir $B/$s --gel "$G/Gelation-BD.gsd,$G/Gelation-BD-part02.gsd" --out $B/arrest_${s}_3e8.json
done
echo ALL DONE
