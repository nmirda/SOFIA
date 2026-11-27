import gsd.hoomd
import numpy as np
import json
import os

def compute_msd(gsd_path):
    if not os.path.exists(gsd_path):
        return None
    
    traj = gsd.hoomd.open(gsd_path, 'r')
    N_frames = len(traj)
    if N_frames < 2:
        return None
    
    N = len(traj[0].particles.position)
    L = float(traj[0].configuration.box[0])
    dt_frame = float(traj[1].configuration.step - traj[0].configuration.step) * 0.001
    
    # Unwrap trajectories frame-by-frame
    unwrapped = np.zeros((N_frames, N, 3))
    unwrapped[0] = traj[0].particles.position
    
    for t in range(1, N_frames):
        pos_prev = traj[t-1].particles.position
        pos_curr = traj[t].particles.position
        dr = pos_curr - pos_prev
        dr = dr - L * np.round(dr / L)
        unwrapped[t] = unwrapped[t-1] + dr

    # Compute MSD for logarithmically or linearly spaced lag times
    max_lag = N_frames // 2
    lags = np.unique(np.int64(np.logspace(0, np.log10(max_lag), num=40)))
    
    msd_vals = []
    lag_times = []
    
    for lag in lags:
        # Time average over window
        diffs = unwrapped[lag:] - unwrapped[:-lag]
        sq_dist = np.sum(diffs ** 2, axis=-1)  # shape: (n_windows, N)
        msd_val = float(np.mean(sq_dist))
        msd_vals.append(msd_val)
        lag_times.append(float(lag * dt_frame))
        
    return {
        "lag_times": lag_times,
        "msd": msd_vals,
        "lags_frames": [int(l) for l in lags]
    }

def main():
    gel_msd = compute_msd("outputs/gel.gsd")
    eq_msd = compute_msd("outputs/eq.gsd")
    
    out = {
        "gel": gel_msd,
        "eq": eq_msd
    }
    
    with open("outputs/msd.json", "w") as f:
        json.dump(out, f, indent=2)
    print("Saved outputs/msd.json")

if __name__ == "__main__":
    main()
