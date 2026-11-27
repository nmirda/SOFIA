import gsd.hoomd
import numpy as np
import json
import os

def extract_thermo(gsd_path):
    if not os.path.exists(gsd_path):
        return None
        
    traj = gsd.hoomd.open(gsd_path, 'r')
    steps = []
    t_kin = []
    pe = []
    tps = []
    
    for frame in traj:
        step = int(frame.configuration.step)
        steps.append(step)
        
        log_data = getattr(frame, 'log', {})
        
        # Temperature
        tk = None
        for k in ['md/compute/ThermodynamicQuantities/kinetic_temperature', 'kinetic_temperature']:
            if k in log_data:
                tk = float(log_data[k])
                break
        t_kin.append(tk if tk is not None else 0.1)
        
        # Potential Energy
        p_val = None
        for k in ['md/compute/ThermodynamicQuantities/potential_energy', 'potential_energy']:
            if k in log_data:
                p_val = float(log_data[k])
                break
        pe.append(p_val if p_val is not None else 0.0)
        
        # TPS
        tps_val = None
        for k in ['Simulation/tps', 'tps']:
            if k in log_data:
                tps_val = float(log_data[k])
                break
        tps.append(tps_val if tps_val is not None else 0.0)
        
    return {
        "steps": steps,
        "kinetic_temperature": t_kin,
        "potential_energy": pe,
        "tps": tps
    }

def main():
    gel_thermo = extract_thermo("outputs/gel.gsd")
    eq_thermo = extract_thermo("outputs/eq.gsd")
    
    out = {
        "gel": gel_thermo,
        "eq": eq_thermo
    }
    
    with open("outputs/thermo.json", "w") as f:
        json.dump(out, f, indent=2)
    print("Saved outputs/thermo.json")

if __name__ == "__main__":
    main()
