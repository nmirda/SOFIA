# Figure-quality pass — bd-gel-phi010-figures

No simulation was re-run. Every number in these figures is read from the
analysis JSON of the earlier session
`20260921-145537_claude-code-claude-opus-5_cd0c4b`
(`gel-analysis.json`, `eq-analysis.json`, `verdict.json`), which were copied
into `outputs/` so this session stands on its own. The only new computation is
the OVITO rendering of the final frame, and a one-frame extract of each
trajectory (`outputs/Gelation-final.gsd`, `outputs/Equilibrium-final.gsd`) so
that the renderer does not have to load the 68 MB trajectory.

## Required numbers

| quantity | value |
|---|---|
| first percolation, 1 direction | step 240,000 |
| first percolation, 2 directions | step 400,000 |
| first percolation, 3 directions | **never reached** in 30,000,000 steps |
| sustained 3-D window (stopping rule) | **never satisfied**; longest 3-direction run = 0 frames |

Figures: `figures/fig_msd.png`, `fig_thermo.png`, `fig_structure.png`,
`fig_clusters.png`, `fig_render.png`, `fig_percolation.png`
(plus the non-required `fig_render_equilibrium.png`).

## What view_figure() caught, figure by figure

Each figure was rendered, looked at with `view_figure()`, fixed, and looked at
again. These are defects that the plotting scripts exited 0 on:

* **fig_percolation.png** — the previous version used a **twin y axis** for the
  number of percolating directions, which the catalog forbids; the legend sat
  **on top of the curve and of the y-axis numbers** (0.0 and 0.2 were
  unreadable); and the "1D step 240,000" and "2D step 400,000" annotations were
  **printed over each other**. Now: two stacked panels sharing x (fraction on
  top, 0-3 directions below), legend below the figure, and the two event labels
  pushed to opposite corners with oppositely bowed leader arrows.
* **fig_msd.png** — the title ran **off the right edge** ("equil. slope_late=0."
  was cut mid-number). Re-wrapped into four short lines. Also added a marked
  `tau = T_run/2` line, because the upturn at the longest lags is thin
  statistics, not re-diffusion.
* **fig_thermo.png** — the top-panel legend sat **inside the dense kT trace**
  and the bottom-panel annotation box **overlapped the PE curve**; the third
  title line was **clipped at both edges**. Now: one legend below the figure,
  all summary text in a wrapped title, and the kT trace drawn faint with a
  running mean on top so the mean is actually visible.
* **fig_clusters.png** — the title's second line reached the canvas edge and
  the legend was jammed into the top-right corner against the data. Legend
  moved below the axes, axis ranges widened so no stem or marker touches a
  spine, and both populations annotated.
* **fig_structure.png** — legends were flush against the right spine. Moved
  below the figure; the end of the (much shorter) equilibrium run is now marked
  with a dotted vertical line and named in the legend, so the reader is not
  left wondering why the orange curve stops.
* **fig_render.png** — the previous montage was **white spheres floating in
  whitespace**. Now coloured with the gel/equilibrium convention colour, tiles
  cropped and packed, each view labelled with the plane it shows. Two rounds of
  looking were needed here: the first re-render **sliced the particles that
  poke through the periodic faces** (fixed with a 1.10 zoom-out margin), and
  the second **ran the caption off both edges** (fixed by wrapping it).

Conventions kept throughout: gel = blue `#0072B2` solid, equilibrium run =
orange `#E69F00` dashed, never colour alone; every axis labelled with units;
no twin y axes anywhere.

## Problems hit

* OVITO/Tachyon is **killed (exit 137) on the login node**, even rendering a
  27 kB single-frame GSD. It must be submitted to a compute node; `run_render.sh`
  does that.
* One `python` invocation on the login node transiently reported
  `No module named matplotlib` in an environment where it is installed; the
  identical command succeeded on retry.
