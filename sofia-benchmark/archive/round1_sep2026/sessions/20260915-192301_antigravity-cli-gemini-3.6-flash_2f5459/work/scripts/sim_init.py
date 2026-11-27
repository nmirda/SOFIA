import hoomd
import hoomd.md
import gsd.hoomd
import numpy as np
import math

phi = 0.10
N_C1 = 500
R_C1 = 1.0
rho = 3.0
V_C1 = (4.0 / 3.0) * math.pi * (R_C1 ** 3)
L_X = (N_C1 * V_C1 / phi) ** (1.0 / 3.0)
L_Y = L_X
L_Z = L_X

print(f"Initializing box size L = {L_X:.4f}, N = {N_C1}, phi = {phi}")

snapshot = gsd.hoomd.Frame()
snapshot.configuration.box = [L_X, L_Y, L_Z, 0, 0, 0]
snapshot.particles.N = N_C1
snapshot.particles.types = ['A']
snapshot.particles.typeid = [0] * N_C1
snapshot.particles.mass = [V_C1 * rho] * N_C1
snapshot.particles.diameter = [2.0 * R_C1] * N_C1

np.random.seed(42)
pos_arr = np.zeros((N_C1, 3))
pos_arr[:, 0] = np.random.uniform(-0.5 * L_X, 0.5 * L_X, N_C1)
pos_arr[:, 1] = np.random.uniform(-0.5 * L_Y, 0.5 * L_Y, N_C1)
pos_arr[:, 2] = np.random.uniform(-0.5 * L_Z, 0.5 * L_Z, N_C1)
snapshot.particles.position = pos_arr

with gsd.hoomd.open(name='init-BD.gsd', mode='w') as f:
    f.append(snapshot)

print("init-BD.gsd created successfully.")
