"""Shared GSD log-key constants for task bd-gel-phi010 (verified against an
actual written frame: snap.log keys have NO 'log/' prefix when read back
through gsd.hoomd, even though on-disk the chunk names start with log/)."""

LOG_KT = "md/compute/ThermodynamicQuantities/kinetic_temperature"
LOG_PE = "md/compute/ThermodynamicQuantities/potential_energy"
LOG_PRESSURE = "md/compute/ThermodynamicQuantities/pressure_tensor"
LOG_TPS = "Simulation/tps"


def get_scalar(snap, key, default=None):
    try:
        val = snap.log[key]
        return float(val[0])
    except Exception:
        return default
