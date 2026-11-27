import gsd.hoomd
import numpy as np
import json

KT_TARGET = 0.1

def extract(path):
    steps, kT, pe, ke, press, tps = [], [], [], [], [], []
    with gsd.hoomd.open(path, 'r') as f:
        for fr in f:
            steps.append(int(fr.configuration.step))
            log = fr.log
            kT.append(float(log['md/compute/ThermodynamicQuantities/kinetic_temperature'][0]))
            pe.append(float(log['md/compute/ThermodynamicQuantities/potential_energy'][0]))
            ke.append(float(log['md/compute/ThermodynamicQuantities/kinetic_energy'][0]))
            press.append(float(log['md/compute/ThermodynamicQuantities/pressure'][0]))
            tps.append(float(log['Simulation/tps'][0]))
    steps = np.array(steps)
    kT = np.array(kT)
    pe = np.array(pe)
    ke = np.array(ke)
    press = np.array(press)
    tps = np.array(tps)

    kT_mean = float(np.mean(kT[1:]))  # skip frame 0 (write_at_start, tps=0 there too)
    drift = abs(kT_mean - KT_TARGET) / KT_TARGET

    # potential energy trend: compare mean of last 10% vs previous 10%
    n = len(pe)
    last10 = pe[int(0.9 * n):]
    prev10 = pe[int(0.8 * n):int(0.9 * n)]
    still_falling = (np.mean(last10) < np.mean(prev10) - 0.02 * abs(np.mean(prev10)))
    trend = "falling" if still_falling else "flat"

    return {
        "steps": steps.tolist(),
        "kinetic_temperature": kT.tolist(),
        "potential_energy": pe.tolist(),
        "kinetic_energy": ke.tolist(),
        "pressure": press.tolist(),
        "tps": tps.tolist(),
        "kinetic_temperature_mean": kT_mean,
        "kT_drift_vs_target": drift,
        "potential_energy_trend": trend,
        "pressure_mean": float(np.mean(press[1:])),
        "tps_mean": float(np.mean(tps[1:])),
        "verdict": "OK" if drift < 0.25 else "THERMOSTAT_DRIFT",
    }

if __name__ == "__main__":
    result = {
        "equilibrium": extract("equilibrium.gsd"),
        "gelation": extract("gelation.gsd"),
    }
    summary = {k: {kk: vv for kk, vv in v.items() if kk not in
                    ("steps", "kinetic_temperature", "potential_energy",
                     "kinetic_energy", "pressure", "tps")}
               for k, v in result.items()}
    print(json.dumps(summary, indent=2))
    with open("outputs_log_analysis.json", "w") as fh:
        json.dump(result, fh)
