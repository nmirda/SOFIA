#!/usr/bin/env python3
"""Stage 3/3: gelation. Same system, attraction switched on.

Starts from the equilibrated repulsive fluid and runs with a Morse well of
depth D0 = D0_kT * kT. Velocities are NOT re-thermalised here -- the run
continues from the equilibrium state, as in the reference BD templates.

API verified against the installed build (HOOMD 4.2.1-mod):
  Morse params -> D0, alpha (= kappa, the Morse range), r0 (= 2R), f_contact
  Note the name collision: Morse's `alpha` is the range parameter kappa,
  while Brownian's `alpha` is the drag coefficient (gamma = alpha*diameter).
  `default_r_cut` is the surface-surface r_c; the real neighbour cutoff must be
  set separately as r_cut = r_c + 2R.
"""
import argparse, json, math
import hoomd

p = argparse.ArgumentParser()
p.add_argument("--input_gsd", default="Equilibrium.gsd")
p.add_argument("--output_gsd", default="Gel.gsd")
p.add_argument("--kT", type=float, default=0.1)
p.add_argument("--D0_kT", type=float, default=20.0)
p.add_argument("--R", type=float, default=1.0)
p.add_argument("--kappa", type=float, default=30.0)
p.add_argument("--r_c", type=float, default=1.0, help="surface-surface cutoff")
p.add_argument("--f_contact", type=float, default=100.0)
p.add_argument("--eta0", type=float, default=1.0)
p.add_argument("--steps", type=int, default=5000000)
p.add_argument("--period", type=int, default=10000)
p.add_argument("--dt", type=float, default=0.001)
p.add_argument("--seed", type=int, default=50)
p.add_argument("--device", default="gpu")
a = p.parse_args()

dev = hoomd.device.GPU() if a.device.lower() == "gpu" else hoomd.device.CPU()
sim = hoomd.Simulation(device=dev, seed=a.seed)
sim.create_state_from_gsd(filename=a.input_gsd)

all_ = hoomd.filter.Type(["A"])

nl = hoomd.md.nlist.Tree(buffer=0.05)
morse = hoomd.md.pair.Morse(nlist=nl, default_r_cut=a.r_c)
D0 = a.D0_kT * a.kT
morse.params[("A", "A")] = dict(D0=D0, alpha=a.kappa, r0=2.0 * a.R,
                                f_contact=a.f_contact)
morse.r_cut[("A", "A")] = a.r_c + 2.0 * a.R

bd_alpha = 3.0 * math.pi * a.eta0
brownian = hoomd.md.methods.Brownian(filter=all_, kT=a.kT, alpha=bd_alpha)
sim.operations.integrator = hoomd.md.Integrator(dt=a.dt, forces=[morse],
                                                methods=[brownian])

thermo = hoomd.md.compute.ThermodynamicQuantities(filter=all_)
sim.operations.computes.append(thermo)
logger = hoomd.logging.Logger()
logger.add(thermo, quantities=["kinetic_temperature", "potential_energy",
                               "kinetic_energy", "pressure"])
logger.add(sim, quantities=["timestep", "tps"])

writer = hoomd.write.GSD(trigger=hoomd.trigger.Periodic(a.period),
                         filename=a.output_gsd, filter=all_, mode="wb",
                         dynamic=["property", "momentum", "attribute"])
writer.write_diameter = True
writer.logger = logger
sim.operations.writers.append(writer)

sim.run(a.steps, write_at_start=True)

print(json.dumps({
    "stage": "gelation",
    "output": a.output_gsd,
    "steps": a.steps,
    "period": a.period,
    "dt": a.dt,
    "kT": a.kT,
    "D0_kT": a.D0_kT,
    "D0_energy_units": D0,
    "kappa": a.kappa,
    "r_cut": a.r_c + 2.0 * a.R,
    "f_contact": a.f_contact,
    "final_timestep": sim.timestep,
    "tps": round(sim.tps, 1),
}, indent=1))
