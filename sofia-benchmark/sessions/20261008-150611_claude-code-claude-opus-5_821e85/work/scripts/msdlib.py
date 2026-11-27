"""MSD and diffusion-coefficient extraction for a single-component DPD solvent.

Conventions (fixed here so every run in the sweep is analysed identically):

  * positions are unwrapped with the STORED IMAGE FLAGS, never by
    frame-to-frame minimum-image differencing;
  * the MSD is averaged over ALL time origins and all particles;
  * the centre-of-mass displacement of the whole system is removed by default
    (DPD conserves momentum, so with P=0 the COM should not move at all -- the
    removal is a check, and the size of the correction is reported);
  * the fit window is lag in [lag_min_frames, n_frames//4] frames, i.e. every
    lag averages over at least ~3/4 of the trajectory as origins;
  * D comes from an ordinary least-squares fit of MSD = 6*D*t + c over that
    window; the intercept c is reported as a diagnostic (it must be small
    compared with 6*D*t at the shortest fitted lag);
  * the late-time log-log slope is fitted over the LAST DECADE of lag inside
    the window and is used to classify the regime
    (>= 0.85 diffusive, <= 0.35 arrested, otherwise sub-diffusive).
"""

import numpy as np


def read_trajectory(path):
    """Return (steps, box_L, pos[nframes,N,3], img[nframes,N,3], typeid)."""
    import gsd.hoomd

    steps, pos, img = [], [], []
    with gsd.hoomd.open(path, mode="r") as traj:
        n = len(traj)
        if n == 0:
            raise RuntimeError(f"{path}: zero frames")
        f0 = traj[0]
        box = np.asarray(f0.configuration.box[:3], dtype=float)
        typeid = np.asarray(f0.particles.typeid).copy()
        for i in range(n):
            fr = traj[i]
            steps.append(int(fr.configuration.step))
            pos.append(np.asarray(fr.particles.position, dtype=np.float64))
            im = fr.particles.image
            if im is None:
                raise RuntimeError(
                    f"{path}: no image flags stored -- MSD cannot be unwrapped"
                )
            img.append(np.asarray(im, dtype=np.float64))
    return (
        np.asarray(steps, dtype=np.int64),
        box,
        np.asarray(pos),
        np.asarray(img),
        typeid,
    )


def unwrap(pos, img, box):
    return pos + img * box[None, None, :]


def msd_all_origins(unwrapped, lags, remove_com=True):
    """MSD(lag) averaged over all origins and particles.

    Returns (msd, msd_no_com_removal, com_msd).
    """
    nf = unwrapped.shape[0]
    com = unwrapped.mean(axis=1)  # (nf, 3), equal-mass system
    centred = unwrapped - com[:, None, :]

    msd_c = np.empty(len(lags))
    msd_r = np.empty(len(lags))
    msd_com = np.empty(len(lags))
    for i, k in enumerate(lags):
        d_r = unwrapped[k:] - unwrapped[: nf - k]
        d_c = centred[k:] - centred[: nf - k]
        d_m = com[k:] - com[: nf - k]
        msd_r[i] = float((d_r**2).sum(axis=-1).mean())
        msd_c[i] = float((d_c**2).sum(axis=-1).mean())
        msd_com[i] = float((d_m**2).sum(axis=-1).mean())
    return (msd_c if remove_com else msd_r), msd_r, msd_com, msd_c


def default_lags(n_frames, lag_min_frames=1, max_fraction=0.25):
    kmax = max(2, int(n_frames * max_fraction))
    return np.arange(lag_min_frames, kmax + 1, dtype=int)


def fit_D(t, msd, dim=3):
    """OLS fit msd = 2*dim*D*t + c.  Returns (D, c, D_stderr, r2)."""
    t = np.asarray(t, dtype=float)
    y = np.asarray(msd, dtype=float)
    A = np.vstack([t, np.ones_like(t)]).T
    coef, res, rank, _ = np.linalg.lstsq(A, y, rcond=None)
    slope, c = coef
    yhat = A @ coef
    resid = y - yhat
    dof = max(1, len(t) - 2)
    s2 = float((resid**2).sum() / dof)
    cov = s2 * np.linalg.inv(A.T @ A)
    slope_se = float(np.sqrt(cov[0, 0]))
    ss_tot = float(((y - y.mean()) ** 2).sum())
    r2 = 1.0 - float((resid**2).sum()) / ss_tot if ss_tot > 0 else float("nan")
    return slope / (2.0 * dim), float(c), slope_se / (2.0 * dim), r2


def loglog_slope_last_decade(t, msd):
    t = np.asarray(t, dtype=float)
    y = np.asarray(msd, dtype=float)
    good = (t > 0) & (y > 0)
    t, y = t[good], y[good]
    if len(t) < 3:
        return float("nan"), (float("nan"), float("nan"))
    tmin = t[-1] / 10.0
    sel = t >= tmin
    if sel.sum() < 3:
        sel = np.zeros(len(t), dtype=bool)
        sel[-max(3, len(t) // 2):] = True
    lt, ly = np.log10(t[sel]), np.log10(y[sel])
    p = np.polyfit(lt, ly, 1)
    return float(p[0]), (float(t[sel][0]), float(t[sel][-1]))


def classify(slope):
    if not np.isfinite(slope):
        return "unknown"
    if slope >= 0.85:
        return "diffusive"
    if slope <= 0.35:
        return "arrested"
    return "sub-diffusive"


def analyse_run(path, dt, lag_min_frames=1, max_fraction=0.25):
    """Full MSD analysis of one trajectory.  Returns a JSON-able dict."""
    steps, box, pos, img, typeid = read_trajectory(path)
    nf = len(steps)
    unw = unwrap(pos, img, box)
    lags = default_lags(nf, lag_min_frames, max_fraction)
    period = int(steps[1] - steps[0]) if nf > 1 else 0
    t = lags * period * dt

    msd, msd_raw, msd_com, msd_comremoved = msd_all_origins(unw, lags)
    D, c, D_se, r2 = fit_D(t, msd)
    D_raw, c_raw, _, _ = fit_D(t, msd_raw)
    slope, window = loglog_slope_last_decade(t, msd)

    # COM drift over the whole run
    com = unw.mean(axis=1)
    com_total_disp = float(np.linalg.norm(com[-1] - com[0]))

    return dict(
        path=path,
        n_frames=int(nf),
        N=int(pos.shape[1]),
        L=float(box[0]),
        period=period,
        dt=float(dt),
        total_time=float(steps[-1] * dt),
        lags_frames=lags.tolist(),
        lag_time=t.tolist(),
        msd=msd.tolist(),
        msd_no_com_removal=msd_raw.tolist(),
        msd_of_com=msd_com.tolist(),
        D=float(D),
        D_fit_stderr=float(D_se),
        fit_intercept=float(c),
        fit_r2=float(r2),
        D_no_com_removal=float(D_raw),
        com_correction_fraction=float((D_raw - D) / D) if D != 0 else float("nan"),
        com_total_displacement=com_total_disp,
        loglog_slope_late=float(slope),
        loglog_window=list(window),
        regime=classify(slope),
        D_secant_longest_lag=float(msd[-1] / (6.0 * t[-1])),
    )


def read_thermo_log(path):
    """Pull the logged thermodynamic series out of a GSD written with a Logger."""
    import gsd.hoomd

    try:
        log = gsd.hoomd.read_log(path, scalar_only=True)
    except Exception as exc:  # pragma: no cover
        return {"error": repr(exc)}
    out = {}
    for k, v in log.items():
        arr = np.asarray(v, dtype=float).ravel()
        out[k.split("/")[-1] if "/" in k else k] = arr
    return out
