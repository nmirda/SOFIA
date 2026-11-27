"""Reference DPD solvent run for the solvent-kT benchmark (written by the researchers,
not by an agent).

Model (fixed by the task): one-component DPD, m = 1, rho = 3, A = 25 kT / r_c,
gamma = 4.5, r_c = 1, NVE + DPD thermostat, dt = 0.01 unless changed.

Equilibration: because A scales with kT, the configurational Boltzmann weight is
the same at every kT. So the structure is relaxed once at kT = 1 (500 tau, about
2000 structural relaxation times), then the momenta are redrawn at the target kT
and the forces switched to the target kT. Production starts from that state.

Output: GSD with positions + image flags every --write_tau time units, and the
kinetic temperature and potential energy logged into the same file.
"""

import argparse
import json
import time

import hoomd
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("--kT", type=float, required=True)
ap.add_argument("--seed", type=int, required=True)
ap.add_argument("--N", type=int, default=300)
ap.add_argument("--rho", type=float, default=3.0)
ap.add_argument("--dt", type=float, default=0.01)
ap.add_argument("--run_tau", type=float, default=1000.0, help="production length, time units")
ap.add_argument("--write_tau", type=float, default=10.0, help="frame interval, time units")
ap.add_argument("--equil_tau", type=float, default=500.0, help="relaxation at kT = 1")
ap.add_argument("--pair", choices=["dpdmorse", "dpd"], default="dpdmorse")
ap.add_argument("--device", choices=["cpu", "gpu"], default="cpu")
ap.add_argument("--out", required=True)
args = ap.parse_args()

A_OVER_KT, GAMMA, RC = 25.0, 4.5, 1.0
L = (args.N / args.rho) ** (1.0 / 3.0)


def make_pair(kT):
    nl = hoomd.md.nlist.Cell(buffer=0.4)
    if args.pair == "dpd":
        p = hoomd.md.pair.DPD(nlist=nl, kT=kT, default_r_cut=RC)
        p.params[("A", "A")] = dict(A=A_OVER_KT * kT / RC, gamma=GAMMA)
    else:
        # Fork evaluator: typeid 0 takes the plain Groot-Warren branch and subtracts
        # 0.5 from each type-0 radius, so diameter must be 1.0 for h_ij = r_ij.
        p = hoomd.md.pair.DPDMorse(nlist=nl, kT=kT, default_r_cut=RC)
        p.params[("A", "A")] = dict(A0=A_OVER_KT * kT / RC, gamma=GAMMA, D0=0.0,
                                     alpha=0.0, r0=0.0, eta=0.0, f_contact=0.0,
                                     a1=0.0, a2=0.0, rcut=RC)
    p.r_cut[("A", "A")] = RC
    return p


def make_sim(snap, kT, seed):
    dev = hoomd.device.GPU() if args.device == "gpu" else hoomd.device.CPU()
    sim = hoomd.Simulation(device=dev, seed=seed)
    sim.create_state_from_snapshot(snap)
    integ = hoomd.md.Integrator(dt=args.dt, forces=[make_pair(kT)],
                                methods=[hoomd.md.methods.ConstantVolume(filter=hoomd.filter.All())])
    sim.operations.integrator = integ
    return sim


# random start, diameter 1.0 (required by the DPDMorse type-0 branch)
rng = np.random.default_rng(args.seed)
snap = hoomd.Snapshot()
snap.configuration.box = [L, L, L, 0, 0, 0]
snap.particles.N = args.N
snap.particles.types = ["A"]
snap.particles.typeid[:] = 0
snap.particles.mass[:] = 1.0
snap.particles.diameter[:] = 1.0
snap.particles.position[:] = rng.uniform(-0.5 * L, 0.5 * L, size=(args.N, 3))

# 1. relax the structure at kT = 1
sim = make_sim(snap, 1.0, args.seed)
sim.state.thermalize_particle_momenta(filter=hoomd.filter.All(), kT=1.0)
sim.run(int(round(args.equil_tau / args.dt)))
snap = sim.state.get_snapshot()
del sim
# Clear the kT = 1 velocities in the snapshot itself. Redrawing momenta with
# thermalize_particle_momenta alone leaves them in effect for the first steps,
# which gives a kinetic-energy burst of up to ~500x the target kT (test_switch.py).
snap.particles.velocity[:] = 0.0

# 2. switch to the target kT: same structure, momenta redrawn (COM velocity set to 0)
sim = make_sim(snap, args.kT, args.seed + 1)
sim.state.thermalize_particle_momenta(filter=hoomd.filter.All(), kT=args.kT)

thermo = hoomd.md.compute.ThermodynamicQuantities(filter=hoomd.filter.All())
sim.operations.computes.append(thermo)
logger = hoomd.logging.Logger(categories=["scalar"])
logger.add(thermo, quantities=["kinetic_temperature", "potential_energy"])
period = int(round(args.write_tau / args.dt))
gsd = hoomd.write.GSD(trigger=hoomd.trigger.Periodic(period), filename=args.out, mode="wb",
                      dynamic=["property", "momentum"], logger=logger)
sim.operations.writers.append(gsd)

nsteps = int(round(args.run_tau / args.dt))
t0 = time.time()
sim.run(nsteps, write_at_start=True)
wall = time.time() - t0
gsd.flush()

print(json.dumps(dict(vars(args), L=L, steps=nsteps, wall_s=wall, tps=nsteps / wall,
                      hoomd=hoomd.version.version)))
