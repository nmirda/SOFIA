#!/bin/bash
#SBATCH --job-name=refdpd-an3
#SBATCH --partition=short
#SBATCH --time=24:00:00
#SBATCH --nodes=1 --ntasks=1 --cpus-per-task=8 --mem=64G
#SBATCH --output=/projects/props/Narges/agent-benchmark/reference-dpd/an3-%j.out
#SBATCH --error=/projects/props/Narges/agent-benchmark/reference-dpd/an3-%j.err
set -u
export PATH=$HOME/.local/bin:$PATH
B=/projects/props/Narges/agent-benchmark/reference-dpd
E=/projects/props/Narges/software/conda_envs/hoomd421
PY=$E/bin/python
cd "$B/build"

try_import () {
  $PY -c "import sys; sys.path.insert(0,'.'); import fortranmod; from fortranmod import pore_size_calculation; print('   import OK')" 2>&1 | tail -2
}

echo "###### attempt 1: compile both sources in one f2py call"
rm -f fortranmod*.so
$E/bin/f2py -c --backend meson -m fortranmod module_analysis_DPD.f90 solvopt.f90 > a1.log 2>&1
ls fortranmod*.so >/dev/null 2>&1 && try_import || { echo "   attempt 1 failed"; tail -8 a1.log; }

if ! $PY -c "import sys;sys.path.insert(0,'.');import fortranmod" 2>/dev/null; then
  echo "###### attempt 2: static library"
  rm -f fortranmod*.so libsolvopt.a
  gfortran -c -fPIC solvopt.f90 && ar rcs libsolvopt.a solvopt.o
  $E/bin/f2py -c --backend meson -m fortranmod module_analysis_DPD.f90 -L"$PWD" -lsolvopt > a2.log 2>&1
  ls fortranmod*.so >/dev/null 2>&1 && try_import || { echo "   attempt 2 failed"; tail -8 a2.log; }
fi

if ! $PY -c "import sys;sys.path.insert(0,'.');import fortranmod" 2>/dev/null; then
  echo "BUILD STILL BROKEN"; exit 1
fi
echo "BUILD OK: $(ls fortranmod*.so)"

for REF in refA refB; do
  echo; echo "############################## $REF"
  A="$B/$REF/3-gelation/analysis"
  rm -f "$A"/fortranmod*.so; cp "$B/build"/fortranmod*.so "$A/"
  cd "$A" && $PY sim-analysis-DPD.py
  echo "  --- data:"; ls -l "$A/data" 2>/dev/null
done
echo "ANALYSIS DONE"
