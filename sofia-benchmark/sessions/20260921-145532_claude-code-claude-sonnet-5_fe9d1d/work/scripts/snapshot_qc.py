"""snapshot_qc for task bd-gel-phi010: automatic sanity check of the
rendered images, cross-checked against the structural numbers for the
same frame (final frame of Gelation-BD.gsd).
"""
import json

import numpy as np
from PIL import Image

import gsd.hoomd

with open("outputs/structure_analysis.json") as f:
    struct = json.load(f)
gel = struct["gel"]

flags = []
report = {}

for view in ["front", "right", "top", "perspective"]:
    path = "figures/_render_%s.png" % view
    img = np.array(Image.open(path).convert("L"))
    total = img.size
    # background in Tachyon renders is typically near-white or near-black;
    # treat pixels far from the modal background value as "occupied"
    vals, counts = np.unique(img, return_counts=True)
    bg_val = vals[np.argmax(counts)]
    occupied = np.abs(img.astype(int) - int(bg_val)) > 15
    occupied_fraction = float(occupied.sum() / total)
    n_tiles = 8
    h, w = img.shape
    empty_tiles = 0
    for i in range(n_tiles):
        for j in range(n_tiles):
            tile = occupied[i * h // n_tiles:(i + 1) * h // n_tiles,
                             j * w // n_tiles:(j + 1) * w // n_tiles]
            if tile.sum() == 0:
                empty_tiles += 1
    is_blank = occupied_fraction < 0.005
    report[view] = dict(occupied_fraction=occupied_fraction, empty_tiles=empty_tiles,
                         blank=is_blank, image_bytes=int(np.asarray(Image.open(path)).nbytes))
    if is_blank:
        flags.append("%s view looks blank (occupied_fraction=%.4f)" % (view, occupied_fraction))

# cross-check against structure numbers for the SAME final frame
lcf = gel["largest_cluster_fraction_final"]
n_clusters = gel["n_clusters_final"]
if lcf > 0.995 and n_clusters == 1:
    flags.append("info: structural numbers show a single fully-connected cluster "
                 "(largest_cluster_fraction=%.3f, n_clusters=%d) -- consistent with "
                 "a dense, space-filling network in the render, not a bug" % (lcf, n_clusters))

images_ok = not any("blank" in fl for fl in flags)

result = dict(images_ok=images_ok, per_view=report, flags=flags,
              cross_check_largest_cluster_fraction=lcf, cross_check_n_clusters=n_clusters)

with open("outputs/snapshot_qc.json", "w") as fh:
    json.dump(result, fh, indent=2)

print(json.dumps(result, indent=2))
