#!/bin/bash
# The decision layer: rebuild the extension table against the FINAL baselines,
# split it per run, then the verdict, the slope trend extrapolation and the
# protocol-sensitivity sweep for each run.
#
# The sensitivity sweep is run because a negative arrest result has to be
# shown to be a property of the physics and not of where the window edges were
# put.  It re-measures the slope under twelve defensible readings of the
# protocol (late window = last half / quarter / eighth, longest lag =
# window/2 / /4 / /8, half-decade and two-decade fits, and no COM removal).
set -uo pipefail
cd "$(dirname "$0")/.."

# SKIP_TABLE=1 skips the rebuild, for use while the table keeper job owns the
# table (both write the same file and would race).
if [ "${SKIP_TABLE:-0}" = "1" ]; then
  echo "################ table rebuild SKIPPED (SKIP_TABLE=1) ################"
else
  echo "################ final extension table ################"
  bash scripts/build_table.sh outputs/arrest-table.json
fi
python scripts/split_table.py --table outputs/arrest-table.json \
  --prefix outputs/arrest-table-

for RUN in A B; do
  GEL=$(ls outputs/Run${RUN}-Gelation-part*.gsd 2>/dev/null | sort)
  [ -z "$GEL" ] && continue
  CAP=$([ "$RUN" = A ] && echo 300000000 || echo 200000000)
  RI=$(ls outputs/Run${RUN}-Gelation-part*-runinfo.json 2>/dev/null | sort | tail -1)
  echo
  echo "################ run $RUN verdict ################"
  python scripts/verdict.py \
    --gel outputs/run${RUN}-gel-analysis.json \
    --eq outputs/run${RUN}-eqbase-analysis.json \
    --arrest outputs/arrest-table-${RUN}.json \
    --runinfo "$RI" \
    --equilibration outputs/run${RUN}-equilibration.json \
    --gel-start outputs/run${RUN}-gel-start.json \
    --max-steps-allowed "$CAP" \
    --out outputs/run${RUN}-verdict.json

  echo
  echo "################ run $RUN slope trend ################"
  python scripts/arrest_trend.py --table outputs/arrest-table-${RUN}.json \
    --threshold 0.35 --out outputs/run${RUN}-arrest-trend.json

  echo
  echo "################ run $RUN protocol sensitivity ################"
  python scripts/arrest_sensitivity.py --gel $GEL \
    --out outputs/run${RUN}-arrest-sensitivity.json
done

echo "DONE verdicts"
