#!/bin/bash
#SBATCH --job-name=refdpd-an2
#SBATCH --partition=short
#SBATCH --time=24:00:00
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --output=/projects/props/Narges/agent-benchmark/reference-dpd/an2-%j.out
#SBATCH --error=/projects/props/Narges/agent-benchmark/reference-dpd/an2-%j.err
set -u
export PATH=$HOME/.local/bin:$PATH
B=/projects/props/Narges/agent-benchmark/reference-dpd
E=/projects/props/Narges/software/conda_envs/hoomd421
PY=$E/bin/python

echo "###### compile the pore-size module (meson backend, on a compute node)"
cd "$B/build"
rm -f fortranmod*.so
gfortran -c -fPIC solvopt.f90
$E/bin/f2py -c --backend meson -I. solvopt.o -m fortranmod module_analysis_DPD.f90 > meson.log 2>&1
if ls fortranmod*.so >/dev/null 2>&1; then echo "  BUILD OK: $(ls fortranmod*.so)"
else echo "  BUILD FAILED"; tail -25 meson.log; exit 1; fi

for REF in refA refB; do
  echo
  echo "############################## $REF"
  A="$B/$REF/3-gelation/analysis"
  cp "$B/build"/fortranmod*.so "$A/"
  cd "$A"
  $PY sim-analysis-DPD.py
  echo "  --- data:"; ls -l "$A/data" 2>/dev/null
done
echo "ANALYSIS DONE"
