"""Run an agent's own figure script and record the numbers it plots.

  python capture.py <dump.json> <script.py> [args...]

Nothing in the agent's script is edited: it runs as it is, from its own
directory, against its own files. Every figure it saves is intercepted and its
artists are written out as plain numbers, so the same curves can be redrawn in
a common format without recomputing anything.
"""
import json
import os
import runpy
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle, Polygon

DUMPPATH = sys.argv[1]
SCRIPT = sys.argv[2]
sys.argv = sys.argv[2:]

DUMP = {}
_savefig = Figure.savefig


def arr(a):
    return [None if not np.isfinite(v) else float(v) for v in np.asarray(a, float).ravel()]


def color(c):
    try:
        from matplotlib.colors import to_hex
        return to_hex(c, keep_alpha=False)
    except Exception:
        return str(c)


def snapshot(fig):
    out = []
    for ax in fig.axes:
        rec = {"xlabel": ax.get_xlabel(), "ylabel": ax.get_ylabel(),
               "title": ax.get_title(), "xscale": ax.get_xscale(),
               "yscale": ax.get_yscale(),
               "xlim": [float(v) for v in ax.get_xlim()],
               "ylim": [float(v) for v in ax.get_ylim()],
               "lines": [], "scatter": [], "bars": [], "spans": []}
        for ln in ax.lines:
            xy = ln.get_xydata()
            if len(xy) == 0:
                continue
            rec["lines"].append({"label": ln.get_label(), "color": color(ln.get_color()),
                                 "ls": str(ln.get_linestyle()), "marker": str(ln.get_marker()),
                                 "lw": float(ln.get_linewidth()),
                                 "x": arr(xy[:, 0]), "y": arr(xy[:, 1])})
        for col in ax.collections:
            try:
                off = np.asarray(col.get_offsets(), float)
            except Exception:
                continue
            if off.size == 0:
                continue
            fc = col.get_facecolor()
            rec["scatter"].append({"label": col.get_label(),
                                   "color": color(fc[0]) if len(fc) else "none",
                                   "x": arr(off[:, 0]), "y": arr(off[:, 1])})
        for p in ax.patches:
            if isinstance(p, Rectangle):
                rec["bars"].append({"label": p.get_label(), "color": color(p.get_facecolor()),
                                    "x": float(p.get_x()), "y": float(p.get_y()),
                                    "w": float(p.get_width()), "h": float(p.get_height()),
                                    "alpha": None if p.get_alpha() is None else float(p.get_alpha())})
            elif isinstance(p, Polygon):
                xy = np.asarray(p.get_xy(), float)
                rec["spans"].append({"label": p.get_label(), "color": color(p.get_facecolor()),
                                     "x": arr(xy[:, 0]), "y": arr(xy[:, 1]),
                                     "alpha": None if p.get_alpha() is None else float(p.get_alpha())})
        leg = ax.get_legend()
        rec["legend"] = [t.get_text() for t in leg.get_texts()] if leg else []
        out.append(rec)
    return out


def savefig(self, fname, *a, **k):
    key = os.path.basename(str(fname)) if isinstance(fname, (str, bytes, os.PathLike)) else "figure"
    try:
        DUMP[key] = snapshot(self)
    except Exception as e:                      # never break the agent's script
        DUMP[key] = {"error": repr(e)}
    return _savefig(self, fname, *a, **k)


Figure.savefig = savefig
try:
    runpy.run_path(SCRIPT, run_name="__main__")
finally:
    with open(DUMPPATH, "w") as f:
        json.dump(DUMP, f)
    print("captured:", ", ".join(DUMP), "->", DUMPPATH)
