"""Build the VAYN shoulder actuator Rev 1.7.

Rev 1.7 = Rev 1.6 made for a first metal build (print-feedback review, 2026-12-19):
- every machined steel part is EN8 / C45, no heat treatment (a fit-and-motion build, about 5 N*m continuous).
- backlash 0.08 mm per mesh (0.04 thinning per gear): the grade-8 tolerance stack keeps it positive.
- cartridge spigot d89 -> d88, so the 8 housing M3 threads keep 1.0 mm of wall to the bore (was 0.5).
- ring-1 is held by 2 radial d3 dowels through the housing wall, drilled with the ring fitted.
  The axial dowel holes (1.25 mm from the tooth roots) and the 41.5 mm deep slots are gone.
- sun-1 bolts with 4 x M3 on d31 (rev 1.4 pattern). The holes are transfer-drilled from the motor at fitting.

Motion: the motor rotor turns sun-1, sun-1 drives three planet-1 gears that
roll in the fixed ring-1 and turn carrier-1, carrier-1 carries sun-2, sun-2
drives three planet-2 gears in the fixed ring-2, and carrier-2 is the arm
flange. Load path to the torso: carrier-2 -> two 61813 -> cartridge ->
housing -> 8 radial M3 -> rear plate -> torso screws.

Rev 1.6 = Rev 1.5 plus three gearbox changes (v1-end-to-end-review.md 4.1, 4.3, 5.1):
- sun-1 bolts to the measured rotor pattern, 4 x M2 on d38. Its flange is d45 and the
  partition labyrinth is d46. The carrier-1 rear washer moves out to d55/47.
- ring-2 is its own d85 ring in the cartridge's straight d85 bore, held by two radial
  d3 dowels that the housing bore captures. The cartridge is no longer heat-treated.
- each planet pin is pressed (R7) into the rear carrier half only. The front half holes
  are H7 slip and go through, so the pins are shear keys between the halves.

Rev 1.5 changed only the rear end of Rev 1.4 (body parts/shoulder/shoulder rev1.4):
- the glued Ø10 cover is gone. The magnet sits on the hex face. Its size is
  not measured; Meukron kits ship Ø6 or Ø8 diametric, and AS5047P boards use
  2.5 mm thick magnets. The envelope here is Ø8 x 2.5, the larger of the two.
- the hex stands 6.7 mm past the stator mounting face, re-measured 2026-11-28.
- so the stack behind the mount face is 9.2 mm, not 13.2, and the plate and
  the housing rear end are 4.0 mm shorter. The gearbox is unchanged.
- the printed plate is hollow, its stator screws are reachable from the rear,
  and its plug clears the housing bore by the proven 0.30 mm per side.

Z = 0 is the rear face of the plate rim. Axis = Z, toward the arm.
Units are mm. The motor, PCB and bought bearings are envelopes, not prints.

Bought parts, the size used, where it came from, and the face that mates:
- LA8308: Ø92.0 x 27.5 flat to flat, measured. Mount face on the shim pack.
  Hex 17.3 across flats, 6.7 proud, measured. Magnet Ø8 x 2.5, see above.
- Meukron board 30 x 30 x 1.6, rhombus 24 / 19, measured (thickness assumed).
  Back face on the lid side. Nothing stands out of the back face.
- ISO 7380 M3 button head, dk 5.7, k 1.65 (the M3 pan head is k 2.4 and hit
  the lid in Rev 1.4).
- ISO 10642 M4 x 12, 90 deg head, dk 8.96, k 2.48.

Print material is PETG for every printed part. Bed faces:
- 08 rear plate: motor face down. Pockets open upward.
- 15 housing: front face down.
- every other print piece: as assembled, rear face down.

Run: D:/VAYN-CAD-env/venv/Scripts/python.exe gen_actuator_3mf.py
It writes checks.txt and section.png every run, and actuator.step,
actuator.3mf (+ actuator_plate<N>.3mf) and actuator_print.zip only when the
problems list is empty.
"""

import ctypes
import math
import os
import re
import struct
import zipfile
from itertools import combinations

import lib3mf
import numpy as np
from manifold3d import CrossSection, Manifold, OpType

REV = "1.7"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "actuator.3mf")
BED = 246.0  # bambu p2s 256 mm, 5 mm kept clear each side (gen_stand.py)
PETG = 1.27  # g/cm3 (gen_stand_lite.py)
CLEAR = 0.30  # mm per side, proven petg plug in a pocket (gen_stand.py)
WALL_MIN = 1.35  # three 0.45 perimeters, a load wall

# rear stack, plate coordinates (z = 0 is the plate rim rear face)
LID_T = 2.0
PCB_Z0, PCB_T = 2.5, 1.6  # the 0.5 behind the board holds the button heads
CHIP_T = 1.1  # as5047p tssop-14
AIR = 1.0  # chip top to magnet face at the 1.0 shim. as5047p wants 0.5 to 3
MAG_D, MAG_T = 8.0, 2.5  # meukron kit is d6 or d8. thickness from other as5047p kits
MAG_BORE_R = 5.5  # d11 over d8: 1.5 radial, 2.5 for a d6
HEX_AF, HEX_STAND = 17.3, 6.7  # measured
HEX_BORE_R = 10.55  # d21.1 over the 20.1 corners
SHIM_T, SHIM_MIN = 1.0, 0.5  # fitted pack 0.5 to 1.5
Z_IC = PCB_Z0 + PCB_T + CHIP_T  # 5.2
Z_MAG = Z_IC + AIR  # 6.2, magnet face
Z_HEX = Z_MAG + MAG_T  # 8.7, hex face
Z_MOUNT = Z_HEX + HEX_STAND  # 15.4, stator mounting face
Z_FACE = Z_MOUNT - SHIM_T  # 14.4, plate motor face
Z_FACE_V14 = 18.4
# hex-bore roof: the hex face on the thinnest shim, minus 0.35 of air
Z_HEX_ROOF = Z_HEX - (SHIM_T - SHIM_MIN) - 0.35  # 7.85

# hollow plate
PLUG_R = 47.25 - CLEAR  # printed plug in the d94.5 housing bore
WALL_T = 3.0
FLOOR_T = 2.4  # motor face floor, on the bed
HUB_R = 14.0  # 3.45 of wall around the hex bore
SEAT_RO, SEAT_RI = 30.05, 27.5  # wall the lid seats on
RIB_T = 4.0
STATOR_CB_R = 4.7  # d9.4 counterbore, the iso 10642 m4 head is d8.96 max
STATOR_HEAD_Z = 8.0
STATOR_BOSS_R = 6.6
TORSO_R, TORSO_INSERT_R, TORSO_BOSS_R = 38.0, 2.8, 5.0  # m4 heat-set insert, hole d5.6
TORSO_INSERT_DEPTH = 9.0
PCB_TAP_R, PCB_TAP_Z1 = 1.25, 7.7  # m3 tap drill, 0.2 past the m3 x 5 tip at 7.5
LID_PILOT_R = 0.85  # m2 into petg
# gearbox, rev 1.6
ROTOR_R, ROTOR_M = 15.5, 3.0  # rev 1.4 pattern, 4 x m3 on d31; the user reads about d30.5. transfer-drilled at fitting
SUN1_FLANGE_R = 22.5  # d45: 1.5 of steel outside the d4 m2 head on r 19
LAB_R = SUN1_FLANGE_R + 0.5  # partition bore d46 h8, 0.5 radial labyrinth as before
W20_RO, W20_RI = 27.5, 23.5  # carrier-1 rear thrust washer d55/47, clears the d46 bore
RING2_DOWEL_ANG, RING2_DOWEL_D = (22.5, 202.5), 3.0  # radial, between the cartridge screws
RING2_DOWEL_DEPTH = 3.6  # into the ring rim (root at r 37.25): a 5 mm dowel ends 0.1 inside the d88 spigot
RING_OD_R = 42.5
SPIGOT_R = 44.0  # cartridge spigot d88 g6 in the housing: 1.0 mm of wall to the m3 threads on r 46.5
RING1_DOWEL_ANG, RING1_DOWEL_R = (45.0, 225.0), (39.5, 47.5)  # radial d3 x 8: 3 into the ring rim, 5 in the housing wall
RING1_Z = (42.5 + 57.85) / 2  # ring-1 mid-width, gearbox coordinates (before the dz shift)
STEEL = "C45 (EN8)"  # every machined steel part of the first metal build
# assembly fixes (rev 1.6, 2026-12-02). the flags exist so a negative test can switch a fix off.
COVER_ACCESS_HOLES = True  # 8 x d6.2 in the cover over the cartridge screws
COVER_ACCESS_D = 6.2
PLATE_STATOR_POSITIONS = 8  # stator holes in the plate and shims: 8 = the motor can sit every 45 deg
LEAD_ARC = (145.0, 215.0)  # arc lead slot, deg. None = the old 15 mm slot at 180
LEAD_ARC_R = (26.1, 32.0)  # inside the torso bosses (r 33), outside the stator counterbores (r 24.7)
LEAD_COVER_W = 11.0  # measured lead cover 11 x 5, 30 from the axis
RING2_CHAMFER = (36.2, 35.0)  # tooth-end chamfer on ring-2: radius at the face -> tip radius, 45 deg
BRG_D1, BRG_D1_OUTER = 71.4, 80.3  # skf 61813: inner-ring land d1, outer-ring land D2
PA = math.radians(20.0)
BACKLASH_HALF = 0.04  # circular thinning per gear at pitch (0.08 per mesh): grade-8 stack stays positive

# material name -> (display colour, density g/cm3)
MATERIALS = {
    "6082-T6": ("#B8BEC6", 2.70),
    "6061-T6": ("#C9CED4", 2.70),  # elbow and arm still use this key
    "20MnCr5": ("#8A6F4E", 7.85),
    "C45 (EN8)": ("#7A7F85", 7.85),
    "Spring steel": ("#4F6D7A", 7.80),
    "52100 bearing steel": ("#9AA3AD", 7.81),
    "Steel 12.9 fastener": ("#2B2B2B", 7.85),
    "Bearing (purchased)": ("#D9B54A", 7.80),
    "Motor envelope": ("#5B7DB1", 0.0),
    "Electronics": ("#2E8B57", 0.0),
    "PETG": ("#C4A574", PETG),
    "NdFeB magnet": ("#B03030", 7.50),
}


# ---------------------------------------------------------------- primitives
def segs(r):
    """Return a circle segment count for radius r (same r -> same count)."""
    return max(24, int(math.ceil(2 * math.pi * r / 0.7 / 4)) * 4)


def cyl(r, z0, z1, x=0.0, y=0.0):
    """Solid cylinder of radius r between z0 and z1, centred at (x, y)."""
    return Manifold.cylinder(z1 - z0, r, r, segs(r)).translate((x, y, z0))


def tube(ro, ri, z0, z1):
    """Hollow cylinder (ro outer, ri inner) between z0 and z1."""
    return cyl(ro, z0, z1) - cyl(ri, z0 - 1, z1 + 1)


def box(x0, x1, y0, y1, z0, z1):
    """Axis-aligned box from min/max corners."""
    return Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def hex_prism(across_flats, z0, z1):
    """Regular hex prism. across_flats is the flat-to-flat width."""
    radius = across_flats / math.sqrt(3.0)
    pts = [(radius * math.cos(math.radians(60 * i + 30)),
            radius * math.sin(math.radians(60 * i + 30))) for i in range(6)]
    return Manifold.extrude(CrossSection([pts]), z1 - z0).translate((0, 0, z0))


def polar(r, deg):
    """Return (x, y) for radius r at angle deg."""
    a = math.radians(deg)
    return r * math.cos(a), r * math.sin(a)


def pattern(fn, angles):
    """Union of fn(angle) over all angles."""
    return Manifold.batch_boolean([fn(a) for a in angles], OpType.Add)


def holes(r_pcd, d, z0, z1, angles):
    """Union of axial round holes of diameter d on a pitch circle."""
    return pattern(lambda a: cyl(d / 2, z0, z1, *polar(r_pcd, a)), angles)


def every(n, start=0.0):
    """List of n equally spaced angles starting at start (deg)."""
    return [start + 360.0 * i / n for i in range(n)]


# ---------------------------------------------------------------- gears
def inv(a):
    """Involute function tan(a) - a."""
    return math.tan(a) - a


def tooth_outline(n, m, r_root, r_tip, half_angle_pitch):
    """Closed involute outline of n teeth (tooth centred on +X).

    r_root/r_tip are the inner/outer radii of the outline and
    half_angle_pitch is the half tooth angle at the pitch circle.
    for an internal ring this is the outline of the tooth *spaces*.
    returns an (k, 2) numpy array, counter-clockwise.
    """
    rp = n * m / 2
    rb = rp * math.cos(PA)

    def theta(r):
        # half tooth angle at radius r (radial below the base circle)
        a = math.acos(rb / max(r, rb))
        return max(half_angle_pitch + inv(PA) - inv(a), 0.002)

    pitch = 2 * math.pi / n
    t_root = theta(r_root)
    r_flank0 = max(r_root, rb)
    one = []
    one += [(r_root, a) for a in np.linspace(-pitch / 2, -t_root, 3)]
    one += [(r, -theta(r)) for r in np.linspace(r_flank0, r_tip, 7)[(0 if r_root < rb else 1):]]
    one += [(r_tip, a) for a in np.linspace(-theta(r_tip), theta(r_tip), 4)[1:-1]]
    one += [(r, theta(r)) for r in np.linspace(r_tip, r_flank0, 7)[:(None if r_root < rb else -1)]]
    one += [(r_root, a) for a in np.linspace(t_root, pitch / 2, 3)[:-1]]
    pts = [(r * math.cos(a + i * pitch), r * math.sin(a + i * pitch)) for i in range(n) for r, a in one]
    return np.array(pts)


def ext_gear(n, m, z0, z1, rot_deg=0.0):
    """External spur gear (ISO 53 basic rack, x = 0, thinned for backlash)."""
    rp = n * m / 2
    half = (math.pi * m / 2 - BACKLASH_HALF) / (2 * rp)
    pts = tooth_outline(n, m, rp - 1.25 * m, rp + m, half)
    return Manifold.extrude(CrossSection([pts]), z1 - z0).rotate((0, 0, rot_deg)).translate((0, 0, z0))


def ring_gear(n, m, r_od, z0, z1, rot_deg=0.0):
    """Internal ring gear with outer diameter 2*r_od (space widened for backlash)."""
    rp = n * m / 2
    half = (math.pi * m / 2 + BACKLASH_HALF) / (2 * rp)
    spaces = tooth_outline(n, m, rp - m, rp + 1.25 * m, half)
    cut = Manifold.extrude(CrossSection([spaces]), z1 - z0 + 2).translate((0, 0, z0 - 1))
    return cyl(r_od, z0, z1) - cut.rotate((0, 0, rot_deg))


def planet_rot(phi_deg, ns, np_):
    """Planet self-rotation (deg) so it meshes with a sun whose tooth is on +X."""
    return phi_deg + 180.0 + 180.0 / np_ + phi_deg * ns / np_


# ---------------------------------------------------------------- fasteners
def shcs(x, y, z_face, length, d, direction=1):
    """Socket head cap screw; head sits on z_face, shank goes along direction."""
    hd, hh = 1.67 * d, d
    head = cyl(hd / 2, z_face - direction * hh, z_face, x, y) if direction > 0 else cyl(hd / 2, z_face, z_face + hh, x, y)
    shank = cyl(d / 2, z_face, z_face + direction * length, x, y) if direction > 0 else cyl(d / 2, z_face - length, z_face, x, y)
    return head + shank


def csk(x, y, z_face, length, d, direction=1):
    """90 deg countersunk screw flush with z_face; length is overall."""
    hd, hh = 2 * d, d / 2
    if direction > 0:
        head = Manifold.cylinder(hh, hd / 2, d / 2, segs(hd / 2)).translate((x, y, z_face))
        return head + cyl(d / 2, z_face + hh - 0.01, z_face + length, x, y)
    head = Manifold.cylinder(hh, d / 2, hd / 2, segs(hd / 2)).translate((x, y, z_face - hh))
    return head + cyl(d / 2, z_face - length, z_face - hh + 0.01, x, y)


def csk_hole(x, y, z_face, depth, d, direction=1):
    """Countersunk clearance hole matching csk()."""
    return csk(x, y, z_face - direction * 0.01, depth + 0.02, d + 0.2, direction)


# ---------------------------------------------------------------- bearings
def ball_bearing(d, D, B, z0, d1, D1, nballs, dball, seals=False):
    """Deep-groove ball bearing as inner ring, outer ring, ball set (+ seals)."""
    zc = z0 + B / 2
    rpitch = (d1 + D1) / 4
    groove = Manifold.revolve(CrossSection.circle(dball / 2 + 0.1, 32).translate((rpitch, 0)), segs(rpitch))
    groove = groove.translate((0, 0, zc))
    inner = tube(d1 / 2, d / 2, z0, z0 + B) - groove
    outer = tube(D / 2, D1 / 2, z0, z0 + B) - groove
    ball = Manifold.sphere(dball / 2, 20)
    balls = Manifold.compose([ball.translate((*polar(rpitch, a), zc)) for a in every(nballs)])
    parts = {"inner ring": inner, "outer ring": outer, "ball set": balls}
    if seals:
        parts["seal rear"] = tube(D1 / 2 - 0.15, d1 / 2 + 0.15, z0 + 0.3, z0 + 0.9)
        parts["seal front"] = tube(D1 / 2 - 0.15, d1 / 2 + 0.15, z0 + B - 0.9, z0 + B - 0.3)
    return parts


# ---------------------------------------------------------------- assembly
def build(shim_t=SHIM_T):
    """Return list of (name, material, manifold) for the whole actuator."""
    p = []

    def add(name, mat, solid):
        p.append((name, mat, solid))

    # gear data (spec section 7)
    s1, p1, r1, m1 = 18, 36, 90, 0.8
    s2, p2, r2, m2 = 18, 27, 72, 1.0
    a1 = (s1 + p1) * m1 / 2  # 21.6
    a2 = (s2 + p2) * m2 / 2  # 22.5
    planet_angles = every(3)
    post_angles = every(3, 60)

    # interface patterns (spec section 6 + 12)
    stator_pcd, stator_ang = 20.0, every(4, 45)  # 4 x m4 on pcd 40 (83xx family default)
    rotor_pcd, rotor_ang = ROTOR_R, every(4)  # 4 x m2 on d38, measured
    rear_ang = every(6, 30)  # plate->housing m3 and torso m4
    # meukron board: diagonals 24 mm and 19 mm, not a square on a 34 mm circle. m3.
    enc_holes = ((12.0, 45.0), (12.0, 225.0), (9.5, 135.0), (9.5, 315.0))
    flange_ang, cover_ang = every(8), every(8, 22.5)
    cart_dowel_ang = [11.25, 191.25]
    hall_ang = 270.0

    # motor flat face to flat face is 27.5. hex 6.7 past the mount face, then the bare d8 x 2.5 magnet.
    motor_r, motor_h = 46.0, 27.5
    stub_r, stub_h = 1.45, 8.9
    lead_ang = 180.0  # phase lead exit angle
    z_face = Z_FACE  # 14.4, plate motor face
    z_mount = z_face + shim_t
    z_hub = z_mount + motor_h
    z_hub0 = z_face + SHIM_T + motor_h
    ds = z_hub - z_hub0  # motor + sun-1 offset from nominal
    dz = z_hub0 - 38.5  # gearbox shift against rev 1.3 (rev 1.4 was 8.4)
    plug_r, z_plug, rad_z, rad_ang = 47.25, 2.0, 6.0, every(8, 22.5)  # housing bore, rim seat, radial m3 ring
    z_ic = Z_IC
    floor_z = z_face - FLOOR_T

    def radial(s, a, z):
        """Turn a part drawn along +z from z = -50 into one pointing inward from r 50 at angle a, height z."""
        return s.rotate((0, -90, 0)).translate((0, 0, z)).rotate((0, 0, a))

    # ---- encoder lid, board, chip (unchanged lid)
    lid = cyl(29.9, 0, LID_T) - cyl(16, 0.5, LID_T + 0.1) - box(24, 31, -2, 2, -1, 3)
    lid = lid - box(25.5, 31, -7.5, 7.5, -1, 3).rotate((0, 0, lead_ang))  # notch beside the phase lead slot
    for a in every(4, 45):
        lid = lid - csk_hole(*polar(27, a), 0.0, 2.0, 2.0, 1)
    add("01 Encoder lid 6082-T6 D59.8x2", "6082-T6", lid)
    for i, a in enumerate(every(4, 45)):
        add(f"02.{i + 1} Screw M2x4 CSK lid", "Steel 12.9 fastener", csk(*polar(27, a), 0.0, 4.0, 2.0, 1))
    pcb = box(-15, 15, -15, 15, PCB_Z0, PCB_Z0 + PCB_T)
    for r, a in enc_holes:
        pcb = pcb - cyl(1.7, PCB_Z0 - 0.1, PCB_Z0 + PCB_T + 0.1, *polar(r, a))  # m3 free fit
    add("03 Motor encoder PCB 30x30x1.6 (Meukron)", "Electronics", pcb)
    add("04 AS5047P IC (TSSOP-14 envelope)", "Electronics", box(-2.5, 2.5, -2.2, 2.2, PCB_Z0 + PCB_T, z_ic))
    for i, (r, a) in enumerate(enc_holes):
        x, y = polar(r, a)
        head = cyl(2.85, PCB_Z0 - 1.65, PCB_Z0, x, y)  # iso 7380 m3 button head
        add(f"05.{i + 1} Screw M3x5 button PCB", "Steel 12.9 fastener", head + cyl(1.5, PCB_Z0 - 0.05, PCB_Z0 + 5.0, x, y))

    # ---- rear plate: d100 x 2 rim, d93.9 plug, hollow behind a 2.4 motor-face floor
    plate = cyl(50, 0, z_plug) + cyl(PLUG_R, z_plug - 0.01, z_face)
    plate = plate - tube(PLUG_R - WALL_T, HUB_R, -1, floor_z)  # cells, open to the rear face
    keep = [tube(SEAT_RO, SEAT_RI, 0, floor_z + 0.05)]  # the lid seats on this wall
    rib = lambda a, ri=HUB_R - 1: box(ri, PLUG_R - WALL_T + 1, -RIB_T / 2, RIB_T / 2, 0, floor_z + 0.05).rotate((0, 0, a))
    keep += [rib(a) for a in rad_ang + stator_ang]
    keep += [box(39.5, PLUG_R - WALL_T + 1, -4.5, 4.5, 0, floor_z + 0.05).rotate((0, 0, a)) for a in rad_ang]  # radial m3 pads
    plate_stator_ang = every(PLATE_STATOR_POSITIONS, 0 if PLATE_STATOR_POSITIONS == 8 else 45)
    keep += [cyl(STATOR_BOSS_R, 0, floor_z + 0.05, *polar(stator_pcd, a)) for a in plate_stator_ang]
    keep += [cyl(TORSO_BOSS_R, 0, floor_z + 0.05, *polar(TORSO_R, a)) for a in rear_ang + [120, 300]]
    keep += [rib(a, TORSO_R) for a in rear_ang + [120, 300]]  # web from each torso boss to the wall
    plate = plate + pattern(lambda k: k, keep)
    plate = plate - cyl(SEAT_RO, -1, LID_T)  # lid recess
    plate = plate - box(-15.3, 15.3, -15.3, 15.3, 1.9, 6.3)  # board pocket
    for r, a in enc_holes:
        x, y = polar(r, a)
        plate = plate + cyl(3.5, PCB_Z0 + PCB_T, 6.45, x, y) - cyl(PCB_TAP_R, 4.0, PCB_TAP_Z1, x, y)  # m3 bosses, tapped
    plate = plate - cyl(MAG_BORE_R, 6.0, Z_HEX_ROOF + 0.05) - cyl(HEX_BORE_R, Z_HEX_ROOF, z_face + 0.1)
    plate = plate - holes(27, 2 * LID_PILOT_R, 1.9, 6.0, every(4, 45))  # lid m2 pilot
    plate = plate - holes(TORSO_R, 2 * TORSO_INSERT_R, -1, TORSO_INSERT_DEPTH, rear_ang)  # torso m4 heat-set
    plate = plate - holes(TORSO_R, 4.0, -1, 6.0, [120, 300])  # torso dowels
    plate = plate - pattern(lambda a: radial(cyl(1.25, -PLUG_R - 1, -41.25), a, rad_z), rad_ang)  # radial m3 tap drill
    grooves = [box(24, 57, -2, 2, -1, 3.0),  # encoder cable groove
               box(LEAD_ARC_R[0] if LEAD_ARC else 25, 57, -7.5, 7.5, -1, 5).rotate((0, 0, lead_ang))]  # phase lead rear groove, starts at the arc
    if LEAD_ARC:
        a0, a1_ = LEAD_ARC
        half = lambda a: box(-100, 100, 0, 100, -2, z_face + 0.3).rotate((0, 0, a))  # angles a .. a + 180
        lead_cut = tube(LEAD_ARC_R[1], LEAD_ARC_R[0], -1, z_face + 0.2) ^ half(a0) ^ half(a1_ - 180)
    else:
        lead_cut = box(25, 39, -7.5, 7.5, -1, z_face + 0.2).rotate((0, 0, lead_ang))
    plate = plate - grooves[0] - grooves[1] - lead_cut
    seat_h = STATOR_CB_R - 2.25  # 90 deg seat from the counterbore down to the m4 clearance
    for a in plate_stator_ang:
        x, y = polar(stator_pcd, a)
        plate = plate - cyl(STATOR_CB_R, -1, STATOR_HEAD_Z + 0.01, x, y)
        plate = plate - Manifold.cylinder(seat_h, STATOR_CB_R, 2.25, segs(STATOR_CB_R)).translate((x, y, STATOR_HEAD_Z))
        plate = plate - cyl(2.25, STATOR_HEAD_Z, z_face + 0.1, x, y)
    add("08 Rear mount plate PETG print (D100 rim + D93.9 plug, hollow)", "PETG", plate)
    for i, a in enumerate(rad_ang):
        add(f"09.{i + 1} Screw M3x8 CSK radial housing->plate", "Steel 12.9 fastener", radial(csk(0, 0, -50, 8.0, 3.0, 1), a, rad_z))
    head_z = STATOR_HEAD_Z + (STATOR_CB_R - 4.48)  # where the d8.96 head meets the 90 deg seat
    for i, a in enumerate(stator_ang):
        x, y = polar(stator_pcd, a)
        screw = Manifold.cylinder(2.48, 4.48, 2.0, segs(4.48)).translate((x, y, head_z)) + cyl(2.0, head_z + 2.47, head_z + 12.0, x, y)
        add(f"11.{i + 1} Screw M4x12 CSK stator", "Steel 12.9 fastener", screw)
    shim = tube(25, HEX_BORE_R, z_face, z_mount) - holes(stator_pcd, 4.5, z_face - 0.1, z_mount + 0.1, plate_stator_ang)
    add(f"48 Motor shim pack {shim_t:.2f} D50/D21.1", "Spring steel", shim)

    # ---- motor envelope (mount face z_mount, hub face z_hub)
    stator = cyl(motor_r, z_mount, z_mount + 3) + cyl(43, z_mount + 3, z_hub - 4.5)
    stator = stator - holes(stator_pcd, 4.0, z_mount - 0.1, z_mount + 6, stator_ang)
    add("12 LA8308 stator + base (envelope, measured)", "Motor envelope", stator)
    bell = tube(motor_r, 44.5, z_mount + 3.5, z_hub - 4) + cyl(motor_r, z_hub - 4, z_hub) - holes(rotor_pcd, ROTOR_M, z_hub - 4.1, z_hub + 0.1, rotor_ang)
    bell = bell + cyl(stub_r, z_hub - 0.1, z_hub + stub_h)
    z_hexface = z_mount - HEX_STAND
    bell = bell + hex_prism(HEX_AF, z_hexface, z_mount) + cyl(MAG_D / 2, z_hexface - MAG_T, z_hexface + 0.05)
    add("13 LA8308 rotor bell + hex cap + D8x2.5 magnet", "Motor envelope", bell)
    add("14 LA8308 shaft D6", "52100 bearing steel", cyl(3, z_mount + 3, z_hub - 4))

    # ---- housing (Z 2-84+dz): d100 tube, d94.5 bore open at the rear over the plate plug
    zp = z_hub0 + 1.5  # partition rear face: 1.5 axial gap to the rotor hub face
    h = cyl(50, z_plug, 84 + dz) - cyl(plug_r, z_plug - 1, zp) - cyl(LAB_R, zp - 1, 43 + dz)
    h = h - cyl(42.5, 42.5 + dz, 59.7 + dz) - cyl(SPIGOT_R, 59.7 + dz, 84.1 + dz)
    h = h - pattern(lambda a: box(44, 51, -1.5, 1.5, 19 + z_face - Z_FACE_V14, 39 + z_face - Z_FACE_V14).rotate((0, 0, a)), every(12, 15))
    # csk centres 0.1 forward of the plate threads so tightening draws the housing onto the plate rim
    h = h - pattern(lambda a: radial(csk_hole(0, 0, -50, 2.8, 3.0, 1), a, rad_z + 0.1), rad_ang) - grooves[0] - grooves[1]
    h = h - pattern(lambda a: radial(cyl(1.5, -50.1, -RING1_DOWEL_R[0]), a, RING1_Z + dz), list(RING1_DOWEL_ANG))  # ring-1 radial dowels, reamed with the ring
    h = h - holes(46.5, 3.0, 76.0 + dz, 84.1 + dz, flange_ang)  # cartridge flange m3 tapped
    h = h - pattern(lambda a: box(SPIGOT_R - 0.1, 49.5, -2.0, 2.0, 79.5 + dz, 84.1 + dz).rotate((0, 0, a)), cart_dowel_ang)
    add("15 Housing one-piece 6082-T6", "6082-T6", h)

    # gearbox parts below are drawn at their rev 1.3 z and moved forward by dz as one block
    n_gear = len(p)

    # ---- stage 1 (6:1, m0.8)
    ring1 = ring_gear(r1, m1, 42.5, 42.5, 57.85, 180.0 / r1) - pattern(lambda a: radial(cyl(1.5, -50.1, -RING1_DOWEL_R[0]), a, RING1_Z), list(RING1_DOWEL_ANG))
    add("16 Ring-1 90T m0.8 (C45)", STEEL, ring1)
    for i, a in enumerate(RING1_DOWEL_ANG):
        add(f"17.{i + 1} Dowel D3x8 ring-1 radial", "52100 bearing steel",
            radial(cyl(1.5, -RING1_DOWEL_R[1], -RING1_DOWEL_R[0]), a, RING1_Z))
    sun1 = cyl(SUN1_FLANGE_R, 38.5, 41.5) + cyl(6, 41.4, 46.4) + ext_gear(s1, m1, 46.3, 56.7)
    sun1 = sun1 - cyl(9, 38.4, 39.0) - cyl(1.75, 38.4, 38.5 + stub_h + 1.6)  # hub-disc relief + bore over the shaft stub
    for a in rotor_ang:
        sun1 = sun1 - csk_hole(*polar(rotor_pcd, a), 41.5, 3.0, ROTOR_M, -1)
    add("18 Sun-1 18T m0.8 flanged pinion D45, 4xM3 on D31 (C45)", STEEL, sun1.translate((0, 0, ds)))
    for i, a in enumerate(rotor_ang):
        add(f"19.{i + 1} Screw M3x6 CSK ISO 10642 sun-1->rotor", "Steel 12.9 fastener", csk(*polar(rotor_pcd, a), 41.5 + ds, 6.0, ROTOR_M, -1))
    add("20 Thrust washer C1 rear D55/47x0.3", "52100 bearing steel", tube(W20_RO, W20_RI, 42.5, 42.8))
    c1r = cyl(30, 43, 46) + pattern(lambda a: cyl(5, 45.9, 57.0, *polar(22, a)), post_angles)
    c1r = c1r - cyl(9, 42, 47) - holes(a1, 8.0, 42.9, 46.1, planet_angles) - holes(22, 3.0, 49.0, 57.1, post_angles)
    add("21 Carrier-1 rear plate + posts (C45)", STEEL, c1r)
    c1f = cyl(30, 57, 60) + cyl(7, 59.9, 71.1) + ext_gear(s2, m2, 71.0, 81.0)
    c1f = c1f - holes(a1, 8.0, 56.9, 60.1, planet_angles) - cyl(9.5, 56.9, 58.2)  # recess: 1.5 axial gap over the sun-1 tips
    for a in post_angles:
        c1f = c1f - csk_hole(*polar(22, a), 60.0, 3.0, 3.0, -1)
    add("22 Carrier-1 front plate + Sun-2 18T m1 (C45)", STEEL, c1f)
    for i, a in enumerate(post_angles):
        add(f"23.{i + 1} Screw M3x10 CSK carrier-1", "Steel 12.9 fastener", csk(*polar(22, a), 60.0, 10.0, 3.0, -1))
    for i, phi in enumerate(planet_angles):
        x, y = polar(a1, phi)
        g = (ext_gear(p1, m1, 46.5, 56.5, planet_rot(phi, s1, p1)) - cyl(6, 46, 57)).translate((x, y, 0))
        add(f"24.{i + 1} Planet-1 36T m0.8 (C45)", STEEL, g)
        add(f"25.{i + 1} HK0810 needle bearing", "Bearing (purchased)", tube(6, 4, 46.5, 56.5).translate((x, y, 0)))
        add(f"26.{i + 1} Planet pin-1 D8x17 h6 52100", "52100 bearing steel", cyl(4, 43.0, 60.0, x, y))
        add(f"27.{i + 1} Thrust washer D14/8.2x0.3 rear", "52100 bearing steel", (tube(7, 4.1, 46.2, 46.5)).translate((x, y, 0)))
        add(f"28.{i + 1} Thrust washer D14/8.2x0.3 front", "52100 bearing steel", (tube(7, 4.1, 56.5, 56.8)).translate((x, y, 0)))

    # ---- preload spring, output bearings, cartridge + stage 2 (5:1, m1)
    wave = tube(42.4, 36.58, 0, 0.76).warp(lambda v: (v[0], v[1], v[2] + 0.945 * (1 - math.cos(4 * math.atan2(v[1], v[0])))))
    add("29 Wave spring Smalley SSB-0335 (2.65 at nominal geometry)", "Spring steel", wave.translate((0, 0, 57.85)))
    add("30 Thrust washer C1 front D40/24x0.3", "52100 bearing steel", tube(20, 12, 60.2, 60.5))
    brg = dict(d=65, D=85, B=10, d1=BRG_D1, D1=BRG_D1_OUTER, nballs=24, dball=4.6)
    for k, v in ball_bearing(z0=60.5, seals=True, **brg).items():
        add(f"31 Rear 61813-2Z (floating outer ring) {k}", "Bearing (purchased)", v)
    c2r = cyl(32.5, 60.5, 70.5) + pattern(lambda a: cyl(7.5, 70.4, 81.5, *polar(27, a)), post_angles)
    c2r = c2r - cyl(11.5, 60, 71) - holes(a2, 8.0, 64.5, 70.6, planet_angles) - holes(27, 4.0, 73.5, 81.6, post_angles)
    c2r = c2r - holes(a2, 3.0, 60.4, 64.6, planet_angles)  # pin seat shoulder, d3 vent + punch-out
    c2r = c2r - tube(40, 32.5, 60, 70.5) - tube(29.5, 21, 60.4, 63.5)  # inner-ring zone clear + lightening groove
    add("32 Carrier-2 rear half (hub D65 + posts, C45)", STEEL, c2r)
    cart = cyl(SPIGOT_R, 60.0, 84.0) + cyl(50, 84.0, 91.5) - cyl(42.5, 59.9, 91.6)
    ring2_z = (70.8 + 81.2) / 2
    dowel_cut = lambda a: radial(cyl(RING2_DOWEL_D / 2, -SPIGOT_R - 0.1, -RING_OD_R + RING2_DOWEL_DEPTH), a, ring2_z)
    cart = cart - holes(46.5, 3.4, 83.9, 91.6, flange_ang) - holes(46.5, 5.8, 88.3, 91.6, flange_ang)
    cart = cart - holes(46.6, 2.5, 86.5, 91.6, cover_ang) - holes(47, 4.0, 83.9, 88.0, cart_dowel_ang)
    cart = cart - pattern(dowel_cut, list(RING2_DOWEL_ANG))
    add("33 Bearing cartridge, straight D85 bore (C45)", STEEL, cart)
    ring2 = ring_gear(r2, m2, RING_OD_R, 70.8, 81.2) - pattern(dowel_cut, list(RING2_DOWEL_ANG))
    if RING2_CHAMFER:
        rf, rt = RING2_CHAMFER
        ch = rf - rt  # 45 deg: as deep as it is tall
        ring2 = ring2 - Manifold.cylinder(ch + 0.01, rf, rt - 0.01, segs(rf)).translate((0, 0, 70.8 - 0.01))
        ring2 = ring2 - Manifold.cylinder(ch + 0.01, rt - 0.01, rf, segs(rf)).translate((0, 0, 81.2 - ch))
    add("49 Ring-2 72T m1 D85 ring", STEEL, ring2)
    for i, a in enumerate(RING2_DOWEL_ANG):
        add(f"50.{i + 1} Dowel D3x5 ring-2 radial", "52100 bearing steel",
            radial(cyl(RING2_DOWEL_D / 2, -(SPIGOT_R - 0.1), -(SPIGOT_R - 0.1) + 5.0), a, ring2_z))
    for i, a in enumerate(flange_ang):
        add(f"34.{i + 1} Screw M3x10 SHCS cartridge->housing", "Steel 12.9 fastener", shcs(*polar(46.5, a), 88.3, 10.0, 3.0, -1))
    for i, a in enumerate(cart_dowel_ang):
        add(f"35.{i + 1} Dowel D4x8 cartridge anti-rotation", "52100 bearing steel", cyl(2, 80.0, 88.0, *polar(47, a)))
    for i, phi in enumerate(planet_angles):
        x, y = polar(a2, phi)
        g = (ext_gear(p2, m2, 71.0, 81.0, planet_rot(phi, s2, p2)) - cyl(6, 70, 82)).translate((x, y, 0))
        add(f"36.{i + 1} Planet-2 27T m1 (C45)", STEEL, g)
        add(f"37.{i + 1} HK0810 needle bearing", "Bearing (purchased)", tube(6, 4, 71.0, 81.0).translate((x, y, 0)))
        add(f"38.{i + 1} Planet pin-2 D8x23 h6 52100", "52100 bearing steel", cyl(4, 64.5, 87.5, x, y))
        add(f"39.{i + 1} Thrust washer D14/8.2x0.3 rear", "52100 bearing steel", tube(7, 4.1, 70.7, 71.0).translate((x, y, 0)))
        add(f"40.{i + 1} Thrust washer D14/8.2x0.3 front", "52100 bearing steel", tube(7, 4.1, 81.0, 81.3).translate((x, y, 0)))
    for k, v in ball_bearing(z0=81.5, seals=True, **brg).items():
        add(f"41 Front 61813-2RS1 (located outer ring) {k}", "Bearing (purchased)", v)
    c2f = cyl(32.5, 81.5, 92.0) + cyl(39, 92.0, 95.5) - cyl(9, 81.4, 87.5) - cyl(18, 89.0, 95.6) - cyl(20, 93.5, 95.6)
    c2f = c2f - holes(26, 5.0, 87.5, 95.6, every(6, 30))  # m5 tapped in steel
    c2f = c2f - holes(a2, 8.0, 81.4, 95.6, planet_angles) - holes(27, 4.5, 81.4, 95.6, post_angles) - holes(27, 8.0, 91.5, 95.6, post_angles)  # pin holes h7 slip, through
    mag = Manifold.cylinder(2.3, 1.5, 1.5, segs(1.5)).rotate((0, 90, 0)).translate((36.8, 0, 93.75))
    add("42 Carrier-2 front half + output flange D78 (C45)", STEEL, c2f - mag)
    for i, a in enumerate(post_angles):
        add(f"43.{i + 1} Screw M4x16 SHCS carrier-2 halves", "Steel 12.9 fastener", shcs(*polar(27, a), 91.5, 16.0, 4.0, -1))
    add("44 Homing magnet D3x2 radial (in flange rim)", "NdFeB magnet", Manifold.cylinder(2.0, 1.5, 1.5, segs(1.5)).rotate((0, 90, 0)).translate((36.8, 0, 93.75)))

    # ---- front cover / bearing retainer (Z 91.5-94.5)
    cov = tube(50, 40, 91.5, 94.5)
    if COVER_ACCESS_HOLES:
        cov = cov - holes(46.5, COVER_ACCESS_D, 91.4, 94.6, flange_ang)  # reach the cartridge screws with the cover on
    for a in cover_ang:
        cov = cov - csk_hole(*polar(46.6, a), 94.5, 3.0, 2.5, -1)
    hall_pocket = box(39.9, 41.6, -2.0, 2.0, 92.0, 94.6) + box(41.5, 50.1, -0.6, 0.6, 93.3, 94.6)
    add("45 Front cover / bearing retainer 6082-T6", "6082-T6", cov - hall_pocket.rotate((0, 0, hall_ang)))
    add("46 Hall homing sensor DRV5033FA SOT-23 (envelope)", "Electronics", box(40.2, 41.4, -1.45, 1.45, 92.6, 94.2).rotate((0, 0, hall_ang)))
    for i, a in enumerate(cover_ang):
        add(f"47.{i + 1} Screw M2.5x6 CSK cover->cartridge", "Steel 12.9 fastener", csk(*polar(46.6, a), 94.5, 6.0, 2.5, -1))
    p[n_gear:] = [(n, m, s.translate((0, 0, dz))) for n, m, s in p[n_gear:]]
    return p


# ---------------------------------------------------------------- checks
SHOULDER_MESHES = [("18 Sun-1", "24.1 Planet-1"), ("24.1 Planet-1", "16 Ring-1"),
                   ("22 Carrier-1 front", "36.1 Planet-2"), ("36.1 Planet-2", "33 Bearing cartridge"),
                   ("13 LA8308 rotor", "15 Housing"), ("18 Sun-1", "15 Housing"), ("18 Sun-1", "21 Carrier-1 rear"),
                   ("18 Sun-1", "22 Carrier-1 front"), ("13 LA8308 rotor", "08 Rear"),
                   ("04 AS5047P", "13 LA8308")]


def check(parts, meshes=SHOULDER_MESHES, motor_g=336):
    """Print watertight status, min gaps of the named pairs, overlaps between parts and mass totals."""
    bad = [n for n, _, s in parts if s.is_empty() or s.status().name != "NoError" or s.volume() <= 0]
    print(f"objects: {len(parts)}   invalid meshes: {bad or 'none'}")
    named = {n: s for n, _, s in parts}
    for a, b in meshes:
        sa = next(s for n, s in named.items() if n.startswith(a))
        sb = next(s for n, s in named.items() if n.startswith(b))
        print(f"min gap {a} <-> {b}: {sa.min_gap(sb, 3.0):.3f} mm")  # 3.0 = search cap
    boxes = [s.bounding_box() for _, _, s in parts]
    hits = []
    for i, j in combinations(range(len(parts)), 2):
        bi, bj = boxes[i], boxes[j]
        if any(bi[k] >= bj[k + 3] or bj[k] >= bi[k + 3] for k in range(3)):
            continue
        v = (parts[i][2] ^ parts[j][2]).volume()
        if v > 0.05:
            hits.append((v, parts[i][0], parts[j][0]))
    print(f"interferences > 0.05 mm3: {len(hits)}")
    for v, a, b in sorted(hits, reverse=True):
        print(f"  {v:9.2f} mm3  {a}  <->  {b}")
    mass = sum(s.volume() / 1000 * MATERIALS[m][1] for _, m, s in parts)
    print(f"modelled mass (excl. motor/electronics): {mass:.0f} g   + motor {motor_g} g = {mass + motor_g:.0f} g")
    lo = np.min([b[:3] for b in boxes], axis=0)
    hi = np.max([b[3:] for b in boxes], axis=0)
    print(f"envelope: X {lo[0]:.1f}..{hi[0]:.1f}  Y {lo[1]:.1f}..{hi[1]:.1f}  Z {lo[2]:.1f}..{hi[2]:.1f} mm")
    return hits


# ---------------------------------------------------------------- 3mf writer
def mesh_arrays(solid):
    """Return (vertices float32 (n,3), triangles uint32 (m,3)) of a manifold."""
    mesh = solid.to_mesh()
    return np.asarray(mesh.vert_properties, dtype=np.float32)[:, :3], np.asarray(mesh.tri_verts, dtype=np.uint32)


def write_3mf(parts, path, title=f"VAYN Shoulder Actuator Rev {REV}"):
    """Write parts as separate named, coloured mesh objects using lib3mf (reference 3MF writer)."""
    w = lib3mf.get_wrapper()
    model = w.CreateModel()
    model.SetUnit(lib3mf.ModelUnit.MilliMeter)
    model.GetMetaDataGroup().AddMetaData("", "Title", title, "string", False)
    group = model.AddBaseMaterialGroup()
    mat_id = {}
    for name, (hexcol, _) in MATERIALS.items():
        r, g, b = (int(hexcol[i:i + 2], 16) for i in (1, 3, 5))
        mat_id[name] = group.AddMaterial(name, w.RGBAToColor(r, g, b, 255))
    for name, mat, solid in parts:
        v, t = mesh_arrays(solid)
        obj = model.AddMeshObject()
        obj.SetName(name)
        obj.SetGeometry([lib3mf.Position((ctypes.c_float * 3)(*p)) for p in v.tolist()],
                        [lib3mf.Triangle((ctypes.c_uint32 * 3)(*f)) for f in t.tolist()])
        obj.SetObjectLevelProperty(group.GetResourceID(), mat_id[mat])
        model.AddBuildItem(obj, w.GetIdentityTransform())
    model.QueryWriter("3mf").WriteToFile(path)
    print(f"wrote {path} ({os.path.getsize(path) / 1e6:.1f} MB)")


# object numbers printed as stand-ins, gears included. bought parts stay out.
PRINT_PARTS = {1, 8, 15, 16, 18, 21, 22, 24, 32, 33, 36, 42, 45, 49}


def part_no(name):
    """Return the leading object number of a part name."""
    return int(name.split()[0].split(".")[0])


def print_parts(parts):
    """Return the parts to 3d-print: machined stand-ins and gears."""
    return [p for p in parts if part_no(p[0]) in PRINT_PARTS]


def write_stl_zip(parts, path):
    """Write every given part as a binary STL (assembled position) into one zip."""
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, _, solid in parts:
            v, t = mesh_arrays(solid)
            tri = v[t]
            n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
            n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
            rec = np.zeros(len(t), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
            rec["n"], rec["v"] = n, tri
            fname = re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("_") + ".stl"
            z.writestr(fname, b"\0" * 80 + struct.pack("<I", len(t)) + rec.tobytes())
    print(f"wrote {path} ({os.path.getsize(path) / 1e6:.1f} MB)")


# ---------------------------------------------------------------- gate
MOTION = ("motion: the rotor turns sun-1, the planet-1 set rolls in ring-1 and turns carrier-1 and sun-2, "
          "the planet-2 set rolls in ring-2 and turns carrier-2, which is the arm flange. "
          "load: arm -> carrier-2 -> two 61813 -> cartridge -> housing -> 8 radial M3 -> rear plate -> torso")
# pairs allowed to overlap: a screw in the hole it threads into (holes are tap drill), and the motor envelope
THREADED = {("02", "08"), ("05", "08"), ("09", "08"), ("12", "14")}
FLIP = {8, 15}  # print upside down: plate motor face down, housing front face down


def first(parts, prefix):
    """Solid of the first part whose name starts with prefix."""
    return next(s for n, _, s in parts if n.startswith(prefix))


def bbox(solid):
    """(xmin, ymin, zmin, xmax, ymax, zmax)."""
    return solid.bounding_box()


def radius_at(solid, z, outer=True):
    """Largest (outer) or smallest (inner) vertex radius of the section at z."""
    r = [math.hypot(x, y) for poly in solid.slice(z).to_polygons() for x, y in poly]
    return max(r) if outer else min(r)


def pair_clashes(parts):
    """Overlaps above 1 mm3 between parts, except threaded pairs. Returns [(vol, a, b)]."""
    boxes = [bbox(s) for _, _, s in parts]
    out = []
    for i, j in combinations(range(len(parts)), 2):
        bi, bj = boxes[i], boxes[j]
        if any(bi[k] >= bj[k + 3] or bj[k] >= bi[k + 3] for k in range(3)):
            continue
        key = tuple(f"{part_no(parts[k][0]):02d}" for k in (i, j))
        if key in THREADED or key[::-1] in THREADED:
            continue
        v = (parts[i][2] ^ parts[j][2]).volume()
        if v > 1.0:
            out.append((v, parts[i][0], parts[j][0]))
    return sorted(out, reverse=True)


# ---------------------------------------------------------------- assembly
# One row per step, in build order. station: where the step happens (a bench, or "main" in the housing).
# moving: part numbers placed in this step, or the name of a finished bench whose parts move together.
# insert: "+z" comes in from the front and travels toward -z; "-z" comes in from the rear. None: set down.
# screws: (part number, tool direction) tightened at the end of the step.
ASSEMBLY = [
    ("motor", "rear plate on the bench, motor face up", [8], None, []),
    ("motor", "shim pack onto the plate", [48], "+z", []),
    ("motor", "motor onto the shims, lead exit inside the arc slot", [12, 13, 14], "+z", []),
    ("motor", "4 x M4 stator screws from the rear", [11], None, [(11, "-z")]),
    ("motor", "sun-1 onto the rotor hub", [18], "+z", []),
    ("motor", "4 x M2 sun-1 screws from the front", [19], None, [(19, "+z")]),
    ("c1", "carrier-1 rear half on the bench", [21], None, []),
    ("c1", "planet-1 gears with needles and washers", [24, 25, 27, 28], "+z", []),
    ("c1", "planet-1 pins pressed from the front (R7 in the rear half)", [26], "+z", []),
    ("c1", "carrier-1 front half and sun-2 onto the pins (H7)", [22], "+z", []),
    ("c1", "3 x M3 carrier-1 screws", [23], None, [(23, "+z")]),
    ("c2r", "carrier-2 rear half on the bench", [32], None, []),
    ("c2r", "rear 61813 pressed onto the hub from the rear", [31], "-z", []),
    ("c2r", "planet-2 pins pressed from the front (R7, onto the shoulder)", [38], "+z", []),
    ("c2r", "planet-2 gears with needles and washers", [36, 37, 39, 40], "+z", []),
    ("c2f", "carrier-2 front half on the bench, arm face down", [42, 44], None, []),
    ("c2f", "front 61813 pressed onto the hub from the rear", [41], "-z", []),
    ("cart", "cartridge on the bench", [33], None, []),
    ("cart", "cartridge dowels pressed from the rear", [35], "-z", []),
    ("cart", "ring-2 into the d85 bore from the front", [49], "+z", []),
    ("cart", "2 radial ring-2 dowels (drilled through cartridge and ring together)", [50], None, [(50, "radial")]),
    ("cart", "carrier-2 rear sub-assembly from the rear", "c2r", "-z", []),
    ("cart", "carrier-2 front sub-assembly from the front, onto the pins", "c2f", "+z", []),
    ("cart", "3 x M4 carrier-2 screws", [43], None, [(43, "+z")]),
    ("main", "housing on the bench, front up", [15], None, []),
    ("main", "ring-1 into the housing from the front (housing warm)", [16], "+z", []),
    ("main", "2 radial ring-1 dowels (drilled and reamed through housing and ring together)", [17], None, [(17, "radial")]),
    ("main", "carrier-1 rear thrust washer", [20], "+z", []),
    ("main", "motor sub-assembly from the rear", "motor", "-z", []),
    ("main", "8 x M3 radial plate screws", [9], None, [(9, "radial")]),
    ("main", "carrier-1 sub-assembly from the front: planets find sun-1 and ring-1", "c1", "+z", []),
    ("main", "carrier-1 front thrust washer", [30], "+z", []),
    ("main", "wave spring onto ring-1", [29], "+z", []),
    ("main", "cartridge sub-assembly from the front: sun-2 finds planet-2", "cart", "+z", []),
    ("main", "8 x M3 cartridge screws", [34], None, [(34, "+z")]),
    ("main", "front cover and hall sensor", [45, 46], "+z", []),
    ("main", "8 x M2.5 cover screws", [47], None, [(47, "+z")]),
    ("main", "encoder board and chip from the rear", [3, 4], "-z", []),
    ("main", "4 x M3 button board screws", [5], None, [(5, "-z")]),
    ("main", "encoder lid from the rear", [1], "-z", []),
    ("main", "4 x M2 lid screws", [2], None, [(2, "-z")]),
]
# hex key or torx bit, radius across corners (mm), by screw part number
TOOL_R = {2: 0.9, 5: 1.2, 9: 1.2, 11: 1.45, 17: 1.2, 19: 1.2, 23: 1.2, 34: 1.45, 43: 1.75, 47: 0.9, 50: 1.2}
SWEEP_STEP, SWEEP_LIMIT, TOOL_LEN, TOOL_LIMIT = 0.5, 0.05, 40.0, 0.5  # 0.05 mm3: a planet tip grazing the wave spring is 0.56


def by_no(parts, nos):
    """(name, solid) of every part whose number is in nos."""
    return [(n, s) for n, _, s in parts if part_no(n) in nos]


def union(solids):
    """One solid from many."""
    return Manifold.batch_boolean(list(solids), OpType.Add)


def threaded(a, b):
    """True for a screw in the hole it threads into, or the motor envelope pair."""
    key = (f"{part_no(a):02d}", f"{part_no(b):02d}")
    return key in THREADED or key[::-1] in THREADED


def sweep(moving, installed, insert):
    """Slide `moving` from clear along its insert direction to 0.5 mm before its seat.

    Returns [(offset mm, moving name, installed name, mm3)] for overlaps above SWEEP_LIMIT.
    A spur gear moving along its own axis in its final phase stays meshed, so it is a fair test.
    """
    if not installed or not moving:
        return []
    sign = 1.0 if insert == "+z" else -1.0
    mb = [bbox(s) for _, s in moving]
    travel = max(b[5] for b in mb) - min(b[2] for b in mb) + 3.0
    m_all, i_all = union(s for _, s in moving), union(s for _, s in installed)
    off = travel
    while off >= SWEEP_STEP - 1e-9:
        if (m_all.translate((0, 0, sign * off)) ^ i_all).volume() > SWEEP_LIMIT:
            # find the pairs at this offset; a screw entering its own tapped hole is not a hit
            hits = []
            for name_m, sm in moving:
                moved = sm.translate((0, 0, sign * off))
                for name_i, si in installed:
                    if not threaded(name_m, name_i):
                        v = (moved ^ si).volume()
                        if v > SWEEP_LIMIT:
                            hits.append((off, name_m, name_i, v))
            if hits:
                return hits  # first blocking position, from the far end
        off -= SWEEP_STEP
    return []


def tool_cylinder(screw, how, r):
    """Key or bit leaving the screw head along `how`, TOOL_LEN long, as a solid."""
    b = bbox(screw)
    x, y = (b[0] + b[3]) / 2, (b[1] + b[4]) / 2
    if how == "+z":
        return cyl(r, b[5] + 0.05, b[5] + TOOL_LEN, x, y)
    if how == "-z":
        return cyl(r, b[2] - TOOL_LEN, b[2] - 0.05, x, y)
    a = math.degrees(math.atan2(y, x))  # radial, outward from the head
    r_head = max(math.hypot(px, py) for poly in screw.slice((b[2] + b[5]) / 2).to_polygons() for px, py in poly)
    rod = Manifold.cylinder(TOOL_LEN, r, r, segs(r)).rotate((0, 90, 0))  # along +x from x = 0
    return rod.translate((r_head + 0.05, 0, (b[2] + b[5]) / 2)).rotate((0, 0, a))


def tool_blocked(screw_name, screw, how, installed):
    """mm3 of installed parts inside the tool, and the worst part's name."""
    tool = tool_cylinder(screw, how, TOOL_R[part_no(screw_name)])
    worst, worst_name = 0.0, ""
    tb = bbox(tool)
    for n, s in installed:
        if n == screw_name:
            continue
        bs = bbox(s)
        if any(tb[k] >= bs[k + 3] or bs[k] >= tb[k + 3] for k in range(3)):
            continue
        v = (tool ^ s).volume()
        if v > worst:
            worst, worst_name = v, n
    return worst, worst_name


def check_assembly(parts):
    """Run ASSEMBLY in order. Returns (report lines, problems)."""
    rep, bad = [f"assembly: {len(ASSEMBLY)} steps, sweep every {SWEEP_STEP} mm, keys {TOOL_LEN:.0f} mm long"], []
    station = {}
    for st, label, moving, insert, screws in ASSEMBLY:
        here = station.setdefault(st, [])
        if isinstance(moving, str):
            group = station.pop(moving)
        else:
            group = by_no(parts, set(moving))
            if not group:
                bad.append(f"assembly '{label}': no part numbered {moving}")
        hits = sweep(group, here, insert) if insert else []
        for off, a, b, v in hits:
            bad.append(f"assembly '{label}': {a} hits {b} {off:.1f} mm before its seat ({v:.2f} mm3)")
        here.extend(group)
        line = f"  [{st}] {label}: " + ("clear" if not hits else f"{len(hits)} blocked")
        for no, how in screws:
            worst = 0.0
            for n, s in by_no(parts, {no}):
                v, who = tool_blocked(n, s, how, here)
                worst = max(worst, v)
                if v > TOOL_LIMIT:
                    bad.append(f"assembly '{label}': key for {n} hits {who} ({v:.1f} mm3)")
            line += f"; key {how} {'reaches' if worst <= TOOL_LIMIT else 'BLOCKED'} ({worst:.1f} mm3)"
        rep.append(line)
    # service: what can still be reached with everything on
    final = station.get("main", [])
    for no, how in ((34, "+z"), (43, "+z"), (47, "+z"), (9, "radial"), (2, "-z")):
        worst = max(tool_blocked(n, s, how, final)[0] for n, s in by_no(parts, {no}))
        rep.append(f"  service, everything fitted: part {no} screws {'reachable' if worst <= TOOL_LIMIT else 'BLOCKED'} ({worst:.1f} mm3)")
        if no == 34 and worst > TOOL_LIMIT:
            bad.append(f"cartridge screws cannot be reached with the cover on ({worst:.1f} mm3)")
    left = [k for k, v in station.items() if k != "main" and v]
    if left:
        bad.append(f"assembly: benches never fitted: {left}")
    return rep, bad


def axial_clearance(moving, fixed, direction, limit=3.0):
    """How far `moving` can slide along direction (+1 or -1 in z) before it touches `fixed`, by bisection."""
    lo, hi = 0.0, limit
    if (moving.translate((0, 0, direction * hi)) ^ fixed).volume() <= 0.01:
        return hi
    for _ in range(30):
        mid = (lo + hi) / 2
        if (moving.translate((0, 0, direction * mid)) ^ fixed).volume() > 0.01:
            hi = mid
        else:
            lo = mid
    return lo


def lead_window(plate, r=30.0, z=None):
    """Clear arc (deg) through the plate at radius r around 180 deg, probed with small pins."""
    b = bbox(plate)
    z0, z1 = b[2] + 0.3, b[5] - 0.3
    clear = lambda a: (cyl(0.25, z0, z1, *polar(r, a)) ^ plate).volume() < 0.01
    if not clear(180.0):
        return 0.0, 0.0
    lo = hi = 180.0
    while clear(lo - 0.5) and lo > 90:
        lo -= 0.5
    while clear(hi + 0.5) and hi < 270:
        hi += 0.5
    return lo, hi


def fit_coupon():
    """Print-only coupons for the bought steel parts in printed bores. Not in the assembly."""
    ring = cyl(46.5, 0, 9) - cyl(42.5, -1, 3.0) - cyl(42.575, 2.99, 6.0) - cyl(42.65, 5.99, 9.1)  # d85.0/85.15/85.3
    boss = cyl(32.5, 0, 3) + cyl(32.425, 2.99, 6) + cyl(32.35, 5.99, 9) - cyl(28.0, -1, 10)  # d65.0/64.85/64.7
    plate = box(0, 64, 0, 22, 0, 6)
    for i, dd in enumerate((-0.1, 0.0, 0.1, 0.2)):
        plate = plate - cyl((12.0 + dd) / 2, -1, 7, 8 + 16 * i, 6) - cyl((8.0 + dd) / 2, -1, 7, 8 + 16 * i, 16)
    return [("51.1 Fit coupon d85.0-85.15-85.3 bore (61813 OD, ring-2)", "PETG", ring),
            ("51.2 Fit coupon d65.0-64.85-64.7 boss (61813 bore)", "PETG", boss),
            ("51.3 Fit coupon d12 and d8 holes at -0.1 0 +0.1 +0.2", "PETG", plate)]


def measure(parts):
    """Measure the solids. Returns (report lines, problems)."""
    rep, bad = [MOTION], []

    def band(name, v, lo, hi, fmt="{:.2f}"):
        rep.append(f"{name}: {fmt.format(v)} (band {lo} to {hi})")
        if not lo <= v <= hi:
            bad.append(f"{name}: {fmt.format(v)}, wanted {lo} to {hi}")

    invalid = [n for n, _, s in parts if s.is_empty() or s.status().name != "NoError"]
    if invalid:
        bad.append(f"invalid meshes: {invalid}")
    clashes = pair_clashes(parts)
    for v, a, b in clashes:
        bad.append(f"clash {a} <-> {b}: {v:.1f} mm3, wanted 0 to 1")
    rep.append(f"pair clashes over 1 mm3 (screws in their tapped holes excepted): {len(clashes)}")

    plate, lid, rotor = first(parts, "08 "), first(parts, "01 "), first(parts, "13 ")
    hs = first(parts, "15 ")
    # encoder air and motor clearance across the shim range. the shim moves the motor and sun-1 only.
    for shim in (0.5, 1.0, 1.5):
        q = parts if shim == SHIM_T else build(shim)
        rot, ch, pl = first(q, "13 "), first(q, "04 "), first(q, "08 ")
        band(f"shim {shim}: chip to magnet face", bbox(rot)[2] - bbox(ch)[5], 0.5, 3.0)
        band(f"shim {shim}: rotor+hex+magnet to plate gap", rot.min_gap(pl, 3.0), 0.30, 3.0)
        band(f"shim {shim}: sun-1 to carrier-1 front", first(q, "18 ").min_gap(first(q, "22 "), 3.0), 0.9, 2.1)
        band(f"shim {shim}: rotor hub to housing partition", rot.min_gap(first(q, "15 "), 3.0), 0.9, 2.1)
        band(f"shim {shim}: stator M4 thread in the motor", bbox(first(q, "11.1 "))[5] - bbox(first(q, "12 "))[2], 4.0, 6.0)
    # stator heads must be reachable from the rear face
    for k in range(1, 5):
        b = bbox(first(parts, f"11.{k} "))
        x, y = (b[0] + b[3]) / 2, (b[1] + b[4]) / 2
        band(f"stator screw {k}: plate over the head", (cyl(4.48, -1, b[2] - 0.05, x, y) ^ plate).volume(), 0.0, 1.0, "{:.1f} mm3")
    # pcb screws: heads clear the lid, tips stay out of the rotor
    band("PCB button head to lid", min(first(parts, f"05.{k} ").min_gap(lid, 3.0) for k in range(1, 5)), 0.20, 2.0)
    band("PCB screw tip to rotor", min(first(parts, f"05.{k} ").min_gap(rotor, 5.0) for k in range(1, 5)), 0.50, 5.0)
    band("lid seat gap (lid to plate)", lid.min_gap(plate, 1.0), 0.0, 0.05)
    # plug in the housing bore, measured on both sections at z 8
    band("plug radial clearance in the housing bore", radius_at(hs, 8.0, outer=False) - radius_at(plate, 8.0), 0.25, 0.35)
    # the wall between a lid pilot hole and a stator counterbore, probed on the solid
    r0, r1 = 20.0 + STATOR_CB_R + 0.02, 27.0 - LID_PILOT_R - 0.02
    probe = box(r0, r1, -0.25, 0.25, 2.5, 5.5).rotate((0, 0, 45))
    band("wall, lid pilot to stator counterbore", (r1 - r0 + 0.04) * (probe ^ plate).volume() / probe.volume(), WALL_MIN, 3.0)
    # rib width, probed across the rib at r 36, 67.5 deg, mid height
    across = box(35.5, 36.5, -3, 3, 4, 10).rotate((0, 0, 67.5))
    band("rib width at r 36", (across ^ plate).volume() / (1.0 * 6.0), WALL_MIN, 6.0)
    # a cell stays empty and the floor under it is there
    cx, cy = polar(36.0, 10.0)
    band("cell at r 36 is empty", (cyl(1.5, 0.5, Z_FACE - FLOOR_T - 0.3, cx, cy) ^ plate).volume(), 0.0, 1.0, "{:.1f} mm3")
    floor = cyl(1.5, Z_FACE - FLOOR_T + 0.2, Z_FACE - 0.2, cx, cy)
    band("floor under that cell (fraction solid)", (floor ^ plate).volume() / floor.volume(), 0.99, 1.0)
    band("plate thickness", bbox(plate)[5] - bbox(plate)[2], Z_FACE - 0.05, Z_FACE + 0.05)
    band("rear plate solids", len([s for s in plate.decompose() if s.volume() > 1]), 1, 1, "{:d}")
    # radial screw thread length in the plate: plate outer radius minus the screw tip radius
    tip_r = min(math.hypot(x, y) for poly in first(parts, "09.1 ").slice(6.0).to_polygons() for x, y in poly)
    band("radial M3 thread length in the plate", radius_at(plate, 6.0) - tip_r, 4.0, 6.0)
    # print: overhangs and bridges named for the motor-face-down plate
    rep.append(f"plate print: motor face on the bed. rim ledge {50.0 - radius_at(plate, 8.0):.2f} mm wide sits "
               f"{Z_FACE - LID_T:.1f} mm above the bed, unsupported: support under the rim only")
    rep.append(f"plate print: named bridge, hex-bore roof at z {Z_HEX_ROOF:.2f}: d{2 * HEX_BORE_R:.1f} span with a d{2 * MAG_BORE_R:.0f} hole")
    rep.append("plate print: radial M3 holes are horizontal d2.5, top arch only")
    # ---- rev 1.6 joints
    sun1, w20 = first(parts, "18 "), first(parts, "20 ")
    z_part = next(z / 10 for z in range(int(bbox(sun1)[2] * 10), int(bbox(sun1)[5] * 10))
                  if radius_at(hs, z / 10, outer=False) < 30)  # first z where the partition exists
    zf = z_part + 0.5
    band("sun-1 flange to partition labyrinth, radial", radius_at(hs, zf, outer=False) - radius_at(sun1, zf), 0.40, 0.60)
    s19 = first(parts, "19.1 ")
    z_head = bbox(s19)[5] - 0.1
    head_r = max(math.hypot(x, y) for poly in s19.slice(z_head).to_polygons() for x, y in poly)
    # the d45 flange stays: room for transfer-drilled holes anywhere from d28 to d38 without a new labyrinth or washer
    band("sun-1 flange steel outside the rotor screw head", radius_at(sun1, z_head) - head_r, WALL_MIN, 5.0)
    band("sun-1 rotor screw thread in the rotor", bbox(sun1)[2] - bbox(s19)[2], 2.5, 4.5)
    band("sun-1 rotor screw tip to stator envelope", s19.min_gap(first(parts, "12 "), 3.0), 0.3, 3.0)
    band("C1 rear washer to sun-1 flange", w20.min_gap(sun1, 3.0), 0.5, 3.0)
    zw = (bbox(w20)[2] + bbox(w20)[5]) / 2
    band("C1 rear washer bore outside the labyrinth bore", radius_at(w20, zw, outer=False) - LAB_R, 0.3, 2.0)
    ring2, cart = first(parts, "49 "), first(parts, "33 ")
    band("ring-2 seated in the cartridge bore", ring2.min_gap(cart, 1.0), 0.0, 0.05)
    band("ring-2 to rear 61813 outer ring", ring2.min_gap(first(parts, "31 Rear 61813-2Z (floating outer ring) outer"), 3.0), 0.2, 1.0)
    band("ring-2 to front 61813 outer ring", ring2.min_gap(first(parts, "41 Front 61813-2RS1 (located outer ring) outer"), 3.0), 0.2, 1.0)
    band("planet-2 to ring-2 mesh gap", first(parts, "36.1 ").min_gap(ring2, 1.0), 0.01, 0.06)
    for k in (1, 2):
        d = first(parts, f"50.{k} ")
        band(f"ring-2 dowel {k} captured by the housing bore", d.min_gap(hs, 1.0), 0.0, 0.3)
        zd = (bbox(d)[2] + bbox(d)[5]) / 2
        inner = min(math.hypot(x, y) for poly in d.slice(zd).to_polygons() for x, y in poly)
        band(f"ring-2 dowel {k} depth in the ring", RING_OD_R - inner, 2.5, 4.0)
    # rev 1.7 walls: housing m3 thread (major d3 on r 46.5) to the spigot bore, ring-1 dowel to the tooth roots
    band("housing M3 thread wall to the spigot bore", 46.5 - 1.5 - radius_at(hs, 80.0 + (bbox(first(parts, "33 "))[2] - 60.0), outer=False), 0.9, 3.0)
    for k in (1, 2):
        d1 = first(parts, f"17.{k} ")
        zd = (bbox(d1)[2] + bbox(d1)[5]) / 2
        inner = min(math.hypot(x, y) for poly in d1.slice(zd).to_polygons() for x, y in poly)
        band(f"ring-1 dowel {k} steel to the tooth roots (r 37.0)", inner - 37.0, 2.0, 4.0)
        band(f"ring-1 dowel {k} below the housing outside", 50.0 - max(math.hypot(x, y) for poly in d1.slice(zd).to_polygons() for x, y in poly), 1.0, 5.0)
    c2f, pin2 = first(parts, "42 "), first(parts, "38.1 ")
    pb = bbox(pin2)
    px, py = (pb[0] + pb[3]) / 2, (pb[1] + pb[4]) / 2
    band("carrier-2 front pin hole open past the pin end", (cyl(3.9, pb[5] + 0.05, bbox(c2f)[5] + 1, px, py) ^ c2f).volume(), 0.0, 1.0, "{:.1f} mm3")
    band("pin-2 length in the front half (H7 slip)", pb[5] - bbox(c2f)[2], 5.5, 6.5)
    # ---- assembly order, sweeps, keys, and the fixes they need (2026-12-02)
    arep, abad = check_assembly(parts)
    rep += arep
    bad += abad
    r2 = first(parts, "49 ")
    band("axial room, rear 61813 inner ring toward ring-2",
         axial_clearance(first(parts, "31 Rear 61813-2Z (floating outer ring) inner"), r2, +1), 0.75, 3.0)
    band("axial room, front 61813 inner ring toward ring-2",
         axial_clearance(first(parts, "41 Front 61813-2RS1 (located outer ring) inner"), r2, -1), 0.75, 3.0)
    rep.append("  (C3 axial play per bearing is 0.16-0.22 mm, worst stack 0.27, calc section 4)")
    band("cover lip on the front 61813 outer ring", first(parts, "45 ").min_gap(first(parts, "41 Front 61813-2RS1 (located outer ring) outer"), 1.0), 0.0, 0.05)
    lo, hi = lead_window(plate)
    lead_half = math.degrees(math.asin(LEAD_COVER_W / 2 / 30.0))
    worst_offset = 360.0 / PLATE_STATOR_POSITIONS / 2
    rep.append(f"lead slot clear at r 30 from {lo:.1f} to {hi:.1f} deg; lead cover {LEAD_COVER_W} mm = +/-{lead_half:.1f} deg; "
               f"{PLATE_STATOR_POSITIONS} motor positions, worst lead offset {worst_offset:.1f} deg")
    band("lead slot margin, any lead angle", (hi - lo) / 2 - lead_half - worst_offset, 0.0, 90.0, "{:.1f} deg")
    rw0, rw1 = 20.0 + STATOR_CB_R + 0.02, LEAD_ARC_R[0] - 0.02
    probe = box(rw0, rw1, -0.25, 0.25, 2.5, 5.5).rotate((0, 0, 180))
    band("wall, stator counterbore at 180 to the lead arc", (rw1 - rw0 + 0.04) * (probe ^ plate).volume() / probe.volume(), WALL_MIN, 3.0)
    # mass
    band("rear plate solid mass", plate.volume() / 1000 * PETG, 0, 75, "{:.1f} g PETG")
    rep.append(f"rear plate in 6082-T6 at this shape: {plate.volume() / 1000 * 2.70:.0f} g. Rev 1.4 plate: 132 g PETG, 280 g 6082")
    pr = print_parts(parts)
    rep.append(f"print pieces solid PETG: {sum(s.volume() for _, _, s in pr) / 1000 * PETG:.0f} g "
               "(machined parts printed solid for the fit check). no infill estimate")
    metal = sum(s.volume() / 1000 * MATERIALS[m][1] for n, m, s in parts if m != "PETG") + plate.volume() / 1000 * 2.70
    rep.append(f"metal actuator modelled: {metal:.0f} g + motor 336 g = {metal + 336:.0f} g (plate counted as 6082-T6)")
    lo = np.min([bbox(s)[:3] for _, _, s in parts], axis=0)
    hi = np.max([bbox(s)[3:] for _, _, s in parts], axis=0)
    rep.append(f"envelope: d{hi[0] - lo[0]:.1f} x {hi[2] - lo[2]:.1f} mm long (Rev 1.4: 103.9)")
    for n, _, s in pr:
        if len([q for q in s.decompose() if q.volume() > 10]) != 1:
            bad.append(f"{n} is not one solid")
    return rep, bad


def lay_on_bed(name, solid):
    """Print orientation: flip the parts in FLIP, then sit the part on z = 0 centred on xy."""
    if part_no(name) in FLIP:
        solid = solid.rotate((180, 0, 0))
    if part_no(name) == 49:  # printed ring-2 gets the petg plug clearance, the steel ring stays d85
        b = bbox(solid)
        solid = solid ^ cyl(RING_OD_R - CLEAR, b[2] - 1, b[5] + 1)
    b = bbox(solid)
    return solid.translate((-(b[0] + b[3]) / 2, -(b[1] + b[4]) / 2, -b[2]))


def pack(items, gap=6.0):
    """Shelf-pack (name, mat, solid) on beds of BED x BED. Returns (beds, problems)."""
    beds, bad = [[]], []
    x = y = row = 0.0
    for name, mat, s in sorted(items, key=lambda t: -(bbox(t[2])[4] - bbox(t[2])[1])):
        b = bbox(s)
        w, d, h = b[3] - b[0], b[4] - b[1], b[5] - b[2]
        if max(w, d, h) > BED:
            bad.append(f"{name} is {max(w, d, h):.0f} mm, wanted 0 to {BED:.0f}")
            continue
        if x + w > BED:
            x, y, row = 0.0, y + row + gap, 0.0
        if y + d > BED:
            beds.append([])
            x = y = row = 0.0
        beds[-1].append((name, mat, s.translate((x - b[0], y - b[1], 0))))
        x, row = x + w + gap, max(row, d)
    return beds, bad


def draw_section(parts, path):
    """XZ section through the axis at the rear end, the stack faces marked."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(15, 6.5))
    for _, mat, s in parts:
        for poly in s.rotate((-90, 0, 0)).slice(0.0).to_polygons():
            xs, zs = zip(*poly)
            ax.fill(list(zs) + [zs[0]], list(xs) + [xs[0]], color=MATERIALS[mat][0], ec="k", lw=0.3,
                    alpha=0.95 if mat == "PETG" else 0.6)
    for z, txt in ((0, "rim rear face 0"), (Z_IC, f"chip top {Z_IC:.1f}"), (Z_MAG, f"magnet face {Z_MAG:.1f}"),
                   (Z_HEX, f"hex face {Z_HEX:.1f}"), (Z_FACE, f"plate face {Z_FACE:.1f}"), (Z_MOUNT, f"mount face {Z_MOUNT:.1f}")):
        ax.axvline(z, color="r", lw=0.4, ls=":")
        ax.text(z, 52, txt, rotation=90, fontsize=7, va="bottom", color="r")
    ax.set_aspect("equal")
    ax.set_xlim(-2, 102)
    ax.set_ylim(-52, 66)
    ax.set_xlabel("z (mm)")
    ax.set_ylabel("x (mm), section at y = 0")
    ax.set_title(f"Shoulder Rev {REV}: sun-1 D45 on M2/D38, separate ring-2 with radial dowels, pins through carrier-2 front")
    fig.tight_layout()
    fig.savefig(path, dpi=140)
    plt.close(fig)


def main():
    """Measure, write checks.txt and section.png, and export only when the problems list is empty."""
    parts = build()
    rep, bad = measure(parts)
    items = [(n, m, lay_on_bed(n, s)) for n, m, s in print_parts(parts)]
    items += [(n, m, lay_on_bed(n, s)) for n, m, s in fit_coupon()]
    beds, bed_bad = pack(items)
    bad += bed_bad
    for n, _, s in items:
        b = bbox(s)
        rep.append(f"bed: {n}: {b[3] - b[0]:.0f} x {b[4] - b[1]:.0f} x {b[5] - b[2]:.0f} mm")
    rep += [f"bed plate {i + 1}: {len(b)} pieces" for i, b in enumerate(beds)]
    rep.append("not run: finite-element check, a print on the machine")
    text = "\n".join(rep + (["", "PROBLEMS:"] + bad if bad else []))
    with open(os.path.join(HERE, "checks.txt"), "w", encoding="utf-8") as f:
        f.write(text + "\n")
    draw_section(parts, os.path.join(HERE, "section.png"))
    print(text)
    if bad:
        print("\nexport stopped: problems list is not empty")
        return 1
    for i, bed in enumerate(beds):
        path = OUT if i == 0 else OUT.replace(".3mf", f"_plate{i + 1}.3mf")
        write_3mf(bed, path, title=f"VAYN Shoulder Rev {REV} print, bed {i + 1}")
    write_stl_zip(items, OUT.replace(".3mf", "_print.zip"))
    import gen_actuator_occ as occ
    occ.use_occ_kernel()
    occ.write_step(occ.g.build(), os.path.join(HERE, "actuator.step"))
    return 0


# assembly steps that need more than the default (one alignment, hand, no blind fit); keys are ASSEMBLY labels
STEP_HINTS = {
    "cartridge sub-assembly from the front: sun-2 finds planet-2": {
        "aligns": 6, "blind": True, "joints": ["cartridge spigot in housing", "cartridge dowel d4 in 4.0 slot"]},
    "carrier-1 sub-assembly from the front: planets find sun-1 and ring-1": {"aligns": 6},
    "carrier-2 front sub-assembly from the front, onto the pins": {
        "aligns": 4, "joints": ["carrier front half on pins (H7)"]},
    "planet-2 pins pressed from the front (R7, onto the shoulder)": {
        "aligns": 1, "joints": ["planet pin in rear carrier (R7)"], "tool": "press"},
}


def simbench_spec():
    """Design spec for the simbench approval check: gear_fit_spec.json plus the ASSEMBLY steps (build() is not run)."""
    import json
    with open(os.path.join(HERE, "..", "checks", "gear_fit_spec.json"), encoding="utf-8") as f:
        spec = json.load(f)
    spec.update(name=f"shoulder rev{REV}", process="cnc-iso")
    steps = []
    for _bench, label, moves, _insert, _screws in ASSEMBLY:
        step = {"label": label, "moves": [moves] if isinstance(moves, str) else [str(n) for n in moves],
                "aligns": 1, "blind": False, "joints": [], "tool": "hand"}
        step.update(STEP_HINTS.get(label, {}))
        steps.append(step)
    spec["assembly"] = steps
    return spec


if __name__ == "__main__":
    raise SystemExit(main())
