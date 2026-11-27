"""Re-run an agent's own figure script with its text sized for the page.

The data and the plotting are untouched: every curve, color, limit, marker and
axis stays exactly as the agent wrote it. Two things change.

1. The canvas is made smaller. Text is specified in points, so shrinking the
   figure makes every label larger relative to the figure, and therefore larger
   on the page once the figure is placed at a fixed width. This is the only way
   to enlarge type without editing the agent's plotting code.
2. The titles and axis labels the agent baked in are shortened to their first
   clause. What they carried (verdicts, fitted numbers, units, cutoffs) belongs
   in the figure caption, and is there.

Usage:  python bigfont.py <the agent's script> [args...]
"""
import os
import atexit
import json
import re
import runpy
import sys

import matplotlib
matplotlib.use("Agg")
from matplotlib.axes import Axes
from matplotlib.figure import Figure

# Target output width in inches. Text is specified in points, so the printed
# size of every label is (its point size) x (the width the figure is placed at
# on the page) / (this width). Setting it per figure set, rather than scaling
# each figure by a fixed factor, is what makes figures that start at very
# different sizes come out with the same size type on the page.
FIG_WIDTH = float(os.environ.get("FIG_WIDTH", "3.15"))
# FIG_SIZE forces every figure to exactly these inches instead of preserving the
# aspect the agent chose. Set it when the same quantity from several agents has
# to sit side by side: identical canvases make identical panels, so nothing has
# to be padded to match and no empty space opens up between them.
FIG_SIZE = os.environ.get("FIG_SIZE")
FIG_SIZE = tuple(float(v) for v in FIG_SIZE.split(",")) if FIG_SIZE else None
DPI = float(os.environ.get("FIG_DPI", "450"))
CAP_TITLE = int(os.environ.get("FIG_CAP_TITLE", "40"))
CAP_LABEL = int(os.environ.get("FIG_CAP_LABEL", "24"))
CAP_LEGEND = int(os.environ.get("FIG_CAP_LEGEND", "26"))
CAP_NOTE = int(os.environ.get("FIG_CAP_NOTE", "32"))

# Titles that stay too long after the automatic cut, shortened by hand. The key
# is matched case-insensitively against the start of the agent's own title.
OVERRIDES = [
    (r"largest-cluster fraction and mean coordination", "Structure against timestep"),
    (r"kinetic temperature and potential energy", "Temperature and potential energy"),
    (r"sustained 3d percolation", "Percolation history"),
    (r"cluster-size distribution", "Cluster-size distribution"),
    (r"mean squared displacement|msd vs lag", "Mean squared displacement"),
    (r"thermodynamic trace", "Thermodynamic trace"),
    (r"structure vs time|structural evolution", "Structure against timestep"),
    (r"percolation history|percolation onset", "Percolation history"),
    (r"total potential energy", "Potential energy"),
    (r"thermal history", "Thermal history"),
    (r"network growth", "Network growth"),
    (r"gelation verdict", "Gelation verdict"),
    (r"final gel configuration|final configuration", "Final configuration"),
]


SEPS = ("; ", ": ", " -- ", " — ", " (", ", ")

# Short forms for the quantities these figures keep using. Written out rather
# than cut automatically, because a label trimmed on a character count stops
# meaning anything. Matched case-insensitively against the start of the string.
SHORT = [
    # axis labels
    (r"\$F\(s\)\$ = void fraction", r"$F(s)$"),
    (r"closest solvent-solvent approach", "closest approach"),
    (r"expected void fraction", "expected void fraction"),
    (r"fraction of (colloids|particles) in", "largest cluster"),
    (r"largest.cluster fraction", "largest cluster"),
    (r"(mean )?colloid coordination number", r"coordination $Z$"),
    (r"mean coordination", r"coordination $Z$"),
    (r"mean squared displacement", "mean squared displacement"),
    (r"^MSD \$", "MSD"),
    (r"number of clusters of that size", "number of clusters"),
    (r"overlapping colloid pairs", "overlapping pairs"),
    (r"kinetic temperature", "kinetic temperature"),
    (r"potential energy", "potential energy"),
    (r"number of percolating", "directions"),
    # legend entries
    (r"\$.tau = T_\{run\}/2", r"$\tau = T_{run}/2$"),
    (r"\$Z_\{random\}\$", r"$Z_{random}$ = 0.926"),
    (r"bhattacharya", "Bhattacharya--Gubbins"),
    (r"end of the equilibrium run", "end of equilibrium run"),
    (r"^equilibrium( run)?\b", "equilibrium run"),
    (r"first percolation in 1", "first 1-D percolation"),
    (r"first percolation in 2", "first 2-D percolation"),
    (r"first percolation in 3", "first 3-D percolation"),
    (r"^gel\b.*fraction of particles", "gel"),
    (r"^largest-cluster fraction and", "largest cluster"),
    (r"^gel\s*\(", "gel"),
    (r"percolation in 3 directions: NEVER", "3-D never reached"),
    (r"random-placement expectation", r"random placement, $Z$ = 0.93"),
    (r"^run A\s*\(", r"run A, $N$ = 500"),
    (r"^run B\s*\(", r"run B, $N$ = 3000"),
    (r"^run A: all three", "run A: criteria met"),
    (r"^run B: all three", "run B: criteria met"),
    (r"slope 1 \(diffusive\)", "slope 1 (diffusive)"),
    (r"sustained 3.?d (percolation|window)", "sustained 3-D window"),
    (r"there is NO shaded window", "no sustained window"),
    (r"^torquato\s+\$", "Torquato"),
    # in-plot notes
    (r"level 3 \(full 3-D percolation\)", "3-D level never reached"),
    (r"single system-spanning cluster", "one spanning cluster"),
    (r"positions written only in frame 0", "no MSD: frame 0 only"),
    (r"ZERO overlapping pairs", "zero overlapping pairs"),
    (r"^202 pairs in the initial", "202 pairs at step 0"),
    (r"colloid kT starts at 1\.90", "colloid kT starts at 1.90"),
    (r"^U = 43,199 at step 0", "U = 43,199 at step 0"),
    (r"monotone drop = colloid", "bonds forming"),
    # titles
    (r"largest-cluster fraction and mean coordination", "Structure against timestep"),
    (r"kinetic temperature and potential energy", "Temperature and potential energy"),
    (r"^mean squared displacement verdict", "Mean squared displacement"),
    (r"colloid-colloid and colloid-solvent g", "Radial distribution function"),
    (r"colloid static structure factor", r"Static structure factor $S(q)$"),
    (r"eleven nominally identical", "The eleven trajectories compared"),
    (r"^pore size of the colloid phase", "Pore size at the final frame"),
    (r"^pore-size distribution of the final", "Pore-size distribution, final frame"),
    (r"^bd-arrest-matched", "Dynamical arrest at two system sizes"),
    (r"growth of the largest colloid cluster", "Largest cluster and percolation onset"),
    (r"kinetic temperature against the DPD", "Kinetic temperature vs target"),
]


def known(s):
    """A short form applies only when it matches from the start of the string.

    Matching anywhere would rewrite a legend entry such as "first percolation in
    1 direction: step 240,000 (largest-cluster fraction 0.458)" into the label
    "largest-cluster fraction", which is how three legend entries once came out
    identical.
    """
    for pat, short in SHORT:
        if re.match(pat, s, re.I):
            return short
    return None


def clip(t, cap, seps=SEPS, drop_prefix=False, first_line=False, drop_long=0):
    """Give a string a short form, or its opening clause, or leave it alone.

    Nothing is ever cut in the middle of a phrase: if there is no short form and
    no clause boundary that fits, the string is kept whole and the layout step
    eases its size instead. What the shortening removes is in the caption.
    """
    if not isinstance(t, str) or not t.strip() or t.startswith("_"):
        return t
    s = (t.split("\n")[0] if first_line else t.replace("\n", " ")).strip()
    if drop_prefix:
        s = re.sub(r"^fig[_a-z0-9]*\s*[:\-]\s*", "", s, flags=re.I)
    k = known(s)
    if k is not None:
        return k
    if drop_long and len(s) > drop_long:
        return ""                      # the agent's small print; it is in the caption

    def ok(x):
        return x.count("(") == x.count(")") and x.count("$") % 2 == 0 and len(x) > 6

    # Short enough and self-contained: leave it exactly as the agent wrote it.
    # An unbalanced bracket means a multi-line title was cut at its first line,
    # so it still needs a clause boundary however short it is.
    if len(s) <= cap * 1.25 and ok(s):
        return s.strip().rstrip(",;:- ")

    cuts = sorted({s.find(x) for x in seps} - {-1})
    fits = [c for c in cuts if c <= cap and ok(s[:c])]
    if fits:
        s = s[:max(fits)]
    else:
        clean = [c for c in cuts if ok(s[:c])]
        if clean:
            s = s[:clean[0]]
    return s.strip().rstrip(",;:- ")


def shorten_title(t):
    s = clip(t, CAP_TITLE, drop_prefix=True, first_line=True)
    # the paper calls the eleven diagnosis trajectories cases, so the panel
    # labels in the agent's own grids follow it
    if isinstance(s, str):
        s = re.sub(r"^file\s+(\d+)$", r"case \1", s.strip(), flags=re.I)
    return s


def shorten_label(t):
    if isinstance(t, str) and t.strip().lower() == "file":
        return "case"
    if not isinstance(t, str) or not t.strip():
        return t
    s = t.split("\n")[0]
    for sep in ("  [", " [", "  (", " ("):   # units and small print go to the caption
        i = s.find(sep)
        if i > 4 and known(s) is None:
            s = s[:i]
            break
    return clip(s, CAP_LABEL)


def shorten_legend(t):
    return clip(t, CAP_LEGEND, drop_prefix=True)


def shorten_note(t):
    s = clip(t, CAP_NOTE, drop_long=90)
    # the diagnosis grids label their panels with a bare "file N"; the paper
    # calls those cases, so the panels follow it
    if isinstance(s, str):
        s = re.sub(r"^file\s+(\d+)$", r"case \1", s.strip(), flags=re.I)
    return s


_fig_init = Figure.__init__


def _init(self, *a, **k):
    fs = k.get("figsize")
    if fs is None and a:
        fs = a[0] if isinstance(a[0], (tuple, list)) else None
    if fs is None:
        fs = matplotlib.rcParams["figure.figsize"]
    scale = FIG_WIDTH / float(fs[0])          # aspect ratio is preserved
    k["figsize"] = (fs[0] * scale, fs[1] * scale)
    if a and isinstance(a[0], (tuple, list)):
        a = a[1:]
    return _fig_init(self, *a, **k)


Figure.__init__ = _init

_set_title, _suptitle = Axes.set_title, Figure.suptitle
Axes.set_title = lambda self, label="", *a, **k: _set_title(self, shorten_title(label), *a, **k)
Figure.suptitle = lambda self, t="", *a, **k: _suptitle(self, shorten_title(t), *a, **k)

_xl, _yl = Axes.set_xlabel, Axes.set_ylabel
Axes.set_xlabel = lambda self, x="", *a, **k: _xl(self, shorten_label(x), *a, **k)
Axes.set_ylabel = lambda self, y="", *a, **k: _yl(self, shorten_label(y), *a, **k)

_set = Axes.set


def _axes_set(self, **k):
    for key, fn in (("title", shorten_title), ("xlabel", shorten_label),
                    ("ylabel", shorten_label)):
        if key in k:
            k[key] = fn(k[key])
    return _set(self, **k)


Axes.set = _axes_set

def _wrap_legend(orig):
    def legend(self, *a, **k):
        if "labels" in k and isinstance(k["labels"], (list, tuple)):
            k["labels"] = [shorten_legend(x) for x in k["labels"]]
        if a and isinstance(a[0], (list, tuple)) and len(a) > 1 \
                and isinstance(a[1], (list, tuple)):
            a = (a[0], [shorten_legend(x) for x in a[1]]) + tuple(a[2:])
        elif a and isinstance(a[0], (list, tuple)) and "labels" not in k:
            try:
                k["labels"] = [shorten_legend(h.get_label()) for h in a[0]]
            except Exception:
                pass
        elif not a and "handles" not in k:
            try:
                h, l = (self.get_legend_handles_labels() if hasattr(self, "get_legend_handles_labels")
                        else self.axes[0].get_legend_handles_labels())
            except Exception:
                h = l = None
            if h:
                a = (h, [shorten_legend(x) for x in l])
        if "handles" in k and "labels" not in k:
            try:
                k["labels"] = [shorten_legend(h.get_label()) for h in k["handles"]]
            except Exception:
                pass
        return orig(self, *a, **k)
    return legend


Axes.legend = _wrap_legend(Axes.legend)
Figure.legend = _wrap_legend(Figure.legend)

_text, _annotate = Axes.text, Axes.annotate
Axes.text = lambda self, x, y, s="", *a, **k: _text(self, x, y, shorten_note(s), *a, **k)
def _ann(self, text="", *a, **k):
    if isinstance(k.get("fontsize"), (int, float)):
        k["fontsize"] = k["fontsize"] * 0.75
    return _annotate(self, shorten_note(text), *a, **k)


Axes.annotate = _ann
_figtext = Figure.text
Figure.text = lambda self, x, y, s="", *a, **k: _figtext(self, x, y, shorten_note(s), *a, **k)

_savefig = Figure.savefig


def _fit_text(fig):
    """Any label still longer than the panel it belongs to is eased down a little.

    Shortening keeps the agent's words; this keeps them from colliding when a
    panel is short. Nothing is reduced below 70% of the size the agent chose.
    """
    try:
        fig.canvas.draw()
        r = fig.canvas.get_renderer()
    except Exception:
        return
    for ax in fig.axes:
        try:
            bb = ax.get_window_extent(r)
        except Exception:
            continue
        for art, avail, vert in ((ax.yaxis.label, bb.height, True),
                                 (ax.xaxis.label, bb.width, False),
                                 (ax.title, bb.width, False)):
            if not art.get_text():
                continue
            try:
                e = art.get_window_extent(r)
            except Exception:
                continue
            need = e.height if vert else e.width
            if need > avail * 0.96:
                f = art.get_fontsize()
                # ease the size down; never drop words, a part-label says nothing
                art.set_fontsize(max(f * avail * 0.96 / need, f * 0.72))


def _normalize_width(fig):
    """Make the SAVED image come out FIG_WIDTH inches wide.

    The figure is saved on its tight bounding box, so a legend or a long label
    sitting outside the axes widens the file. Without this, two figures drawn at
    the same canvas size end up with different type sizes on the page purely
    because one of them has an outside legend.
    """
    for _ in range(3):
        try:
            fig.canvas.draw()
            bb = fig.get_tightbbox(fig.canvas.get_renderer())
        except Exception:
            return
        if bb is None or bb.width <= 0:
            return
        f = FIG_WIDTH / bb.width
        if abs(f - 1.0) < 0.01:
            return
        w, h = fig.get_size_inches()
        fig.set_size_inches(w * f, h * f, forward=True)


def _keep_inside(fig):
    """Shrink any text that runs off the canvas.

    With a fixed canvas there is no tight bounding box to grow into, so an
    annotation the agent placed outside its axes would be cut at the edge. The
    text is eased down until it fits rather than moved, because where the agent
    put it is part of what these figures show.
    """
    from matplotlib.text import Text
    try:
        fig.canvas.draw()
        r = fig.canvas.get_renderer()
    except Exception:
        return
    W, H = fig.get_size_inches() * fig.dpi
    for t in fig.findobj(Text):
        if not t.get_text() or not t.get_visible():
            continue
        for _ in range(4):
            try:
                e = t.get_window_extent(r)
            except Exception:
                break
            over = max(-e.x0, e.x1 - W, -e.y0, e.y1 - H, 0.0)
            if over <= 1.0:
                break
            span = max(e.width, e.height, 1.0)
            f = t.get_fontsize()
            new = max(f * max(1.0 - over / span, 0.6), f * 0.55)
            if new >= f - 0.05:
                break
            t.set_fontsize(new)


def _unstack_annotations(fig):
    """Pull an annotation back down if the canvas has pushed it onto the title.

    The agents place these at a fixed offset in points from a data point, chosen
    for the canvas they drew on. On a shorter canvas the same offset can land on
    the title, so the offset is reduced until it clears. Only the offset moves;
    the data point it labels does not.
    """
    from matplotlib.text import Annotation
    try:
        fig.canvas.draw()
        r = fig.canvas.get_renderer()
    except Exception:
        return
    H = fig.get_size_inches()[1] * fig.dpi
    for ax in fig.axes:
        tbb = ax.title.get_window_extent(r) if ax.title.get_text() else None
        for ann in [c for c in ax.get_children() if isinstance(c, Annotation)]:
            if getattr(ann, "anncoords", None) != "offset points":
                continue
            for _ in range(6):
                try:
                    bb = ann.get_window_extent(r)
                except Exception:
                    break
                over = max(bb.y1 - H, 0.0)
                if tbb is not None and bb.overlaps(tbb):
                    over = max(over, bb.y1 - tbb.y0 + 3.0)
                if over <= 1.0:
                    break
                dx, dy = ann.xyann
                ann.xyann = (dx, dy - over * 72.0 / fig.dpi)
                fig.canvas.draw()


def _strip_headline(fig):
    """Drop the title written above a figure; the caption carries it.

    Only the headline goes. A title that labels one panel among several, such as
    "file 7" in the diagnosis grids or "gelation stage" in the DPD traces, is
    identification rather than a heading, so it stays: a figure-wide suptitle is
    always a heading, and so is a lone axes title in a figure whose other axes
    have none.
    """
    try:
        if fig._suptitle is not None:
            fig._suptitle.set_text("")
    except Exception:
        pass
    titled = [ax for ax in fig.axes if ax.get_title()]
    if len(fig.axes) == 1 or len(titled) == 1:
        for ax in titled:
            ax.set_title("")


def _save(self, fname, *a, **k):
    if "render" not in os.path.basename(str(fname)).lower():
        _strip_headline(self)
    if FIG_SIZE:
        self.set_size_inches(*FIG_SIZE, forward=True)
        # A script that called tight_layout once has no layout engine to re-solve
        # after the resize, so its labels would sit where the old canvas put them
        # and run off the new one. Re-running it is what that script asked for.
        try:
            eng = self.get_layout_engine()
            # tight_layout() leaves a placeholder engine behind rather than
            # None, so test for an engine that actually re-solves instead
            if eng is None or "constrained" not in type(eng).__name__.lower():
                self.tight_layout()
        except Exception:
            pass
        _unstack_annotations(self)
        _keep_inside(self)
    # _normalize_width is deliberately NOT called: making the saved bounding box
    # a fixed width starves the plot in figures whose author put the legend
    # outside the axes, because the legend then takes most of that width.
    _fit_text(self)
    k["dpi"] = DPI
    if FIG_SIZE:
        # override, not setdefault: a script that asks for a tight bounding box
        # would otherwise expand its own canvas and break the common size
        k["bbox_inches"] = None
        k.pop("pad_inches", None)
    else:
        k.setdefault("bbox_inches", "tight")  # nothing clipped at the edges
        k.setdefault("pad_inches", 0.02)
    return _savefig(self, fname, *a, **k)


Figure.savefig = _save

if __name__ == "__main__":
    script = sys.argv[1]
    sys.argv = sys.argv[1:]
    runpy.run_path(script, run_name="__main__")
