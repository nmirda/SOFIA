import hoomd
import gsd.hoomd
import numpy as np
import math
import os

# System specification
N = 500
R = 1.0
phi = 0.10
v_particle = (4.0 / 3.0) * math.pi * (R**3)
v_total = N * v_particle / phi
L = v_total**(1.0 / 3.0)

print(f"Creating init-BD.gsd with N={N}, L={L:.4f}, phi={phi}")

frame = gsd.hoomd.Frame()
frame.particles.N = N
frame.particles.types = ['A']
frame.particles.typeid = [0] * N
frame.particles.diameter = [2.0 * R] * N

# Random positions without overlap if possible, or simple grid / random box
np.random.seed(42)
positions = (np.random.rand(N, 3) - 0.5) * L
frame.particles.position = positions
frame.configuration.box = [L, L, L, 0, 0, 0]

with gsd.hoomd.open(name='init-BD.gsd', mode='w') as f:
    f.append(frame)

print("init-BD.gsd created successfully.")
