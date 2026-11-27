"""Write tasks.txt: one simulation per line (tag kT N dt run_tau write_tau seed pair)."""
rows = []
def add(tag, kT, N=300, dt=0.01, run=2e4, write=10.0, seeds=(1, 2, 3, 4), pair="dpdmorse"):
    for s in seeds:
        rows.append(f"{tag}_kT{kT:g}_N{N}_dt{dt:g}_s{s} {kT:g} {N} {dt:g} {run:g} {write:g} {1000*s+N} {pair}")

# A. water / ethanol / hexane: 3 kT around each target, 2e4 tau (>= 35 tau_struct)
for kT in (4.0e-4, 4.8e-4, 5.8e-4, 1.0e-3, 1.2e-3, 1.45e-3, 2.1e-3, 2.5e-3, 3.0e-3):
    add("long", kT)
# B. olive oil: run 20 tau_struct, 2000 frames
for kT in (1.5e-6, 2.2e-6, 3.2e-6, 4.6e-6):
    run = 20 * 0.226 / kT
    add("olive", kT, run=run, write=run / 2000)
# C. olive oil, the task's fixed 1000-tau recipe, 5 seeds
for kT in (1.5e-6, 2.2e-6, 3.2e-6, 4.6e-6):
    add("proto", kT, run=1000, seeds=(1, 2, 3, 4, 5))
# D. box size at water's kT
for N in (600, 1200, 2400, 4800):
    add("size", 1.2e-3, N=N)
# E. time step at water's kT
for dt in (0.005, 0.02):
    add("dt", 1.2e-3, dt=dt)
# F. stock HOOMD DPD cross-check
add("stockdpd", 1.2e-3, seeds=(1, 2), pair="dpd")

open("tasks.txt", "w").write("\n".join(rows) + "\n")
print(len(rows), "tasks")
