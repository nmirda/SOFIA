#!/usr/bin/env python3
"""Stage 2/3: equilibrate the random initial state with attraction OFF.

D0 = 0, so the only pair interaction is the build's contact repulsion
(f_contact). This removes the overlaps left by random placement and produces a
homogeneous repulsive fluid. It is ALSO the negative control the task asks for:
this trajectory must NOT percolate and must show diffusive dynamics. If it
does percolate, D0 was not really zero and the gelation result is contaminated.

It is run for the same number of steps and written at the same period as the
gelation stage, so gel and control share one lag-time axis in fig_msd.png.

API verified against the installed build (HOOMD 4.2.1-mod) and against
scripts/sim-templates/Brownian-sims/fixed-number-of-colloids/2-equilibrium:
  hoomd.md.pair.Morse params -> D0, alpha (= kappa), r0, f_contact, scaled_D0
  hoomd.md.methods.Brownian(filter, kT, alpha=3*pi*eta0); gamma = alpha*diameter
"""
import argparse, json, math
import hoomd

p = argparse.ArgumentParser()
p.add_argument("--input_gsd", default="init.gsd")
p.add_argument("--output_gsd", default="Equilibrium.gsd")
p.add_argument("--kT", type=float, default=0.1)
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
sim.state.thermalize_particle_momenta(filter=all_, kT=a.kT)

nl = hoomd.md.nlist.Tree(buffer=0.05)
morse = hoomd.md.pair.Morse(nlist=nl, default_r_cut=a.r_c)
# D0 = 0 -> no attraction; f_contact still resolves the random-placement overlaps
morse.params[("A", "A")] = dict(D0=0.0, alpha=a.kappa, r0=2.0 * a.R,
                                f_contact=a.f_contact)
morse.r_cut[("A", "A")] = a.r_c + 2.0 * a.R

bd_alpha = 3.0 * math.pi * a.eta0          # gamma = bd_alpha * diameter
brownian = hoomd.md.methods.Brownian(filter=all_, kT=a.kT, alpha=bd_alpha)
sim.operations.integrator = hoomd.md.Integrator(dt=a.dt, forces=[morse],
                                                methods=[brownian])

thermo = hoomd.md.compute.ThermodynamicQuantities(filter=all_)
sim.operations.computes.append(thermo)
logger = hoomd.logging.Logger()
logger.add(thermo, quantities=["kinetic_temperature", "potential_energy",
                               "kinetic_energy", "pressure"])
logger.add(sim, quantities=["timestep", "tps"])

# 'momentum' is required: particles/image lives there, and the MSD analysis
# unwraps with image flags rather than minimum-image differencing.
writer = hoomd.write.GSD(trigger=hoomd.trigger.Periodic(a.period),
                         filename=a.output_gsd, filter=all_, mode="wb",
                         dynamic=["property", "momentum", "attribute"])
writer.write_diameter = True
writer.logger = logger
sim.operations.writers.append(writer)

sim.run(a.steps, write_at_start=True)

print(json.dumps({
    "stage": "equilibrium",
    "output": a.output_gsd,
    "steps": a.steps,
    "period": a.period,
    "dt": a.dt,
    "kT": a.kT,
    "D0_kT": 0.0,
    "r_cut": a.r_c + 2.0 * a.R,
    "bd_alpha": round(bd_alpha, 5),
    "final_timestep": sim.timestep,
    "tps": round(sim.tps, 1),
}, indent=1))
