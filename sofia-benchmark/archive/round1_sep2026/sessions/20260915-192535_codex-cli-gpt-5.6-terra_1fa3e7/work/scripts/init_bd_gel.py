import numpy as np, math, gsd.hoomd
N=500; R=1.0; phi=0.10
L=(N*(4.0/3.0)*math.pi*R**3/phi)**(1.0/3.0)
rng=np.random.default_rng(20260915)
# Random sequential insertion with hard separation; low phi makes this robust.
pos=[]
while len(pos)<N:
    p=rng.uniform(-L/2,L/2,3)
    if all(np.linalg.norm(p-q-L*np.rint((p-q)/L)) >= 2.02 for q in pos):
        pos.append(p)
f=gsd.hoomd.Frame()
f.configuration.box=[L,L,L,0,0,0]
f.particles.N=N; f.particles.types=["A"]
f.particles.typeid=np.zeros(N,dtype=np.uint32)
f.particles.position=np.asarray(pos,dtype=np.float32)
f.particles.diameter=np.full(N,2.0,dtype=np.float32)
f.particles.mass=np.full(N,(4/3)*math.pi,dtype=np.float32)
f.particles.image=np.zeros((N,3),dtype=np.int32)
with gsd.hoomd.open("init.gsd","w") as out: out.append(f)
print(f"N={N} phi={phi} L={L:.8f} min_initial_gap>0.02")
