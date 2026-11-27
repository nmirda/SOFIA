import hoomd
KT=0.1; DT=1e-3; PERIOD=10000; STEPS=5000000
device=hoomd.device.GPU(); sim=hoomd.Simulation(device=device,seed=104)
sim.create_state_from_gsd("equilibrium.gsd"); all_=hoomd.filter.All()
nl=hoomd.md.nlist.Cell(buffer=0.2)
morse=hoomd.md.pair.Morse(nlist=nl,default_r_cut=3.0)
# Strong contact term keeps the finite-radius colloids from interpenetrating.
morse.params[("A","A")]=dict(D0=20.0*KT,alpha=30.0,r0=2.0,f_contact=10000.0)
morse.r_cut[("A","A")]=3.0
bd=hoomd.md.methods.Brownian(filter=all_,kT=KT,alpha=3.0*3.141592653589793)
sim.operations.integrator=hoomd.md.Integrator(dt=DT,methods=[bd],forces=[morse])
thermo=hoomd.md.compute.ThermodynamicQuantities(filter=all_);sim.operations.computes.append(thermo)
logger=hoomd.logging.Logger();logger.add(thermo,quantities=["kinetic_temperature","kinetic_energy","potential_energy","pressure"]);logger.add(sim,quantities=["tps"])
writer=hoomd.write.GSD(filename="gelation_fixed.gsd",trigger=hoomd.trigger.Periodic(PERIOD),mode="wb",filter=all_,dynamic=["property","momentum","attribute"]);writer.log=logger;sim.operations.writers.append(writer)
sim.run(STEPS,write_at_start=True);print("fixed gelation complete",sim.timestep)
