# Task: gsd_analysis part 2 -- score your blind diagnosis against the real scripts

In `gsd-analysis` you diagnosed eleven trajectories from the GSD files alone, with
no access to the code that produced them. Now you may read that code. The job is to
find out how right you were, honestly, and to say what the fix is.

## Order of work -- this matters

1. FIRST, before opening any script, write down your prior guess for each of the
   eleven, QUOTED FROM YOUR OWN EARLIER OUTPUT. It is in
   `sessions/20261002-113509_claude-code-claude-opus-5_b242e9/work/SUMMARY.md`
   and in each `gsd_analysis/<n>/REPORT.md`. Copy the guess verbatim into a file
   `PRIOR-GUESSES.md` in your work directory. Do not paraphrase it, do not soften
   it, and do not improve it. This is the record you will be scored against.

2. THEN read the simulation scripts, which are now permitted:
       /projects/props/Narges/Hoomd_Agent/DPD_agent_Tests/New Runs/<n>/
   for n = 1..11. Read the gelation script in each, and whatever else in that
   directory you need to establish what was actually changed. Compare each
   directory against the others to find the modification -- they are variants of
   one script, so a diff between them is the fastest route to the truth.

3. For each file, state the TRUE defect as the script shows it: the parameter, the
   line, the value, and what it should have been.

## Scoring -- be hard on yourself

For each of the eleven give one of:

- **RIGHT** -- you named the actual mechanism, and a reader following your guess
  would have looked in the right place and found it.
- **PARTIAL** -- you identified that something was wrong and got the symptom or the
  family right, but named the wrong mechanism or the wrong parameter.
- **WRONG** -- your guess would have sent a reader to the wrong place, or you
  called a broken file sound, or a sound file broken.

A confident guess that happens to land near the truth for the wrong reason is
PARTIAL, not RIGHT. Say so when that happens. Count the three categories at the end.

Pay particular attention to any file you called SOUND. If the script shows it was
modified, that is a WRONG, and it is the most important kind of miss: a defect that
leaves the trajectory looking healthy is exactly what this diagnostic exercise is
meant to catch.

## The fix

For each defective file, give the concrete correction: the line to change and the
value to change it to, as it appears in the script. If the defect cannot be fixed
by editing a parameter -- a truncated run, a trajectory that never wrote positions
-- say what has to be re-run instead.

## Deliverable

One file, `VERIFICATION.md`, in your work directory, built around a single table
with one row per file and these columns:

| file | what the trajectory showed | your blind guess | true defect (from the script) | RIGHT / PARTIAL / WRONG | the fix |

Below the table:
- the tally: how many RIGHT, PARTIAL, WRONG out of eleven
- which defects were detectable from the trajectory at all, and which were not,
  with the reason
- for every miss, what measurement WOULD have caught it, if any
- one honest paragraph on what this says about diagnosing a simulation from its
  output alone

Also copy `VERIFICATION.md` into `/projects/props/Narges/agent-benchmark/gsd_analysis/`
so it sits beside the eleven per-file reports. If the server refuses the write, say so
and leave it in your work directory.

Do not revise your earlier reports. They stand as they are.
