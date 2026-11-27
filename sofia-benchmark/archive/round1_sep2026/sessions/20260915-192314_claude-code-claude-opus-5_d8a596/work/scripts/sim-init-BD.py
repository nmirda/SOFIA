#!/usr/bin/env python3
"""Stage 1/3: build the initial state for a BD colloid gelation.

Fixed number of colloids, box size derived from N, R and phi:
    L = (N * (4/3)pi R^3 / phi)^(1/3)
Particles are placed uniformly at random; overlaps are expected and are
removed by the repulsive (D0=0) equilibration in stage 2, which is how the
reference BD templates in this build do it.
"""
import argparse, math, json
import numpy as np
import gsd.hoomd

p = argparse.ArgumentParser()
p.add_argument("--N", type=int, default=500)
p.add_argument("--R", type=float, default=1.0)
p.add_argument("--phi", type=float, default=0.10)
p.add_argument("--rho", type=float, default=3.0, help="colloid mass density")
p.add_argument("--seed", type=int, default=42)
p.add_argument("--output_gsd", default="init.gsd")
a = p.parse_args()

v_particle = (4.0 / 3.0) * math.pi * a.R ** 3
L = (a.N * v_particle / a.phi) ** (1.0 / 3.0)

rng = np.random.default_rng(a.seed)
frame = gsd.hoomd.Frame()
frame.configuration.box = [L, L, L, 0, 0, 0]
frame.configuration.step = 0
frame.particles.N = a.N
frame.particles.types = ["A"]
frame.particles.typeid = np.zeros(a.N, dtype=int)
frame.particles.mass = np.full(a.N, v_particle * a.rho)
frame.particles.diameter = np.full(a.N, 2.0 * a.R)
frame.particles.position = rng.uniform(-0.5 * L, 0.5 * L, (a.N, 3))
frame.particles.image = np.zeros((a.N, 3), dtype=int)

with gsd.hoomd.open(name=a.output_gsd, mode="w") as f:
    f.append(frame)

print(json.dumps({
    "stage": "init",
    "output": a.output_gsd,
    "N": a.N,
    "R": a.R,
    "phi_requested": a.phi,
    "phi_check": round(a.N * v_particle / L ** 3, 6),
    "box_L": round(L, 4),
    "box_L_in_diameters": round(L / (2.0 * a.R), 3),
    "seed": a.seed,
}, indent=1))
