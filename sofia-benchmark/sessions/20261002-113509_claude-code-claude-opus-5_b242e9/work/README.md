# gsd-analysis — 02 October 2026

| | |
|---|---|
| Task | `gsd-analysis` |
| Agent | claude-code |
| Model | claude-opus-5 |
| Date | 2026-10-02 11:57 |
| Time taken | 0h 22m |
| Result | **success** |

## What was asked

  Eleven DPD colloid gelation trajectories; diagnose each as SOUND or ANOMALOUS from the GSD files alone. WRITE-UP ONLY continuation: measurements already on disk in the prior session's outputs/ and figures/.

## What the agent did

Eleven simulation files of the same kind of system were given to me, and the job was to say for each one whether it is a good simulation or a broken one, using only the files themselves. An earlier run of mine had already done all the measuring but its connection dropped before it wrote anything up, so this time I read those measurements back, put all eleven side by side in one table, and worked out my own answer for each file.

One file is good: file 2. The other ten are each broken, and they are not broken in the same way. The single most useful thing I found is that all eleven files start from exactly the same snapshot, down to the last digit. That means the starting energy of each file tells you directly what forces were used in it, with nothing else getting in the way. Read that way: file 4's repulsion is about 18 times too strong, which froze its solvent solid; file 8's has the wrong sign, so it pulls instead of pushes and the solvent collapsed in on itself before the run died a third of the way through; file 7 has essentially no forces at all, so its particles fly in straight lines and pass through each other; file 10 lost the solvent's repulsion, so the solvent drifts straight through the colloids; files 9 and 11 both carry an extra long-range push between the colloids that keeps them apart so no gel can ever form, and file 11 has file 10's problem on top of that. Of the files whose starting energy looks normal, file 1 simply has no stickiness so nothing ever clumps, file 3 has its colloids running about sixteen times hotter than the liquid around them and ploughing through each other, and file 5's pressure is badly wrong in a way its own energy and structure cannot explain.

File 6 is a different kind of problem. The simulation behind it looks fine from the numbers it recorded, but the file only saved the particle positions once, at the start, so all later frames are just copies of the first. I checked the installed software to confirm how that happens, and it matches exactly. I still had to call it bad, because almost nothing can be checked without positions.

I wrote a report for each of the eleven into its own folder, as asked, plus one summary with everything in a single table and a figure comparing all eleven. Where I am guessing at the cause rather than measuring it I said so in each report; file 5 is the one I am least sure about.

## Cluster jobs

```
  (none)
```

## What is in this folder

| folder | contents |
|---|---|
| `scripts/` | every script the agent wrote |
| `outputs/` | trajectories (`.gsd`) and analysis results (`.json`) |
| `figures/` | the plots and renders (`fig_*.png`) |
| `logs/` | Slurm output and the generated job files |
| `.history/` | earlier versions of every script, one per rewrite |

Main results: /projects/props/Narges/agent-benchmark/gsd_analysis/1..11/REPORT.md, SUMMARY.md, figures/fig_cohort.png, outputs/cohort_table.json, outputs/extras.json, reports/1..11-REPORT.md, scripts/extract_cohort.py, scripts/extract_extras.py, scripts/write_reports.py, scripts/write_summary.py

`REPORT.md` next to this file is the scorecard for this run — outcome,
compliance, effort, cost, problems and the human grade — in the same layout
for every agent, so two runs can be read side by side.

The full record of the run — every tool call with timings, the problems hit,
and the final scorecard — is one level up in `events.jsonl`, `issues.jsonl`
and `metrics.json`.
