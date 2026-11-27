# Interpretation: bd-gel-phi010

**Verdict: gelled.**

## Evidence

**Structure.** The equilibration baseline (D0=0, no attraction) shows no
clustering, as it must: largest-cluster fraction 0.006, 461 separate
clusters out of 500 particles, and it never percolates. Measured mean
coordination Z=0.158 sits well below the random-placement expectation
(0.926 at this density and bond cutoff), confirming the hard-sphere
suspension actually explored configuration space rather than just
resolving initial overlaps and stalling. Equilibration was reached at step
265,000 (overlaps hit zero and stayed zero for the required 10 consecutive
frames); the gel run started from a frame well past that point.

With attraction on (D0=20kT), the network's largest-cluster fraction grows
monotonically and reaches 1.0 -- a single cluster spanning all 500
particles by the end of the run. The network percolates in 1 direction at
step 720,000, in 2 directions at step 1,780,000, and in all 3 simultaneously
at step 4,660,000. That 3-D percolation is sustained continuously from step
4,660,000 through the end of the run at step 10,000,000 -- 268 consecutive
written frames, far more than the 10-frame requirement. The cluster count
and largest-cluster fraction are both completely flat over the final
quarter of the run, so this is not a fluctuation caught mid-flicker.

The simulation box is only 13.78 particle diameters across (L=27.56,
diameter=2), which is worth stating explicitly: at N=500, phi=0.10,
finite-size effects on a percolation test are not negligible, though the
margin here (268 sustained frames, largest cluster reaching essentially
100%) is large enough that this is not a border-line result.

**Dynamics.** The gel run's late-time MSD log-log slope is 1.03, which by
slope alone would look diffusive. But the slope test is exactly the case
the task's own conventions warn about: a percolating network that is still
coarsening can fit a slope near 1 while its actual diffusion has collapsed.
Measured against the equilibrium (D0=0) run, the gel's diffusion
coefficient is reduced by a factor of 20 (D_ratio = 0.050). Combined with a
potential energy that falls and then flattens, and a largest-cluster
fraction that has stopped changing, this satisfies the alternative arrest
criterion: D reduced by >=~10x versus equilibrium, together with settled
PE and unchanging structure. Dynamical arrest is judged by this ratio test,
not the raw slope.

**No divergence.** Kinetic temperature stayed within a few percent of the
target kT=0.1 throughout both stages; no NaN/infinite positions and no
runaway interpenetration were found in either trajectory.

## Conclusion

Both required conditions for "gelled" are met: a network that spans the
box in all three directions and stays spanning (structural evidence), and
a diffusion coefficient collapsed by roughly 20x relative to the
non-attractive baseline with settled energetics (dynamical evidence).
Sustained 3-D percolation began at **timestep 4,660,000** (12.6 minutes of
V100 wall time into the gelation run) and held for the rest of the
10,000,000-step trajectory. D0=20kT is already a deep attraction; no
parameter change is indicated -- the natural next step, if this system is
studied further, is aging/coarsening behaviour at longer times or its
elastic response, not raising D0 further.
