import hoomd
import hoomd.md
import gsd.hoomd
import numpy as np

KT = 0.1
D0 = 20.0 * KT
kappa = 30.0
N_time_steps = 5000000
dt_Integration = 0.001
period = 10000

R_C1 = 1.0
eta0 = 1.0
alpha = 3.0 * np.pi * eta0
r_c = 1.0
f_contact = 100.0

device = hoomd.device.GPU()
sim = hoomd.Simulation(device=device, seed=50)

with gsd.hoomd.open('Equilibrium-BD.gsd', 'r') as f:
    last_frame = len(f) - 1
    print(f"Loading Equilibrium-BD.gsd containing {len(f)} frames, selecting frame {last_frame}...")

sim.create_state_from_gsd(filename='Equilibrium-BD.gsd', frame=last_frame)

all_ = hoomd.filter.Type(['A'])

nl = hoomd.md.nlist.Tree(buffer=0.05)
morse = hoomd.md.pair.Morse(nlist=nl, default_r_cut=1.0 * r_c)
morse.params[('A', 'A')] = dict(D0=D0, alpha=kappa, r0=(R_C1 + R_C1), f_contact=f_contact)
morse.r_cut[('A', 'A')] = r_c + (R_C1 + R_C1)

brownian = hoomd.md.methods.Brownian(filter=all_, kT=KT, alpha=alpha)
integrator = hoomd.md.Integrator(dt=dt_Integration, forces=[morse], methods=[brownian])
sim.operations.integrator = integrator

logger = hoomd.logging.Logger()
thermodynamic_properties = hoomd.md.compute.ThermodynamicQuantities(filter=all_)
sim.operations.computes.append(thermodynamic_properties)
logger.add(thermodynamic_properties, quantities=['kinetic_temperature', 'pressure_tensor', 'virial_ind_tensor', 'potential_energy'])
logger.add(sim, quantities=['tps'])

gsd_writer = hoomd.write.GSD(trigger=period, filename="Gelation-BD.gsd", filter=all_, mode='wb', dynamic=['property', 'momentum', 'attribute'])
gsd_writer.write_diameter = True
gsd_writer.logger = logger
sim.operations.writers.append(gsd_writer)

print("Running gelation (D0 = 20 kT, 5e6 steps)...")
sim.run(N_time_steps, write_at_start=True)

del sim.operations.writers[0]
del gsd_writer
del sim
print("Gelation run finished.")
