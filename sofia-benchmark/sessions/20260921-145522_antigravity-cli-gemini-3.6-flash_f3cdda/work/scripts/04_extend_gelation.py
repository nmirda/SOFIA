import hoomd
import hoomd.md
import gsd.hoomd
import numpy as np
import os
import argparse

parser = argparse.ArgumentParser()
parser.add_argument("--steps", type=int, default=10000000)
parser.add_argument("--period", type=int, default=10000)
args = parser.parse_args()

kT = 0.1
D0 = 2.0  # 20 * kT
kappa = 30.0
dt = 0.001
R_C1 = 1.0
eta0 = 1.0
alpha_bd = 3.0 * np.pi * eta0
f_contact = 100.0

device = hoomd.device.GPU()
sim = hoomd.Simulation(device=device, seed=50)

# Load state from gel.gsd (last frame)
sim.create_state_from_gsd(filename="outputs/gel.gsd")

all_filter = hoomd.filter.Type(['A'])

nl = hoomd.md.nlist.Tree(buffer=0.05)
morse = hoomd.md.pair.Morse(nlist=nl, default_r_cut=3.0)
morse.params[('A', 'A')] = dict(D0=D0, alpha=kappa, r0=2.0 * R_C1, f_contact=f_contact)
morse.r_cut[('A', 'A')] = 3.0

brownian = hoomd.md.methods.Brownian(filter=all_filter, kT=kT, alpha=alpha_bd)
integrator = hoomd.md.Integrator(dt=dt, forces=[morse], methods=[brownian])
sim.operations.integrator = integrator

logger = hoomd.logging.Logger()
thermo = hoomd.md.compute.ThermodynamicQuantities(filter=all_filter)
sim.operations.computes.append(thermo)
logger.add(thermo, quantities=['kinetic_temperature', 'pressure_tensor', 'virial_ind_tensor', 'potential_energy'])
logger.add(sim, quantities=['tps'])

output_file = "outputs/gel.gsd"

gsd_writer = hoomd.write.GSD(
    trigger=args.period,
    filename=output_file,
    filter=all_filter,
    mode='ab',
    dynamic=['property', 'momentum', 'attribute']
)
gsd_writer.write_diameter = True
gsd_writer.logger = logger
sim.operations.writers.append(gsd_writer)

print(f"Extending gelation run for {args.steps} additional steps starting from step {sim.timestep}...")
sim.run(args.steps, write_at_start=False)
print("Extended gelation run completed.")
