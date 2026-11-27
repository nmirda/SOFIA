#!/usr/bin/env python
"""Collect the per-file extras the reports need (per-type T, bond width, frame-0
virial channels, pressure scatter, colloid rms displacement) into one file.
Reads only the previous session's measurement JSONs; recomputes nothing."""
import json
from statistics import pstdev

SRC = "/projects/props/Narges/agent-benchmark/sessions/20261001-155732_claude-code-claude-opus-5_fe5148/work/outputs"

td = json.load(open(f"{SRC}/tempdetail.json"))
bw = json.load(open(f"{SRC}/bondwidth.json"))
vi = json.load(open(f"{SRC}/virialind.json"))
dd = json.load(open(f"{SRC}/deepdive.json"))["colloid_displacement"]

out = {}
for n in range(1, 12):
    k = str(n)
    d = json.load(open(f"{SRC}/file-{n}.json"))
    out[k] = dict(
        T_A_lateQ=td[k]["T_A_lateQ"], T_B_lateQ=td[k]["T_B_lateQ"],
        ratio_lateQ=td[k]["ratio_lateQ"], violation=td[k]["violation_sustained"],
        T_B_first=td[k]["T_B_first"], T_B_max=td[k]["T_B_max"],
        T_B_argmax_frame=td[k]["T_B_argmax_frame"],
        n_bonds_per_frame=bw[k].get("n_bonds_per_frame"),
        bond_peak_r=bw[k].get("peak_r"), bond_fwhm=bw[k].get("fwhm"),
        bond_p05=bw[k].get("p05"), bond_p95=bw[k].get("p95"),
        D0_estimate=bw[k].get("D0_estimate"),
        vi0=vi[k]["virial_ind"][0],
        vi_lateQ=vi[k]["late_quarter_mean"],
        P_trace_lateQ=vi[k]["P_trace_over_3_lateQ"],
        P_sd=pstdev(d["thermo"]["pressure"]["series"]),
        PE_sd=pstdev(d["thermo"]["potential_energy"]["series"]),
        rms_disp_com_removed=dd[k]["rms_disp_com_removed"],
        rms_disp=dd[k]["rms_disp_in_R"],
        Z_by_cutoff=dd[k]["Z_by_cutoff"],
        frac_moved_gt_1R=dd[k]["frac_moved_gt_1R"],
    )
json.dump(out, open("outputs/extras.json", "w"), indent=1)
print("wrote outputs/extras.json for", len(out), "files")
