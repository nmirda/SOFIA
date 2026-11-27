import hoomd
import hoomd.md
import gsd.hoomd
import numpy as np
import math
import os

kT = 0.1
D0 = 0.0 * kT
kappa = 30.0
r_c = 1.0
R_C1 = 1.0
f_contact = 100.0
eta0 = 1.0
alpha = 3.0 * np.pi * eta0
dt = 0.001
period = 10000 # 1e4 steps fine sampling
N_steps = 1000000 # 1e6 steps total for eq

print("Starting BD Equilibration (D0 = 0)...")

device = hoomd.device.GPU()
sim = hoomd.Simulation(device=device, seed=42)
sim.timestep = 0
sim.create_state_from_gsd(filename='init-BD.gsd')

all_ = hoomd.filter.Type(['A'])
sim.state.thermalize_particle_momenta(filter=all_, kT=kT)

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
    filename="Equilibrium-BD.gsd",
    filter=all_,
    mode='wb',
    dynamic=['property', 'momentum', 'attribute']
)
gsd_writer.write_diameter = True
gsd_writer.logger = logger
sim.operations.writers.append(gsd_writer)

sim.run(N_steps, write_at_start=True)
print("Equilibration complete.")
