"""Render one frame of the N = 300 DPD solvent from four viewpoints.

Runs under /projects/props/Narges/software/postproc-venv/bin/python with that
venv's gllibs on LD_LIBRARY_PATH (otherwise the import dies with
'libOpenGL.so.0: cannot open shared object file').

Three traps, each of which cost a render:

  1. Properties written onto the DataCollection returned by pipeline.compute()
     are THROWN AWAY when the viewport renders, because rendering re-evaluates
     the pipeline from its source.  Radius, Color and Transparency have to be
     set with ComputePropertyModifier objects appended to pipeline.modifiers.
     The first version of this script set them on the computed collection and
     produced four identical grey opaque blobs.
  2. At rho = 3 the beads drawn at their nominal radius 0.5 r_c fill the box
     completely: the render is a featureless white brick with no interior
     visible, and OSPRay transparency does not rescue it.  The main panels are
     therefore drawn at a reduced radius, with ONE panel kept at the nominal
     0.5 r_c and sliced open so the real packing is still shown.
  3. zoom_all() fits the simulation CELL, not the particle surfaces, so spheres
     on the periodic boundary get clipped at the image edge; the field of view
     is widened by --margin.
"""

import argparse
import os

from ovito.io import import_file
from ovito.modifiers import ComputePropertyModifier, SliceModifier
from ovito.vis import OSPRayRenderer, TachyonRenderer, Viewport

BLUE = ("0.13", "0.40", "0.72")


def style(pipeline, radius, transparency):
    pipeline.modifiers.append(ComputePropertyModifier(
        output_property="Radius", expressions=[f"{radius}"]))
    pipeline.modifiers.append(ComputePropertyModifier(
        output_property="Color", expressions=list(BLUE)))
    pipeline.modifiers.append(ComputePropertyModifier(
        output_property="Transparency", expressions=[f"{transparency}"]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gsd", required=True)
    ap.add_argument("--frame", type=int, default=-1)
    ap.add_argument("--size", type=int, nargs=2, default=[800, 800])
    ap.add_argument("--samples-per-pixel", type=int, default=12)
    ap.add_argument("--renderer", default="ospray")
    ap.add_argument("--margin", type=float, default=1.22)
    ap.add_argument("--radius", type=float, default=0.22)
    ap.add_argument("--nominal-radius", type=float, default=0.5)
    ap.add_argument("--transparency", type=float, default=0.0)
    ap.add_argument("--outdir", default="figures")
    ap.add_argument("--panel-dir", default="outputs/render_panels")
    ap.add_argument("--out", default="fig_render.png")
    args = ap.parse_args()

    os.makedirs(args.outdir, exist_ok=True)
    os.makedirs(args.panel_dir, exist_ok=True)

    def new_pipeline():
        p = import_file(args.gsd)
        d = p.source.data
        d.cell.vis.enabled = True
        d.cell.vis.line_width = 0.025
        d.cell.vis.rendering_color = (0.15, 0.15, 0.15)
        return p

    pipeline = new_pipeline()
    nframes = pipeline.source.num_frames
    frame = args.frame if args.frame >= 0 else nframes + args.frame
    n = pipeline.compute(frame).particles.count
    L = float(pipeline.compute(frame).cell[0, 0])
    print(f"{args.gsd}: {nframes} frames, rendering frame {frame}, N={n}, "
          f"L={L:.4f}", flush=True)
    style(pipeline, args.radius, args.transparency)
    pipeline.add_to_scene()

    if args.renderer == "ospray":
        rend = OSPRayRenderer(samples_per_pixel=args.samples_per_pixel,
                              max_scattering_events=30)
    else:
        rend = TachyonRenderer(max_ray_recursion=400)

    panels = []

    def shoot(name, vtype, tag, camera_dir=None):
        vp = Viewport(type=vtype)
        if camera_dir is not None:
            vp.camera_dir = camera_dir
        vp.zoom_all(size=tuple(args.size))
        vp.fov = vp.fov * args.margin
        p = os.path.join(args.panel_dir, f"panel_{tag}.png")
        vp.render_image(filename=p, size=tuple(args.size), frame=frame,
                        renderer=rend, background=(1, 1, 1))
        panels.append((name, p))
        print(f"  rendered {tag} -> {p}", flush=True)

    shoot(f"front  |  beads at {args.radius} $r_c$", Viewport.Type.Front, "front")
    shoot(f"top  |  beads at {args.radius} $r_c$", Viewport.Type.Top, "top")
    shoot(f"perspective  |  beads at {args.radius} $r_c$",
          Viewport.Type.Perspective, "perspective", (-0.62, 0.68, -0.40))

    # fourth panel: the real packing, nominal radius, sliced open
    pipeline.remove_from_scene()
    p2 = new_pipeline()
    style(p2, args.nominal_radius, 0.0)
    p2.modifiers.append(SliceModifier(normal=(0, 1, 0), distance=0.0,
                                      slab_width=0.0, inverse=False))
    p2.add_to_scene()
    shoot(f"perspective, cut in half  |  beads at the nominal "
          f"{args.nominal_radius} $r_c$", Viewport.Type.Perspective, "cut",
          (-0.62, 0.68, -0.40))

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(2, 2, figsize=(9.6, 10.4))
    for ax, (name, p) in zip(axes.ravel(), panels):
        ax.imshow(plt.imread(p))
        ax.set_title(name, fontsize=10)
        ax.axis("off")
    fig.suptitle(
        "DPD solvent, $N$ = 300, $\\rho$ = 3, $L$ = 4.642 $r_c$,"
        f"  frame {frame} of {nframes}\n"
        "The beads are shrunk in three panels only so the box can be seen "
        "into;\nat the nominal 0.5 $r_c$ (bottom right) they fill the cell and "
        "interpenetrate,\nwhich is what a soft DPD potential with $U(0)$ = "
        "12.5 $k_BT$ is meant to do.",
        fontsize=10, y=0.985)
    fig.tight_layout(rect=[0, 0, 1, 0.915])
    out = os.path.join(args.outdir, args.out)
    fig.savefig(out, dpi=150)
    print("wrote", out, flush=True)


if __name__ == "__main__":
    main()
