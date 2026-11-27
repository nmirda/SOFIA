#!/bin/bash
#SBATCH -J eqdiag
#SBATCH -p short
#SBATCH -N 1 -n 4 --mem=16Gb -t 0:30:00
#SBATCH -o eqdiag-%j.out -e eqdiag-%j.err
set -u
source /etc/profile.d/modules.sh >/dev/null 2>&1
source /projects/props/Narges/software/hoomd_mod_env.sh >/dev/null 2>&1
cd /projects/props/Narges/agent-benchmark/reference
python - <<'PY'
import gsd.hoomd, numpy as np
for S in (101,202,303):
    with gsd.hoomd.open(f'seed{S}/Equilibrium.gsd','r') as t:
        steps, kT, pe, ke, pr = [],[],[],[],[]
        for fr in t:
            steps.append(fr.configuration.step)
            lg = fr.log or {}
            def g(name):
                for k,v in lg.items():
                    if name in k.lower():
                        a=np.asarray(v).ravel()
                        return float(a[0]) if a.size else float('nan')
                return float('nan')
            kT.append(g('kinetic_temperature')); pe.append(g('potential_energy'))
            ke.append(g('kinetic_energy')); pr.append(g('pressure'))
    steps=np.array(steps); kT=np.array(kT); pe=np.array(pe); pr=np.array(pr)
    print(f'=== seed {S}: {len(steps)} frames, steps {steps[0]}..{steps[-1]}')
    idx=[0,1,2,5,10,20,40,80,len(steps)-1]
    for i in idx:
        if i < len(steps):
            print('   step %8d  kT=%8.5f  PE=%12.3f  P=%10.4f' % (steps[i],kT[i],pe[i],pr[i]))
    # when does kT first stay within 5% of 0.1 for 10 consecutive frames?
    ok = np.abs(kT-0.1)/0.1 < 0.05
    first=None
    for i in range(len(ok)-10):
        if ok[i:i+10].all(): first=steps[i]; break
    print('   -> kT within 5%% of target for 10 straight frames from step:', first)
    # PE settle
    tail=pe[-len(pe)//4:]
    print('   -> PE mean(last quarter)=%.4f  std=%.4f  |  PE at first frame=%.3f' % (tail.mean(), tail.std(), pe[0]))
PY
echo DIAG_DONE
