#!/usr/bin/env python3
"""When did the y-gap open, and was y ever percolating before it did?"""
import json, sys
import numpy as np, gsd.hoomd
from scipy.spatial import cKDTree
BOND = 2.1

def perc_and_gap(p, L, nbin=20):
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
    adj = {i: [] for i in idx}
    for a, b in pairs:
        if a in iset and b in iset: adj[a].append(b); adj[b].append(a)
    perc = [False]*3
    if len(idx) > 1:
        pu = {int(idx[0]): np.zeros(3)}; st = [int(idx[0])]
        while st:
            a = st.pop()
            for b in adj[a]:
                d = q[b]-q[a]; d -= L*np.round(d/L)
                c = pu[a]+d
                if b not in pu: pu[b] = c; st.append(b)
                else:
                    df = c - pu[b]
                    for ax in range(3):
                        if abs(df[ax]) > L/2: perc[ax] = True
    gaps = []
    for ax in range(3):
        h, _ = np.histogram(q[:, ax], bins=nbin, range=(0, L))
        gaps.append(int((h == 0).sum()))        # number of empty slabs on this axis
    return perc, gaps, float(big.sum())/N

if __name__ == "__main__":
    name, path = sys.argv[1], sys.argv[2]
    with gsd.hoomd.open(path, "r") as t:
        n = len(t)
        sel = np.unique(np.linspace(0, n-1, 60).astype(int))
        L = float(t[0].configuration.box[0])
        print(f"### {name}  ({n} frames)")
        print(f"{'step':>11} {'largest':>8}  perc(x,y,z)   empty-slabs(x,y,z)")
        rows=[]
        for i in sel:
            f = t[int(i)]
            perc, gaps, lcf = perc_and_gap(np.array(f.particles.position), L)
            s = int(f.configuration.step)
            rows.append(dict(step=s, perc=perc, gaps=gaps, lcf=lcf))
            flag = "   <-- y gap" if gaps[1] > 0 else ""
            print(f"{s:>11d} {lcf:>8.3f}  {''.join('T' if x else 'F' for x in perc)}"
                  f"           {gaps}{flag}")
    json.dump(rows, open(f"/projects/props/Narges/agent-benchmark/reference-bd-arrest/crack_{name}.json","w"))
