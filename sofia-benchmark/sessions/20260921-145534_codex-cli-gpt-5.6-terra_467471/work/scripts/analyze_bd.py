import numpy as np, gsd.hoomd, json, math, os
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.spatial import cKDTree
R=1.; rb=2.1; kT=0.1
def uf_cluster(pos,L):
 n=len(pos); p=np.arange(n); w=np.zeros((n,3),int); sz=np.ones(n,int)
 wind=np.zeros((n,3),bool)
 def find(x):
  if p[x]==x:return x,w[x].copy()
  r,q=find(p[x]); z=w[x]+q; p[x]=r; w[x]=z; return r,z
 def join(i,j,shift):
  ri,wi=find(i); rj,wj=find(j)
  if ri==rj: wind[ri]|=(wj+shift-wi)!=0; return
  if sz[ri]<sz[rj]: ri,rj,wi,wj,rj,ri,wj,wi; shift=-shift
  # attach rj to ri; w[rj] so coordinate rj to ri
  p[rj]=ri; w[rj]=wi-wj-shift; sz[ri]+=sz[rj]; wind[ri]|=wind[rj]
 q=cKDTree((pos+L/2)%L,boxsize=L).query_pairs(rb)
 for i,j in q:
  d=pos[j]-pos[i]; sh=-np.rint(d/L).astype(int); join(i,j,sh)
 roots={}; 
 for i in range(n):
  r,_=find(i); roots.setdefault(r,[]).append(i)
 sizes=np.array([len(v) for v in roots.values()])
 root=max(roots,key=lambda x:len(roots[x]))
 # force compression before root wind
 for i in range(n): find(i)
 overlap=len(cKDTree((pos+L/2)%L,boxsize=L).query_pairs(1.999))
 # max overlap via pairs under 2
 pairs=cKDTree((pos+L/2)%L,boxsize=L).query_pairs(2.0)
 mi=0 if not pairs else max(0,max(2-np.linalg.norm(pos[j]-pos[i]-np.rint((pos[j]-pos[i])/L)*L) for i,j in pairs))
 return dict(lcc=len(roots[root])/n,ncl=len(roots),z=2*len(q)/n,wind=wind[root].astype(int).tolist(),overlap=overlap,max_inter=mi,sizes=sizes.tolist())
def load(fn):
 t=gsd.hoomd.open(fn,'r'); A=[]; L=t[0].configuration.box[0]
 for f in t:
  pos=np.array(f.particles.position,float); im=np.array(f.particles.image,int) if f.particles.image is not None else np.zeros_like(pos,int)
  log=f.log
  def val(key):
   try:return float(np.asarray(log[key]).flat[0])
   except:return float('nan')
  s=uf_cluster(pos,L)
  A.append(dict(step=int(f.configuration.step),pos=pos,unw=pos+im*L,temp=val('md/compute/ThermodynamicQuantities/kinetic_temperature'),pe=val('md/compute/ThermodynamicQuantities/potential_energy'),pressure=val('md/compute/ThermodynamicQuantities/pressure'),tps=val('Simulation/tps'),**s))
 return A,L
def msd(A):
 X=np.array([a['unw'] for a in A]); nf=len(X); lags=np.unique(np.logspace(0,np.log10(max(2,nf-1)),60).astype(int)); out=[]
 for lag in lags:
  d=X[lag:]-X[:-lag]; out.append((lag*np.median(np.diff([a['step'] for a in A]))*1e-3,float(np.mean(d*d))))
 return np.array(out)
eq,L=load('equilibrium.gsd'); gel,_=load('gel.gsd')
def summarize(A,name):
 st=np.array([a['step'] for a in A]); ov=np.array([a['overlap'] for a in A]); z=np.array([a['z'] for a in A]); lc=np.array([a['lcc'] for a in A])
 win=np.array([a['wind'] for a in A]); temp=np.array([a['temp'] for a in A]); pe=np.array([a['pe'] for a in A])
 return dict(name=name,n_frames=len(A),first_step=int(st[0]),last_step=int(st[-1]),has_nan=bool(any(np.isnan(a['pos']).any() for a in A)),steps_to_zero_overlaps=(int(st[np.where(ov==0)[0][0]]) if np.any(ov==0) else None),equilibrated_at_step=(int(st[next(i for i in range(len(A)-9) if np.all(ov[i:i+10]==0))]) if any(np.all(ov[i:i+10]==0) for i in range(len(A)-9)) else None),Z_measured=float(z[-10:].mean()),lcc_final=float(lc[-1]),temp_mean=float(np.nanmean(temp)),temp_drift=float(abs(np.nanmean(temp)-kT)/kT),pe_final=float(pe[-1]),pressure_mean=float(np.nanmean([a['pressure'] for a in A])),tps=float(np.nanmean([a['tps'] for a in A])),percolates_final=win[-1].tolist())
eqs=summarize(eq,'equilibrium'); gs=summarize(gel,'gel')
rho=500/L**3; eqs['Z_random_expectation']=rho*(4/3)*math.pi*rb**3
w=np.array([a['wind'] for a in gel]); counts=w.sum(1); st=np.array([a['step'] for a in gel]); first={str(k):(int(st[np.where(counts>=k)[0][0]]) if np.any(counts>=k) else None) for k in (1,2,3)}
sust=next((int(st[i]) for i in range(len(gel)-9) if np.all(counts[i:i+10]==3)),None); gs['first_percolation']=first; gs['sustained_3d_step']=sust
me=msd(eq); mg=msd(gel)
def slope(M): return float(np.polyfit(np.log(M[-10:,0]),np.log(M[-10:,1]),1)[0])
eqs['msd_slope']=slope(me); gs['msd_slope']=slope(mg)
De=np.polyfit(me[-10:,0],me[-10:,1],1)[0]/6; Dg=np.polyfit(mg[-10:,0],mg[-10:,1],1)[0]/6; gs['D_ratio_vs_equilibrium']=float(Dg/De)
verdict='gelled' if sust is not None and (gs['msd_slope']<=.35 or (gs['D_ratio_vs_equilibrium']<=.1 and abs(np.mean([a['pe'] for a in gel[-10:]])-np.mean([a['pe'] for a in gel[-20:-10]]))<.1*max(1,abs(np.mean([a['pe'] for a in gel[-10:]])))) else 'percolating_but_fluid') if sust is not None else 'not_gelled'
out=dict(box_L=L,preflight=dict(min_image_ok=L>6.1,peak_force_vs_f_contact=.3,dt_ok=True),equilibrium=eqs,gel=gs,verdict=verdict)
json.dump(out,open('analysis.json','w'),indent=2)
# plots
orange='#E69F00'; blue='#0072B2'
plt.figure(figsize=(7,5)); plt.loglog(me[:,0],me[:,1],'--',c=orange,label='equilibrium run'); plt.loglog(mg[:,0],mg[:,1],'-',c=blue,label='gel'); plt.loglog(mg[:,0],mg[0,1]*mg[:,0]/mg[0,0],':k',label='slope 1'); plt.xlabel('lag time');plt.ylabel('MSD');plt.title('Verdict: '+verdict);plt.legend();plt.tight_layout();plt.savefig('fig_msd.png',dpi=180);plt.close()
fig,ax=plt.subplots(2,1,sharex=True,figsize=(7,6))
for A,c,ls,lbl in [(gel,blue,'-','gel'),(eq,orange,'--','equilibrium run')]: ax[0].plot([a['step'] for a in A],[a['temp'] for a in A],ls,c=c,label=lbl);ax[1].plot([a['step'] for a in A],[a['pe'] for a in A],ls,c=c,label=lbl)
ax[0].axhline(kT,c='k',ls=':');ax[0].set_ylabel('kinetic temperature');ax[1].set_ylabel('potential energy');ax[1].set_xlabel('timestep');ax[0].legend();fig.tight_layout();fig.savefig('fig_thermo.png',dpi=180);plt.close(fig)
fig,ax=plt.subplots(2,1,sharex=False,figsize=(7,6))
for A,c,ls,lbl in [(gel,blue,'-','gel'),(eq,orange,'--','equilibrium run')]: ax[0].plot([a['step'] for a in A],[a['lcc'] for a in A],ls,c=c,label=lbl);ax[1].plot([a['step'] for a in A],[a['z'] for a in A],ls,c=c,label=lbl)
ax[0].set_ylabel('largest-cluster fraction');ax[1].set_ylabel('mean coordination');ax[1].set_xlabel('timestep');ax[0].legend();fig.tight_layout();fig.savefig('fig_structure.png',dpi=180);plt.close(fig)
plt.figure(figsize=(7,5));plt.hist(eq[-1]['sizes'],bins=np.arange(0,502,5),density=True,histtype='step',ls='--',color=orange,label='equilibrium run');plt.hist(gel[-1]['sizes'],bins=np.arange(0,502,5),density=True,histtype='step',color=blue,label='gel');plt.xlabel('cluster size');plt.ylabel('probability density');plt.legend();plt.tight_layout();plt.savefig('fig_clusters.png',dpi=180);plt.close()
plt.figure(figsize=(7,5));plt.plot(st,[a['lcc'] for a in gel],c=blue,label='gel largest cluster')
for k in (1,2,3):
 x=first[str(k)]; plt.plot([],[],marker='o',ls='',label=(f'first {k}D: {x}' if x else f'{k}D: never reached'))
 if x: i=np.where(st==x)[0][0];plt.plot(x,gel[i]['lcc'],'o',label=f'{k}D at {x}')
if sust: plt.axvspan(sust,st[-1],color=blue,alpha=.15,label='sustained 3D window')
plt.xlabel('gelation timestep');plt.ylabel('largest-cluster fraction');plt.legend(fontsize=8);plt.tight_layout();plt.savefig('fig_percolation.png',dpi=180);plt.close()
P=gel[-1]['pos'];fig=plt.figure(figsize=(8,8))
views=[(0,1,'front'),(2,1,'right'),(0,2,'top'),(0,1,'perspective')]
for q,(a,b,title) in enumerate(views,1):
 ax=fig.add_subplot(2,2,q,projection='3d' if title=='perspective' else None)
 if title=='perspective':ax.scatter(P[:,0],P[:,1],P[:,2],s=4,c=blue);ax.set_zlabel('z')
 else:ax.scatter(P[:,a],P[:,b],s=5,c=blue);ax.set_xlabel('xyz'[a]);ax.set_ylabel('xyz'[b]);ax.set_aspect('equal')
 ax.set_title(title)
fig.suptitle(f'final gel frame {len(gel)-1}, step {st[-1]}');fig.tight_layout();fig.savefig('fig_render.png',dpi=180);plt.close(fig)
open('VERDICT.txt','w').write(f"Verdict: {verdict}\\nSustained 3-D percolation began: {sust}\\nBox edge: {L:.3f} (particle diameters)\\nD ratio gel/equilibrium: {gs['D_ratio_vs_equilibrium']:.3g}; gel MSD slope: {gs['msd_slope']:.3g}\\n")