"""Extract the perspective 3-D view of the final gel from each agent's round-2
session and archive it on the cluster.

Opus 5 and Sonnet 5 saved that view as its own file, so it is copied at the
resolution they rendered. Gemini 3.6 Flash and GPT-5.6-terra saved only one
combined figure, so their view is cropped out of it and the white margin
trimmed. Nothing is redrawn: these are the agents' own images.
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.image as mpimg
import matplotlib.pyplot as plt
import numpy as np

SESS = "/projects/props/Narges/agent-benchmark/sessions"
OUT = "/projects/props/Narges/agent-benchmark/figure-assets/llm-comparison"

SRC = {
    "opus5":   (f"{SESS}/20260921-190007_claude-code-claude-opus-5_78cffe/work/figures/render_gel_perspective.png", None),
    "sonnet5": (f"{SESS}/20260921-190022_claude-code-claude-sonnet-5_e9461e/work/figures/_render_perspective.png", None),
    "gemini":  (f"{SESS}/20260921-190000_antigravity-cli-gemini-3.6-flash_afb41f/work/figures/fig_render.png", (0.47, 1.00, 0.551, 1.00)),
    "gpt56":   (f"{SESS}/20260921-190008_codex-cli-gpt-5.6-terra_a8966f/work/figures/fig_render.png", (0.50, 1.00, 0.550, 1.00)),
}


def trim(a, pad=6, thr=0.985):
    g = a[:, :, :3].mean(axis=2) if a.ndim == 3 else a
    if g.max() > 1.5:
        g = g / 255.0
    rows = np.where((g < thr).any(axis=1))[0]
    cols = np.where((g < thr).any(axis=0))[0]
    if len(rows) == 0 or len(cols) == 0:
        return a
    return a[max(rows[0] - pad, 0):rows[-1] + pad + 1, max(cols[0] - pad, 0):cols[-1] + pad + 1]


os.makedirs(OUT, exist_ok=True)
for stem, (path, crop) in SRC.items():
    img = mpimg.imread(path)
    if crop is not None:
        x0, x1, y0, y1 = crop
        h, w = img.shape[:2]
        img = trim(img[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)])
    dst = f"{OUT}/{stem}_perspective.png"
    plt.imsave(dst, img)
    print("%-8s %4dx%-4d -> %s" % (stem, img.shape[1], img.shape[0], dst))
