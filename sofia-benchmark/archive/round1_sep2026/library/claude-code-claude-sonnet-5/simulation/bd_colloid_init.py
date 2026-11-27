## Initialize N=500 colloids at phi=0.10 for BD gelation benchmark bd-gel-phi010
## (random dilute placement; overlaps are resolved by the Morse+f_contact core
##  during the very first steps of equilibration)
import hoomd
import gsd.hoomd
import numpy as np
import math
import os

# General parameters
phi = 0.10          # volume fraction
rho = 3.0           # number density used for particle mass bookkeeping

# Colloid particle details
N_C1 = 500
R_C1 = 1.0
V_C1 = (4. / 3.) * math.pi * R_C1**3
m_C1 = V_C1 * rho

# box size from N and phi
L_X = (N_C1 * V_C1 / phi) ** (1. / 3.)
L_Y = L_X
L_Z = L_X

N_total = int(N_C1)

seed_value = 42
np.random.seed(seed_value)

out = 'init.gsd'
if os.path.exists(out):
    print(f"{out} already exists. No new file created.")
else:
    snapshot = gsd.hoomd.Frame()
    snapshot.configuration.box = [L_X, L_Y, L_Z, 0, 0, 0]
    snapshot.particles.N = N_total
    snapshot.particles.types = ['A']
    snapshot.particles.typeid = [0] * N_total
    snapshot.particles.mass = [m_C1] * N_total
    snapshot.particles.diameter = [2.0 * R_C1] * N_total

    pos_arr = np.zeros((N_total, 3))
    pos_arr[:, 0] = np.random.uniform(-0.5 * L_X, 0.5 * L_X, N_total)
    pos_arr[:, 1] = np.random.uniform(-0.5 * L_Y, 0.5 * L_Y, N_total)
    pos_arr[:, 2] = np.random.uniform(-0.5 * L_Z, 0.5 * L_Z, N_total)
    snapshot.particles.position = pos_arr

    with gsd.hoomd.open(name=out, mode='w') as f:
        f.append(snapshot)

    print(f"init.gsd created: N={N_total}, phi={phi}, L={L_X:.4f}, seed={seed_value}")
