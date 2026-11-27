"""Figure: both agent runs against the reference calculation (solvent-kT benchmark).

(a) D/kT against kT for the offline run, the web-enabled run and the reference.
(b) Matched kT* relative to the reference, per liquid.
Writes fig_solvent_comparison.pdf/.png.
"""

import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"
REF, OFF, WEB, REFFIX = "#3a3a38", "#2a78d6", "#eb6834", "#8c8b86"

plt.rcParams.update({"font.size": 8, "axes.edgecolor": INK2, "axes.labelcolor": INK,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.linewidth": 0.8,
                     "font.family": "sans-serif"})

# offline run (its REPORT.md, section 2)
off = np.array([(1, .310), (.3, .136), (.1, .0655), (.03, .0332), (.01, .0133), (.003, 5.27e-3),
                (.001, 2.02e-3), (3e-4, 6.22e-4), (1e-4, 2.64e-4), (3e-5, 9.41e-5), (1e-5, 4.95e-5),
                (3e-6, 1.88e-5), (1e-6, 7.00e-6)])
# web-enabled run, fixed 1e5-step recipe (its REPORT.md, Table 1)
web = np.array([(1e-6, 3.88e-6), (3.162e-6, 1.179e-5), (5.623e-6, 2.031e-5), (1e-5, 3.281e-5),
                (1.778e-5, 5.4e-5), (3.162e-5, 9.476e-5), (5.623e-5, 1.499e-4), (1e-4, 2.544e-4),
                (1.778e-4, 4.253e-4), (3.162e-4, 7.261e-4), (5.623e-4, 1.199e-3), (1e-3, 2.039e-3),
                (1.778e-3, 3.332e-3), (3.162e-3, 5.284e-3), (5.623e-3, 8.483e-3), (1e-2, .01347),
                (1.778e-2, .02053), (3.162e-2, .03092), (.1, .06847), (.3162, .1471), (1, .2855),
                (3.162, .5465), (10, 1.021)])
# reference: long runs (mean, s.e.m.) and the equilibrated fixed recipe at olive-oil kT
t = json.load(open("reference_table.json"))
ref = np.array(sorted({tuple(p) for v in t["grid"].values() for p in v}))
reffix = np.array([(1.5e-6, 5.705e-6, 1.2e-7), (2.2e-6, 8.31e-6, 2.0e-7),
                   (3.2e-6, 1.13e-5, 2.0e-7), (4.6e-6, 1.635e-5, 4.7e-7)])

liquids = ["water", "ethanol", "n-hexane", "olive oil"]
kref = {k: t["matched"][k]["kT"] for k in liquids}
uref = {k: np.hypot(t["matched"][k]["rel_sim"], t["matched"][k]["rel_exp"]) for k in liquids}
k_off = {"water": 1.12e-3, "ethanol": 4.70e-4, "n-hexane": 2.38e-3, "olive oil": 1.54e-6}
k_web = {"water": 1.178e-3, "ethanol": 4.708e-4, "n-hexane": 2.518e-3, "olive oil": 2.301e-6}
k_fix = {"water": 1.246e-3, "ethanol": 5.055e-4, "n-hexane": 2.629e-3, "olive oil": 2.682e-6}
k_reffix_olive = 2.17e-6

fig, (a, b) = plt.subplots(1, 2, figsize=(7.0, 2.9), gridspec_kw={"width_ratios": [1.35, 1]})

for ax in (a, b):
    ax.grid(True, color=GRID, lw=0.6, zorder=0)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)

# (a)
a.plot(off[:, 0], off[:, 1] / off[:, 0], "-o", color=OFF, lw=1.6, ms=4.5, mec="white", mew=0.8,
       label="Offline run", zorder=3)
a.plot(web[:, 0], web[:, 1] / web[:, 0], "-s", color=WEB, lw=1.6, ms=4, mec="white", mew=0.8,
       label="Web-enabled run (fixed recipe)", zorder=3)
a.errorbar(reffix[:, 0], reffix[:, 1] / reffix[:, 0], yerr=reffix[:, 2] / reffix[:, 0], fmt="D",
           ms=4.5, mfc="white", mec=REFFIX, ecolor=REFFIX, mew=1.2, capsize=0,
           label=r"Reference, fixed $10^5$-step recipe", zorder=4)
a.errorbar(ref[:, 0], ref[:, 1] / ref[:, 0], yerr=ref[:, 2] / ref[:, 0], fmt="o", ms=5,
           color=REF, mec="white", mew=0.8, capsize=0, label="Reference, long runs", zorder=5)
for lab, (x0, x1) in {"olive oil": (1.2e-6, 6e-6), "ethanol": (3.4e-4, 6.6e-4),
                      "water": (8.5e-4, 1.65e-3), "n-hexane": (1.8e-3, 3.5e-3)}.items():
    a.axvspan(x0, x1, color="#f1f0ec", zorder=0.5, lw=0)
a.text(2.6e-6, 9.0, "olive oil", ha="center", color=INK2, fontsize=7)
a.text(1.0e-3, 9.0, "ethanol, water,\nhexane", ha="center", va="center", color=INK2, fontsize=7)
a.set_xscale("log"); a.set_yscale("log")
a.set_xlim(6e-7, 15); a.set_ylim(0.08, 13)
a.set_xlabel(r"$k_BT$ (reduced units)")
a.set_ylabel(r"$D/k_BT$ (reduced units)")
a.set_title("(a) Measured diffusion", loc="left", fontsize=8.5, color=INK)
a.legend(loc="lower left", frameon=False, fontsize=6.8, handletextpad=0.4, borderaxespad=0.2)

# (b)
y = np.arange(len(liquids))[::-1]
for yi, k in zip(y, liquids):
    u = uref[k]
    b.fill_betweenx([yi - 0.3, yi + 0.3], 1 - u, 1 + u, color="#d9d8d3", lw=0, zorder=1)
    b.plot([k_web[k] / kref[k], k_fix[k] / kref[k]], [yi - 0.12] * 2, color=WEB, lw=1, zorder=2)
    b.plot(k_off[k] / kref[k], yi + 0.12, "o", color=OFF, ms=6, mec="white", mew=0.8, zorder=3)
    b.plot(k_web[k] / kref[k], yi - 0.12, "s", color=WEB, ms=5.5, mec="white", mew=0.8, zorder=3)
    b.plot(k_fix[k] / kref[k], yi - 0.12, "s", mfc="white", mec=WEB, mew=1.3, ms=5.5, zorder=3)
b.plot(k_reffix_olive / kref["olive oil"], y[-1], "D", mfc="white", mec=REFFIX, mew=1.2, ms=5, zorder=3)
b.axvline(1, color=REF, lw=1, zorder=1.5)
b.set_yticks(y); b.set_yticklabels(["Water", "Ethanol", r"$n$-Hexane", "Olive oil"])
b.set_xlim(0.4, 1.2); b.set_ylim(-0.6, 3.6)
b.set_xlabel(r"$k_BT^{*}$ / reference")
b.set_title(r"(b) Matched temperature", loc="left", fontsize=8.5, color=INK)
h = [plt.Line2D([], [], ls="", marker="o", color=OFF, mec="white", ms=6, label="Offline run"),
     plt.Line2D([], [], ls="", marker="s", color=WEB, mec="white", ms=5.5, label="Web-enabled, fixed recipe"),
     plt.Line2D([], [], ls="", marker="s", mfc="white", mec=WEB, mew=1.3, ms=5.5,
                label="Web-enabled, attempted\nrun-length fix"),
     plt.Line2D([], [], ls="", marker="D", mfc="white", mec=REFFIX, mew=1.2, ms=5,
                label="Reference, fixed recipe"),
     plt.Rectangle((0, 0), 1, 1, color="#d9d8d3", label="Reference uncertainty")]
b.legend(handles=h, loc="upper left", frameon=False, fontsize=6.5, handletextpad=0.4,
         borderaxespad=0.2, labelspacing=0.35)

fig.tight_layout(w_pad=1.5)
fig.savefig("fig_solvent_comparison.pdf")
fig.savefig("fig_solvent_comparison.png", dpi=220)
print("wrote fig_solvent_comparison.pdf/.png")
