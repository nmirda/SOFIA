"""Emit the markdown tables that go into REPORT.md, straight from analysis.json
so the report and the data cannot drift apart."""

import argparse
import json


def f(x, n=4):
    return "n/a" if x is None else f"{x:.{n}g}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--analysis", default="outputs/analysis.json")
    ap.add_argument("--verdict", default="outputs/verdict.json")
    ap.add_argument("--out", default="outputs/tables.md")
    args = ap.parse_args()

    an = json.load(open(args.analysis))
    try:
        vd = json.load(open(args.verdict))
    except Exception:
        vd = None
    L = []

    L.append("### Table 1 — the measured D(kT) relation\n")
    L.append("| $k_BT$ | $\\gamma^*=\\gamma/\\sqrt{k_BT}$ | $D$ ($r_c^2/\\tau$) "
             "| $D$ (m²/s) | seed s.e.m. | seed spread | late log-log slope "
             "| $k_BT$ error | $U/(Nk_BT)$ | $D/k_BT$ | rms disp. / spacing |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|")
    for r in an["table"]:
        L.append(
            f"| {r['kT']:.4g} | {r['gamma_star']:.1f} | {r['D']:.4g} "
            f"| {r['D_SI']:.3e} | {r['D_rel_sem']*100:.2f} % "
            f"| {r['D_rel_spread']*100:.1f} % | {r['loglog_slope_late']:.3f} "
            f"| {r['kT_rel_error']*100:+.2f} % | {r['PE_over_NkT']:.3f} "
            f"| {r['D_over_kT']:.3f} | {r['displacement_over_spacing']:.3f} |")

    L.append("\n### Table 2 — fits of log₁₀D against log₁₀kT\n")
    L.append("| fit | degree | kT range | r.m.s. residual (dex) "
             "| worst-case error | exponent (if a power law) |")
    L.append("|---|---|---|---|---|---|")
    for k, fit in an["fits"].items():
        ex = f"{fit['coeffs'][0]:.4f}" if fit["degree"] == 1 else "—"
        L.append(f"| `{k}` | {fit['degree']} "
                 f"| {fit['kT_range'][0]:.3g} – {fit['kT_range'][1]:.3g} "
                 f"| {fit['rms_residual_dex']:.4f} "
                 f"| {fit['max_residual_percent']:.1f} % | {ex} |")
    c = an["fits"][an["best_fit"]]["coeffs"]
    L.append(f"\nThe fit used for the inversion is `{an['best_fit']}`:\n")
    L.append("```")
    L.append("log10 D = a3*X^3 + a2*X^2 + a1*X + a0,   X = log10(kT)")
    L.append(f"a3 = {c[0]:+.6f}   a2 = {c[1]:+.6f}   "
             f"a1 = {c[2]:+.6f}   a0 = {c[3]:+.6f}")
    L.append(f"valid for {an['fits'][an['best_fit']]['kT_range'][0]:.3g} "
             f"<= kT <= {an['fits'][an['best_fit']]['kT_range'][1]:.3g}")
    L.append("```")

    L.append("\n### Table 3 — matched temperatures\n")
    L.append("| solvent | $D_{exp}$ (m²/s) | $D$ (sim units) | matched $k_BT$ "
             "| total range | local exponent $n$ | sim. unc. | fit unc. "
             "| exp. unc. | local-power-law cross-check |")
    L.append("|---|---|---|---|---|---|---|---|---|---|")
    for name, m in an["matched"].items():
        if "kT" not in m:
            L.append(f"| {name} | {m['D_exp']:.4g} | {m['D_sim_units']:.4g} "
                     f"| {m['status']} | | | | | | |")
            continue
        lp = an["matched_local_powerlaw"].get(name)
        L.append(
            f"| **{name}** | {m['D_exp']:.4g} | {m['D_sim_units']:.4g} "
            f"| **{m['kT']:.4g}** "
            f"| {m['kT_lo_total']:.3g} – {m['kT_hi_total']:.3g} "
            f"| {m['local_exponent']:.3f} "
            f"| ±{m['rel_unc_simulation']*100:.1f} % "
            f"| ±{m['rel_unc_fit']*100:.1f} % "
            f"| ±{m['rel_unc_experiment']*100:.1f} % "
            f"| {lp['kT']:.4g} |" if lp else "| |")

    L.append("\n### Table 4 — timestep study (1000 time units at every dt)\n")
    L.append("| $k_BT$ | $\\Delta t$ | $D$ | s.e.m. | $D/D(\\Delta t{=}0.01)-1$ "
             "| measured $k_BT$ error |")
    L.append("|---|---|---|---|---|---|")
    for k, rws in sorted(an.get("dt_study", {}).items(),
                         key=lambda kv: -float(kv[0])):
        if not isinstance(rws, list):
            continue
        for r in rws:
            rel = r["rel_to_dt0p01"]
            L.append(f"| {float(k):.4g} | {r['dt']:g} | {r['D']:.5g} "
                     f"| {r['D_sem']/r['D']*100:.2f} % "
                     f"| {100*rel:+.2f} % |" if rel is not None else
                     f"| {float(k):.4g} | {r['dt']:g} | {r['D']:.5g} | | |")
            L[-1] += f" {r['kT_rel_error']*100:+.2f} % |"

    L.append("\n### Table 5 — finite size: Yeh–Hummer 1/L extrapolation\n")
    L.append("| $k_BT$ | $N$ | $L$ | $D$ | s.e.m. |")
    L.append("|---|---|---|---|---|")
    for k, d in sorted(an.get("size_study", {}).items(),
                       key=lambda kv: -float(kv[0])):
        if "rows" not in d:
            continue
        for r in d["rows"]:
            L.append(f"| {float(k):.4g} | {r['N']} | {r['L']:.4f} "
                     f"| {r['D']:.5g} | {r['D_sem']/r['D']*100:.2f} % |")
    L.append("\n| $k_BT$ | $D_\\infty$ | $D(N{=}300)/D_\\infty-1$ "
             "| $\\eta$ from the 1/L slope | $\\eta$ Groot–Warren | fit $R^2$ |")
    L.append("|---|---|---|---|---|---|")
    for k, d in sorted(an.get("size_study", {}).items(),
                       key=lambda kv: -float(kv[0])):
        if "D_infinite" not in d:
            continue
        d300 = [r["D"] for r in d["rows"] if r["N"] == 300]
        rel = (d300[0] / d["D_infinite"] - 1) * 100 if d300 else None
        L.append(f"| {float(k):.4g} | {d['D_infinite']:.5g} "
                 f"| {rel:+.1f} % | {f(d['eta_from_YH'])} "
                 f"| {f(d['eta_groot_warren'])} | {d['fit_r2']:.4f} |")

    L.append("\n### Table 6 — the other three checks\n")
    L.append("| check | $k_BT$ | result |")
    L.append("|---|---|---|")
    for k, d in sorted(an.get("pair_study", {}).items(),
                       key=lambda kv: -float(kv[0])):
        if "relative_difference" not in d:
            continue
        L.append(f"| DPDMorse ($D_0$=0) vs stock HOOMD DPD | {float(k):.4g} "
                 f"| {d['relative_difference']*100:+.2f} % "
                 f"({f(d['difference_in_sigma'],2)}σ) |")
    for k, d in sorted(an.get("long_study", {}).items(),
                       key=lambda kv: -float(kv[0])):
        if not isinstance(d, dict) or d.get("relative_difference") is None:
            continue
        L.append(f"| 10⁶ steps vs 10⁵ steps | {float(k):.4g} "
                 f"| {d['relative_difference']*100:+.2f} % "
                 f"(slope {d['loglog_slope_late']:.3f}, "
                 f"longest lag {d['lag_time_max']:.0f} τ) |")
    for k, d in sorted(an.get("equil_study", {}).items(),
                       key=lambda kv: -float(kv[0])):
        if not isinstance(d, dict) or "relative_difference" not in d:
            continue
        te = d["equil_at_target_kT"]["equil_time"]
        ts = d["equil_at_target_kT"]["tau_struct"]
        L.append(f"| equilibrate at $k_BT$=1 and rescale vs equilibrate at the "
                 f"target for {te:.0f} τ = {te/ts:.0f} $\\tau_{{struct}}$ "
                 f"| {float(k):.4g} | {d['relative_difference']*100:+.2f} % "
                 f"({f(d['difference_in_sigma'],2)}σ) |")

    if "unequilibrated_table" in an:
        L.append("\n### Table 7 — what the inadequate first equilibration did\n")
        L.append("| $k_BT$ | $D$, 200 τ at the target $k_BT$ | slope "
                 "| $D$, correct protocol | slope | error |")
        L.append("|---|---|---|---|---|---|")
        eq = {r["kT"]: r for r in an["table"]}
        for r in an["unequilibrated_table"]:
            g = eq.get(r["kT"])
            if not g:
                continue
            L.append(f"| {r['kT']:.4g} | {r['D']:.5g} "
                     f"| {r['loglog_slope_late']:.3f} | {g['D']:.5g} "
                     f"| {g['loglog_slope_late']:.3f} "
                     f"| {100*(r['D']/g['D']-1):+.1f} % |")

    if vd:
        L.append("\n### Verdict\n")
        L.append(f"**{vd['verdict']}**\n")
        for c in vd["caveats"]:
            L.append(f"- caveat: {c}")
        L.append("\n```json")
        L.append(json.dumps(vd["evidence"], indent=1))
        L.append("```")

    txt = "\n".join(L) + "\n"
    with open(args.out, "w") as fh:
        fh.write(txt)
    print(txt)


if __name__ == "__main__":
    main()
