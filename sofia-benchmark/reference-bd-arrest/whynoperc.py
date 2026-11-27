#!/usr/bin/env python3
"""Why did the agent's BD arrest run never percolate in 3-D when 3/3 reference seeds did?

Tests, per trajectory, at the gel start and at the final frame:
  1. per-axis density profile of the colloids  -> is there a depleted slab, and when?
  2. gyration tensor of the largest cluster    -> is the network slab-like or isotropic?
  3. per-axis winding percolation vs time      -> which axis fails, and from when?
  4. per-axis late-window MSD                  -> is the failing axis the mobile one?
"""
import json, sys
import numpy as np, gsd.hoomd
from scipy.spatial import cKDTree

BOND = 2.1

def frames(path, idx):
    with gsd.hoomd.open(path, "r") as t:
        n = len(t)
        out = []
        for i in idx:
            k = i if i >= 0 else n + i
            f = t[k]
            out.append((int(f.configuration.step),
                        np.array(f.particles.position),
                        np.array(f.particles.image),
                        float(f.configuration.box[0])))
        return out, n

def density_profile(p, L, nbin=20):
    q = np.mod(p + L/2, L)
    prof = []
    for ax in range(3):
        h, _ = np.histogram(q[:, ax], bins=nbin, range=(0, L))
        prof.append(h)
    return np.array(prof)

def clusters_and_perc(p, L):
    q = np.mod(p + L/2, L)
    tree = cKDTree(q, boxsize=L)
    pairs = tree.query_pairs(BOND, output_type="ndarray")
    N = len(p); parent = np.arange(N)
    def find(a):
        while parent[a] != a: parent[a] = parent[parent[a]]; a = parent[a]
        return a
    for a, b in pairs:
        ra, rb = find(a), find(b)
        if ra != rb: parent[ra] = rb
    roots = np.array([find(i) for i in range(N)])
    big = roots == np.bincount(roots).argmax()
    idx = np.where(big)[0]; iset = set(idx.tolist())
    perc = [False]*3
    adj = {i: [] for i in idx}
    for a, b in pairs:
        if a in iset and b in iset: adj[a].append(b); adj[b].append(a)
    if len(idx) > 1:
        pos_u = {int(idx[0]): np.zeros(3)}; stack = [int(idx[0])]
        while stack:
            a = stack.pop()
            for b in adj[a]:
                d = q[b]-q[a]; d -= L*np.round(d/L)
                cand = pos_u[a]+d
                if b not in pos_u: pos_u[b] = cand; stack.append(b)
                else:
                    diff = cand - pos_u[b]
                    for ax in range(3):
                        if abs(diff[ax]) > L/2: perc[ax] = True
    # gyration tensor of the largest cluster, unwrapped by BFS
    if len(idx) > 2:
        P = np.array([pos_u[i] for i in sorted(pos_u)])
        P = P - P.mean(0)
        ev = np.linalg.eigvalsh(P.T @ P / len(P))
        ev = np.sort(ev)[::-1]
    else:
        ev = np.zeros(3)
    return perc, float(big.sum())/N, ev

def axis_msd(path, frac=0.25):
    with gsd.hoomd.open(path, "r") as t:
        n = len(t); i0 = int(n*(1-frac))
        L = float(t[0].configuration.box[0])
        un = np.stack([t[i].particles.position + t[i].particles.image*L for i in range(i0, n)])
    un = un - un.mean(axis=1, keepdims=True)
    m = len(un); k = max(1, m//4)
    d = un[k:] - un[:-k]
    return (d**2).mean(axis=(0, 1)).tolist()   # per-axis MSD at one long lag

if __name__ == "__main__":
    runs = json.loads(sys.argv[1])
    res = {}
    for name, path in runs.items():
        print("="*16, name, flush=True)
        (f_first, f_last), nfr = frames(path, [0, -1])
        r = {"path": path, "n_frames": nfr}
        for tag, (step, p, img, L) in (("start", f_first), ("final", f_last)):
            prof = density_profile(p, L)
            perc, lcf, ev = clusters_and_perc(p, L)
            r[tag] = dict(step=step, L=L,
                          perc=perc, largest=lcf,
                          gyr_eigs=ev.tolist(),
                          gyr_aspect=float(np.sqrt(ev[0]/max(ev[2], 1e-12))),
                          prof_min_over_mean=[float(pr.min()/pr.mean()) for pr in prof],
                          prof_cv=[float(pr.std()/pr.mean()) for pr in prof])
            print(f"  {tag:5s} step={step:>10d} perc={perc} largest={lcf:.3f} "
                  f"gyr_aspect={r[tag]['gyr_aspect']:.2f} "
                  f"prof_min/mean={['%.2f'%x for x in r[tag]['prof_min_over_mean']]}", flush=True)
        r["axis_msd_late"] = axis_msd(path)
        a = r["axis_msd_late"]
        print(f"  per-axis late MSD: x={a[0]:.3f} y={a[1]:.3f} z={a[2]:.3f} "
              f"(max/min = {max(a)/min(a):.2f})", flush=True)
        res[name] = r
    json.dump(res, open("/projects/props/Narges/agent-benchmark/reference-bd-arrest/whynoperc.json", "w"), indent=1)
    print("written")
