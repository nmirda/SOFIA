"""One-line patch: GSD stores the box as float32, and json.dump refuses it.

Kept as a script rather than an in-place shell edit so the change is versioned
with everything else.
"""
import re

P = "scripts/verdict.py"
src = open(P).read()
old = "                box = list(fl.configuration.box[:3])"
new = "                box = [float(v) for v in fl.configuration.box[:3]]"
assert old in src, "anchor not found"
src = src.replace(old, new)
open(P, "w").write(src)
print("patched", P)
assert new in open(P).read()
assert not re.search(r"box = list\(fl", open(P).read())
