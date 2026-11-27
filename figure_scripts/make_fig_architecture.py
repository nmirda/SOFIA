"""Figure 2: the framework.

A vector redraw of the PowerPoint schematic (slide 2 of
Agentic HOOMD/slides/Agent-presentation.pptx), same content and same color
coding, set in Times to match the body text.

Each block is laid out from its text: the words are placed first, measured, and
the rounded frame is then fitted around them with the same padding everywhere,
so no box carries more empty space than another. The arrows are drawn between
the fitted edges. The two icons are the ones from that slide (figure_scripts/
icons/).

Run from the repository root:  python figure_scripts/make_fig_architecture.py
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.image as mpimg
import numpy as np
from matplotlib.patches import FancyBboxPatch

INK = "#000000"
ICONS = "figure_scripts/icons"

# fill / edge per block, kept to the colors of the original schematic
AGENT = ("#ece6f5", "#7a5fa3")
MEM = ("#f2f2f0", "#8d8d87")
RES = ("#e3efe0", "#5f8f63")
MCP = ("#fceeda", "#cf9340")
HPC = ("#deeaf6", "#4a7ca8")
BOUND = "#44525a"

HEAD, ITEM, BLOCK, SMALL, ARROW_TXT = 10.5, 8.3, 9.6, 8.6, 7.7
PAD = 0.135                       # the same breathing room inside every frame

plt.rcParams.update({"font.family": "serif",
                     "font.serif": ["Times New Roman", "Nimbus Roman", "DejaVu Serif"],
                     "mathtext.fontset": "stix", "text.color": INK,
                     "pdf.fonttype": 42})

W, H = 7.1, 4.35                     # inches; data units are inches
fig = plt.figure(figsize=(W, H))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, W); ax.set_ylim(0, H)
ax.set_aspect("equal"); ax.axis("off")
ren = fig.canvas.get_renderer()


def extent(artist):
    """The artist's box in inches, which are this axes' data units."""
    bb = artist.get_window_extent(renderer=ren)
    return np.array([bb.x0, bb.y0, bb.x1, bb.y1]) / fig.dpi


def union(artists):
    e = np.array([extent(a) for a in artists])
    return np.array([e[:, 0].min(), e[:, 1].min(), e[:, 2].max(), e[:, 3].max()])


def box(rect, colors, lw=0.9, r=0.10, z=2):
    face, edge = colors
    x0, y0, x1, y1 = rect
    ax.add_patch(FancyBboxPatch((x0, y0), x1 - x0, y1 - y0,
                                boxstyle=f"round,pad=0,rounding_size={r}",
                                facecolor=face, edgecolor=edge, lw=lw, zorder=z))


def arrow(x0, y0, x1, y1, style="-", lw=1.0, z=4):
    ax.annotate("", xy=(x1, y1), xytext=(x0, y0),
                arrowprops=dict(arrowstyle="-|>", color=INK, lw=lw, linestyle=style,
                                shrinkA=0, shrinkB=0, mutation_scale=10,
                                joinstyle="miter"), zorder=z)


def label(x, y, s, size=ARROW_TXT, **kw):
    return ax.text(x, y, s, fontsize=size, color=INK, zorder=6,
                   ha=kw.pop("ha", "center"), va=kw.pop("va", "bottom"), **kw)


def icon(path, cx, cy, height):
    img = mpimg.imread(f"{ICONS}/{path}")
    h, w = img.shape[:2]
    half_w = height * w / h / 2
    ax.imshow(img, extent=(cx - half_w, cx + half_w, cy - height / 2, cy + height / 2),
              interpolation="lanczos", zorder=5)
    return np.array([cx - half_w, cy - height / 2, cx + half_w, cy + height / 2])


def numbered(x, y_top, items, step, size=ITEM, num_gap=0.185):
    out = []
    for i, s in enumerate(items):
        y = y_top - i * step
        out.append(ax.text(x, y, f"{i + 1}.", fontsize=size, color=INK, ha="left",
                           va="center", zorder=6))
        out.append(ax.text(x + num_gap, y, s, fontsize=size, color=INK, ha="left",
                           va="center", zorder=6))
    return out


# --- the agent ---------------------------------------------------------------
agent_txt = [ax.text(1.92, 4.00, "Agent", fontsize=HEAD, fontweight="bold",
                     color=INK, va="center", zorder=6)]
agent_txt += numbered(1.94, 3.72, ["Writes the scripts", "Calls tools",
                                   "Runs simulations", "Writes the analysis",
                                   "Resolves errors", "Interprets results",
                                   "Suggests next steps"], step=0.185)
chip = icon("agent_chip.png", 3.95, 3.28, 0.80)
agent = union(agent_txt)
agent = np.array([agent[0] - PAD, min(agent[1], chip[1]) - PAD,
                  max(agent[2], chip[2]) + PAD, agent[3] + PAD])
box(agent, AGENT)

# --- the user ----------------------------------------------------------------
user = icon("user.png", 0.42, (agent[1] + agent[3]) / 2, 0.66)
mid = (agent[1] + agent[3]) / 2
arrow(user[2] + 0.07, mid + 0.15, agent[0] - 0.03, mid + 0.15)
arrow(agent[0] - 0.03, mid - 0.15, user[2] + 0.07, mid - 0.15)
label((user[2] + agent[0]) / 2, mid + 0.20, "prompt")
label((user[2] + agent[0]) / 2, mid - 0.10, "answer")

# --- memory ------------------------------------------------------------------
mem_txt = [ax.text(6.46, mid, "Memory", fontsize=BLOCK, fontweight="bold", color=INK,
                   ha="center", va="center", zorder=6)]
mem = union(mem_txt) + np.array([-PAD - 0.22, -PAD - 0.20, PAD + 0.22, PAD + 0.20])
box(mem, MEM)
arrow(agent[2] + 0.03, mid + 0.15, mem[0] - 0.03, mid + 0.15, style=(0, (4, 2)))
arrow(mem[0] - 0.03, mid - 0.15, agent[2] + 0.03, mid - 0.15, style=(0, (4, 2)))
label((agent[2] + mem[0]) / 2, mid + 0.20, "store")
label((agent[2] + mem[0]) / 2, mid - 0.10, "recall")

# --- the MCP server environment ----------------------------------------------
mcp_txt = [ax.text(0.62, 1.41, "MCP Server", fontsize=HEAD, fontweight="bold",
                   color=INK, va="center", zorder=6)]
mcp_txt += numbered(0.64, 1.14, ["Defines the workflow and criteria",
                                 "Provides the tools and HOOMD-blue templates",
                                 "Runs the pre-flight parameter check",
                                 "Provides post-processing tools: OVITO render and QC"],
                    step=0.215)
mcp = union(mcp_txt) + np.array([-PAD, -PAD, PAD, PAD])
box(mcp, MCP)

hpc_txt = [ax.text(5.90, 1.12, "HPC cluster", fontsize=BLOCK, fontweight="bold",
                   color=INK, ha="center", va="center", zorder=6),
           ax.text(5.90, 0.89, "running HOOMD-blue", fontsize=SMALL, color=INK,
                   ha="center", va="center", zorder=6)]
hpc = union(hpc_txt) + np.array([-PAD - 0.14, -PAD - 0.10, PAD + 0.14, PAD + 0.10])
box(hpc, HPC)

hmid = (hpc[1] + hpc[3]) / 2
arrow(hpc[0] - 0.03, hmid + 0.15, mcp[2] + 0.03, hmid + 0.15)
arrow(mcp[2] + 0.03, hmid - 0.15, hpc[0] - 0.03, hmid - 0.15)
label((mcp[2] + hpc[0]) / 2, hmid + 0.20, "results")
label((mcp[2] + hpc[0]) / 2, hmid - 0.10, "submit")

bound = np.array([min(mcp[0], hpc[0]) - 0.22, min(mcp[1], hpc[1]) - 0.17,
                  max(mcp[2], hpc[2]) + 0.22, max(mcp[3], hpc[3]) + 0.17])
ax.add_patch(FancyBboxPatch((bound[0], bound[1]), bound[2] - bound[0],
                            bound[3] - bound[1],
                            boxstyle="round,pad=0,rounding_size=0.13",
                            facecolor="none", edgecolor=BOUND, lw=1.3,
                            linestyle=(0, (6, 3)), zorder=1))

# --- results, on the way back up ---------------------------------------------
res_y = (bound[3] + agent[1]) / 2
res_txt = [ax.text(4.05, res_y, "Results: plots, data, structure, verdicts, errors",
                   fontsize=ITEM, color=INK, ha="center", va="center", zorder=6)]
res = union(res_txt) + np.array([-PAD - 0.08, -PAD + 0.01, PAD + 0.08, PAD - 0.01])
box(res, RES)

# --- the two vertical legs ----------------------------------------------------
arrow(2.05, agent[1] - 0.02, 2.05, mcp[3] + 0.02, lw=1.1)   # agent down to the server
arrow(3.05, mcp[3] + 0.02, 3.05, res[1] - 0.02, lw=1.1)     # server up to the results
arrow(3.05, res[3] + 0.02, 3.05, agent[1] - 0.02, lw=1.1)   # results up to the agent

fig.savefig("fig_architecture.pdf")
fig.savefig("fig_architecture.png", dpi=400)
print("wrote fig_architecture.pdf/.png")
