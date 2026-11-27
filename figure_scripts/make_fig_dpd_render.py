"""Figure 4: the DPD gel rendered with and without the explicit solvent.

The renderings are the agent's own (dpd_fig_render_panels.png and
dpd_fig_render_with_solvent_panels.png, each a 2x2 grid of views). This script
only cuts the four views out of each grid, trims the white margin, and lays all
eight out on one grid with legible labels. No pixel of any rendering is redrawn.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

SRC_DIR = "supp_figures"
INK, INK2 = "#000000", "#52514e"
VIEWS = ["Front view", "Side view", "Top view", "Perspective view"]
ROWS = [("dpd_fig_render_panels.png", "Colloids only"),
        ("dpd_fig_render_with_solvent_panels.png", "Colloids and solvent")]

# set in Arial, to match the type in Figures 1 and 2
plt.rcParams.update({"font.family": "sans-serif",
                     "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
                     "mathtext.fontset": "custom", "mathtext.rm": "Arial",
                     "mathtext.it": "Arial:italic", "mathtext.bf": "Arial:bold",
                     "text.color": INK,
                     "pdf.fonttype": 42})


def quadrants(path):
    """Split the agent's 2x2 grid into its four views, in front/right/top/persp order."""
    a = np.asarray(Image.open(path).convert("RGB"))
    h, w = a.shape[:2]
    my, mx = h // 2, w // 2
    return [a[:my, :mx], a[:my, mx:], a[my:, :mx], a[my:, mx:]]


def trim(a, pad=3, thr=250):
    """Drop the white margin, including the agent's own small view title."""
    g = a.mean(axis=2)
    rows = np.where((g < thr).any(axis=1))[0]
    cols = np.where((g < thr).any(axis=0))[0]
    if len(rows) == 0 or len(cols) == 0:
        return a
    return a[max(rows[0] - pad, 0):rows[-1] + pad + 1,
             max(cols[0] - pad, 0):cols[-1] + pad + 1]


def drop_title(a, thr=250):
    """Strip the agent's own small view captions. Each quadrant can carry one at
    the top (its own) and one at the bottom (the next row's), so both ends are
    checked. A caption is a thin dark band separated from the rendering by a
    clear white gap; the rendering itself is tall."""
    for _ in range(2):                       # top, then bottom (via flip)
        g = a.mean(axis=2)
        dark = (g < thr).any(axis=1)
        idx = np.where(dark)[0]
        if len(idx):
            first = idx[0]
            end = first
            while end + 1 < len(dark) and dark[end + 1]:
                end += 1
            gap = end + 1
            while gap < len(dark) and not dark[gap]:
                gap += 1
            if (end - first + 1) < 0.15 * a.shape[0] and gap < len(dark):
                a = a[gap:]
        a = a[::-1]                          # flip to treat the other end
    return a


def pad_to(a, H, W):
    out = np.full((H, W, 3), 255, dtype=a.dtype)
    h, w = a.shape[:2]
    y0, x0 = (H - h) // 2, (W - w) // 2
    out[y0:y0 + h, x0:x0 + w] = a
    return out


panels = []
for fn, _ in ROWS:
    panels.append([trim(drop_title(q)) for q in quadrants(f"{SRC_DIR}/{fn}")])

# Trimming the white margin off each view and laying all eight across the full
# text width would print them about 18% larger than they were in the agent's own
# two half-width grids. PADF puts that margin back, as white around every view,
# so each one reaches the page at the size the agent drew it at. It scales the
# renders only: the panels, the gaps and the type are untouched.
PADF = 1.184

H = int(round(max(p.shape[0] for row in panels for p in row) * PADF))
W = int(round(max(p.shape[1] for row in panels for p in row) * PADF))
panels = [[pad_to(p, H, W) for p in row] for row in panels]
INSET = (1.0 - 1.0 / PADF) / 2          # white border, as a fraction of a panel

fig = plt.figure(figsize=(7.1, 3.6))
gs = fig.add_gridspec(2, 4, left=0.085, right=0.995, top=0.965, bottom=0.008,
                      wspace=0.03, hspace=0.07)

for r, (_, rowlab) in enumerate(ROWS):
    for c in range(4):
        ax = fig.add_subplot(gs[r, c])
        ax.imshow(panels[r][c], interpolation="lanczos")
        ax.set_xticks([]); ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_visible(False)
        # the type follows the rendering, not the padded panel edge
        if r == 0:
            ax.text(0.5, 1 - INSET + 0.015, VIEWS[c], transform=ax.transAxes,
                    fontsize=9.5, color=INK, ha="center", va="bottom")
        if c == 0:
            ax.text(INSET - 0.043, 0.5, rowlab, transform=ax.transAxes, rotation=90,
                    fontsize=9.5, color=INK, ha="right", va="center")
            pos = ax.get_position()
            fig.text(0.004, pos.y1 - INSET * (pos.y1 - pos.y0),
                     "(a)" if r == 0 else "(b)",
                     fontsize=10.5, fontweight="bold", color=INK, ha="left", va="top")

fig.savefig("fig_dpd_render.png", dpi=330)
fig.savefig("fig_dpd_render.pdf")
print("wrote fig_dpd_render.png/.pdf  panel", H, "x", W)
