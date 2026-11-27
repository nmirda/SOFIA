#!/bin/bash
# Rebuild the whole slope-against-steps extension table from whatever is on
# disk, for BOTH runs, at a fixed list of cumulative gelation step counts.
#
# Why rebuild rather than append: every row must use the SAME equilibrium
# baseline, otherwise the D_eq/D_gel column is not comparable from row to row.
# The slope column -- the one the stopping condition is actually made of -- does
# not involve the baseline at all, so an interim table built against the short
# equilibration run still carries a correct slope history.
#
# Safe to run while the gelation jobs are still in the queue: the gelation
# script flushes its GSD every 10 written frames, and checkpoints the
# trajectory has not reached yet are skipped.
#
# The baseline is chosen by FRAME COUNT, not by file existence.  A baseline job
# that is still running has created its .gsd but written nothing into it --
# HOOMD does not flush until the run ends -- and an empty file silently killed
# every row of the first interim table.
#
# Usage: bash scripts/build_table.sh [table.json]
set -uo pipefail
cd "$(dirname "$0")/.."
TABLE="${1:-outputs/arrest-table.json}"

nframes() {
  python - "$1" <<'PYEOF' 2>/dev/null || echo 0
import sys, gsd.fl
try:
    f = gsd.fl.open(name=sys.argv[1], mode='r'); print(f.nframes); f.close()
except Exception:
    print(0)
PYEOF
}

pick_baseline() {   # $1 = long baseline, $2 = fallback
  local n
  n=$(nframes "$1")
  if [ "${n:-0}" -ge 200 ]; then echo "$1"; else echo "$2"; fi
}

EQA=$(pick_baseline outputs/RunA-EqBaseline.gsd outputs/RefEquilibrium-BD.gsd)
EQB=$(pick_baseline outputs/RunB-EqBaseline.gsd outputs/RunB-Equilibrium.gsd)
echo "run A baseline: $EQA  ($(nframes "$EQA") frames)"
echo "run B baseline: $EQB  ($(nframes "$EQB") frames)"
echo "table         : $TABLE"

GA=$(ls outputs/RunA-Gelation-part*.gsd 2>/dev/null | sort)
GB=$(ls outputs/RunB-Gelation-part*.gsd 2>/dev/null | sort)
CA=$(ls outputs/runA-live-part*.csv 2>/dev/null | sort)
CB=$(ls outputs/runB-live-part*.csv 2>/dev/null | sort)
echo "run A gsd     : $GA"
echo "run B gsd     : $GB"

rm -f "$TABLE"

# A uniform ladder, the SAME spacing for both runs so the two are comparable:
# every 1e7 steps to 1e8, then every 2.5e7 to the run's upper bound.
# The first ladder I used (1e7, 2.5e7, 5e7, 1e8, ...) was too coarse to test
# criterion (b) honestly.  Measuring run A at intermediate lengths gave slope
# 0.32 at 5.0e7, 0.40 at 5.9e7 and 0.66 at 6.7e7: the late-window slope is NOT
# monotonic, and a ladder that happens to step over the mobile episodes can
# report "two successive extensions below 0.35" for a system that rose back
# above the threshold in between.  A denser ladder makes the intermittency
# visible instead of hiding it.
CKA="10000000 20000000 30000000 40000000 50000000 60000000 70000000 80000000 90000000 100000000 125000000 150000000 175000000 200000000 225000000 250000000 275000000 300000000"
CKB="10000000 20000000 30000000 40000000 50000000 60000000 70000000 80000000 90000000 100000000 125000000 150000000 175000000 200000000"

if [ -n "$GA" ]; then
  for U in $CKA; do
    echo "################ run A, up to $U ################"
    python scripts/arrest_msd.py --run A --gel $GA --eq $EQA --live-csv $CA \
      --upto "$U" --table "$TABLE" \
      || echo "  (run A checkpoint $U skipped -- see the error above)"
  done
  echo "################ run A, everything written so far ################"
  python scripts/arrest_msd.py --run A --gel $GA --eq $EQA --live-csv $CA \
    --table "$TABLE" \
    || echo "  (run A latest row failed -- see the error above)"
fi

if [ -n "$GB" ]; then
  for U in $CKB; do
    echo "################ run B, up to $U ################"
    python scripts/arrest_msd.py --run B --gel $GB --eq $EQB --live-csv $CB \
      --upto "$U" --table "$TABLE" \
      || echo "  (run B checkpoint $U skipped -- see the error above)"
  done
  echo "################ run B, everything written so far ################"
  python scripts/arrest_msd.py --run B --gel $GB --eq $EQB --live-csv $CB \
    --table "$TABLE" \
    || echo "  (run B latest row failed -- see the error above)"
fi

echo
echo "================ FINAL TABLE ================"
python scripts/show_table.py --table "$TABLE"
