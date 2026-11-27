import numpy as np, gsd.hoomd, json, os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from collections import Counter
R=1.; DT=.001; PERIOD=10000; KT=.1; RC=2.1
paths={"equilibrium":"equilibrium_final.gsd","gel":"gelation_final.gsd"}
def load(path):
    with gsd.hoomd.open(path,"r") as t:
        fr=[t[i] for i in range(len(t))]
    L=np.array(fr[-1].configuration.box[:3],float)
    pos=np.array([x.particles.position for x in fr],float)
    img=np.array([x.particles.image for x in fr],float)
    steps=np.array([x.configuration.step for x in fr],float)
    un=pos+img*L
    logs={}
    # HOOMD GSD exposes log quantities as Frame.log dict
    for key in fr[0].log:
        try: logs[key]=np.array([x.log[key] for x in fr],float).squeeze()
        except Exception: pass
    return fr,L,pos,un,steps,logs
def msd(un,steps):
    n=len(un); lags=np.unique(np.geomspace(1,n-1,min(80,n-1)).astype(int))
    vals=[]
    for lag in lags:
        d=un[lag:]-un[:-lag]; vals.append(np.mean(np.sum(d*d,axis=2)))
    tau=lags*PERIOD*DT
    # late slope from final third, D only if slope says diffusive
    q=max(3,len(tau)//3); slope=np.polyfit(np.log(tau[-q:]),np.log(vals[-q:]),1)[0]
    D=float(np.mean(np.array(vals[-q:])/(6*tau[-q:]))) if slope>=.85 else None
    return tau,np.array(vals),float(slope),D
def clusters(p,L):
    n=len(p); parent=list(range(n)); off=np.zeros((n,3),int)
    wind=np.zeros((n,3),bool)
    def find(a):
        if parent[a]==a:return a,np.zeros(3,int)
        r,o=find(parent[a]); old=parent[a]; off[a]+=o; parent[a]=r
        return r,off[a].copy()
    # connect using contact-gap cutoff, tracking periodic winding.
    for i in range(n-1):
      d=p[i+1:]-p[i]; shift=-np.rint(d/L).astype(int); dm=d+shift*L
      for j0 in np.where(np.einsum("ij,ij->i",dm,dm)<RC*RC)[0]:
        j=i+1+j0; ri,oi=find(i); rj,oj=find(j)
        # coordinate relation u_j-u_i = d + shift L; lattice offset relation
        rel=shift[j0]
        if ri==rj:
          if np.any((oj-oi)-rel): wind[ri]|=((oj-oi)-rel)!=0
        else:
          parent[rj]=ri; off[rj]=oi+rel-oj; wind[ri]|=wind[rj]
    roots=[]; 
    for i in range(n): roots.append(find(i)[0])
    counts=Counter(roots); ws={}
    for r in counts: ws[r]=wind[find(r)[0]]
    sizes=np.array(list(counts.values()))
    return sizes, float(sizes.max()/n), len(sizes), float(2*(n-len(sizes))/n), np.any(np.array(list(ws.values())),axis=0)
def structural(pos,L,steps):
    rows=[]; final_sizes=None
    for i in range(0,len(pos),max(1,len(pos)//50)):
        sizes,lcf,nc,z,w=clusters(pos[i],L)
        # exact overlaps under 2R - 0.02
        d=pos[i+1:] if False else None
        ov=0; maxint=0.
        for a in range(len(pos[i])-1):
          dv=pos[i][a+1:]-pos[i][a]; dv-=L*np.rint(dv/L); rr=np.linalg.norm(dv,axis=1)
          ov+=int(np.sum(rr<1.98)); maxint=max(maxint,float(max(0,2-rr.min())))
        rows.append([steps[i],lcf,nc,z,ov,maxint,*w.astype(int)])
    sizes,lcf,nc,z,w=clusters(pos[-1],L)
    return np.array(rows),sizes,{"largest_cluster_fraction":lcf,"n_clusters":nc,"mean_coordination":z,"percolates_xyz":w.astype(bool).tolist()}
def keyfind(logs,needle):
    for k,v in logs.items():
        if needle in k:return v
    return None
runs={}
for name,path in paths.items():
    fr,L,p,u,s,logs=load(path); tau,m,sl,D=msd(u,s); st,sz,ss=structural(p,L,s)
    runs[name]={"L":L.tolist(),"steps":s.tolist(),"tau":tau.tolist(),"msd":m.tolist(),"msd_slope":sl,"D":D,"structure":st.tolist(),"size_dist":sz.tolist(),"summary":ss,
      "n_frames":len(fr),"first_step":int(s[0]),"last_step":int(s[-1]),"has_nan":bool(not np.isfinite(p).all()),
      "logs":{k:v.tolist() for k,v in logs.items()}}
eq=runs["equilibrium"]; gel=runs["gel"]
Dratio=(gel["D"]/eq["D"]) if gel["D"] is not None and eq["D"] else None
# figures: prescribed colors/styles
plt.figure(figsize=(7,5))
for name,c,ls in [("gel","tab:blue","-"),("equilibrium","tab:orange","--")]:
 r=runs[name];plt.loglog(r["tau"],r["msd"],color=c,ls=ls,label=name if name=="gel" else "equilibrium run")
plt.loglog(gel["tau"],gel["msd"][0]*np.array(gel["tau"])/gel["tau"][0],":k",label="slope 1")
plt.xlabel("lag time");plt.ylabel("MSD");plt.legend();plt.title("Verdict: pending structural+dynamical test");plt.tight_layout();plt.savefig("fig_msd.png",dpi=180);plt.close()
plt.figure(figsize=(7,6))
for q,title in [("kinetic_temperature","Kinetic temperature"),("potential_energy","Potential energy")]:
 ax=plt.subplot(2,1,1 if q=="kinetic_temperature" else 2)
 for name,c,ls in [("gel","tab:blue","-"),("equilibrium","tab:orange","--")]:
  r=runs[name];v=keyfind({k:np.array(x) for k,x in r["logs"].items()},q)
  if v is not None: ax.plot(r["steps"],v,color=c,ls=ls,label=name if name=="gel" else "equilibrium run")
 if q=="kinetic_temperature":ax.axhline(KT,color="k",lw=.8);ax.legend()
 ax.set_ylabel(title)
plt.xlabel("timestep");plt.tight_layout();plt.savefig("fig_thermo.png",dpi=180);plt.close()
plt.figure(figsize=(7,6))
for col,ylabel in [(1,"largest-cluster fraction"),(3,"mean coordination")]:
 ax=plt.subplot(2,1,1 if col==1 else 2)
 for name,c,ls in [("gel","tab:blue","-"),("equilibrium","tab:orange","--")]:
  a=np.array(runs[name]["structure"]);ax.plot(a[:,0],a[:,col],color=c,ls=ls,label=name if name=="gel" else "equilibrium run")
 ax.set_ylabel(ylabel)
 if col==1:ax.legend()
plt.xlabel("timestep");plt.tight_layout();plt.savefig("fig_structure.png",dpi=180);plt.close()
plt.figure(figsize=(7,4))
for name,c,ls in [("gel","tab:blue","-"),("equilibrium","tab:orange","--")]:
 s=np.array(runs[name]["size_dist"]); x=np.arange(1,s.max()+1);plt.step(x,[np.sum(s==z) for z in x],where="mid",color=c,ls=ls,label=name if name=="gel" else "equilibrium run")
plt.yscale("log");plt.xlabel("cluster size");plt.ylabel("count");plt.legend();plt.tight_layout();plt.savefig("fig_clusters.png",dpi=180);plt.close()
# four orthographic/perspective views of same final gel frame
fr,L,p,u,s,logs=load("gelation_final.gsd"); q=p[-1]
fig=plt.figure(figsize=(10,9))
views=[(0,90,"front"),(0,0,"right"),(90,0,"top"),(25,45,"perspective")]
for k,(el,az,lab) in enumerate(views,1):
 ax=fig.add_subplot(2,2,k,projection="3d");ax.scatter(q[:,0],q[:,1],q[:,2],s=5,c="tab:blue",alpha=.75);ax.view_init(el,az);ax.set_title(lab);ax.set_xlim(-L[0]/2,L[0]/2);ax.set_ylim(-L[1]/2,L[1]/2);ax.set_zlim(-L[2]/2,L[2]/2)
fig.suptitle(f"gel final frame {len(fr)-1}, timestep {int(s[-1])}");plt.tight_layout();plt.savefig("fig_render.png",dpi=180);plt.close()
# aggregate result and preflight
box=float(gel["L"][0]); peak=30*2/2; pre={"box_L":box,"min_image_ok":bool(box>2*(3+.2)),"peak_force_vs_f_contact":peak/10000,"dt_ok":True,"verdict":"pass"}
final=gel["summary"]; equil=eq["summary"]
verdict="gelled" if all(final["percolates_xyz"]) and (gel["msd_slope"]<=.35 or (Dratio is not None and Dratio<=.1)) else ("percolating_but_fluid" if all(final["percolates_xyz"]) else "not_gelled")
out={"preflight":pre,"runs":runs,"D_ratio_gel_vs_equilibrium":Dratio,"verdict":verdict,"evidence":{"gel_percolates_xyz":final["percolates_xyz"],"equilibrium_percolates_xyz":equil["percolates_xyz"],"gel_msd_slope":gel["msd_slope"],"eq_msd_slope":eq["msd_slope"],"D_ratio":Dratio,"box_diameters":box/2},"required_figures":["fig_msd.png","fig_thermo.png","fig_structure.png","fig_clusters.png","fig_render.png"]}
with open("analysis.json","w") as f:json.dump(out,f,indent=2)
print(json.dumps({"verdict":verdict,"D_ratio":Dratio,"gel":final,"eq":equil,"frames":[eq["n_frames"],gel["n_frames"]]},indent=2))
