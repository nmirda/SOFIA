import hoomd, hoomd.md
N=500; kT=0.1; dt=1e-3; period=10000
sim=hoomd.Simulation(device=hoomd.device.GPU(),seed=20260921)
sim.create_state_from_gsd(filename='init.gsd')
all_=hoomd.filter.All()
nl=hoomd.md.nlist.Tree(buffer=0.05)
m=hoomd.md.pair.Morse(nlist=nl,default_r_cut=3.0)
m.params[('A','A')]=dict(D0=0.0,alpha=30.0,r0=2.0,f_contact=100.0,scaled_D0=False)
m.r_cut[('A','A')]=3.0
bd=hoomd.md.methods.Brownian(filter=all_,kT=kT,alpha=3.0*3.141592653589793)
sim.operations.integrator=hoomd.md.Integrator(dt=dt,forces=[m],methods=[bd])
thermo=hoomd.md.compute.ThermodynamicQuantities(filter=all_); sim.operations.computes.append(thermo)
log=hoomd.logging.Logger(); log.add(thermo,quantities=['kinetic_temperature','potential_energy','pressure','kinetic_energy']); log.add(sim,quantities=['tps'])
w=hoomd.write.GSD(trigger=period,filename='equilibrium.gsd',filter=all_,mode='wb',dynamic=['property','momentum','attribute']); w.logger=log; w.write_diameter=True; sim.operations.writers.append(w)
sim.run(2000000,write_at_start=True); print('equilibrium_done',sim.timestep)