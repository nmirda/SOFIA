from PIL import Image
import numpy as np
import json

im = Image.open('fig_render.png')
arr = np.array(im.convert('RGB'))
h, w, _ = arr.shape
quads = {
    'front': arr[:h // 2, :w // 2],
    'right': arr[:h // 2, w // 2:],
    'top': arr[h // 2:, :w // 2],
    'perspective': arr[h // 2:, w // 2:],
}
occupied = {}
empty_tiles = []
for name, q in quads.items():
    frac = float(np.mean(np.any(q < 250, axis=2)))
    occupied[name] = round(frac, 4)
    if frac < 0.02:
        empty_tiles.append(name)

flags = []
if empty_tiles:
    flags.append(f"empty/near-blank views: {empty_tiles}")
if max(occupied.values()) > 0.98:
    flags.append("a view is almost entirely foreground -- check for a collapsed blob")

images_ok = len(empty_tiles) == 0

result = {
    "images_ok": images_ok,
    "occupied_fraction": occupied,
    "empty_tiles": empty_tiles,
    "flags": flags,
}
print(json.dumps(result, indent=2))
with open('outputs_snapshot_qc.json', 'w') as f:
    json.dump(result, f, indent=2)
