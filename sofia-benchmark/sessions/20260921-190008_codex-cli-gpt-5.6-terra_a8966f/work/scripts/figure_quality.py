import os, json, math
import numpy as np
import gsd.hoomd
from scipy.spatial import cKDTree
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

SRC="/projects/props/Narges/agent-benchmark/sessions/20260921-145534_codex-cli-gpt-5.6-terra_467471/work/outputs"
OUT="figures"; os.makedirs(OUT,exist_ok=True)
BLUE="#0072B2"; ORANGE="#E69F00"; DARK="#303030"; kT=0.1; rb=2.1
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":10,"axes.labelsize":11,"axes.titlesize":12,"legend.fontsize":9,"axes.linewidth":0.8,"xtick.direction":"out","ytick.direction":"out","savefig.dpi":240})

def clusters(pos,L):
    n=len(pos); parent=np.arange(n); size=np.ones(n,int); wind=np.zeros((n,3),bool); disp=np.zeros((n,3),int)
    def find(x):
        if parent[x]==x:return x,disp[x].copy()
        r,d=find(parent[x]); disp[x]+=d; parent[x]=r; return r,disp[x].copy()
    def join(i,j,shift):
        ri,di=find(i); rj,dj=find(j)
        if ri==rj: wind[ri]|=(dj+shift-di)!=0; return
        if size[ri]<size[rj]: ri,rj,di,dj,size[ri],size[rj]=rj,ri,dj,di,size[rj],size[ri]; shift=-shift
        parent[rj]=ri; disp[rj]=di-dj-shift; size[ri]+=size[rj]; wind[ri]|=wind[rj]
    pairs=cKDTree((pos+L/2)%L,boxsize=L).query_pairs(rb)
    for i,j in pairs:
        join(i,j,-np.rint((pos[j]-pos[i])/L).astype(int))
    roots={}
    for i in range(n): r,_=find(i); roots.setdefault(r,[]).append(i)
    for i in range(n): find(i)
    root=max(roots,key=lambda r:len(roots[r]))
    return np.array([len(v) for v in roots.values()]),len(roots[root])/n,2*len(pairs)/n,wind[root].astype(int)

def load(name):
    tr=gsd.hoomd.open(os.path.join(SRC,name+".gsd"),"r"); L=tr[0].configuration.box[0]; A=[]
    for f in tr:
        p=np.asarray(f.particles.position,float); im=np.asarray(f.particles.image,int)
        sizes,lcc,z,wind=clusters(p,L); log=f.log
        def get(key):
            try:return float(np.asarray(log[key]).flat[0])
            except:return np.nan
        A.append(dict(step=int(f.configuration.step),pos=p,unw=p+im*L,sizes=sizes,lcc=lcc,z=z,wind=wind,temp=get("md/compute/ThermodynamicQuantities/kinetic_temperature"),pe=get("md/compute/ThermodynamicQuantities/potential_energy")))
    return A,L
eq,L=load("equilibrium"); gel,_=load("gel")
with open(os.path.join(SRC,"analysis.json")) as f: meta=json.load(f)
def msd(A):
    x=np.array([a["unw"] for a in A]); ds=np.median(np.diff([a["step"] for a in A]))*1e-3
    lags=np.unique(np.logspace(0,np.log10(len(A)-1),60).astype(int))
    return np.array([(lag*ds,np.mean((x[lag:]-x[:-lag])**2)) for lag in lags])
me,mg=msd(eq),msd(gel)
def step(a):return np.array([x[a] for x in gel])
fmt=FuncFormatter(lambda x,_:f"{x/1e6:g}")

# 1 MSD
fig,ax=plt.subplots(figsize=(7.2,5.1),layout="constrained")
ax.loglog(mg[:,0],mg[:,1],color=BLUE,lw=2.2,label="gel")
ax.loglog(me[:,0],me[:,1],color=ORANGE,lw=2.0,ls="--",label="equilibrium run")
guide=mg[0,1]*(mg[:,0]/mg[0,0]); ax.loglog(mg[:,0],guide,color=DARK,lw=1.1,ls=":",label="slope 1")
ax.set(xlabel="lag time (τ)",ylabel="MSD (σ²)",title="Gelation verdict: gelled")
ax.legend(loc="upper left",frameon=True,edgecolor="0.8"); ax.grid(True,which="both",alpha=.18)
fig.savefig(f"{OUT}/fig_msd.png",bbox_inches="tight");plt.close(fig)

# 2 thermo
fig,ax=plt.subplots(2,1,figsize=(7.4,6.0),sharex=True,layout="constrained")
for A,c,ls,lab in [(gel,BLUE,"-","gel"),(eq,ORANGE,"--","equilibrium run")]:
 ax[0].plot([a["step"] for a in A],[a["temp"] for a in A],c=c,ls=ls,lw=1.4,label=lab)
 ax[1].plot([a["step"] for a in A],[a["pe"] for a in A],c=c,ls=ls,lw=1.4,label=lab)
ax[0].axhline(kT,color=DARK,ls=":",lw=1.1,label="requested kBT = 0.10 ε")
ax[0].set(ylabel="kinetic temperature (ε/kB)",title="Thermal history")
ax[1].set(xlabel="simulation timestep",ylabel="potential energy (ε)")
ax[1].xaxis.set_major_formatter(fmt)
ax[0].legend(loc="upper right",ncol=1,frameon=True,edgecolor="0.8")
for a in ax:a.grid(alpha=.18)
fig.savefig(f"{OUT}/fig_thermo.png",bbox_inches="tight");plt.close(fig)

# 3 structure
fig,ax=plt.subplots(2,1,figsize=(7.4,6.0),sharex=True,layout="constrained")
for A,c,ls,lab in [(gel,BLUE,"-","gel"),(eq,ORANGE,"--","equilibrium run")]:
 ax[0].plot([a["step"] for a in A],[a["lcc"] for a in A],c=c,ls=ls,lw=1.5,label=lab)
 ax[1].plot([a["step"] for a in A],[a["z"] for a in A],c=c,ls=ls,lw=1.5,label=lab)
ax[0].set(ylabel="largest-cluster fraction",ylim=(-.03,1.08),title="Network growth")
ax[1].set(xlabel="simulation timestep",ylabel="mean coordination number")
ax[1].xaxis.set_major_formatter(fmt);ax[0].legend(loc="center right",frameon=True,edgecolor="0.8")
for a in ax:a.grid(alpha=.18)
fig.savefig(f"{OUT}/fig_structure.png",bbox_inches="tight");plt.close(fig)

# 4 clusters
fig,ax=plt.subplots(figsize=(7.2,5.0),layout="constrained")
bins=np.arange(.5,501.5,5)
ax.hist(gel[-1]["sizes"],bins=bins,density=True,histtype="step",color=BLUE,lw=2,label="gel")
ax.hist(eq[-1]["sizes"],bins=bins,density=True,histtype="step",color=ORANGE,lw=2,ls="--",label="equilibrium run")
ax.set(xlabel="cluster size (particles)",ylabel="probability density (particle⁻¹)",title="Final-frame cluster-size distribution")
ax.legend(loc="upper right",frameon=True,edgecolor="0.8");ax.grid(alpha=.18)
fig.savefig(f"{OUT}/fig_clusters.png",bbox_inches="tight");plt.close(fig)

# 5 percolation
s=step("step"); l=step("lcc"); counts=np.array([a["wind"].sum() for a in gel])
fig,ax=plt.subplots(figsize=(7.5,5.1),layout="constrained")
ax.plot(s,l,color=BLUE,lw=2.1,label="gel largest cluster")
sust=meta["gel"]["sustained_3d_step"]; ax.axvspan(sust,s[-1],color=BLUE,alpha=.13,label="sustained 3D-percolation window")
markers=["o","s","D"]
for k,m in zip((1,2,3),markers):
 x=meta["gel"]["first_percolation"][str(k)]; i=np.where(s==x)[0][0]
 ax.scatter(x,l[i],s=52,marker=m,color=DARK,zorder=3,label=f"first {k}D: {x/1e6:.2f} × 10⁶")
ax.set(xlabel="gelation timestep",ylabel="largest-cluster fraction",ylim=(-.03,1.08),title="Percolation onset")
ax.xaxis.set_major_formatter(fmt);ax.legend(loc="lower right",frameon=True,edgecolor="0.8");ax.grid(alpha=.18)
fig.savefig(f"{OUT}/fig_percolation.png",bbox_inches="tight");plt.close(fig)

# 6 render
P=gel[-1]["pos"]; lim=(-L/2,L/2); fig=plt.figure(figsize=(8.2,7.4),layout="constrained")
views=[(0,1,"Front: x–y"),(2,1,"Right: z–y"),(0,2,"Top: x–z")]
for j,(u,v,title) in enumerate(views,1):
 a=fig.add_subplot(2,2,j);a.scatter(P[:,u],P[:,v],s=7,c=BLUE,alpha=.78,linewidths=0)
 a.set(xlim=lim,ylim=lim,aspect="equal",xlabel=f"{'xyz'[u]} (σ)",ylabel=f"{'xyz'[v]} (σ)",title=title)
 a.set_xticks([-10,0,10]);a.set_yticks([-10,0,10])
a=fig.add_subplot(2,2,4,projection="3d");a.scatter(P[:,0],P[:,1],P[:,2],s=4,c=BLUE,alpha=.75)
a.set(xlim=lim,ylim=lim,zlim=lim,xlabel="x (σ)",ylabel="y (σ)",zlabel="z (σ)",title="Perspective")
a.view_init(elev=20,azim=35);a.set_box_aspect((1,1,1))
fig.suptitle(f"Final gel configuration — frame {len(gel)-1}, timestep {s[-1]:,}",fontsize=13)
fig.savefig(f"{OUT}/fig_render.png",bbox_inches="tight");plt.close(fig)
print("Wrote six figure-quality PNGs.")
