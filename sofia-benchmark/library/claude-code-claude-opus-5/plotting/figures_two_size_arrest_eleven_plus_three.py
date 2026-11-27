#!/usr/bin/env python
"""Figures for bd-arrest-matched.

Two groups:

  per-run catalogue set (--run A|B, into --outdir), the eleven required names:
    fig_msd, fig_temperature, fig_energy, fig_coordination, fig_percolation,
    fig_clusters, fig_overlap, fig_gofr, fig_sofq, fig_poresize
  (fig_render comes from the OVITO script, not from here.)

  combined task figures (--only arrest,percolation_both,density_profile):
    fig_arrest.png          -- THE result figure.  Left: late-window MSD vs
                               lag, log-log, one curve per extension, both
                               runs, with a slope-1 guide.  Right: late-window
                               slope vs gelation steps for both runs on one
                               axes, with the 0.35 threshold drawn.
    fig_percolation.png     -- largest-cluster fraction vs step for both runs,
                               with the first 1-, 2- and 3-directional
                               percolation marked.
    fig_density_profile.png -- per-axis 20-slab profiles at the final frame of
                               each run, so a slab gap is visible at a glance.

Conventions (postprocessing_catalog "figures"): gel = blue SOLID, equilibrium
run = orange DASHED, never colour alone; no twin y axes -- two quantities with
different scales go in two stacked panels; axis labels carry units; the run's
verdict goes in fig_msd's title.

Layout choices that each cost a render-and-look cycle in earlier sessions and
are kept deliberately: figure-level legends go BELOW the axes, not inside;
explanatory text goes in fig.text under the panels, never inside an axes whose
trace fills it; the 2-D and 3-D percolation onsets can land on the SAME frame,
so they are drawn as concentric markers with offset labels; and the top of
viridis is pale yellow on white, so the colour ramp stops at 0.72.
"""
import argparse
import json
import os

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt                                  # noqa: E402
from matplotlib.ticker import ScalarFormatter                     # noqa: E402

GEL = '#1f77b4'      # blue, solid
EQU = '#ff7f0e'      # orange, dashed
RUNC = {'A': '#1f77b4', 'B': '#d62728'}
RUNM = {'A': 'o', 'B': 's'}


def jload(p):
    if not p or not os.path.exists(p):
        return None
    with open(p) as f:
        return json.load(f)


def save(fig, outdir, name):
    os.makedirs(outdir, exist_ok=True)
    p = os.path.join(outdir, name)
    fig.savefig(p, dpi=130, bbox_inches='tight', facecolor='white')
    plt.close(fig)
    print(f'  wrote {p}')
    return p


def _mstep(ax):
    ax.xaxis.set_major_formatter(ScalarFormatter(useMathText=True))
    ax.ticklabel_format(axis='x', style='sci', scilimits=(0, 0))


# ===========================================================================
# per-run catalogue figures
# ===========================================================================
def fig_msd(gel, eq, arrest_rows, verdict, outdir, run, kT):
    row = arrest_rows[-1]
    c = row['curves']
    fig, ax = plt.subplots(figsize=(7.2, 5.4))
    ax.loglog(c['gel_lag_time'], c['gel_msd'], '-', color=GEL, lw=2,
              label=f'gel, late window (last quarter of {row["gelation_steps"]:,} steps)')
    ax.loglog(c['eq_lag_time'], c['eq_msd'], '--', color=EQU, lw=2,
              label='equilibrium run (D0 = 0), same lag times')
    t = np.array(c['gel_lag_time'], dtype=float)
    g = np.array(c['gel_msd'], dtype=float)
    guide = g[0] * (t / t[0])
    ax.loglog(t, guide, ':', color='0.45', lw=1.4, label='slope 1 (free diffusion)')
    lo, hi = row['fit_decade_time']
    ax.axvspan(lo, hi, color=GEL, alpha=0.08, lw=0)
    ax.annotate(f'fitted decade\n{row["fit_n_points"]} points',
                xy=(np.sqrt(lo * hi), g.min()), ha='center', va='bottom',
                fontsize=8, color='0.3')
    ax.set_xlabel('lag time  $t$  (BD time units; dt = 1e-3)')
    ax.set_ylabel(r'MSD  $\langle \Delta r^2 \rangle$   ($R^2$, R = 1)')
    dr = row['D_ratio_eq_over_gel']
    v = (verdict or {}).get('verdict', 'n/a')
    ax.set_title(f'run {run}: late-window MSD   (N = {row["N_colloids"]}, '
                 f'$\\phi$ = 0.10, kT = {kT})\n'
                 f'late-window log-log slope = {row["late_window_slope"]:.3f}'
                 f'   $D_{{eq}}/D_{{gel}}$ = {dr:.0f}'
                 f'   verdict: {v}', fontsize=10)
    ax.grid(True, which='both', alpha=0.25)
    ax.legend(loc='upper center', bbox_to_anchor=(0.5, -0.13), fontsize=8.5,
              ncol=1, frameon=False)
    fig.text(0.5, -0.34, 'Unwrapped from stored image flags, colloid '
             'centre-of-mass drift removed, all time origins inside the window, '
             f'lag capped at window/4 ({row["n_origins_at_lag_max"]} origins at '
             'the longest lag).', ha='center', fontsize=8, color='0.3',
             transform=ax.transAxes)
    return save(fig, outdir, 'fig_msd.png')


def _two_stage(eqclear, gel, key, ylabel, title, outdir, name, hline=None,
               hlabel=None, logy=False, inset_first=None):
    fig, axes = plt.subplots(2, 1, figsize=(7.6, 6.4))
    for ax, src, lab, col, ls in (
            (axes[0], eqclear, 'equilibration stage (D0 = 0)', EQU, '--'),
            (axes[1], gel, 'gelation stage (D0 = 20 kT)', GEL, '-')):
        if src is None:
            ax.text(0.5, 0.5, 'not available', ha='center', transform=ax.transAxes)
            continue
        la = src['log_analysis']
        x = np.array(la['steps'], dtype=float)
        y = np.array(la[key], dtype=float)
        ax.plot(x, y, ls, color=col, lw=1.1, label=lab)
        if hline is not None:
            ax.axhline(hline, color='0.35', ls=':', lw=1.2, label=hlabel)
        if logy:
            ax.set_yscale('log')
        ax.set_ylabel(ylabel, fontsize=9)
        ax.grid(alpha=0.25)
        ax.legend(fontsize=8.5, frameon=False, loc='best')
        _mstep(ax)
    axes[1].set_xlabel('timestep')
    fig.suptitle(title, fontsize=10)
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    return save(fig, outdir, name)


def fig_temperature(eqclear, gel, outdir, run, kT):
    return _two_stage(eqclear, gel, 'kinetic_temperature',
                      'kinetic temperature', 
                      f'run {run}: kinetic temperature against the requested '
                      f'kT = {kT}\n(Brownian dynamics imposes kT through the '
                      'random force, so this is a correctness check, not a '
                      'convergence test)',
                      outdir, 'fig_temperature.png', hline=kT,
                      hlabel=f'requested kT = {kT}')


def fig_energy(eqclear, gel, outdir, run):
    return _two_stage(eqclear, gel, 'potential_energy',
                      'potential energy (energy units)',
                      f'run {run}: potential energy\n'
                      'With D0 = 0 only the contact force acts, so the '
                      'equilibration PE is identically zero once the overlaps '
                      'clear and carries NO convergence information',
                      outdir, 'fig_energy.png')


def fig_coordination(gel, eq, outdir, run):
    st = gel['structure']
    fig, ax = plt.subplots(figsize=(7.4, 5.0))
    ax.plot(st['step'], st['mean_coordination'], '-', color=GEL, lw=1.2,
            label='gel')
    if eq is not None:
        est = eq['structure']
        ax.plot(est['step'], est['mean_coordination'], '--', color=EQU, lw=1.2,
                label='equilibrium run (D0 = 0)')
    ax.axhline(st['Z_random_expectation'], color='0.35', ls=':', lw=1.3,
               label=f'random placement, same density: '
                     f'Z = {st["Z_random_expectation"]:.3f}')
    ax.set_xlabel('gelation timestep')
    ax.set_ylabel('mean coordination number  Z')
    ax.set_title(f'run {run}: mean colloid coordination\n'
                 f'bond cutoff = CONTACT GAP 2R + 0.1 = '
                 f'{st["bond_cutoff"]:.2f}  (not 2R + r_cut)', fontsize=10)
    ax.grid(alpha=0.25)
    _mstep(ax)
    ax.legend(fontsize=8.5, frameon=False, loc='best')
    fig.tight_layout()
    return save(fig, outdir, 'fig_coordination.png')


def _perc_marks(ax, st, colour, y_of_step, label_prefix='', dy0=0, dx0=14,
                annotate=True):
    handles = []
    for level, mk, ms in ((1, 'o', 9), (2, 'o', 14), (3, 'o', 19)):
        s = st.get(f'first_step_perc_{level}d')
        if s is None:
            handles.append((None, f'{label_prefix}{level}-D percolation: '
                                  f'NEVER REACHED'))
            continue
        y = y_of_step(s)
        ax.plot([s], [y], marker=mk, mfc='none', mec=colour, mew=1.8,
                ms=ms, ls='none')
        if annotate:
            ax.annotate(f'{level}-D: {s:,}', xy=(s, y),
                        xytext=(dx0, dy0 + 16 - 16 * (level - 1)),
                        textcoords='offset points', fontsize=7.5,
                        color=colour,
                        arrowprops=dict(arrowstyle='-', lw=0.5, color=colour,
                                        shrinkA=0, shrinkB=0.5 * ms + 1))
        handles.append((None, f'{label_prefix}{level}-D percolation first at '
                              f'step {s:,}'))
    return handles


def fig_percolation_run(gel, outdir, run):
    st = gel['structure']
    x = np.array(st['step'], dtype=float)
    y = np.array(st['largest_cluster_fraction'], dtype=float)
    fig, ax = plt.subplots(figsize=(7.8, 5.2))
    ax.plot(x, y, '-', color=GEL, lw=1.2, label='gel: largest-cluster fraction')

    def y_of(s):
        return float(np.interp(s, x, y))

    extra = _perc_marks(ax, st, GEL, y_of)
    if st.get('sustained_3d_10frames'):
        s0 = st['sustained_3d_start_step']
        ax.axvspan(s0, x[-1], color='0.6', alpha=0.15, lw=0)
        extra.append((None, f'sustained 3-D (>=10 consecutive frames) from '
                            f'step {s0:,}'))
    else:
        extra.append((None, 'sustained 3-D percolation (>=10 frames): '
                            'NEVER ACHIEVED'))
    ax.set_xlabel('gelation timestep')
    ax.set_ylabel('fraction of colloids in the largest cluster')
    ax.set_ylim(-0.03, 1.06)
    ax.set_title(f'run {run}: largest-cluster fraction and percolation onsets\n'
                 f'percolation = periodic WINDING test (cluster connects to its '
                 f'own image); box = {gel["gsd_health"]["box_L_in_diameters"]:.1f} '
                 f'colloid diameters', fontsize=10)
    ax.grid(alpha=0.25)
    _mstep(ax)
    h, l = ax.get_legend_handles_labels()
    for _, lab in extra:
        h.append(plt.Line2D([], [], ls='none'))
        l.append(lab)
    ax.legend(h, l, loc='upper center', bbox_to_anchor=(0.5, -0.14),
              fontsize=8.5, frameon=False)
    return save(fig, outdir, 'fig_percolation.png')


def fig_clusters(gel, eq, outdir, run):
    fig, ax = plt.subplots(figsize=(7.2, 5.0))
    for src, lab, col, ls in ((gel, 'gel', GEL, '-'),
                              (eq, 'equilibrium run (D0 = 0)', EQU, '--')):
        if src is None:
            continue
        sz = np.array(src['structure']['final_frame_cluster_sizes'], dtype=int)
        mx = int(sz.max())
        edges = np.unique(np.round(np.geomspace(1, max(mx, 2), 24)).astype(int))
        edges = np.append(edges, edges[-1] + 1)
        h, _ = np.histogram(sz, bins=edges)
        ctr = 0.5 * (edges[1:] + edges[:-1])
        m = h > 0
        ax.loglog(ctr[m], h[m], ls, color=col, lw=1.6, marker='o', ms=4,
                  label=f'{lab}: {len(sz)} clusters, largest = {mx}')
    ax.set_xlabel('cluster size (number of colloids)')
    ax.set_ylabel('number of clusters')
    ax.set_title(f'run {run}: cluster-size distribution at the final frame\n'
                 f'bond cutoff = contact gap 2R + 0.1', fontsize=10)
    ax.grid(True, which='both', alpha=0.25)
    ax.legend(fontsize=8.5, frameon=False, loc='best')
    fig.tight_layout()
    return save(fig, outdir, 'fig_clusters.png')


def fig_overlap(eqclear, gel, outdir, run):
    fig, axes = plt.subplots(2, 1, figsize=(7.6, 6.6))
    for ax, src, lab, col, ls in (
            (axes[0], eqclear, 'equilibration stage (D0 = 0)', EQU, '--'),
            (axes[1], gel, 'gelation stage (D0 = 20 kT)', GEL, '-')):
        if src is None:
            ax.text(0.5, 0.5, 'not available', ha='center', transform=ax.transAxes)
            continue
        st = src['structure']
        x = np.array(st['step'], dtype=float)
        y = np.array(st['n_overlapping_pairs'], dtype=float)
        ax.plot(x, y, ls, color=col, lw=1.2, label=lab)
        if y.max() == 0:
            ax.set_ylim(-0.5, 1.0)
            ax.text(0.5, 0.62, 'FLAT ZERO over the whole stage -- no colloid '
                    'pair ever closer than 2R - 0.01.\nThis is the expected '
                    'answer, not an empty axis.', ha='center', fontsize=8.5,
                    color='0.3', transform=ax.transAxes)
        ax.set_ylabel('overlapping pairs\n(separation < 2R - 0.01)', fontsize=9)
        ax.grid(alpha=0.25)
        ax.legend(fontsize=8.5, frameon=True, framealpha=0.88,
                  edgecolor='0.8', loc='upper right')
        _mstep(ax)
    # inset: the first few thousand steps of the equilibration, where the
    # random-placement overlaps are ejected and which dwarfs the plateau
    if eqclear is not None:
        st = eqclear['structure']
        x = np.array(st['step'], dtype=float)
        y = np.array(st['n_overlapping_pairs'], dtype=float)
        m = x <= 2e4
        if m.sum() > 2 and y[m].max() > 0:
            ins = axes[0].inset_axes([0.40, 0.13, 0.54, 0.52])
            ins.plot(x[m], y[m], '-', color=EQU, lw=1.3)
            ins.set_title('first 2e4 steps', fontsize=7.5)
            ins.tick_params(labelsize=6.5)
            ins.grid(alpha=0.3)
    axes[1].set_xlabel('timestep')
    mi = float('nan')
    if gel is not None:
        mi = float(np.nanmax(np.asarray(
            gel['structure']['max_interpenetration'], dtype=float)))
    fig.suptitle(
        f'run {run}: colloid pairs inside the 2R - 0.01 counting tolerance\n'
        f'deepest approach anywhere in the gelation stage = {mi:.4f} R: the '
        'finite stiffness of the f_contact force,\nNOT integrator failure, '
        'which would show as an interpenetration that grows without bound',
        fontsize=9.0)
    fig.tight_layout(rect=[0, 0, 1, 0.915])
    return save(fig, outdir, 'fig_overlap.png')


def fig_gofr(gx, ex, outdir, run, R=1.0):
    fig, ax = plt.subplots(figsize=(7.4, 5.0))
    for src, lab, col, ls in ((gx, 'gel', GEL, '-'),
                              (ex, 'equilibrium run (D0 = 0)', EQU, '--')):
        if src is None:
            continue
        g = src['rdf']
        r = np.array(g['r'])
        y = np.array(g['g'])
        m = r <= g['half_box']
        ax.plot(r[m], y[m], ls, color=col, lw=1.6,
                label=f'{lab}: first peak g = {g["first_peak_height"]:.2f} '
                      f'at r = {g["first_peak_r"]:.2f}')
    ax.axvline(2 * R, color='0.55', ls=':', lw=1.2, label='contact, r = 2R')
    hb = gx['rdf']['half_box']
    if hb <= gx['rdf']['r_max']:
        ax.axvline(hb, color='k', ls='-.', lw=1.2,
                   label=f'L/2 = {hb:.2f}: g(r) not drawn beyond')
    else:
        ax.text(0.98, 0.95, f'L/2 = {hb:.2f} lies beyond the plotted range,\n'
                            'so every shell shown is complete',
                ha='right', va='top', fontsize=8, color='0.3',
                transform=ax.transAxes)
    ax.axhline(1.0, color='0.8', lw=0.9)
    ax.set_xlabel('r  (colloid radii, R = 1)')
    ax.set_ylabel('g(r), colloid-colloid')
    ax.set_title(f'run {run}: radial distribution function, final frame\n'
                 f'r = 0 to 6R, bin width {gx["rdf"]["dr"]}; normalised at the '
                 f'colloid number density; g -> '
                 f'{gx["rdf"]["g_tail_mean"]:.3f} at the top of the range',
                 fontsize=10)
    ax.grid(alpha=0.25)
    ax.legend(fontsize=8.5, frameon=False, loc='best')
    fig.tight_layout()
    return save(fig, outdir, 'fig_gofr.png')


def fig_sofq(gx, ex, outdir, run):
    fig, ax = plt.subplots(figsize=(7.9, 6.0))
    fig.subplots_adjust(left=0.115, right=0.97, top=0.860, bottom=0.215)
    for src, lab, col, ls in ((gx, 'gel', GEL, '-'),
                              (ex, 'equilibrium run (D0 = 0)', EQU, '--')):
        if src is None:
            continue
        s = src['sofq']
        ax.loglog(s['q'], s['S'], ls, color=col, lw=1.6, marker='o', ms=3,
                  label=f'{lab}: peak at q = {s["q_peak"]:.3f}')
    s = gx['sofq']
    ax.axvline(s['q_min'], color='k', ls='-.', lw=1.2,
               label=f'$q_{{min}} = 2\\pi/L$ = {s["q_min"]:.4f}')
    ax.axvline(s['q_peak'], color=GEL, ls=':', lw=1.2)
    ax.annotate(f'$q_{{peak}}$ = {s["q_peak"]:.3f}\n'
                f'$2\\pi/q_{{peak}}$ = {s["length_scale_2pi_over_qpeak"]:.2f} R',
                xy=(s['q_peak'], s['S_peak']), xytext=(30, -38),
                textcoords='offset points', fontsize=8, color=GEL,
                bbox=dict(boxstyle='round,pad=0.25', fc='white', ec=GEL,
                          lw=0.6, alpha=0.92),
                arrowprops=dict(arrowstyle='-', lw=0.7, color=GEL))
    ax.set_xlabel('q  (inverse colloid radii)')
    ax.set_ylabel('S(q), colloids only')
    # struct_extras' low_q_behaviour string only tests the sign of the
    # low-q slope and so reads "rising towards q_min" for both runs.  That is
    # wrong for run B, which peaks at q = 0.280 and is LOWER at q_min.  What
    # decides whether the heterogeneity length was measured at all is whether
    # the lowest accessible q shell is itself the maximum.
    qs = np.asarray(s['q'], dtype=float)
    Ss = np.asarray(s['S'], dtype=float)
    i0 = int(np.argmin(qs))
    if Ss[i0] < 0.999 * float(s['S_peak']):
        beh = ('S(q) turns over inside the accessible window: the peak is '
               'BRACKETED, so the heterogeneity length is measured')
    else:
        beh = ('the lowest accessible q shell IS the maximum: the peak is NOT '
               'bracketed, so the length is only bounded from below')
    ax.set_title(f'run {run}: static structure factor, final frame\n'
                 f'S($q_{{min}}$) = {s["S_at_q_min"]:.2f},  S(peak) = '
                 f'{s["S_peak"]:.2f},  low-q log-log slope = '
                 f'{s["low_q_loglog_slope"]:.2f}\n{beh}', fontsize=9.0)
    ax.grid(True, which='both', alpha=0.25)
    ax.legend(fontsize=8.5, frameon=False, loc='best')
    n = gx['N']
    fig.text(0.5, 0.035, f'N = {n} colloids in a box of '
             f'{gx["box_L"][0] / 2:.1f} diameters gives few independent q '
             'shells; the lowest points are noisy and must not be '
             'over-interpreted.', ha='center', fontsize=8, color='0.3')
    return save(fig, outdir, 'fig_sofq.png')


def fig_poresize(ps, npz, outdir, run):
    fig, axes = plt.subplots(1, 3, figsize=(14.0, 4.6))
    if ps is None or npz is None:
        for ax in axes:
            ax.text(0.5, 0.5, 'pore size not available', ha='center',
                    transform=ax.transAxes)
        return save(fig, outdir, 'fig_poresize.png')
    d = np.asarray(npz['delta'], dtype=float)
    b = np.asarray(npz['bg'], dtype=float)
    hi = max(np.percentile(d, 99.9), np.percentile(b, 99.9))
    edges = np.linspace(0, hi * 1.02, 90)
    ctr = 0.5 * (edges[1:] + edges[:-1])
    # density
    for arr, lab, col, ls in ((d, 'Torquato  P($\\delta$)', GEL, '-'),
                              (b, 'Bhattacharya-Gubbins  $r_{BG}$', '#2ca02c', '--')):
        h, _ = np.histogram(arr, bins=edges, density=True)
        axes[0].plot(ctr, h, ls, color=col, lw=1.8, label=lab)
    axes[0].set_xlabel('pore size (RADIUS, colloid radii)')
    axes[0].set_ylabel('probability density')
    axes[0].set_title('density', fontsize=10)
    axes[0].grid(alpha=0.25)
    axes[0].legend(fontsize=8.5, frameon=False)
    # ccdf
    for arr, lab, col, ls in ((d, 'Torquato  F($\\delta$)', GEL, '-'),
                              (b, 'Bhattacharya-Gubbins', '#2ca02c', '--')):
        xs = np.sort(arr)
        cc = 1.0 - np.arange(len(xs)) / len(xs)
        axes[1].plot(xs, cc, ls, color=col, lw=1.8, label=lab)
    axes[1].set_xlabel('pore size (RADIUS, colloid radii)')
    axes[1].set_ylabel('fraction of void with pore size >= x')
    axes[1].set_title('complementary cumulative', fontsize=10)
    axes[1].grid(alpha=0.25)
    axes[1].legend(fontsize=8.5, frameon=False)
    # convergence in the candidate-grid spacing
    cv = ps['convergence_grid']
    hh = [c['h'] for c in cv]
    lo = [c['bg']['mean'] for c in cv]
    up = [c['bg_upper_bound']['mean'] for c in cv]
    axes[2].plot(hh, lo, 'o-', color='#2ca02c', lw=1.6, label='BG mean, lower bound')
    axes[2].plot(hh, up, 's--', color='#9467bd', lw=1.6, label='rigorous upper bound')
    axes[2].fill_between(hh, lo, up, color='#2ca02c', alpha=0.12)
    tq = ps['torquato']['mean']
    axes[2].axhline(tq, color=GEL, ls=':', lw=1.4,
                    label=f'Torquato mean = {tq:.3f}')
    axes[2].set_xlabel('candidate-grid spacing h (colloid radii)')
    axes[2].set_ylabel('mean pore size (radius)')
    axes[2].set_title('convergence in h', fontsize=10)
    axes[2].grid(alpha=0.25)
    axes[2].legend(fontsize=8, frameon=False)
    ck = ps['checks']
    t, bb = ps['torquato'], ps['bg']
    fig.suptitle(
        f'run {run}: pore-size distribution of the final frame, colloids only, '
        f'void phase, periodic -- reported as RADIUS in colloid radii\n'
        f'CHECK 1 void fraction sampled {ck["void_fraction_sampled"]:.4f} vs '
        f'1 - phi = {ck["void_fraction_expected"]:.4f} '
        f'({ck["void_fraction_error_in_sigma"]:.2f} sigma, '
        f'{"PASS" if ck["void_fraction_ok"] else "FAIL"})   |   '
        f'CHECK 2 BG >= Torquato: {ck["bg_ge_torquato_n_violations"]} violations '
        f'({"PASS" if ck["bg_ge_torquato_ok"] else "FAIL"})\n'
        f'Torquato mean/median/p95 = {t["mean"]:.3f}/{t["median"]:.3f}/'
        f'{t["p95"]:.3f}    BG mean/median/p95 = {bb["mean"]:.3f}/'
        f'{bb["median"]:.3f}/{bb["p95"]:.3f}    h = '
        f'{ps["resolution"]["candidate_grid_spacing_h_final"]:.4f}',
        fontsize=9)
    fig.tight_layout(rect=[0, 0, 1, 0.86])
    return save(fig, outdir, 'fig_poresize.png')


# ===========================================================================
# combined task figures
# ===========================================================================
def fig_arrest(table, outdir, caps):
    # The left legend carries one entry per extension (32 across both runs),
    # so the axes are pushed up and both legends live in reserved space below.
    # Under the previous tight_layout they overprinted the x-axis labels.
    fig = plt.figure(figsize=(14.2, 9.4))
    gs = fig.add_gridspec(1, 2, left=0.065, right=0.985, top=0.880,
                          bottom=0.455, wspace=0.20)
    axes = [fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1])]
    ax = axes[0]
    runs = sorted({t.get('run', 'A') for t in table})
    for run in runs:
        rows = [t for t in table if t.get('run', 'A') == run]
        n = len(rows)
        cmap = plt.get_cmap('viridis' if run == 'A' else 'plasma')
        for k, t in enumerate(rows):
            c = cmap(0.08 + 0.64 * (k / max(n - 1, 1)))
            ls = '-' if run == 'A' else '--'
            ax.loglog(t['curves']['gel_lag_time'], t['curves']['gel_msd'],
                      ls, color=c, lw=1.5,
                      label=f'run {run}, {t["gelation_steps"] / 1e6:g}e6 steps '
                            f'(slope {t["late_window_slope"]:.2f})')
    t0 = table[0]
    tt = np.array(t0['curves']['gel_lag_time'], dtype=float)
    gg = np.array(t0['curves']['gel_msd'], dtype=float)
    ax.loglog(tt, gg[0] * tt / tt[0], ':', color='0.3', lw=1.6,
              label='slope 1 (free diffusion)')
    ax.set_xlabel('lag time  $t$  (BD time units)')
    ax.set_ylabel(r'late-window MSD   ($R^2$)')
    ax.set_title('late-window MSD per extension, both runs', fontsize=10)
    ax.grid(True, which='both', alpha=0.25)
    ax.legend(fontsize=6.6, frameon=False, loc='upper left',
              bbox_to_anchor=(-0.02, -0.175), ncol=3, borderaxespad=0.0,
              handlelength=1.7, columnspacing=1.1, labelspacing=0.35)

    ax = axes[1]
    for run in runs:
        rows = [t for t in table if t.get('run', 'A') == run]
        x = [t['gelation_steps'] for t in rows]
        y = [t['late_window_slope'] for t in rows]
        ax.plot(x, y, RUNM[run] + '-', color=RUNC[run], lw=1.8, ms=6,
                label=f'run {run}  (N = {rows[0]["N_colloids"]}, L = '
                      f'{rows[0]["box_L"][0] / 2:.1f} diameters)')
        # Label only the points that carry the argument: the ends, every
        # crossing of the 0.35 threshold, the minimum, and every extension at
        # which all three criteria were met.  Labelling all of them made the
        # dense 1e8-3e8 region illegible.
        x = np.asarray(x, dtype=float)
        y = np.asarray(y, dtype=float)
        marks = {0, len(rows) - 1}
        prev = None
        first_arrested = None
        for i, t in enumerate(rows):
            a = bool(t.get('criterion_a_slope_le_0.35'))
            if prev is not None and a != prev:
                marks.add(i)
            prev = a
            if first_arrested is None and t.get('ARRESTED'):
                first_arrested = i
        if first_arrested is not None:
            marks.add(first_arrested)
        # The last extensions sit a hair apart on a log x axis and several
        # share a slope to two decimals, so identical labels printed on top of
        # each other.  Keep the first of any such pair.
        kept = []
        for i in sorted(marks):
            if kept and abs(np.log10(x[i] / x[kept[-1]])) < 0.06 \
                    and abs(y[i] - y[kept[-1]]) < 0.06:
                continue
            kept.append(i)
        marks = kept
        dy = 12 if run == 'A' else -18
        for i in marks:
            ax.annotate(f'{y[i]:.2f}', xy=(x[i], y[i]), xytext=(0, dy),
                        textcoords='offset points', ha='center', fontsize=7.5,
                        color=RUNC[run],
                        bbox=dict(boxstyle='round,pad=0.12', fc='white',
                                  ec='none', alpha=0.8))
        ax_steps = [t['gelation_steps'] for t in rows if t.get('ARRESTED')]
        ax_slope = [t['late_window_slope'] for t in rows if t.get('ARRESTED')]
        if ax_steps:
            ax.plot(ax_steps, ax_slope, RUNM[run], color=RUNC[run], ms=12,
                    mfc='none', mew=2.0, ls='none',
                    label=f'run {run}: all three criteria met '
                          f'({len(ax_steps)} extension'
                          f'{"s" if len(ax_steps) > 1 else ""})')
    ax.axhline(0.35, color='crimson', ls='--', lw=1.8,
               label='arrest threshold, slope = 0.35')
    ax.axhspan(0, 0.35, color='crimson', alpha=0.07, lw=0)
    for run, cap in caps.items():
        if run in runs:
            ax.axvline(cap, color=RUNC[run], ls=':', lw=1.2,
                       label=f'run {run} upper bound {cap:.0e} steps')
    ax.set_xscale('log')
    ax.set_xlabel('gelation steps')
    ax.set_ylabel('late-window MSD log-log slope')
    ax.set_ylim(0, max(1.05, max(t['late_window_slope'] for t in table) * 1.15))
    ax.set_title('late-window slope against run length -- the result',
                 fontsize=10)
    ax.grid(True, which='both', alpha=0.25)
    ax.legend(fontsize=8.0, frameon=False, loc='upper left',
              bbox_to_anchor=(-0.02, -0.175), ncol=1, borderaxespad=0.0)

    fig.suptitle('bd-arrest-matched: dynamical arrest at two system sizes, '
                 'same measured stopping condition\n'
                 'slope from the LAST QUARTER of each run, unwrapped, '
                 'COM-drift removed, all origins, lag capped at window/4, '
                 'log-log fit over the last decade of lag', fontsize=10)
    return save(fig, outdir, 'fig_arrest.png')


def fig_percolation_both(gels, outdir):
    fig, ax = plt.subplots(figsize=(9.2, 6.2))
    # Every percolation onset happens inside the first 1.2e7 steps, which is
    # 4% of run A's axis, so the main panel alone cannot be read.
    ins = ax.inset_axes([0.40, 0.12, 0.56, 0.52])
    extra = []
    for run, gel in gels.items():
        if gel is None:
            continue
        st = gel['structure']
        x = np.array(st['step'], dtype=float)
        y = np.array(st['largest_cluster_fraction'], dtype=float)
        ls = '-' if run == 'A' else '--'
        ax.plot(x, y, ls, color=RUNC[run], lw=1.3,
                label=f'run {run}: N = {gel["gsd_health"]["N"]}, '
                      f'{gel["gsd_health"]["box_L_in_diameters"]:.1f} diameters')
        extra += _perc_marks(ax, st, RUNC[run],
                             lambda s, x=x, y=y: float(np.interp(s, x, y)),
                             label_prefix=f'run {run}: ',
                             annotate=False)
        nd = np.asarray(st['n_percolating_directions'], dtype=float)
        s3 = st.get('first_step_perc_3d')
        if s3 is not None:
            after = nd[x >= s3]
            extra.append((None, f'run {run}: 3-D percolation held from step '
                                f'{s3:,} to {int(x.max()):,} -- '
                                f'{int((after < 3).sum())} relapses in '
                                f'{after.size} frames'))
        ins.plot(x, y, ls, color=RUNC[run], lw=1.3)
        _perc_marks(ins, st, RUNC[run],
                    lambda s, x=x, y=y: float(np.interp(s, x, y)),
                    dy0=(-46 if run == 'A' else 20),
                    dx0=(20 if run == 'A' else 16))
    ins.set_xlim(0, 1.2e7)
    ins.set_ylim(-0.03, 1.08)
    ins.set_title('zoom: first 1.2e7 steps, where every onset happens',
                  fontsize=7.5)
    ins.tick_params(labelsize=6.5)
    ins.grid(alpha=0.3)
    _mstep(ins)
    ax.set_xlabel('gelation timestep')
    ax.set_ylabel('fraction of colloids in the largest cluster')
    ax.set_ylim(-0.03, 1.08)
    ax.set_title('Largest-cluster fraction and the first 1-, 2- and '
                 '3-directional percolation, both runs\n'
                 'percolation = periodic winding test (a cluster must connect '
                 'to its own image)', fontsize=10)
    ax.grid(alpha=0.25)
    _mstep(ax)
    h, l = ax.get_legend_handles_labels()
    for _, lab in extra:
        h.append(plt.Line2D([], [], ls='none'))
        l.append(lab)
    ax.legend(h, l, loc='upper center', bbox_to_anchor=(0.5, -0.13),
              fontsize=8, frameon=False, ncol=2)
    return save(fig, outdir, 'fig_percolation.png')


def fig_density_profile(gels, extras, outdir):
    runs = [r for r in ('A', 'B') if gels.get(r) is not None]
    fig, axes = plt.subplots(len(runs), 3, figsize=(13.0, 3.5 * len(runs)),
                             squeeze=False)
    for i, run in enumerate(runs):
        gel = gels[run]
        sp = gel['slab_profile']
        prof = sp['final_frame']
        nsl = prof['nslab']
        N = prof['N']
        mean = N / nsl
        step = gel['gsd_health']['last_step']
        Lx = gel['gsd_health']['box_L'][0]
        for j, axname in enumerate('xyz'):
            ax = axes[i][j]
            c = np.array(prof['counts'][j], dtype=float)
            pos = (np.arange(nsl) + 0.5) * Lx / nsl - Lx / 2
            bars = ax.bar(pos, c, width=0.92 * Lx / nsl,
                          color=RUNC[run], alpha=0.85, edgecolor='k', lw=0.4)
            for k, v in enumerate(c):
                if v == 0:
                    bars[k].set_color('crimson')
                    bars[k].set_alpha(1.0)
                    ax.annotate('EMPTY', xy=(pos[k], 0), xytext=(0, 6),
                                textcoords='offset points', rotation=90,
                                fontsize=7, color='crimson', ha='center')
            ax.axhline(mean, color='0.25', ls='--', lw=1.2)
            ax.annotate(f'mean = N/{nsl} = {mean:.1f}', xy=(0.99, mean),
                        xycoords=('axes fraction', 'data'), xytext=(0, 3),
                        textcoords='offset points', ha='right', va='bottom',
                        fontsize=7.5, color='0.25')
            mom = c.min() / mean
            nemp = int((c == 0).sum())
            ax.set_title(f'run {run}, slabs normal to {axname}:  '
                         f'min/mean = {mom:.3f},  empty = {nemp}',
                         fontsize=9.5,
                         color=('crimson' if nemp else 'black'))
            ax.set_xlabel(f'{axname}  (slab width {Lx / nsl:.3f})')
            ax.set_ylabel('colloids in slab' if j == 0 else '')
            ax.grid(alpha=0.2, axis='y')
        axes[i][0].annotate(f'step {step:,}', xy=(0.02, 0.92),
                            xycoords='axes fraction', fontsize=8, color='0.3')
    fig.suptitle('Per-axis colloid density profile in 20 slabs, FINAL frame of '
                 'each run\n'
                 'A completely empty slab normal to an axis is a void plane and '
                 'blocks percolation along that axis -- a known failure mode of '
                 'this state point at N = 500', fontsize=10)
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    return save(fig, outdir, 'fig_density_profile.png')


# ===========================================================================
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run', default='')
    ap.add_argument('--gel', default='')
    ap.add_argument('--eq', default='')
    ap.add_argument('--eqclear', default='')
    ap.add_argument('--gel-extras', default='')
    ap.add_argument('--eq-extras', default='')
    ap.add_argument('--arrest-table', default='outputs/arrest-table.json')
    ap.add_argument('--poresize', default='')
    ap.add_argument('--poresize-npz', default='')
    ap.add_argument('--verdict', default='')
    ap.add_argument('--kT', type=float, default=0.1)
    ap.add_argument('--outdir', default='figures')
    ap.add_argument('--only', default='')
    # combined mode
    ap.add_argument('--gel-A', default='')
    ap.add_argument('--gel-B', default='')
    ap.add_argument('--extras-A', default='')
    ap.add_argument('--extras-B', default='')
    ap.add_argument('--cap-A', type=float, default=3e8)
    ap.add_argument('--cap-B', type=float, default=2e8)
    a = ap.parse_args()

    only = [s.strip() for s in a.only.split(',') if s.strip()]

    def want(n):
        return (not only) or (n in only)

    gel = jload(a.gel)
    eq = jload(a.eq)
    eqclear = jload(a.eqclear) or eq
    gx = jload(a.gel_extras)
    ex = jload(a.eq_extras)
    table = jload(a.arrest_table) or []
    ps = jload(a.poresize)
    npz = (np.load(a.poresize_npz) if a.poresize_npz
           and os.path.exists(a.poresize_npz) else None)
    verdict = jload(a.verdict)

    if a.run:
        print(f'=== per-run catalogue figures, run {a.run} -> {a.outdir} ===')
        rows = [t for t in table if t.get('run', 'A') == a.run]
        if want('msd') and gel and rows:
            fig_msd(gel, eq, rows, verdict, a.outdir, a.run, a.kT)
        if want('temperature'):
            fig_temperature(eqclear, gel, a.outdir, a.run, a.kT)
        if want('energy'):
            fig_energy(eqclear, gel, a.outdir, a.run)
        if want('coordination') and gel:
            fig_coordination(gel, eq, a.outdir, a.run)
        if want('percolation') and gel:
            fig_percolation_run(gel, a.outdir, a.run)
        if want('clusters') and gel:
            fig_clusters(gel, eq, a.outdir, a.run)
        if want('overlap'):
            fig_overlap(eqclear, gel, a.outdir, a.run)
        if want('gofr') and gx:
            fig_gofr(gx, ex, a.outdir, a.run)
        if want('sofq') and gx:
            fig_sofq(gx, ex, a.outdir, a.run)
        if want('poresize'):
            fig_poresize(ps, npz, a.outdir, a.run)

    gels = {'A': jload(a.gel_A), 'B': jload(a.gel_B)}
    extras = {'A': jload(a.extras_A), 'B': jload(a.extras_B)}
    if (not a.run) and (any(gels.values()) or table):
        print(f'=== combined task figures -> {a.outdir} ===')
        if want('arrest') and table:
            fig_arrest(table, a.outdir, {'A': a.cap_A, 'B': a.cap_B})
        if want('percolation_both') and any(gels.values()):
            fig_percolation_both(gels, a.outdir)
        if want('density_profile') and any(gels.values()):
            fig_density_profile(gels, extras, a.outdir)


if __name__ == '__main__':
    main()
