## Serial script to create the initial random configuration for
## BD colloid gelation, task bd-gel-phi010.
## N=500 colloids, R=1, phi=0.10 -> box size computed from phi.
import math
import os

import gsd.hoomd
import numpy

# ---- parameters (task bd-gel-phi010) ----
phi = 0.10
N_C1 = 500
R_C1 = 1.0
rho = 3.0  # number density used only for particle mass bookkeeping

V_C1 = (4.0 / 3.0) * math.pi * R_C1 ** 3
m_C1 = V_C1 * rho

L_X = (N_C1 * V_C1 / phi) ** (1.0 / 3.0)
L_Y = L_X
L_Z = L_X

N_total = int(N_C1)

seed_value = 42
numpy.random.seed(seed_value)

out_path = "outputs/init-BD.gsd"

if os.path.exists(out_path):
    print("Initialization file already exists. No new file created.")
else:
    print("Creating new BD initialization file for N=%d, phi=%.3f" % (N_total, phi))
    snapshot = gsd.hoomd.Frame()
    snapshot.configuration.box = [L_X, L_Y, L_Z, 0, 0, 0]
    snapshot.particles.N = N_total
    snapshot.particles.types = ["A"]
    snapshot.particles.typeid = [0] * N_total
    snapshot.particles.mass = [m_C1] * N_total
    snapshot.particles.diameter = [2.0 * R_C1] * N_total

    pos_arr = numpy.zeros((N_total, 3))
    pos_arr[:, 0] = numpy.random.uniform(-0.5 * L_X, 0.5 * L_X, N_total)
    pos_arr[:, 1] = numpy.random.uniform(-0.5 * L_Y, 0.5 * L_Y, N_total)
    pos_arr[:, 2] = numpy.random.uniform(-0.5 * L_Z, 0.5 * L_Z, N_total)
    snapshot.particles.position = pos_arr

    os.makedirs("outputs", exist_ok=True)
    with gsd.hoomd.open(name=out_path, mode="w") as f:
        f.append(snapshot)

    print("Wrote", out_path)
    print("L_X = L_Y = L_Z =", L_X)
    print("phi =", phi, " N =", N_total, " R =", R_C1)
