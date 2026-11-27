import hoomd
import gsd.hoomd
import numpy as np
import math
import os

N = 500
R = 1.0
phi = 0.10
rho = 3.0

V_particle = (4.0 / 3.0) * math.pi * (R ** 3)
m_particle = V_particle * rho

V_box = N * V_particle / phi
L = V_box ** (1.0 / 3.0)

os.makedirs("outputs", exist_ok=True)
output_path = "outputs/init.gsd"

if os.path.exists(output_path):
    print(f"{output_path} already exists.")
else:
    snapshot = gsd.hoomd.Frame()
    snapshot.configuration.box = [L, L, L, 0, 0, 0]
    snapshot.particles.N = N
    snapshot.particles.types = ['A']
    snapshot.particles.typeid = [0] * N
    snapshot.particles.mass = [m_particle] * N
    snapshot.particles.diameter = [2.0 * R] * N

    np.random.seed(42)
    pos = np.random.uniform(-0.5 * L, 0.5 * L, (N, 3))
    snapshot.particles.position = pos

    with gsd.hoomd.open(name=output_path, mode='w') as f:
        f.append(snapshot)
    print(f"Created {output_path} with N={N}, L={L:.4f}, phi={phi}.")
