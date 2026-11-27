import math
import numpy as np

N = 500
R = 1.0
phi = 0.10
v_particle = (4.0 / 3.0) * math.pi * (R**3)
v_total = N * v_particle / phi
L = v_total**(1.0 / 3.0)
print(f"N = {N}, R = {R}, phi = {phi}")
print(f"Total volume = {v_total:.4f}, Box length L = {L:.4f}")
