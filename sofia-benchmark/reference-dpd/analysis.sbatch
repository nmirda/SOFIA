#!/bin/bash
#SBATCH --job-name=refdpd-an
#SBATCH --partition=short
#SBATCH --time=24:00:00
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --output=/projects/props/Narges/agent-benchmark/reference-dpd/an-%j.out
#SBATCH --error=/projects/props/Narges/agent-benchmark/reference-dpd/an-%j.err
set -u
B=/projects/props/Narges/agent-benchmark/reference-dpd
PY=/projects/props/Narges/software/conda_envs/hoomd421/bin/python
F2PY=/projects/props/Narges/software/conda_envs/hoomd421/bin/f2py

echo "###### fix the non-ASCII apostrophes that break f2py (COMMENTS ONLY, lines 839-840)"
cd "$B/build"
$PY - <<'PYFIX'
p = "module_analysis_DPD.f90"
raw = open(p, "rb").read()
n = raw.count("’".encode())
raw = raw.replace("’".encode(), b"'")
open(p, "wb").write(raw)
print(f"  replaced {n} U+2019 characters with ASCII apostrophes (comment text only)")
PYFIX

echo "###### compile"
rm -f fortranmod*.so
gfortran -c -fPIC solvopt.f90
$F2PY -c -I. solvopt.o -m fortranmod module_analysis_DPD.f90 > f2py.log 2>&1
if ls fortranmod*.so >/dev/null 2>&1; then echo "  BUILD OK: $(ls fortranmod*.so)"; else
  echo "  BUILD FAILED"; tail -30 f2py.log; exit 1; fi

for REF in refA refB; do
  echo
  echo "############################## $REF analysis"
  A="$B/$REF/3-gelation/analysis"
  cp "$B/build"/fortranmod*.so "$A/"
  cd "$A"
  ls -l ../Gelation-DPD.gsd 2>/dev/null || { echo "  no gelation file, skipping"; continue; }
  $PY sim-analysis-DPD.py
  echo "  --- data produced:"; ls -l "$A/data" 2>/dev/null
done
echo "ANALYSIS DONE"
