"""Diagnose the kinetic-energy burst right after switching kT = 1 -> target kT.

Logs kinetic temperature / target every 100 steps for the first 5000 steps,
for three ways of doing the switch.
"""
import sys

import hoomd
import numpy as np

kT, N, rho, dt = 1.5e-6, 300, 3.0, 0.01
L = (N / rho) ** (1 / 3)
variant = sys.argv[1]


def pair(k):
    p = hoomd.md.pair.DPDMorse(nlist=hoomd.md.nlist.Cell(buffer=0.4), kT=k, default_r_cut=1.0)
    p.params[("A", "A")] = dict(A0=25 * k, gamma=4.5, D0=0, alpha=0, r0=0, eta=0, f_contact=0,
                                a1=0, a2=0, rcut=1.0)
    p.r_cut[("A", "A")] = 1.0
    return p


def sim_from(snap, k, seed):
    s = hoomd.Simulation(device=hoomd.device.CPU(), seed=seed)
    s.create_state_from_snapshot(snap)
    s.operations.integrator = hoomd.md.Integrator(
        dt=dt, forces=[pair(k)], methods=[hoomd.md.methods.ConstantVolume(filter=hoomd.filter.All())])
    return s


rng = np.random.default_rng(1)
snap = hoomd.Snapshot()
snap.configuration.box = [L, L, L, 0, 0, 0]
snap.particles.N = N
snap.particles.types = ["A"]
snap.particles.diameter[:] = 1.0
snap.particles.position[:] = rng.uniform(-L / 2, L / 2, (N, 3))
s = sim_from(snap, 1.0, 1)
s.state.thermalize_particle_momenta(filter=hoomd.filter.All(), kT=1.0)
s.run(50000)
snap = s.state.get_snapshot()

if variant == "zero_v_snapshot":
    snap.particles.velocity[:] = 0.0          # remove old kT=1 velocities from the snapshot itself
s = sim_from(snap, kT, 2)
if variant == "run0_first":
    s.run(0)                                   # attach everything before redrawing momenta
s.state.thermalize_particle_momenta(filter=hoomd.filter.All(), kT=kT)
th = hoomd.md.compute.ThermodynamicQuantities(filter=hoomd.filter.All())
s.operations.computes.append(th)
out = []
for i in range(50):
    s.run(100)
    out.append(th.kinetic_temperature / kT)
print(variant, np.round(out[:12], 2), "max", round(max(out), 2))
