"""Gear mesh and fit checks of a drawn design against a making process (steel or FDM print).

Units: mm. Backlash is circular, on the reference circle, per mesh.

A process is a set of surface deviations:
    hole   diameter lost by a printed hole
    od     diameter gained by a printed outer diameter
    flank  outward offset (normal to the surface) of a printed tooth flank, tip and root
Steel parts take ISO 286 codes instead (fits.py).

    mesh(18, 36, 0.8, ds1=0.025, ds2=0.025, process=FDM["typical"])
    -> backlash, tip clearance and a lock flag for that pair
"""

import math

from . import fits, gears, materials

PA = gears.PA

# printed-surface deviations, mm. "hole" follows the published FDM hole errors
# (0.1 normal, Slic3r manual; 0.2-0.3 measured, Prusa forum; 0.26 needed, Processes 2023 doi 10.3390/pr11102810).
# shortcut: od and flank are assumed at about half the hole loss; replace with fit-coupon numbers once measured.
# foot: elephant-foot flare per side on the first layers (shortcut: assumed range, not measured on the P2S).
FDM = {
    "ideal": dict(hole=0.0, od=0.0, flank=0.0, foot=0.0),
    "good": dict(hole=0.10, od=0.05, flank=0.025, foot=0.05),
    "typical": dict(hole=0.20, od=0.10, flank=0.05, foot=0.15),
    "poor": dict(hole=0.30, od=0.20, flank=0.10, foot=0.30),
}

# per-side clearance a printed slide needs (agent-guide/humanoid-cad-gates.md)
SLIDE_GATE = {"PLA": 0.45, "PETG": 0.30}


def mesh(z1, z2, m, internal=False, ds1=0.0, ds2=0.0, a_built=None, ring_shrink=0.0, process=None, pa=PA):
    """Backlash and tip clearance of one pair as made.

    z1 is the pinion (external). z2 is the mate, a ring when internal=True.
    ds1, ds2: circular tooth thinning (ring: space widening) of each gear at the reference circle.
    a_built: centre distance as made (default: theory). ring_shrink: inward radial move of the ring teeth (mm).
    process: dict with 'flank' (FDM) or None for exact geometry.
    Returns a dict; lock is True when backlash or a tip clearance is not positive.
    """
    g1, g2 = gears.dims(z1, m), gears.dims(z2, m, internal=internal)
    a0 = m * (z2 - z1) / 2 if internal else m * (z1 + z2) / 2
    a = a0 if a_built is None else a_built
    # radial approach: how much closer the two tooth sets sit than in theory
    approach = (a - a0 if internal else a0 - a) + (ring_shrink if internal else 0.0)
    flank = (process or {}).get("flank", 0.0)
    j0 = ds1 + ds2
    j = j0 - 2 * approach * math.tan(pa) - 2 * flank / math.cos(pa)
    c0 = 0.25 * m
    c = c0 - approach - 2 * flank  # tip grows by flank, the facing root grows by flank
    return dict(a_theory=a0, a=a, approach=approach, j0=j0, j=j, c0=c0, c=c,
                da1=g1["da"], df1=g1["df"], da2=g2["da"], df2=g2["df"],
                eps=gears.contact_ratio(z1, z2, m, internal=internal), lock=(j <= 0) | (c <= 0))


def iso1328_fr(m, d, grade=8):
    """Radial runout tolerance Fr (mm) of a gear, ISO 1328-2 formula: (0.24 m + 1.0 sqrt(d) + 5.6) um at grade 5,
    times sqrt(2) per grade step. The tooth set's eccentricity is then up to Fr / 2."""
    return (0.24 * m + math.sqrt(d) + 5.6) * 2 ** ((grade - 5) / 2) / 1000


def steel_backlash(z1, z2, m, internal=False, ds1=0.0, ds2=0.0, grade=8, centre_err=0.0, ring_coax=0.0,
                   distortion=0.0, pa=PA):
    """Smallest backlash of a steel pair over its tolerances. Every radial error that can close the mesh is listed:
    half the runout of each gear, centre_err (radius error of the pin or axis position, mm), ring_coax / 2 (ring
    tooth set to its seat), distortion (heat treatment, radial). Thinning tolerances only add backlash, so the
    lower bound is j0 minus 2 tan(pa) times the radial errors. Returns items (mm) and j_min worst case and RSS."""
    items = {f"runout {z1}T / 2": iso1328_fr(m, z1 * m, grade) / 2, f"runout {z2}T / 2": iso1328_fr(m, z2 * m, grade) / 2,
             "centre position": centre_err, "ring coaxiality / 2": ring_coax / 2 if internal else 0.0,
             "heat-treat distortion": distortion}
    j0, k = ds1 + ds2, 2 * math.tan(pa)
    wc = sum(items.values())
    rss = math.sqrt(sum(v * v for v in items.values()))
    return dict(items=items, j0=j0, j_min_wc=j0 - k * wc, j_min_rss=j0 - k * rss, radial_wc=wc, radial_rss=rss)


def hob_reach(r_root, r_shoulder, gap, hob_d):
    """Can a hob of diameter hob_d cut full depth up to a shoulder? The hob axis lies across the gear axis; at full
    depth on the last face its centre is level with that face and r_root + R from the gear axis. Its edge reaches
    the shoulder plane (gap mm beyond the face) at radius r_root + R - sqrt(R^2 - gap^2); the shoulder blocks it
    when that is inside r_shoulder. Returns (ok, largest hob diameter that clears)."""
    def clears(R):
        return gap >= R or r_root + R - math.sqrt(R * R - gap * gap) >= r_shoulder
    R, lo, hi = hob_d / 2, 0.0, 200.0
    for _ in range(60):  # largest radius that clears, by bisection (clearing gets harder as R grows)
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if clears(mid) else (lo, mid)
    return clears(R), 2 * lo


def lock_flank(ds1, ds2):
    """Flank growth (mm per surface) at which a pair with thinning ds1 + ds2 loses all backlash, centres exact."""
    return (ds1 + ds2) * math.cos(PA) / 2


def ring_press_shrink(interf_d, d_od, d_root, d_housing_out, ring="PLA", housing="PLA"):
    """Inward radial move (mm) of a ring's tooth roots when pressed into a bore with interf_d diametral interference.

    The ring is a hollow shaft (inner = root diameter) in a hub (the housing). The teeth add little hoop
    stiffness, so the root circle is a fair inner edge. Returns (pressure MPa, radial move mm).
    """
    if interf_d <= 0:
        return 0.0, 0.0
    mr, mh = materials.get(ring), materials.get(housing)
    p = fits.press_pressure(interf_d * 1000, d_od, d_housing_out, d_root, E_hub=mh["E"], E_shaft=mr["E"],
                            nu_hub=mh["nu"], nu_shaft=mr["nu"])
    a, b = d_root / 2, d_od / 2
    return p, 2 * p * b * b * a / (mr["E"] * (b * b - a * a))


def printed_size(d, kind, printed, process):
    """Size as made: a printed hole shrinks, a printed outer diameter grows, bought or steel stays."""
    if not printed or not process:
        return d
    return d - process["hole"] if kind == "hole" else d + process["od"]


def deviation(d, code=None, band_um=None, hole=True):
    """(low, high) deviation in mm from an ISO 286 code or an explicit (low, high) band in um."""
    if band_um:
        return band_um[0] / 1000, band_um[1] / 1000
    if code:
        lo, hi = fits.hole(d, code) if hole else fits.shaft(d, code)
        return lo / 1000, hi / 1000
    return 0.0, 0.0


HAND_N = 200.0  # shortcut: assumed most one person can push by hand; replace with a measured push if it matters
MU_PRESS = 0.3  # shortcut: assumed friction for plastic on steel or plastic while pressing


def joint(hole_d, shaft_d, hole_printed=True, shaft_printed=True, hole_dev=(0.0, 0.0), shaft_dev=(0.0, 0.0),
          process=None, material="PLA", length=None, hub_od=None, shaft_id=0.0, hole_mat=None, shaft_mat=None,
          hole_bed_entry=False, shaft_bed_leads=False, mu=None):
    """Diametral clearance band (min, max) of a joint as made, and how it assembles.

    A printed side takes the process deviation. A steel or bought side takes its deviation (low, high) in mm,
    from deviation(). With length (engaged, mm) and hub_od (outer diameter of the part with the hole), the worst
    interference is turned into a push force (Lame pressure x area x MU_PRESS).
    feel: 'slides' (per-side clearance at least the material's slide gate; 0 for steel), 'snug' (0 to gate),
    'hand press' (interference, force up to HAND_N), 'press tool' (more). Without length: 'press' / 'hammer'
    by interference only (0.10 mm on the diameter).
    hole_bed_entry / shaft_bed_leads: the printed bed face is where the parts first meet, so the elephant-foot
    flare (process 'foot' per side) narrows the entry only. c_entry is the clearance there; a thin lip that
    has to be pushed past ('lip') is reported apart from the body fit, which sets the force.
    """
    foot = (process or {}).get("foot", 0.0)
    lip = 2 * foot * ((hole_bed_entry and hole_printed) + (shaft_bed_leads and shaft_printed))
    if hole_printed:
        h_lo = h_hi = printed_size(hole_d, "hole", True, process)
    else:
        h_lo, h_hi = hole_d + hole_dev[0], hole_d + hole_dev[1]
    if shaft_printed:
        s_lo = s_hi = printed_size(shaft_d, "od", True, process)
    else:
        s_lo, s_hi = shaft_d + shaft_dev[0], shaft_d + shaft_dev[1]
    c_min, c_max = h_lo - s_hi, h_hi - s_lo
    gate = SLIDE_GATE.get(material, 0.0)
    force = None
    if c_min < 0 and length and hub_od:
        mh, ms = materials.get(hole_mat or material), materials.get(shaft_mat or material)
        p = fits.press_pressure(-c_min * 1000, hole_d, hub_od, shaft_id, E_hub=mh["E"], E_shaft=ms["E"],
                                nu_hub=mh["nu"], nu_shaft=ms["nu"])
        force = p * math.pi * hole_d * length * (mu or MU_PRESS)
    if c_min / 2 >= gate:
        feel = "slides"
    elif c_min >= 0:
        feel = "snug"
    elif force is not None:
        feel = "hand press" if force <= HAND_N else "press tool"
    else:
        feel = "press" if c_min >= -0.10 else "hammer"
    c_entry = c_min - lip
    if lip and c_entry < 0 <= c_min:
        feel += " + entry lip"
    return dict(c_min=c_min, c_max=c_max, c_entry=c_entry, per_side_min=c_min / 2, feel=feel, gate=gate, force=force)


def inspection(z, m, ds=0.0, internal=False):
    """Caliper numbers for a made gear: tip and root diameter, and span Wk (external) or Mi between pins (internal)."""
    g = gears.dims(z, m, internal=internal)
    out = dict(da=g["da"], df=g["df"])
    if internal:
        dp = 1.2 if m < 1 else 1.5
        out.update(pin=dp, Mi=gears.over_pins(z, m, dp, ds=ds, internal=True)["M"])
    else:
        sp = gears.span_wk(z, m, ds=ds)
        out.update(k=sp["k"], Wk=sp["W_allow"])
    return out
