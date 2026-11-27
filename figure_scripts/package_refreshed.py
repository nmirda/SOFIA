"""Pad the refreshed agent figures to a common frame and copy them into the paper.

The figures themselves come from the agents' own scripts, re-run with their text
sized for the page (see figure-refresh/bigfont.py on the cluster). This script
does not touch a plot: it only pads each panel of a sheet with background so
that all panels in that sheet share one frame, which is what makes a row of
them line up at equal widths.

Run from the repository root with the refreshed figures in <indir>.
"""
import sys
import numpy as np
from PIL import Image

OUT = "supp_figures/print"

SHEETS = {
    "opus5":   ["msd", "thermo", "structure", "clusters", "percolation", "render"],
    "sonnet5": ["msd", "thermo", "structure", "clusters", "percolation", "render"],
    "gemini":  ["msd", "thermo", "structure", "clusters", "percolation", "render"],
    "gpt56":   ["msd", "thermo", "structure", "clusters", "percolation", "render"],
    "gsd":     ["temperature", "energy", "msd", "gofr"],
    "dpd":     ["coordination", "percolation", "temperature", "energy", "overlap"],
}
# figures that stand alone and so need no common frame
SOLO = {"gsd": ["cohort", "poresize"], "dpd": ["poresize", "msd_late"],
        "arrest": ["arrest", "percolation", "density_profile"]}


def bg_of(a):
    v, c = np.unique(a.reshape(-1, 3), axis=0, return_counts=True)
    return v[c.argmax()]


def trim(a, bg):
    m = np.abs(a.astype(int) - bg.astype(int)).sum(axis=2) > 18
    r = np.where(m.any(axis=1))[0]
    c = np.where(m.any(axis=0))[0]
    if not len(r) or not len(c):
        return a
    return a[max(r[0] - 4, 0):r[-1] + 5, max(c[0] - 4, 0):c[-1] + 5]


def pad(a, H, W, bg):
    out = np.tile(np.asarray(bg, dtype=a.dtype), (H, W, 1))
    h, w = a.shape[:2]
    y, x = (H - h) // 2, (W - w) // 2
    out[y:y + h, x:x + w] = a
    return out


def main(indir):
    import os
    os.makedirs(OUT, exist_ok=True)
    for group, keys in SHEETS.items():
        imgs, names = [], []
        for k in keys:
            p = f"{indir}/{group}/fig_{k}.png"
            if not os.path.exists(p):
                p = f"supp_figures/{group}_fig_{k}.png"   # fall back to the original
                if not os.path.exists(p):
                    print(f"  .. {group}/{k}: missing")
                    continue
                print(f"  .. {group}/{k}: not regenerated, using the original")
            a = np.asarray(Image.open(p).convert("RGB"))
            imgs.append(trim(a, bg_of(a)))
            names.append(k)
        if not imgs:
            continue
        # One frame for the sheet, taken from the plots. The three-dimensional
        # rendering is portrait and much taller, so letting it set the frame
        # would make every panel square and the sheet too tall for a page; it is
        # scaled down to fit the frame instead.
        plots = [a for k, a in zip(names, imgs) if k != "render"] or imgs
        W = max(i.shape[1] for i in plots)
        H = max(i.shape[0] for i in plots)
        bg = bg_of(imgs[0])
        for k, a in zip(names, imgs):
            if a.shape[0] > H or a.shape[1] > W:
                f = min(H / a.shape[0], W / a.shape[1])
                a = np.asarray(Image.fromarray(a).resize(
                    (max(int(a.shape[1] * f), 1), max(int(a.shape[0] * f), 1)),
                    Image.LANCZOS))
            Image.fromarray(pad(a, H, W, bg)).save(f"{OUT}/{group}_fig_{k}.png")
        print(f"{group}: {len(imgs)} panels at {W}x{H}")
    for group, keys in SOLO.items():
        for k in keys:
            p = f"{indir}/{group}/fig_{k}.png"
            if not os.path.exists(p):
                p = f"supp_figures/{group}_fig_{k}.png"
                if not os.path.exists(p):
                    print(f"  .. {group}/{k}: missing")
                    continue
                print(f"  .. {group}/{k}: not regenerated, using the original")
            a = np.asarray(Image.open(p).convert("RGB"))
            Image.fromarray(trim(a, bg_of(a))).save(f"{OUT}/{group}_fig_{k}.png")
            print(f"{group}_{k}: standalone")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "refresh")
