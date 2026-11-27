import gsd.hoomd
import numpy as np
import json

DT = 1e-3
PERIOD = 10_000
TIME_PER_FRAME = DT * PERIOD  # time units between saved frames


def unwrapped_trajectory(path):
    """Return array (n_frames, N, 3) of unwrapped positions."""
    with gsd.hoomd.open(path, 'r') as f:
        n_frames = len(f)
        box = f[0].configuration.box[:3]
        N = f[0].particles.N
        pos = np.zeros((n_frames, N, 3))
        for i, fr in enumerate(f):
            image = fr.particles.image.astype(np.float64)
            pos[i] = fr.particles.position + image * box
    return pos, n_frames


def msd_all_origins(pos, max_lag_frac=0.5):
    """Average MSD over ALL time origins for each lag (colloid MSD)."""
    n_frames = pos.shape[0]
    max_lag = int(n_frames * max_lag_frac)
    msd = np.zeros(max_lag)
    for lag in range(1, max_lag + 1):
        disp = pos[lag:] - pos[:-lag]          # (n_frames-lag, N, 3), all origins
        sq = np.sum(disp ** 2, axis=2)         # (n_frames-lag, N)
        msd[lag - 1] = np.mean(sq)
    lags = np.arange(1, max_lag + 1) * TIME_PER_FRAME
    return lags, msd


def late_time_slope(lags, msd, frac_start=0.6):
    n = len(lags)
    i0 = int(frac_start * n)
    log_t = np.log(lags[i0:])
    log_m = np.log(msd[i0:])
    slope, intercept = np.polyfit(log_t, log_m, 1)
    return float(slope), i0


def effective_D(lags, msd, i0):
    """D = MSD/(6t) averaged over the late-time window (3D diffusion)."""
    t = lags[i0:]
    m = msd[i0:]
    return float(np.mean(m / (6.0 * t)))


def classify(slope):
    if slope >= 0.85:
        return "diffusive"
    elif slope <= 0.35:
        return "arrested"
    else:
        return "subdiffusive"


def analyze(path):
    pos, n_frames = unwrapped_trajectory(path)
    lags, msd = msd_all_origins(pos)
    slope, i0 = late_time_slope(lags, msd)
    regime = classify(slope)
    D_eff = effective_D(lags, msd, i0)
    D_reported = D_eff if regime == "diffusive" else None
    return {
        "lags": lags.tolist(),
        "msd": msd.tolist(),
        "loglog_slope_late": slope,
        "regime": regime,
        "D_or_null": D_reported,
        "D_effective_proxy": D_eff,   # used only to build the ratio, valid regardless of regime
    }


if __name__ == "__main__":
    eq = analyze("equilibrium.gsd")
    gel = analyze("gelation.gsd")

    D_ratio = gel["D_effective_proxy"] / eq["D_effective_proxy"]

    out = {
        "equilibrium": eq,
        "gelation": gel,
        "D_ratio_vs_equilibrium": D_ratio,
    }
    summary = {
        "equilibrium": {k: v for k, v in eq.items() if k not in ("lags", "msd")},
        "gelation": {k: v for k, v in gel.items() if k not in ("lags", "msd")},
        "D_ratio_vs_equilibrium": D_ratio,
    }
    print(json.dumps(summary, indent=2))
    with open("outputs_msd.json", "w") as fh:
        json.dump(out, fh)
