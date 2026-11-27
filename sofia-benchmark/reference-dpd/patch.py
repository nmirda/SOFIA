"""Build two reference run trees from the verbatim lab template.

Only the state point, the device and the run lengths are changed. Every edit is
recorded so the deviation from the template is auditable.
"""
import os, shutil, difflib

SRC = "code-verbatim"
L = "27.564674377441406"        # box that gives exactly 500 colloids at phi=0.10
PHI = "0.1"

COMMON = {
 "sim-init-DPD.py": [
   ("phi = 0.2 # volume fraction",  f"phi = {PHI} # volume fraction  [REF: task state point]"),
   ("L_X = 30",                     f"L_X = {L}  # REF: gives exactly N_C1=500 at phi=0.10"),
 ],
 "sim-eq-DPD.py": [
   ("phi =  0.2 # volume fraction", f"phi =  {PHI} # volume fraction  [REF: task state point]"),
   ("N_time_steps = 100000 # number  of  time steps",
    "N_time_steps = 1000000 # number  of  time steps  [REF: matched to the agent run]"),
   ("device = hoomd.device.CPU()",
    "device = hoomd.device.GPU()  # REF: template says CPU; 57k particles needs a GPU"),
 ],
 "sim-gel-DPD.py": [
   ("phi =  0.2 # volume fraction", f"phi =  {PHI} # volume fraction  [REF: task state point]"),
   ("D0 = 12.0 * KT # attraction strength (gels at >=4kT)",
    "D0 = 20.0 * KT # attraction strength (gels at >=4kT)  [REF: task state point]"),
   ("N_time_steps = 1500000 # number of time steps",
    "N_time_steps = 1920000 # number of time steps  [REF: matched to the agent run]"),
   ("device = hoomd.device.CPU()",
    "device = hoomd.device.GPU()  # REF: template says CPU; 57k particles needs a GPU"),
 ],
 "sim-analysis-DPD.py": [
   ("Lbox_shortest = 30 # the shortest side of the simulation box",
    f"Lbox_shortest = {L} # the shortest side of the simulation box  [REF]"),
 ],
}

FCONTACT_SRC = "f_contact = 10000.0 * KT / r_c # set colloid-colloid hard-sphere interactions "
FCONTACT_B   = ("f_contact = 100.0 # REF-B: matched to the agent run and the BD task "
                "(template formula gives 10000*KT/r_c = 1000)")

LAYOUT = {"sim-init-DPD.py": "1-initialize",
          "sim-eq-DPD.py": "2-equilibrium",
          "sim-gel-DPD.py": "3-gelation",
          "sim-analysis-DPD.py": "3-gelation/analysis"}

for ref, extra in (("refA", {}), ("refB", {"sim-eq-DPD.py": [(FCONTACT_SRC, FCONTACT_B)],
                                           "sim-gel-DPD.py": [(FCONTACT_SRC, FCONTACT_B)]})):
    log = []
    for fn, sub in LAYOUT.items():
        d = os.path.join(ref, sub); os.makedirs(d, exist_ok=True)
        text = open(os.path.join(SRC, fn)).read()
        orig = text
        for old, new in COMMON.get(fn, []) + extra.get(fn, []):
            assert text.count(old) >= 1, f"{ref}/{fn}: pattern not found -> {old!r}"
            text = text.replace(old, new)
        open(os.path.join(d, fn), "w").write(text)
        diff = list(difflib.unified_diff(orig.splitlines(), text.splitlines(),
                                         fn+" (template)", fn+f" ({ref})", lineterm="", n=0))
        log += diff + [""]
    open(os.path.join(ref, "DEVIATIONS-from-template.diff"), "w").write("\n".join(log))
    print(f"--- {ref}: {sum(1 for l in log if l.startswith('+') and not l.startswith('+++'))} lines changed")
