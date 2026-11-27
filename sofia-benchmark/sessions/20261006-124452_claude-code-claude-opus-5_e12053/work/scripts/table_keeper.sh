#!/bin/bash
# Rebuild the extension table every --interval seconds for as long as the
# gelation jobs run, so the slope-against-steps history is always on disk and
# an interruption at any moment leaves a usable record.
#
# It rebuilds from scratch each time (every row against the same baseline) and
# writes outputs/arrest-table.{json,md,csv} plus a timestamped log, so nothing
# depends on this process surviving.
#
# Do not run build_table.sh by hand while this is alive -- both write the same
# table and would race.  scancel it first.
#
# Usage: bash scripts/table_keeper.sh [interval_s] [max_rounds]
set -uo pipefail
cd "$(dirname "$0")/.."
INTERVAL="${1:-1200}"
ROUNDS="${2:-30}"

for i in $(seq 1 "$ROUNDS"); do
  echo "############################################################"
  echo "### table keeper round $i/$ROUNDS at $(date -Is)"
  echo "############################################################"
  bash scripts/build_table.sh outputs/arrest-table.json 2>&1 | tail -40
  cp -f outputs/arrest-table.md "outputs/arrest-table-round$(printf '%02d' "$i").md" 2>/dev/null || true

  # stop early once both gelation chains are out of the queue
  LEFT=$(squeue -h -u "$USER" -o "%j" | grep -c 'gel-' || true)
  echo "### gelation jobs still queued or running: $LEFT"
  if [ "${LEFT:-0}" -eq 0 ] && [ "$i" -gt 1 ]; then
    echo "### all gelation jobs finished -- keeper stopping after a final rebuild"
    bash scripts/build_table.sh outputs/arrest-table.json 2>&1 | tail -40
    break
  fi
  sleep "$INTERVAL"
done
echo "### table keeper done at $(date -Is)"
