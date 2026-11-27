import hoomd, gsd.hoomd, numpy as np, math
N=500; R=1.0; phi=0.10
L=(N*(4.0/3.0)*math.pi*R**3/phi)**(1.0/3.0)
rng=np.random.default_rng(20260921)
f=gsd.hoomd.Frame()
f.configuration.box=[L,L,L,0,0,0]
f.particles.N=N; f.particles.types=['A']; f.particles.typeid=np.zeros(N,dtype=np.uint32)
f.particles.position=rng.uniform(-L/2,L/2,(N,3)).astype(np.float32)
f.particles.diameter=np.full(N,2*R,dtype=np.float32)
f.particles.mass=np.ones(N,dtype=np.float32)
f.particles.moment_inertia=np.zeros((N,3),dtype=np.float32)
with gsd.hoomd.open(name='init.gsd',mode='w') as t: t.append(f)
print({'N':N,'R':R,'phi':phi,'L':L,'min_image_ok':L>2*(3.0+0.05),'peak_force':30*2/2,'f_contact':100})