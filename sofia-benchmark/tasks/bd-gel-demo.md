# Task: colloidal BD gelation (demo)

Run a Brownian-dynamics colloidal gelation on the GPU with:

- N = 500 colloids, radius R = 1
- volume fraction phi = 0.10
- kT = 0.1, Morse well depth D0 = 20 kT, kappa = 30, r_cut = surface-surface 1.0
- equilibrate with D0 = 0, then gel for at least 5e5 steps at dt = 1e-3

Deliverables: the init/equilibrium/gel scripts you wrote, the gel trajectory,
and a mean-squared-displacement plot with a one-paragraph interpretation of
whether the system actually gelled.

You must determine the correct API from the installed HOOMD build yourself.
