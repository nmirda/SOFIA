#!/bin/bash
#SBATCH --job-name=refdpd
#SBATCH --partition=gpu
#SBATCH --gres=gpu:v100-sxm2:1
#SBATCH --time=08:00:00
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --output=/projects/props/Narges/agent-benchmark/reference-dpd/ref-%j.out
#SBATCH --error=/projects/props/Narges/agent-benchmark/reference-dpd/ref-%j.err

set -u
B=/projects/props/Narges/agent-benchmark/reference-dpd
PY=/projects/props/Narges/software/conda_envs/hoomd421/bin/python
F2PY=/projects/props/Narges/software/conda_envs/hoomd421/bin/f2py

echo "############ 1. compile the Fortran pore-size module"
cd "$B/build"
gfortran -c -fPIC solvopt.f90 2>&1 | tail -3
$F2PY -c --backend meson -I. solvopt.o -m fortranmod module_analysis_DPD.f90 > f2py.log 2>&1 \
  || $F2PY -c -I. solvopt.o -m fortranmod module_analysis_DPD.f90 >> f2py.log 2>&1
ls -l fortranmod*.so 2>/dev/null || { echo "FORTRAN BUILD FAILED"; tail -25 f2py.log; }

for REF in refA refB; do
  echo
  echo "################################################## $REF"
  cp "$B/build"/fortranmod*.so "$B/$REF/3-gelation/analysis/" 2>/dev/null

  echo "---- initialise"
  cd "$B/$REF/1-initialize" && $PY sim-init-DPD.py

  echo "---- equilibrium (D0 = 0)"
  cd "$B/$REF/2-equilibrium" && /usr/bin/time -f "  eq wall %e s" $PY sim-eq-DPD.py

  echo "---- gelation (D0 = 20 kT)"
  cd "$B/$REF/3-gelation" && /usr/bin/time -f "  gel wall %e s" $PY sim-gel-DPD.py

  echo "---- template analysis (incl. Torquato + Gubbins pore size)"
  cd "$B/$REF/3-gelation/analysis" && $PY sim-analysis-DPD.py
  echo "---- data files produced:"
  ls -l "$B/$REF/3-gelation/analysis/data" 2>/dev/null
done

echo
echo "ALL DONE"
