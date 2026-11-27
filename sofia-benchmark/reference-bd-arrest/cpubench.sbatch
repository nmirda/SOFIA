#!/bin/bash
#SBATCH --job-name=bdcpubench
#SBATCH --partition=short
#SBATCH --time=01:00:00
#SBATCH --nodes=1 --ntasks=1 --cpus-per-task=8 --mem=16G
#SBATCH --output=/projects/props/Narges/agent-benchmark/reference-bd-arrest/cpubench-%j.out
#SBATCH --error=/projects/props/Narges/agent-benchmark/reference-bd-arrest/cpubench-%j.err
set -u
source /projects/props/Narges/software/hoomd_mod_env.sh
PY=$(command -v python)
B=/projects/props/Narges/agent-benchmark/reference-bd-arrest
cd "$B"
$PY - <<'PYEOF'
# Benchmark the EXACT reference gelation force field on CPU, at several thread
# counts, to decide whether the 1e8-step runs need a GPU at all.
import time, os, hoomd, numpy as np

SRC = "/projects/props/Narges/agent-benchmark/reference-bd-arrest/seed101/2-equilibrium/Equilibrium-BD.gsd"
KT, D0_kT, kappa, R, r_c, f_contact, dt = 0.1, 20.0, 30.0, 1.0, 1.0, 100, 0.001
eta0 = 1.0; alpha = 3.0*np.pi*eta0
STEPS = 200000

for nthreads in (1, 4, 8):
    dev = hoomd.device.CPU(num_cpu_threads=nthreads)
    sim = hoomd.Simulation(device=dev, seed=999)
    sim.create_state_from_gsd(filename=SRC)
    all_ = hoomd.filter.All()
    nl = hoomd.md.nlist.Tree(buffer=0.05)
    morse = hoomd.md.pair.Morse(nlist=nl, default_r_cut=1.0*r_c)
    morse.params[('A','A')] = dict(D0=D0_kT*KT, alpha=kappa, r0=2*R, f_contact=f_contact)
    morse.r_cut[('A','A')] = r_c + 2*R
    bd = hoomd.md.methods.Brownian(filter=all_, kT=KT, alpha=alpha)
    sim.operations.integrator = hoomd.md.Integrator(dt=dt, forces=[morse], methods=[bd])
    sim.run(2000)                       # warm up
    t0 = time.time(); sim.run(STEPS); el = time.time() - t0
    tps = STEPS/el
    print(f"  CPU threads={nthreads:>2}:  {tps:8.0f} TPS  ->  1e8 steps in {1e8/tps/3600:6.2f} h", flush=True)
PYEOF
