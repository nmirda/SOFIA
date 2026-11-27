#!/usr/bin/env bash
# Structural + connectivity post-processing on six representative temperatures
# spanning the whole sweep.  Submit with:
#   submit_job("bash scripts/run_postproc.sh", gpu=False, cpus=1)
set -u
mkdir -p outputs/struct

# The continuum-percolation transition for this fluid sits between d = 0.6 and
# d = 0.7 r_c, so the grid is refined there.
DIST="0.15 0.2 0.25 0.3 0.35 0.4 0.45 0.5 0.55 0.58 0.60 0.62 0.64 0.66 0.68 0.70 0.75 0.8 0.9 1.0"

run_one () {
  local tag="$1" kT="$2"
  local gsd="outputs/sweep/${tag}.gsd"
  if [ ! -s "$gsd" ]; then echo "MISSING $gsd"; return 1; fi
  python scripts/structure.py --gsd "$gsd" --kT "$kT" --label "$tag" \
      --frame-stride 2 --out "outputs/struct/struct_${tag}.json" || return 1
  python scripts/connectivity.py --gsd "$gsd" --kT "$kT" --label "$tag" \
      --frame-stride 10 --distances $DIST \
      --out "outputs/struct/conn_${tag}.json" || return 1
}

fail=0
run_one sw_kT1em06_s1      1e-6   || fail=1
run_one sw_kT0p0001_s0     1e-4   || fail=1
run_one sw_kT0p001_s0      1e-3   || fail=1
run_one sw_kT0p01_s0       1e-2   || fail=1
run_one sw_kT1_s0          1.0    || fail=1
run_one sw_kT10_s0         10.0   || fail=1

# a hard failure, not a skip: a missing input must not look like success
if [ "$fail" -ne 0 ]; then
  echo "POSTPROC FAILED"; exit 1
fi

n_struct=$(ls outputs/struct/struct_*.json 2>/dev/null | wc -l)
n_conn=$(ls outputs/struct/conn_*.json 2>/dev/null | wc -l)
echo "struct files: $n_struct   conn files: $n_conn"
if [ "$n_struct" -ne 6 ] || [ "$n_conn" -ne 6 ]; then
  echo "EXPECTED 6 OF EACH"; exit 1
fi
echo "postproc OK"
