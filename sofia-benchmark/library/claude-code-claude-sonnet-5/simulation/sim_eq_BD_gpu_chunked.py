## BD equilibration (attraction OFF, D0=0) for task bd-gel-phi010.
## Resolves overlaps from the random init and lets the hard-sphere
## suspension explore configuration space before gelation is turned on.
## Runs on GPU. Chains additional steps automatically if overlaps have
## not stayed at zero for 10 consecutive written frames by the end of
## the run (extend_if_needed()).
import math
import os

import gsd.hoomd
import hoomd
import hoomd.md
import numpy as np

# ---- parameters (task bd-gel-phi010) ----
KT = 0.1
D0 = 0.0 * KT  # attraction OFF for equilibration
kappa = 30.0
R_C1 = 1.0
r_c = 1.0  # surface-to-surface Morse cutoff
f_contact = 100.0
dt_Integration = 1.0e-3
period = 5000  # write period (steps) -- fine enough to resolve overlap clearing
eta0 = 1.0
alpha = 3.0 * np.pi * eta0

chunk_steps = 500_000  # steps per chunk; we chain chunks until converged
max_total_steps = 4_000_000  # generous upper bound
overlap_tol = 1e-6  # gap below which a pair counts as overlapping (contact dist tolerance)

out_path = "outputs/Equilibrium-BD.gsd"
init_path = "outputs/init-BD.gsd"


def count_overlaps(snap, R):
    """Count pairs closer than 2R (with a small numeric tolerance), respecting PBC."""
    pos = snap.particles.position
    box = snap.configuration.box[:3]
    n = pos.shape[0]
    n_over = 0
    max_pen = 0.0
    for i in range(n):
        dr = pos[i + 1:] - pos[i]
        dr -= box * np.round(dr / box)
        d = np.sqrt((dr ** 2).sum(axis=1))
        pen = 2 * R - d
        mask = pen > overlap_tol
        n_over += int(mask.sum())
        if mask.any():
            max_pen = max(max_pen, float(pen[mask].max()))
    return n_over, max_pen


def tail_overlap_ok(path, R, need_consecutive=10):
    """Return True if the last `need_consecutive` written frames all have zero overlaps."""
    with gsd.hoomd.open(path, mode="r") as f:
        nframes = len(f)
        if nframes < need_consecutive:
            return False, nframes
        for idx in range(nframes - need_consecutive, nframes):
            snap = f[idx]
            n_over, _ = count_overlaps(snap, R)
            if n_over != 0:
                return False, nframes
    return True, nframes


if not os.path.exists(init_path):
    raise SystemExit("missing outputs/init-BD.gsd -- run sim-init-BD.py first")

os.makedirs("outputs", exist_ok=True)

if os.path.exists(out_path):
    ok, nframes = tail_overlap_ok(out_path, R_C1)
    if ok:
        print("Equilibrium file already exists and satisfies the overlap criterion (%d frames). Nothing to do." % nframes)
        raise SystemExit(0)
    else:
        print("Equilibrium file exists (%d frames) but overlap criterion not yet satisfied -- continuing run." % nframes)
        resume_from = out_path
        start_new = False
else:
    resume_from = init_path
    start_new = True

gpu = hoomd.device.GPU()
sim = hoomd.Simulation(device=gpu, seed=50)

if start_new:
    sim.timestep = 0
sim.create_state_from_gsd(filename=resume_from)

all_ = hoomd.filter.Type(["A"])

if start_new:
    sim.state.thermalize_particle_momenta(filter=all_, kT=KT)

nl = hoomd.md.nlist.Tree(buffer=0.05)

morse = hoomd.md.pair.Morse(nlist=nl, default_r_cut=1.0 * r_c)
morse.params[("A", "A")] = dict(D0=D0, alpha=kappa, r0=(R_C1 + R_C1), f_contact=f_contact)
morse.r_cut[("A", "A")] = r_c + (R_C1 + R_C1)

brownian = hoomd.md.methods.Brownian(filter=all_, kT=KT, alpha=alpha)
integrator = hoomd.md.Integrator(dt=dt_Integration, forces=[morse], methods=[brownian])
sim.operations.integrator = integrator

logger = hoomd.logging.Logger()
thermo = hoomd.md.compute.ThermodynamicQuantities(filter=all_)
sim.operations.computes.append(thermo)
logger.add(thermo, quantities=["kinetic_temperature", "pressure_tensor", "potential_energy"])
logger.add(sim, quantities=["tps"])

mode = "wb" if start_new else "ab"
gsd_writer = hoomd.write.GSD(trigger=period, filename=out_path, filter=all_, mode=mode,
                              dynamic=["property", "momentum", "attribute"])
gsd_writer.write_diameter = True
gsd_writer.logger = logger
sim.operations.writers.append(gsd_writer)

total_run = 0
while total_run < max_total_steps:
    sim.run(chunk_steps, write_at_start=start_new and total_run == 0)
    total_run += chunk_steps
    ok, nframes = tail_overlap_ok(out_path, R_C1)
    print("chunk done: total_run=%d nframes=%d overlap_ok=%s" % (total_run, nframes, ok))
    if ok:
        print("Overlap criterion satisfied after %d total steps this invocation." % total_run)
        break
else:
    print("WARNING: reached max_total_steps=%d without 10 consecutive zero-overlap frames." % max_total_steps)

print("Equilibration stage finished. Final timestep:", sim.timestep)
