"""Slide-friendly remake of the Opus 5 BD-task figures (N = 500).

Same data and same quantities as the agent's own figures. What changes is the
presentation: one short title per panel saying what it shows, no multi-line
headers, no verbose legends, and fonts sized to stay readable when the panel is
about 3 inches wide on a slide.

Put this file, gel-analysis.json, eq-analysis.json and render_gel_perspective.png
in one directory, then run it from anywhere:

    python make_slide_figs.py

Output goes to a slide-figs/ subdirectory next to the script.
"""
import json, os, collections, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

S = ("/projects/props/Narges/agent-benchmark/sessions/"
     "20260921-190007_claude-code-claude-opus-5_78cffe/work/")
OUT = "/projects/props/Narges/agent-benchmark/figure-assets/slide-figs/"
os.makedirs(OUT, exist_ok=True)
gel = json.load(open(S + "outputs/gel-analysis.json"))
eq = json.load(open(S + "outputs/eq-analysis.json"))

plt.rcParams.update({
    "font.size": 10, "axes.titlesize": 11.5, "axes.labelsize": 10.5,
    "xtick.labelsize": 9.5, "ytick.labelsize": 9.5, "legend.fontsize": 9,
    "axes.linewidth": 0.9, "lines.linewidth": 1.9, "axes.titlepad": 5,
    "savefig.dpi": 300, "savefig.bbox": "tight", "savefig.pad_inches": 0.03,
})
GEL, EQU, GUIDE = "#1f77b4", "#e8820c", "#666666"
XL = r"timestep  ($\times 10^6$)"


def save(f, name):
    f.savefig(OUT + name)
    plt.close(f)
    print("wrote", name)


# 1 -- mean squared displacement
f, ax = plt.subplots(figsize=(3.1, 2.6))
ax.loglog(gel["msd"]["lag_time"][1:], gel["msd"]["msd"][1:], color=GEL, label="gel")
ax.loglog(eq["msd"]["lag_time"][1:], eq["msd"]["msd"][1:], "--", color=EQU,
          label="no attraction")
t = np.array(eq["msd"]["lag_time"][1:])
ax.loglog(t, eq["msd"]["msd"][1] * t / t[0], ":", color=GUIDE, lw=1.3, label="slope 1")
ax.set_xlabel("lag time")
ax.set_ylabel(r"MSD  $\langle\Delta r^2\rangle$")
ax.set_title("Mean squared displacement")
ax.legend(frameon=False, loc="upper left", handlelength=1.4, borderpad=0.1)
save(f, "slide_msd.png")

# 2 -- temperature and potential energy
la = gel["log_analysis"]
s = np.array(la["steps"]) / 1e6
kt = np.array(la["kinetic_temperature"])
k = 51
sm = np.convolve(kt, np.ones(k) / k, mode="same")
f, (a1, a2) = plt.subplots(2, 1, sharex=True, figsize=(3.1, 2.95))
a1.plot(s, kt, color=GEL, lw=0.4, alpha=0.35)
a1.plot(s[k:-k], sm[k:-k], color=GEL, lw=1.6)
a1.axhline(0.1, color="k", lw=1.1)
a1.set_ylabel("kT")
a2.plot(s, la["potential_energy"], color=GEL)
a2.set_ylabel("U")
a2.set_xlabel(XL)
a1.set_title("Temperature and potential energy")
f.subplots_adjust(hspace=0.12)
save(f, "slide_thermo.png")

# 3 -- largest cluster and coordination number
st = gel["structure"]
s = np.array(st["step"]) / 1e6
f, (a1, a2) = plt.subplots(2, 1, sharex=True, figsize=(3.1, 2.95))
a1.plot(s, st["largest_cluster_fraction"], color=GEL)
a1.set_ylabel("largest\ncluster frac.")
a1.set_ylim(0, 1.08)
a2.plot(s, st["mean_coordination"], color=GEL)
a2.axhline(st["Z_random_expectation"], ls=":", color=GUIDE, lw=1.4)
a2.set_ylabel("Z")
a2.set_xlabel(XL)
a2.set_ylim(0, 7)
a1.set_title("Largest cluster and coordination")
f.subplots_adjust(hspace=0.12)
save(f, "slide_structure.png")


# 4 -- cluster-size distribution at the final frame
def dist(cs):
    c = collections.Counter(cs)
    ks = sorted(c)
    return np.array(ks), np.array([c[i] for i in ks])


gx, gy = dist(gel["structure"]["final_frame_cluster_sizes"])
ex, ey = dist(eq["structure"]["final_frame_cluster_sizes"])
f, ax = plt.subplots(figsize=(3.1, 2.6))
ax.vlines(ex, 0.4, ey, color=EQU, lw=2.4, linestyles="dashed")
ax.plot(ex, ey, "s", mfc="none", mec=EQU, mew=1.8, ms=7, label="no attraction")
ax.vlines(gx, 0.4, gy, color=GEL, lw=2.4)
ax.plot(gx, gy, "o", color=GEL, ms=8, label="gel")
ax.set_xscale("log")
ax.set_yscale("log")
ax.set_ylim(0.4, 2000)
ax.set_xlabel("cluster size")
ax.set_ylabel("count")
ax.set_title("Cluster sizes, final frame")
ax.legend(frameon=False, loc="upper center", handlelength=1.2, borderpad=0.1)
save(f, "slide_clusters.png")

# 5 -- percolation history, in the agent's own two-panel layout
npd = np.array(st["n_percolating_directions"])
lccf = np.array(st["largest_cluster_fraction"])
steps = np.array(st["step"], dtype=float) / 1e6
G1, G2, LVL = "#2ca02c", "#c47ba8", "#ff7f0e"

f, (a1, a2) = plt.subplots(2, 1, sharex=True, figsize=(3.1, 2.95),
                           gridspec_kw={"height_ratios": [2.1, 1]})
a1.plot(steps, lccf, color=GEL)
for x, lab, col, mk, ty in (
        (st["first_step_perc_1d"], "1-D", G1, "o", 0.62),
        (st["first_step_perc_2d"], "2-D", G2, "s", 0.24)):
    j = int(np.argmin(np.abs(np.array(st["step"]) - x)))
    a1.plot(steps[j], lccf[j], mk, color=col, mec="k", mew=0.6, ms=7, zorder=5)
    a1.annotate("%s at $%.1f\\times10^5$" % (lab, x / 1e5),
                xy=(steps[j], lccf[j]), xytext=(0.33, ty),
                textcoords="axes fraction", fontsize=8.5, color=col,
                fontweight="bold", va="center",
                arrowprops=dict(arrowstyle="->", color=col, lw=1.2,
                                connectionstyle="arc3,rad=0.25"))
a1.set_ylabel("largest\ncluster frac.")
a1.set_ylim(-0.05, 1.12)
a1.set_title("Percolation history")

a2.fill_between(steps, 0, npd, step="post", color="#dddddd")
a2.step(steps, npd, where="post", color="#333333", lw=1.5)
a2.axhline(3, ls="--", color=LVL, lw=1.8)
a2.text(steps.max() / 2, 3.2, "3-D never reached", color=LVL, fontsize=8.5,
        fontweight="bold", ha="center")
a2.set_ylim(-0.2, 3.9)
a2.set_yticks([0, 1, 2, 3])
a2.set_ylabel("percolating\ndirections")
a2.set_xlabel(XL)
f.subplots_adjust(hspace=0.12)
save(f, "slide_percolation.png")

# 6 -- the render: single perspective view, without the montage captions
src = S + "figures/render_gel_perspective.png"
if os.path.exists(src):
    import shutil
    shutil.copy(src, OUT + "slide_render.png")
    print("copied render")
else:
    print("NOTE: render_gel_perspective.png not found, skipped")

for n in sorted(os.listdir(OUT)):
    print("%9d  %s" % (os.path.getsize(OUT + n), n))
