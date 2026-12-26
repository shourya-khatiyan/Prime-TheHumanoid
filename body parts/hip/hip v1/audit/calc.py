"""Load and torque audit of full_actuator_assembly.step (hip, 2-stage cycloid).

Every number in ../actuator_specs.md under "Torque capacity" comes from here.
Run with any Python 3 + numpy:  python calc.py > calc.txt

Units: N, mm, MPa, N*mm unless the name says otherwise.
Load sharing between the two discs of a stage: 55 / 45 (manufacturing error).
Pin and bearing loads use the standard cycloid distribution
(Blagojevic et al., Strojniski vestnik 57 (2011)): ring-pin force
proportional to its lever arm, output-pin force F = 4 T sin(phi) / (n R).
"""
import math
import numpy as np

SHARE = 0.55            # fraction of stage torque on the worse disc
E_ST, NU_ST = 210e3, 0.30
E_PLA, NU_PLA = 3.5e3, 0.36

# ---- geometry read from the STEP (see measurements table) ----
S2 = dict(name="Stage 2 (output)", e=1.0, Zp=26, Rp=50.0, rp=2.5,
          Nw=8, Rw=42.0, d_pin=3.5, d_hole=5.5, L=8.0,
          arm_far=14.5,      # pin root (Z -1, face of 41) to mid of far disc 36 (Z 13.5)
          brg_C=6.4e3, brg_C0=7.4e3)   # 65x75x6: no catalogue part, ISO 281 estimate (3 mm balls, Z 56)
S1 = dict(name="Stage 1 (input)", e=2/3, Zp=11, Rp=20.0, rp=5/3,
          Nw=6, Rw=37/3, d_pin=8/3, d_hole=16/3, L=4.5, d_roller=4.0,
          arm_far=8.8,       # pin root (Z -0.5, face of 111) to mid of far disc 52 (Z 8.3)
          brg_C=2.7e3, brg_C0=3.6e3)   # 16 x needle 1.6 x 4 on the 12 mm lobe: ISO 281 estimate

ETA1, ETA2 = 0.85, 0.80          # bare sliding pins in stage 2, rollers on stage-1 output pins
KT = 0.0919                       # N*m/A, LA8308 KV90 (body parts/measurements/eaglepower-la8308.md)
I_PEAK_SET, I_PEAK_HW = 20.0, 40.0
T_CONT_MOTOR = 0.85               # N*m, mid of the project's 0.70-0.99 thermal estimate
KV = 90.0


def estar(E1, n1, E2, n2):
    return 1.0 / ((1 - n1**2) / E1 + (1 - n2**2) / E2)


def hertz_line(F, L, R1, R2, Es):
    """Peak line-contact pressure. R2 < 0 for a concave surface."""
    return math.sqrt(F * Es * (1 / R1 + 1 / R2) / (math.pi * L))


def per_Nm(st):
    """Loads per 1 N*m on ONE disc."""
    e, Zp, Rp = st["e"], st["Zp"], st["Rp"]
    K1 = e * Zp / Rp
    phi = 2 * np.pi * np.arange(Zp) / Zp
    lever = K1 * Rp * np.sin(phi) / np.sqrt(1 + K1**2 - 2 * K1 * np.cos(phi))
    lever = np.clip(lever, 0, None)
    f_ring_max = 1000.0 * K1 * Rp / np.sum(lever**2)
    f_out_max = 4 * 1000.0 / (st["Nw"] * st["Rw"])
    # eccentric bearing load ~ resultant of ring and output pin forces
    f_brg = 1.76 * 1000.0 / (e * Zp)
    return K1, f_ring_max, f_out_max, f_brg


def pin_bending(F, arm, d):
    return 32 * F * arm / (math.pi * d**3)


def limits(st, stage_torque_per_out):
    """Return {element: (peak N*m at output, rated N*m at output)}."""
    K1, fr, fo, fb = per_Nm(st)
    k = SHARE * stage_torque_per_out          # disc torque per 1 N*m at the actuator output
    Fr, Fo, Fb = fr * k, fo * k, fb * k       # N per output N*m
    es = estar(E_ST, NU_ST, E_ST, NU_ST)
    out = {}
    # output pin bending, cantilevered from its root plate
    s = pin_bending(Fo, st["arm_far"], st["d_pin"])
    out["output pin bending"] = (1200 / s, 500 / s, f"{s:.2f} MPa per N*m")
    # output pin in disc hole (steel/steel)
    p1 = hertz_line(Fo, st["L"], st.get("d_roller", st["d_pin"]) / 2, -st["d_hole"] / 2, es)
    out["output pin contact"] = ((2500 / p1) ** 2, (1500 / p1) ** 2, f"{p1:.0f} MPa at 1 N*m")
    # ring pin on disc lobe (lobe taken flat: conservative between convex/concave)
    p2 = hertz_line(Fr, st["L"], st["rp"], 1e9, es)
    out["ring pin contact"] = ((2500 / p2) ** 2, (1500 / p2) ** 2, f"{p2:.0f} MPa at 1 N*m")
    # eccentric bearing: static C0, and life
    out["eccentric bearing"] = (st["brg_C0"] / Fb, None, f"{Fb:.2f} N per N*m")
    return dict(K1=K1, Fr=Fr, Fo=Fo, Fb=Fb, lim=out)


def main():
    i1, i2 = S1["Zp"] - 1, S2["Zp"] - 1
    ratio = i1 * i2
    eta = ETA1 * ETA2
    print("== Ratio and motor ==")
    print(f"stage 1 {i1}:1 (11 pins, 10 lobes, ring fixed), stage 2 {i2}:1 (26 pins, 25 lobes, ring fixed)")
    print(f"total {ratio}:1, output turns the same way as the motor; efficiency assumed {ETA1}x{ETA2} = {eta:.2f}")
    for v in (24, 48):
        n = KV * v
        print(f"  {v} V: motor no-load {n:.0f} rpm -> output {n/ratio:.1f} rpm = {n/ratio*2*math.pi/60:.2f} rad/s")
    for lab, tm in (("continuous", T_CONT_MOTOR), ("peak 20 A", KT * I_PEAK_SET), ("peak 40 A", KT * I_PEAK_HW)):
        print(f"  motor {lab}: {tm:.2f} N*m -> output {tm*ratio*eta:.0f} N*m")

    # torque each stage sees per 1 N*m at the output
    t2 = 1.0
    t1 = 1.0 / (i2 * ETA2)
    print("\n== Element limits (N*m at the actuator output, steel parts) ==")
    rows = []
    for st, tper in ((S2, t2), (S1, t1)):
        r = limits(st, tper)
        print(f"{st['name']}: K1 {r['K1']:.3f}; per output N*m: ring pin {r['Fr']:.2f} N, "
              f"output pin {r['Fo']:.2f} N, eccentric bearing {r['Fb']:.2f} N")
        for k, (pk, rt, note) in r["lim"].items():
            rows.append((st["name"], k, pk, rt))
            print(f"   {k:22s} peak {pk:8.0f}   rated {('%.0f' % rt) if rt else '   -':>6}   ({note})")

    # eccentric bearing life at a hip duty: 20 rpm mean output, 5000 h
    n_out = 20.0
    for st, tper in ((S2, t2), (S1, t1)):
        _, _, _, fb = per_Nm(st)
        Fb = fb * SHARE * tper
        if st is S1:   # needle cage: crank vs disc turns at input speed x 11/10
            rev = 5000 * 60 * n_out * ratio * (i1 + 1) / i1
            P = st["brg_C"] / (rev / 1e6) ** (3 / 10)   # roller exponent 10/3
        else:          # ball bearing: cam vs disc turns at output speed x 26
            rev = 5000 * 60 * n_out * (i2 + 1)
            P = st["brg_C"] / (rev / 1e6) ** (1 / 3)
        print(f"   {st['name']} eccentric bearing, 5000 h at {n_out:.0f} rpm out: rated {P/Fb:.0f} N*m")

    # stage-1 crank bearings 688-2Z, 8 x 16 x 5 (Schaeffler C0r 590 N)
    _, _, _, fb1 = per_Nm(S1)
    F688 = fb1 * SHARE * t1 * 5.8 / 16.2 * 2   # couple of the two lobes over the 16.2 bearing span
    print(f"   688 crank bearing: {F688:.2f} N per output N*m -> static limit {590/F688:.0f} N*m")

    # PLA prototype: steel pins on PLA discs
    es_pla = estar(E_ST, NU_ST, E_PLA, NU_PLA)
    print("\n== PLA prototype (PLA discs/housing, steel pins) ==")
    for st, tper in ((S2, t2), (S1, t1)):
        _, fr, fo, _ = per_Nm(st)
        Fo = fo * SHARE * tper
        Fr = fr * SHARE * tper
        p_o = hertz_line(Fo, st["L"], st.get("d_roller", st["d_pin"]) / 2, -st["d_hole"] / 2, es_pla)
        p_r = hertz_line(Fr, st["L"], st["rp"], 1e9, es_pla)
        # PLA: ~60 MPa compressive yield, 25 MPa for repeated contact
        print(f"   {st['name']}: output-pin contact peak {(60/p_o)**2:.0f} / rated {(25/p_o)**2:.0f} N*m; "
              f"ring-pin contact peak {(60/p_r)**2:.0f} / rated {(25/p_r)**2:.0f} N*m")

    # disc ligaments
    print("\n== Disc walls ==")
    for st, bore, root in ((S2, 75.0, 46.5), (S1, 16.0, 17.667)):
        h_in = st["Rw"] - st["d_hole"] / 2 - bore / 2
        h_out = root - (st["Rw"] + st["d_hole"] / 2)
        print(f"   {st['name']}: hole-to-bore wall {h_in:.2f} mm, hole-to-tooth-root wall {h_out:.2f} mm")

    # reflected inertia
    J_rotor = 0.150 * 0.043**2   # kg m^2: ~150 g of rotor bell at r 43 mm (estimate)
    for i in (ratio, i2, 36):
        print(f"   reflected rotor inertia at {i}:1 = {J_rotor*i*i:.3f} kg m^2")


if __name__ == "__main__":
    main()
