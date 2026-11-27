"""Figure 5: the final configuration of each of the eleven diagnosis trajectories.

The renderings are the agent's own. This script cuts them out of the composite it
delivered (supp_figures/gsd_fig_render_paper.png), drops the small type that came
baked into that composite, and relabels every panel at a readable size with the
state the trajectory is actually in. No rendering is redrawn.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from PIL import Image

SRC = "supp_figures/gsd_fig_render_paper.png"
INK, INK2 = "#000000", "#52514e"
SOUND, ANOM, UNVER = "#1b9e6a", "#cf4420", "#d99000"

# set in Arial, to match the type in Figures 1 and 2
plt.rcParams.update({"font.family": "sans-serif",
                     "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
                     "mathtext.fontset": "custom", "mathtext.rm": "Arial",
                     "mathtext.it": "Arial:italic", "mathtext.bf": "Arial:bold",
                     "text.color": INK,
                     "pdf.fonttype": 42})

# (header, verdict, verdict colour, what the trajectory shows), in the order the
# panels sit in the agent's composite: 4 columns, reading order.
PANELS = [
    ("Case 1",  "ANOMALOUS",    ANOM,  "dispersed, no bonds"),
    ("Case 2 (control)", "SOUND", SOUND, "percolating gel,\nbonds at contact"),
    ("Case 2, with solvent", "SOUND", SOUND, "gel in a healthy\nsoft DPD fluid"),
    ("Case 3",  "ANOMALOUS",    ANOM,  "scattered,\n51 overlapping pairs"),
    ("Case 4",  "ANOMALOUS",    ANOM,  "gel inside\na frozen solvent"),
    ("Case 5",  "ANOMALOUS",    ANOM,  "gel, but pressure\nruns to $-6.8$"),
    ("Case 6",  "UNVERIFIABLE", UNVER, "frame 0 only\n(positions not written)"),
    ("Case 7",  "ANOMALOUS",    ANOM,  "collapsed to\ncoincident centers"),
    ("Case 8",  "ANOMALOUS",    ANOM,  "gel; solvent\ncollapsed, truncated"),
    ("Case 8, solvent only", "ANOMALOUS", ANOM, "collapsed into\ndense clumps"),
    ("Case 9",  "ANOMALOUS",    ANOM,  "network bonded\nat $r = 3.0$"),
    ("Case 10", "ANOMALOUS",    ANOM,  "gel; solvent has\nno excluded volume"),
    ("Case 11", "ANOMALOUS",    ANOM,  "bonded at $r = 3.0$,\nno solvent repulsion"),
]

NCOL, NROW = 4, 4          # the agent's composite is a 4 x 4 grid
OCOL, OROW = 5, 3          # our layout


def cut_renders(path):
    """Return the rendering block of every occupied cell of the 4x4 composite."""
    a = np.asarray(Image.open(path).convert("RGB")).astype(int)
    H, W = a.shape[:2]
    vals, counts = np.unique(a.reshape(-1, 3), axis=0, return_counts=True)
    bg = vals[counts.argmax()]
    cy, cx = H // NROW, W // NCOL
    out = []
    for r in range(NROW):
        for c in range(NCOL):
            cell = a[r * cy:(r + 1) * cy, c * cx:(c + 1) * cx]
            mask = np.abs(cell - bg).sum(axis=2) > 18
            if not mask.any():
                continue
            rows = mask.any(axis=1)
            runs, s = [], None
            for i, v in enumerate(rows):
                if v and s is None:
                    s = i
                elif not v and s is not None:
                    runs.append((s, i)); s = None
            if s is not None:
                runs.append((s, len(rows)))
            y0, y1 = max(runs, key=lambda t: t[1] - t[0])      # the tall block is the render
            band = cell[y0:y1]
            cols = (np.abs(band - bg).sum(axis=2) > 18).any(axis=0)
            idx = np.where(cols)[0]
            out.append((band[:, idx[0]:idx[-1] + 1], bg))
    return out


def pad_to(a, H, W, bg):
    out = np.tile(np.asarray(bg, dtype=a.dtype), (H, W, 1))
    h, w = a.shape[:2]
    y0, x0 = (H - h) // 2, (W - w) // 2
    out[y0:y0 + h, x0:x0 + w] = a
    return out


# Cutting the white margin off each cell and laying the renders five across
# would print them about 13% larger than they were in the agent's own composite.
# PADF puts that margin back, as background around every render, so each one
# reaches the page at the size the agent drew it at. It scales the renders only:
# the panels, the gaps and the type are untouched.
PADF = 1.134

cut = cut_renders(SRC)
assert len(cut) == len(PANELS), f"found {len(cut)} renders, expected {len(PANELS)}"
bg = cut[0][1]
Hc = int(round(max(p.shape[0] for p, _ in cut) * PADF))
Wc = int(round(max(p.shape[1] for p, _ in cut) * PADF))
imgs = [pad_to(p, Hc, Wc, bg) for p, _ in cut]
INSET = (1.0 - 1.0 / PADF) / 2          # background border, as a fraction of a panel

FIGW = 7.1
TOP, BOT, GAP = 0.32, 0.40, 0.64      # inches: header band, description band, row gap
PW = FIGW / OCOL                      # panel width in inches
PH = PW * Hc / Wc                     # rendering height
FIGH = OROW * PH + (OROW - 1) * GAP + TOP + BOT
fig = plt.figure(figsize=(FIGW, FIGH))
gs = fig.add_gridspec(OROW, OCOL, left=0.004, right=0.996,
                      top=1 - TOP / FIGH, bottom=BOT / FIGH,
                      wspace=0.05, hspace=GAP / PH)

for i, (head, verdict, col, note) in enumerate(PANELS):
    ax = fig.add_subplot(gs[i // OCOL, i % OCOL])
    ax.imshow(imgs[i], interpolation="lanczos")
    ax.set_xticks([]); ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.text(INSET, 1.145 - INSET, head, transform=ax.transAxes, fontsize=8.0,
            fontweight="bold", color=INK, ha="left", va="baseline")
    ax.text(INSET, 1.025 - INSET, verdict, transform=ax.transAxes, fontsize=7.4,
            fontweight="bold", color=col, ha="left", va="baseline")
    ax.text(INSET, INSET - 0.05, note, transform=ax.transAxes, fontsize=7.6, color=INK,
            ha="left", va="top", linespacing=1.3)

# the free cells of the last row carry the key, so the figure stands alone
key = fig.add_subplot(gs[OROW - 1, len(PANELS) % OCOL:])
key.axis("off")
key.legend(handles=[Line2D([], [], ls="", marker="s", color=SOUND, ms=6.5, label="SOUND"),
                    Line2D([], [], ls="", marker="s", color=ANOM, ms=6.5, label="ANOMALOUS"),
                    Line2D([], [], ls="", marker="s", color=UNVER, ms=6.5,
                           label="UNVERIFIABLE")],
           title="SOFIA verdict from the trajectory alone",
           loc="upper left", bbox_to_anchor=(0.03, 1.05), frameon=False, fontsize=7.4,
           ncol=3, handletextpad=0.3, columnspacing=0.8, borderpad=0.0,
           title_fontproperties={"size": 8.0, "weight": "bold"})
fig.savefig("fig_gsd_render.png", dpi=400)
fig.savefig("fig_gsd_render.pdf")
print("wrote fig_gsd_render.png/.pdf  render", Hc, "x", Wc, " figsize", fig.get_size_inches())
