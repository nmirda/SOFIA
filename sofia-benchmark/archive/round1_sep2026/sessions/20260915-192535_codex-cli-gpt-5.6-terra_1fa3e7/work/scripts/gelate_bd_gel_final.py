import hoomd
KT=.1;DT=.001;PERIOD=10000;STEPS=5000000
sim=hoomd.Simulation(device=hoomd.device.GPU(),seed=203)
sim.create_state_from_gsd("equilibrium_final.gsd"); all_=hoomd.filter.All(); nl=hoomd.md.nlist.Cell(buffer=.2)
pair=hoomd.md.pair.Morse(nlist=nl,default_r_cut=3.0);pair.params[("A","A")]=dict(D0=20.*KT,alpha=30.,r0=2.,f_contact=10000.);pair.r_cut[("A","A")]=3.
bd=hoomd.md.methods.Brownian(filter=all_,kT=KT,alpha=3.*3.141592653589793);sim.operations.integrator=hoomd.md.Integrator(dt=DT,methods=[bd],forces=[pair])
th=hoomd.md.compute.ThermodynamicQuantities(filter=all_);sim.operations.computes.append(th)
log=hoomd.logging.Logger();log.add(th,quantities=["kinetic_temperature","kinetic_energy","potential_energy","pressure"]);log.add(sim,quantities=["tps"])
w=hoomd.write.GSD(filename="gelation_final.gsd",trigger=hoomd.trigger.Periodic(PERIOD),mode="wb",filter=all_,dynamic=["property","momentum","attribute"]);w.logger=log;sim.operations.writers.append(w)
sim.run(STEPS,write_at_start=True);print(sim.timestep)
