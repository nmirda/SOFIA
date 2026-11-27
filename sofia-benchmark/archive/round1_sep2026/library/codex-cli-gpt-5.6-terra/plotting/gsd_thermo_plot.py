import gsd.hoomd, numpy as np, json
import matplotlib;matplotlib.use("Agg")
import matplotlib.pyplot as plt
names={"equilibrium":"equilibrium_final.gsd","gel":"gelation_final.gsd"}
out={}
for label,path in names.items():
 t=gsd.hoomd.open(path,"r"); keys=list(t[0].log.keys()); steps=np.array([t[i].configuration.step for i in range(len(t))])
 d={"steps":steps.tolist()}
 for k in keys:d[k.split("/")[-1]]=np.array([t[i].log[k] for i in range(len(t))],float).squeeze().tolist()
 out[label]=d;t.close()
plt.figure(figsize=(7,6))
for panel,(key,y) in enumerate([("kinetic_temperature","kinetic temperature"),("potential_energy","potential energy")],1):
 ax=plt.subplot(2,1,panel)
 for lab,c,ls in [("gel","tab:blue","-"),("equilibrium","tab:orange","--")]:ax.plot(out[lab]["steps"],out[lab][key],color=c,ls=ls,label=lab if lab=="gel" else "equilibrium run")
 if key=="kinetic_temperature":ax.axhline(.1,color="k",lw=.8,label="target kT");ax.legend()
 ax.set_ylabel(y)
plt.xlabel("timestep");plt.tight_layout();plt.savefig("fig_thermo.png",dpi=180)
s={}
for lab in out:
 d=out[lab];s[lab]={"kinetic_temperature_mean":float(np.mean(d["kinetic_temperature"])),"kT_drift_vs_target":float(np.mean(d["kinetic_temperature"])/.1-1),"potential_energy_first_last":[float(d["potential_energy"][0]),float(d["potential_energy"][-1])],"pressure_mean":float(np.mean(d["pressure"])),"tps_mean":float(np.mean(d["tps"]))}
with open("thermo.json","w") as f:json.dump({"series":out,"summary":s},f,indent=2)
print(json.dumps(s,indent=2))
