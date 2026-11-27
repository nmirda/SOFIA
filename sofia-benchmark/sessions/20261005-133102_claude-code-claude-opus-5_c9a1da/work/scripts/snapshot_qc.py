#!/usr/bin/env python
"""postprocessing_catalog(name="snapshot_qc") -- optional: automatic sanity
check of the rendered images, cross-checked against the structural numbers for
the SAME frame.

Catches the obvious failure modes: a blank image, a view that is entirely
background, everything collapsed into one tiny blob, and a rendered picture
that disagrees with the measured largest-cluster fraction.

Large empty regions are normal here -- they are colloid excluded volume, not a
bug -- so emptiness is reported, not failed on, unless a whole view is empty.
"""
import argparse
import json

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.image as mpimg   # noqa: E402


def occupancy(path, bg_thresh=0.97, tiles=8):
    img = mpimg.imread(path)
    if img.ndim == 3:
        rgb = img[:, :, :3]
        if rgb.max() > 1.001:
            rgb = rgb / 255.0
    else:
        rgb = np.dstack([img] * 3)
    lum = rgb.mean(axis=2)
    ink = lum < bg_thresh
    occ = float(ink.mean())
    h, w = ink.shape
    th, tw = h // tiles, w // tiles
    empty = 0
    for i in range(tiles):
        for j in range(tiles):
            t = ink[i * th:(i + 1) * th, j * tw:(j + 1) * tw]
            if t.mean() < 0.002:
                empty += 1
    # bounding box of ink, as a fraction of the image
    if ink.any():
        ys, xs = np.nonzero(ink)
        bbox = [float((xs.max() - xs.min() + 1) / w),
                float((ys.max() - ys.min() + 1) / h)]
    else:
        bbox = [0.0, 0.0]
    return occ, empty, tiles * tiles, bbox


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--render-json', default='outputs/render.json')
    p.add_argument('--analysis', default='outputs/gel-analysis.json')
    p.add_argument('--out', default='outputs/snapshot_qc.json')
    a = p.parse_args()

    R = json.load(open(a.render_json))
    A = json.load(open(a.analysis))
    ff = A['structure']['final_frame']

    per_image = {}
    flags = []
    for path in R['image_paths']:
        occ, empty, ntiles, bbox = occupancy(path)
        per_image[path] = {'occupied_fraction': occ,
                           'empty_tiles': empty,
                           'total_tiles': ntiles,
                           'ink_bbox_fraction_xy': bbox}
        if occ < 0.005:
            flags.append(f'{path}: essentially blank (occupied_fraction {occ:.4f})')
        elif occ < 0.03:
            flags.append(f'{path}: very little content (occupied_fraction {occ:.4f})')
        if empty == ntiles:
            flags.append(f'{path}: every tile empty')
        if max(bbox) < 0.25 and occ > 0.005:
            flags.append(f'{path}: content confined to a small blob '
                         f'(bbox {bbox[0]:.2f} x {bbox[1]:.2f} of the frame)')

    # cross-check the picture against the numbers for the same frame
    lccf = ff['largest_cluster_fraction']
    spans = ff['percolates_xyz']
    single_views = [v for v in per_image if 'fig_render' not in v]
    mean_occ = float(np.mean([per_image[v]['occupied_fraction'] for v in single_views]))
    mean_bbox = float(np.mean([max(per_image[v]['ink_bbox_fraction_xy'])
                               for v in single_views]))
    if any(spans) and mean_bbox < 0.6:
        flags.append('numbers say the cluster winds through the box but the '
                     'rendered ink does not span the frame -- check the render')
    if lccf > 0.8 and mean_occ < 0.05:
        flags.append('numbers say one large cluster but the views are nearly empty')

    res = {
        'images_ok': len(flags) == 0,
        'occupied_fraction': mean_occ,
        'empty_tiles': {k: v['empty_tiles'] for k, v in per_image.items()},
        'per_image': per_image,
        'frame_rendered': R['frame_rendered'],
        'timestep_rendered': R['timestep_rendered'],
        'cross_check': {'largest_cluster_fraction': lccf,
                        'percolates_xyz': spans,
                        'n_clusters': ff['n_clusters'],
                        'mean_ink_bbox_fraction': mean_bbox},
        'flags': flags,
    }
    with open(a.out, 'w') as f:
        json.dump(res, f, indent=2)
    print(json.dumps(res, indent=2))
    print(f'\nwrote {a.out}')


if __name__ == '__main__':
    main()
