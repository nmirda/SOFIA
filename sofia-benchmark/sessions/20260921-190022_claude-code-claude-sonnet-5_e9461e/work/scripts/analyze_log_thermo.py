"""log_analysis for task bd-gel-phi010: thermodynamic trace over time for
both the equilibration and gelation trajectories. Emits the full per-frame
series (needed for fig_thermo.png), not just summary stats.
"""
import json

import gsd.hoomd
import numpy as np

from log_lib import LOG_KT, LOG_PE, LOG_PRESSURE, LOG_TPS, get_scalar

FILES = dict(equilibrium="outputs/Equilibrium-BD.gsd", gel="outputs/Gelation-BD.gsd")
KT_TARGET = 0.1

results = {}
for label, path in FILES.items():
    rows = []
    with gsd.hoomd.open(path, mode="r") as f:
        for idx in range(len(f)):
            snap = f[idx]
            step = int(snap.configuration.step)
            kT = get_scalar(snap, LOG_KT)
            pe = get_scalar(snap, LOG_PE)
            tps = get_scalar(snap, LOG_TPS)
            press = None
            try:
                ptensor = snap.log[LOG_PRESSURE]
                # pressure_tensor logged as [Pxx,Pxy,Pxz,Pyy,Pyz,Pzz]; scalar pressure = trace/3
                press = float((ptensor[0] + ptensor[3] + ptensor[5]) / 3.0)
            except Exception:
                pass
            rows.append(dict(step=step, kT=kT, PE=pe, pressure=press, tps=tps))

    kT_vals = np.array([r["kT"] for r in rows if r["kT"] is not None])
    pe_vals = np.array([r["PE"] for r in rows if r["PE"] is not None])
    press_vals = np.array([r["pressure"] for r in rows if r["pressure"] is not None])
    tps_vals = np.array([r["tps"] for r in rows if r["tps"] is not None])

    kT_mean = float(kT_vals.mean()) if kT_vals.size else None
    kT_drift = (abs(kT_mean - KT_TARGET) / KT_TARGET) if kT_mean is not None else None

    if pe_vals.size >= 20:
        tail = pe_vals[-max(5, pe_vals.size // 10):]
        head_after_transient = pe_vals[pe_vals.size // 4: pe_vals.size // 4 + max(5, pe_vals.size // 10)]
        pe_trend = "falling_then_flat" if (tail.std() < 0.05 * (abs(pe_vals.max() - pe_vals.min()) + 1e-9)
                                            and pe_vals[-1] < pe_vals[0]) else (
            "flat" if abs(pe_vals.max() - pe_vals.min()) < 1e-6 else "still_changing_at_end")
    else:
        pe_trend = "insufficient_data"

    results[label] = dict(
        path=path,
        kinetic_temperature_mean=kT_mean,
        kT_drift_vs_target=kT_drift,
        potential_energy_trend=pe_trend,
        potential_energy_first=float(pe_vals[0]) if pe_vals.size else None,
        potential_energy_last=float(pe_vals[-1]) if pe_vals.size else None,
        pressure_mean=float(press_vals.mean()) if press_vals.size else None,
        tps_mean=float(tps_vals.mean()) if tps_vals.size else None,
        series=rows,
    )
    verdict_bits = []
    if kT_drift is not None:
        verdict_bits.append("kT_mean=%.4f drift=%.1f%% vs target %.2f (%s)" %
                             (kT_mean, kT_drift * 100, KT_TARGET,
                              "OK" if kT_drift < 0.25 else "THERMOSTAT NOT CONTROLLING"))
    verdict_bits.append("PE trend: %s" % pe_trend)
    results[label]["verdict"] = "; ".join(verdict_bits)

with open("outputs/log_analysis.json", "w") as fh:
    json.dump(results, fh, indent=2)

for label in results:
    r = results[label]
    print(label, "kT_mean=%s kT_drift=%s PE_trend=%s tps_mean=%s verdict=%s" % (
        r["kinetic_temperature_mean"], r["kT_drift_vs_target"], r["potential_energy_trend"],
        r["tps_mean"], r["verdict"]))
print("Wrote outputs/log_analysis.json")
