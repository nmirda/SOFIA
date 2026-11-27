# Figure scripts

## Main text

| script | writes | notes |
|---|---|---|
| `make_fig_architecture.py` | `fig_architecture.png/.pdf` (Figure 2) | vector redraw of the PowerPoint schematic (slide 2 of `slides/Agent-presentation.pptx`): same wording, same color coding, laid out wide and tight, set in Times. The two icons are that slide's own, in `icons/` |
| `make_fig_dpd_render.py` | `fig_dpd_render.png/.pdf` (Figure 4) | cuts the four views out of the agent's two render grids and relabels them |
| `make_fig_gsd_render.py` | `fig_gsd_render.png/.pdf` (Figure 5) | cuts the thirteen renders out of the agent's composite and relabels them |

Figures 3 and 6 are built outside this repository, from the data they plot:

- Figure 3, `fig_llm_comparison.pdf`: `Manuscript's results/llm-comparison-figure/make_fig_llm.py`
- Figure 6, `fig_solvent_comparison.pdf`: `Manuscript's results/reference-solvent/make_fig_solvent.py`

## Supplementary figures

Figures S1 to S6 put the four agents' versions of one quantity side by side,
each set in one common format:

| script | writes | notes |
|---|---|---|
| `make_fig_si_msd.py` | `si_fig_msd` (Figure S1) | mean squared displacement, from `data/si_msd_curves.json` |
| `make_fig_si_quantities.py` | `si_fig_thermo`, `si_fig_structure`, `si_fig_clusters`, `si_fig_percolation` (Figures S2-S5) | from `data/si_agent_series.json` |
| `make_fig_si_dpd.py` | `si_fig_dpd_series`, `si_fig_dpd_thermo`, `si_fig_dpd_overlap`, `si_fig_dpd_pore`, `si_fig_dpd_msd` (Figures S7-S11) | the explicit-solvent DPD run, from `data/si_dpd_series.json` |
| `make_fig_si_gsd.py` | `si_fig_gsd_cohort`, `si_fig_gsd_temperature`, `si_fig_gsd_energy`, `si_fig_gsd_msd`, `si_fig_gsd_gofr`, `si_fig_gsd_pore` (Figures S12-S17) | the eleven diagnosis cases, from `data/si_gsd_series.json` |
| `make_fig_si_bd.py` | `si_fig_bd_arrest`, `si_fig_bd_percolation`, `si_fig_bd_render` (Figures S18-S20) | the arrest task at two system sizes, from `data/si_bd_series.json` and the agent's own render sheets |
| `make_fig_si_render.py` | `si_fig_render` (Figure S6) | four views per agent, one row each: the two sphere renderings cut out of the delivered images, the two marker plots redrawn from `data/si_render_positions.json` with the agents' own markers and cameras |

The series in both data files are the agents' own and are unchanged; each
file's header says where every one of them came from. They were captured on the
cluster with `capture_agent_figures.py`, kept here for the record: it runs an
agent's own figure script, unaltered, from that agent's own directory and
records the numbers each figure plots. On the cluster it sits in
`agent-benchmark/figure-refresh/capture.py`, with one sandbox directory per
agent beside it. Where an agent saved no series of its own (GPT-5.6-terra),
its own routine was re-run unchanged on its own trajectories.

`supp_figures/*.png` are the image files the agents delivered, kept unchanged.
`supp_figures/print/*.png` are the versions the supplement uses: the same
figures, produced by re-running each agent's own figure script on its own data.

`bigfont.py` is the wrapper that does it. It runs an agent's script untouched
and intercepts only the text:

- titles, axis labels, legend entries and in-plot notes are cut back to their
  opening clause, with what they carried moved into the figure captions;
- the canvas is drawn smaller, which is what makes the type larger relative to
  the figure and so larger once the figure is placed at a fixed width in print;
- anything that still does not fit its panel is eased down, and only then
  trimmed.

No data, curve, color, limit, marker or axis is touched, and the agents' own
files are never edited. On the cluster the wrapper and the copies it runs live
in `agent-benchmark/figure-refresh/`, one directory per agent or task, each
holding that session's `scripts/` and `outputs/`; `refresh.sbatch` and
`refresh2.sbatch` there re-run the lot.

`package_refreshed.py` takes the refreshed figures and pads the panels of each
sheet to one common frame, so that a row of them lines up at equal widths, and
writes them to `supp_figures/print/`. The three-dimensional renderings come from
a renderer rather than a plotting script, so for those it keeps the agent's own
image and only crops the title block off the top.
