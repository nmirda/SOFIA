import sys
import hoomd
import gsd.hoomd

print(f"Python: {sys.version}")
print(f"HOOMD version attr: {getattr(hoomd, 'version', None)}")

# Run init
import sim_init

# Run eq
import sim_eq

# Run gel
import sim_gel
