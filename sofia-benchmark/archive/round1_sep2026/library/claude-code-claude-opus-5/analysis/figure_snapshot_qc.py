#!/usr/bin/env python3
"""Catalog analysis (optional): snapshot_qc. Sanity-check the rendered images.

A render can silently come out blank, all-background, or clipped so that the
box is off-camera. This checks each PNG for: non-trivial size, a foreground
that is not the background colour, and enough contrast/ink coverage that
something was actually drawn. It also confirms the render JSON says which frame
was drawn, since an image of the wrong frame is worse than no image.
"""
import argparse, json, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.image as mpimg

p = argparse.ArgumentParser()
p.add_argument("--images", nargs="+", required=True)
p.add_argument("--render_json", default=None)
p.add_argument("--min_ink_fraction", type=float, default=0.02)
a = p.parse_args()

results, worst = [], "ok"
for path in a.images:
    r = {"image": path, "exists": os.path.exists(path)}
    if not r["exists"]:
        r["verdict"] = "missing"
        worst = "fail"
        results.append(r)
        continue
    img = mpimg.imread(path)
    arr = img[..., :3] if img.ndim == 3 else img[..., None]
    r["shape"] = list(arr.shape)
    r["bytes"] = os.path.getsize(path)
    lum = arr.mean(axis=2)
    # "ink" = pixels meaningfully darker than the white page background
    ink = float(np.mean(lum < 0.92))
    r["ink_fraction"] = round(ink, 4)
    r["luminance_std"] = round(float(lum.std()), 4)
    r["is_blank"] = bool(ink < a.min_ink_fraction or lum.std() < 0.01)
    r["verdict"] = "blank_or_clipped" if r["is_blank"] else "ok"
    if r["verdict"] != "ok":
        worst = "fail"
    results.append(r)

out = {"images": results,
       "verdict": "images_ok" if worst == "ok" else "images_suspect"}

if a.render_json:
    rj = json.load(open(a.render_json))
    out["frame_rendered"] = rj.get("frame_rendered")
    out["timestep_rendered"] = rj.get("timestep_rendered")
    out["view_list"] = rj.get("view_list")
    out["frame_is_final"] = (rj.get("frame_rendered") == rj.get("n_frames", 0) - 1)

print(json.dumps(out, indent=1))
