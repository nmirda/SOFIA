"""Supplementary figures for the DPD, diagnosis and arrest tasks.

Same treatment as the BD sheets: the plots are the agents' own and are not
redrawn. This script crops the multi-line title block (and, where the agent added
one, the small-print footnote) off each image so the information can live in the
caption instead, and builds the two-panel figures from panels padded to a common
frame so that they are the same size.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

SRC = "supp_figures"
INK = "#0b0b0b"

# file : (number of leading title bands to drop, number of trailing bands to drop)
SINGLE = {
    "gsd_fig_temperature": (1, 1),
    "gsd_fig_energy":      (1, 1),
    "gsd_fig_msd":         (1, 1),
    "gsd_fig_gofr":        (1, 1),
    "gsd_fig_cohort":      (1, "legend"),   # footnote out, verdict key kept
    "gsd_fig_poresize":    (1, "legend"),   # same
    "dpd_fig_coordination": (2, 0),
    "dpd_fig_percolation":  (2, 0),
    "dpd_fig_temperature":  (2, 0),    # its last band is the legend: keep
    "dpd_fig_energy":       (2, 0),
    "dpd_fig_overlap":      (2, 0),
    "dpd_fig_poresize":     (2, 0),
    "dpd_fig_msd_late":     (2, 0),
    "bd_fig_arrest":        (1, 0),    # its last bands are the legend: keep
    "bd_fig_percolation":   (1, 0),
    "bd_fig_density_profile": (1, 0),
    "bd_fig_render_A":      (1, 1),
    "bd_fig_render_B":      (1, 1),
}

# figures built from two panels, laid out at one common frame size
# bd_fig_percolation and bd_fig_density_profile are too different in aspect to
# share a page, so each gets its own full-width figure (si_bd_fig_*.png above).
PAIRS = [("si_bd_render", ["bd_fig_render_A", "bd_fig_render_B"],
          # the agent already lettered the four views inside each render, so the
          # outer headings carry the run instead of another letter
          ["Run A, $N = 500$, $3\\times10^{8}$ steps",
           "Run B, $N = 3000$, $2\\times10^{8}$ steps"], 2)]


def bands(a, bg, thr=20, mingap=4):
    m = (np.abs(a - bg).sum(axis=2) > thr)
    rows = m.any(axis=1)
    runs, s = [], None
    for i, v in enumerate(rows):
        if v and s is None:
            s = i
        elif not v and s is not None:
            runs.append([s, i]); s = None
    if s is not None:
        runs.append([s, len(rows)])
    out = []
    for r in runs:
        if out and r[0] - out[-1][1] < mingap:
            out[-1][1] = r[1]
        else:
            out.append(r)
    return out


def crop(name, nlead, ntail):
    """Drop the leading title bands, and either the last `ntail` bands or, with
    ntail="legend", everything below the plot except the verdict key, which is
    located by its green swatch."""
    a = np.asarray(Image.open(f"{SRC}/{name}.png").convert("RGB"))
    vals, counts = np.unique(a.reshape(-1, 3), axis=0, return_counts=True)
    bg = vals[counts.argmax()]
    b = bands(a.astype(int), bg.astype(int))
    y0 = b[nlead][0] if nlead else max(b[0][0] - 6, 0)
    if ntail == "legend":
        plot_end = max(b, key=lambda r: r[1] - r[0])[1]      # the tall band is the plot
        f = a[plot_end:].astype(int)
        green = (f[:, :, 1] - f[:, :, 0] > 40) & (f[:, :, 1] - f[:, :, 2] > 40)
        rows = np.where(green.any(axis=1))[0]
        keep = a[plot_end + rows[0] - 6:plot_end + rows[-1] + 7]
        a = np.vstack([a[y0:plot_end], keep])
    else:
        y1 = b[len(b) - ntail - 1][1] if ntail else min(b[-1][1] + 6, a.shape[0])
        a = a[y0:y1]
    m = (np.abs(a.astype(int) - bg.astype(int)).sum(axis=2) > 20)
    c = np.where(m.any(axis=0))[0]
    return a[:, max(c[0] - 6, 0):c[-1] + 7], bg


def pad_to(a, H, W, bg):
    out = np.tile(np.asarray(bg, dtype=a.dtype), (H, W, 1))
    h, w = a.shape[:2]
    y0, x0 = (H - h) // 2, (W - w) // 2
    out[y0:y0 + h, x0:x0 + w] = a
    return out


# the four diagnosis-battery grids: the agent's x-axis label sat inside the
# footnote band, so it goes back on in our own type after the crop
GSD_BATTERY = [("gsd_fig_temperature", "Kinetic temperature per species", "timestep"),
               ("gsd_fig_energy",      "Total potential energy",          "timestep"),
               ("gsd_fig_msd",         "Colloid mean squared displacement",
                                       "lag time (steps)"),
               ("gsd_fig_gofr",        "Radial distribution function of the final frame",
                                       "$r$ (units of $R$)")]

cropped = {}
for name, (nl, nt) in SINGLE.items():
    a, bg = crop(name, nl, nt)
    cropped[name] = (a, bg)
    Image.fromarray(a).save(f"{SRC}/si_{name[:-4] if False else name}.png".replace(
        f"{SRC}/si_", f"{SRC}/si_"))
    print(f"si_{name}.png  {a.shape[1]}x{a.shape[0]}")

for name, head, xlab in GSD_BATTERY:
    a, bg = cropped[name]
    FIGW, TITLE, XLAB = 7.0, 0.24, 0.36
    PH = FIGW * a.shape[0] / a.shape[1]
    FIGH = PH + TITLE + XLAB
    fig = plt.figure(figsize=(FIGW, FIGH))
    ax = fig.add_axes([0.0, XLAB / FIGH, 1.0, PH / FIGH])
    ax.imshow(a, interpolation="lanczos")
    ax.set_xticks([]); ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_title(head, fontsize=9.5, color=INK, loc="left", pad=5,
                 fontfamily="sans-serif")
    fig.text(0.5, 0.030, xlab, fontsize=9, color=INK, ha="center", va="bottom",
             fontfamily="sans-serif")
    fig.savefig(f"{SRC}/si_{name}_sheet.png", dpi=300)
    plt.close(fig)
    print(f"si_{name}_sheet.png  fig {FIGW}x{FIGH:.2f}")

for out, members, labels, ncol in PAIRS:
    imgs = [cropped[m][0] for m in members]
    bg = cropped[members[0]][1]
    nrow = int(np.ceil(len(imgs) / ncol))
    FIGW, TITLE, GAP = 7.0, 0.24, 0.10
    PW = (FIGW - (ncol - 1) * GAP) / ncol
    if ncol == 1:
        # stacked: each panel keeps its own aspect, all at the same width
        heights = [PW * i.shape[0] / i.shape[1] for i in imgs]
    else:
        # side by side: pad to one frame so the panels are the same size
        H = max(i.shape[0] for i in imgs)
        W = max(i.shape[1] for i in imgs)
        imgs = [pad_to(i, H, W, bg) for i in imgs]
        heights = [PW * H / W] * len(imgs)
    rowh = [max(heights[r * ncol:(r + 1) * ncol]) for r in range(nrow)]
    FIGH = sum(rowh) + nrow * TITLE + (nrow - 1) * GAP + 0.04
    fig = plt.figure(figsize=(FIGW, FIGH))
    for i, lab in enumerate(labels):
        r, c = divmod(i, ncol)
        top = sum(rowh[:r]) + (r + 1) * TITLE + r * GAP
        ax = fig.add_axes([c * (PW + GAP) / FIGW,
                           1 - (top + rowh[r]) / FIGH,
                           PW / FIGW, rowh[r] / FIGH])
        ax.imshow(imgs[i], interpolation="lanczos")
        ax.set_xticks([]); ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.set_title(lab, fontsize=9.5, color=INK, loc="left", pad=5,
                     fontfamily="sans-serif")
    fig.savefig(f"{SRC}/{out}.png", dpi=300)
    plt.close(fig)
    print(f"{out}.png  {ncol}x{nrow}  fig {FIGW}x{FIGH:.2f}")
