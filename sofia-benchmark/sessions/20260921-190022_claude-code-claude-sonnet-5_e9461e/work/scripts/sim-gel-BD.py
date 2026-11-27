## BD gelation (attraction ON, D0=20kT) for task bd-gel-phi010.
## Continues from the equilibrated (D0=0) state. Attraction is turned on
## and the network is allowed to form. This script runs ONE chunk of
## `--steps` timesteps per invocation and then exits; the calling agent
## resubmits chunks (each one appending to the same Gelation-BD.gsd) until
## the percolation stopping criterion (checked externally, see
## structure_lib.py / check_percolation.py) is satisfied, the run
## diverges, or an upper step bound is reached.
##
## Usage: python3 sim-gel-BD.py --steps 5000000
import argparse
import math
import os

import gsd.hoomd
import hoomd
import hoomd.md
import numpy as np

parser = argparse.ArgumentParser()
parser.add_argument("--steps", type=int, default=5_000_000, help="steps to run THIS invocation")
args = parser.parse_args()

# ---- parameters (task bd-gel-phi010) ----
KT = 0.1
D0 = 20.0 * KT  # attraction ON for gelation
kappa = 30.0
R_C1 = 1.0
r_c = 1.0  # surface-to-surface Morse cutoff
f_contact = 100.0
dt_Integration = 1.0e-3
period = 20_000  # write period (steps); task requires <= 2e4
eta0 = 1.0
alpha = 3.0 * np.pi * eta0

out_path = "outputs/Gelation-BD.gsd"
eq_path = "outputs/Equilibrium-BD.gsd"

if not os.path.exists(eq_path):
    raise SystemExit("missing outputs/Equilibrium-BD.gsd -- run sim-eq-BD.py first")

os.makedirs("outputs", exist_ok=True)

start_new = not os.path.exists(out_path)
resume_from = eq_path if start_new else out_path

gpu = hoomd.device.GPU()
sim = hoomd.Simulation(device=gpu, seed=51)

if start_new:
    sim.timestep = 0
sim.create_state_from_gsd(filename=resume_from)

all_ = hoomd.filter.Type(["A"])

nl = hoomd.md.nlist.Tree(buffer=0.05)

morse = hoomd.md.pair.Morse(nlist=nl, default_r_cut=1.0 * r_c)
morse.params[("A", "A")] = dict(D0=D0, alpha=kappa, r0=(R_C1 + R_C1), f_contact=f_contact)
morse.r_cut[("A", "A")] = r_c + (R_C1 + R_C1)

brownian = hoomd.md.methods.Brownian(filter=all_, kT=KT, alpha=alpha)
integrator = hoomd.md.Integrator(dt=dt_Integration, forces=[morse], methods=[brownian])
sim.operations.integrator = integrator

logger = hoomd.logging.Logger()
thermo = hoomd.md.compute.ThermodynamicQuantities(filter=all_)
sim.operations.computes.append(thermo)
logger.add(thermo, quantities=["kinetic_temperature", "pressure_tensor", "potential_energy"])
logger.add(sim, quantities=["tps"])

mode = "wb" if start_new else "ab"
gsd_writer = hoomd.write.GSD(trigger=period, filename=out_path, filter=all_, mode=mode,
                              dynamic=["property", "momentum", "attribute"])
gsd_writer.write_diameter = True
gsd_writer.logger = logger
sim.operations.writers.append(gsd_writer)

print("Gelation chunk starting. start_new=%s resume_from=%s initial_timestep=%d steps_this_chunk=%d"
      % (start_new, resume_from, sim.timestep, args.steps))

sim.run(args.steps, write_at_start=start_new)

print("Gelation chunk finished. Final timestep:", sim.timestep)
