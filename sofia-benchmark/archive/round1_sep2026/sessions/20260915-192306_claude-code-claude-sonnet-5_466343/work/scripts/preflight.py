import math, json

N = 500
R = 1.0
phi = 0.10
kT = 0.1
D0 = 20.0 * kT
kappa = 30.0
r_cut_surf = 1.0       # surface-to-surface
f_contact = 100.0
dt = 1e-3
buffer = 0.05

V1 = (4./3.)*math.pi*R**3
L = (N*V1/phi)**(1./3.)

r_cut_center = r_cut_surf + 2*R   # center-to-center cutoff used in morse.r_cut
min_image_ok = L > 2*(r_cut_center + buffer)

peak_force = kappa*D0/2.0
ratio = peak_force/f_contact

result = {
    "box_L": L,
    "r_cut_center_to_center": r_cut_center,
    "min_image_ok": bool(min_image_ok),
    "peak_morse_force": peak_force,
    "f_contact": f_contact,
    "peak_force_vs_f_contact_ratio": ratio,
    "dt_ok": dt <= 0.01,
    "verdict": "OK" if (min_image_ok and ratio < 1.0 and dt <= 0.01) else "CHECK"
}
print(json.dumps(result, indent=2))
