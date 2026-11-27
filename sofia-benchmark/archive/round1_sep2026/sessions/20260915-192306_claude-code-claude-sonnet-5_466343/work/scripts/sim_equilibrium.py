## Bring the initialized colloid suspension to thermal equilibrium with the
## Morse attraction OFF (D0=0). This trajectory IS the negative control used
## throughout post-processing (equilibrium/repulsive baseline).
## bd-gel-phi010 benchmark task.
import hoomd
import hoomd.md
import gsd.hoomd
import numpy as np
import math
import os

# General parameters
KT = 0.1
D0 = 0.0 * KT          # attraction OFF -- negative control
kappa = 30.0

N_time_steps = 5_000_000   # match gelation run length for a fair MSD/structure comparison
dt_Integration = 1e-3
period = 10_000

R_C1 = 1.0

eta0 = 1.0
alpha = 3. * np.pi * eta0   # BD drag coefficient, gamma = alpha * diameter

r_c = 1.0                   # surface-to-surface cutoff
f_contact = 100.0

out = 'equilibrium.gsd'
if os.path.exists(out):
    print(f"{out} already exists. No new file created.")
else:
    device = hoomd.device.GPU()
    sim = hoomd.Simulation(device=device, seed=50)

    sim.timestep = 0
    sim.create_state_from_gsd(filename='init.gsd')

    all_ = hoomd.filter.Type(['A'])
    sim.state.thermalize_particle_momenta(filter=all_, kT=KT)

    nl = hoomd.md.nlist.Tree(buffer=0.05)

    morse = hoomd.md.pair.Morse(nlist=nl, default_r_cut=1.0 * r_c)
    morse.params[('A', 'A')] = dict(D0=D0, alpha=kappa, r0=(R_C1 + R_C1), f_contact=f_contact)
    morse.r_cut[('A', 'A')] = r_c + (R_C1 + R_C1)

    brownian = hoomd.md.methods.Brownian(filter=all_, kT=KT, alpha=alpha)
    integrator = hoomd.md.Integrator(dt=dt_Integration, forces=[morse], methods=[brownian])
    sim.operations.integrator = integrator

    logger = hoomd.logging.Logger()
    thermo = hoomd.md.compute.ThermodynamicQuantities(filter=all_)
    sim.operations.computes.append(thermo)
    logger.add(thermo, quantities=['kinetic_temperature', 'potential_energy',
                                    'kinetic_energy', 'pressure'])
    logger.add(sim, quantities=['tps'])

    gsd_writer = hoomd.write.GSD(trigger=period, filename=out, filter=all_,
                                  mode='wb', dynamic=['property', 'momentum', 'attribute'])
    gsd_writer.write_diameter = True
    sim.operations.writers.append(gsd_writer)
    gsd_writer.logger = logger

    sim.run(N_time_steps, write_at_start=True)

    print(f"{out} created after {N_time_steps} steps (D0={D0}, negative control).")
