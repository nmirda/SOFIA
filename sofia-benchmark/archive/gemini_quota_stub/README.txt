Two abandoned Gemini attempts, 2026-09-22. Neither is a benchmark result.

20260922-191625_..._993abc   24 calls, figure-only re-run. Abandoned because it
                             copied outputs from its own 09-21 session rather
                             than starting clean, so the cost was not comparable.
20260922-192146_..._7ce811   23 calls, 7.3 min. Full re-run launched with
                             --output-format json to capture cost. Killed by the
                             Antigravity free-tier quota:
                             "Individual quota reached ... Resets in 139h25m56s."
                             Usage captured before it died (the only real cost
                             data we have for Gemini):
                               input 140,283 / output 9,565 / cache read 1,120,042
                               = $0.225 for 23 of an expected ~118 tool calls.
                             Quota resets ~2026-09-28 15:00.

The LIVE Gemini round-2 results are back in sessions/:
  20260921-145522_..._f3cdda   main run,    118 calls, 67.8 min
  20260921-190000_..._afb41f   figure pass,  45 calls, 10.0 min
