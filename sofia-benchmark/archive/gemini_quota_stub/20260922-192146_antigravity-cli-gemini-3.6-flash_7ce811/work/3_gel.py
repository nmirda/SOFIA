import hoomd
import hoomd.md
import gsd.hoomd
import numpy as np
import math
import os
import sys

# Parameters
kT = 0.1
D0 = 20.0 * kT
kappa = 30.0
r_c = 1.0
R_C1 = 1.0
f_contact = 100.0
eta0 = 1.0
alpha = 3.0 * np.pi * eta0
dt = 0.001
period = 20000 # 2e4 steps written period (matches protocol requirement <= 2e4)
chunk_steps = 2000000 # 2e6 steps per run invocation (2 million steps)

# Input arguments: optional starting frame/file or chunk index
init_gsd = "Equilibrium-BD.gsd"
out_gsd = "Gel-BD.gsd"

print(f"Starting BD Gelation (D0 = {D0:.2f} = 20kT)...")

device = hoomd.device.GPU()
sim = hoomd.Simulation(device=device, seed=100)

if not os.path.exists(out_gsd):
    print(f"Initializing gelation from {init_gsd} (last frame)")
    sim.create_state_from_gsd(filename=init_gsd, frame=-1)
    mode = 'wb'
else:
    print(f"Continuing gelation from {out_gsd} (last frame)")
    sim.create_state_from_gsd(filename=out_gsd, frame=-1)
    mode = 'a'

all_ = hoomd.filter.Type(['A'])
nl = hoomd.md.nlist.Tree(buffer=0.05)
morse = hoomd.md.pair.Morse(nlist=nl, default_r_cut=1.0 * r_c)
morse.params[('A', 'A')] = dict(D0=D0, alpha=kappa, r0=(R_C1 + R_C1), f_contact=f_contact)
morse.r_cut[('A', 'A')] = r_c + (R_C1 + R_C1)

brownian = hoomd.md.methods.Brownian(filter=all_, kT=kT, alpha=alpha)
integrator = hoomd.md.Integrator(dt=dt, forces=[morse], methods=[brownian])
sim.operations.integrator = integrator

logger = hoomd.logging.Logger()
thermo = hoomd.md.compute.ThermodynamicQuantities(filter=all_)
sim.operations.computes.append(thermo)
logger.add(thermo, quantities=['kinetic_temperature', 'potential_energy', 'pressure'])
logger.add(sim, quantities=['tps'])

gsd_writer = hoomd.write.GSD(
    trigger=period,
    filename=out_gsd,
    filter=all_,
    mode=mode,
    dynamic=['property', 'momentum', 'attribute']
)
gsd_writer.write_diameter = True
gsd_writer.logger = logger
sim.operations.writers.append(gsd_writer)

sim.run(chunk_steps, write_at_start=(mode == 'wb'))
print(f"Gelation chunk of {chunk_steps} steps complete. Current timestep: {sim.timestep}")
