"""All solids of the party blaster v14.1. Sizes marked ASSUMED must be measured before the final print."""
import math

import cadquery as cq

from lib import (V, arc_x, box, cut, cx, cy, cz, ex, extrude_z, fuse, one, pipe, rot_x, rot_z, rrect, soft_box, tx, wedge, wire_x)

# ---------------------------------------------------------------- bought parts, ASSUMED sizes (mm)
CAN_R, CAN_R_MAX, CAN_L = 32.5, 34.5, 180.0
HEAD_R, HEAD_L = 20.0, 40.0
VALVE = dict(l=43.0, w=30.0, coil_w=42.0, h=76.0, port=12.0)
FIT_R, FIT_L = 8.0, 23.0                    # 1/4 BSP to 1/8 tube fitting
FAN_R, FAN_L = 24.0, 72.0
BAT = (80.0, 50.0, 20.0)
SPARK = (50.0, 14.0, 18.0)
TUBE_R = 1.6                                # 1/8 inch copper
# ---------------------------------------------------------------- layout (mm)
LY = 93.0                                   # launcher axis
LR, LI, BR, BI = 42.0, 39.4, 45.5, 42.9     # launcher and fan-bay radii, outer and inner
X_NOSE, X_J1, X_J2, X_END = 196.0, 250.0, 490.0, 613.0
CHAN_Y = LY - 16.2                          # roof of the air channel
SLOT, SLOT_X = 18.0, (262.0, 478.0)
AY, TO, TI = -80.0, 39.5, 37.1              # can tube
CX = 212.0                                  # torch head front
FY = LY - 14.0                              # fan axis
VX, VY = 424.0, -35.5                       # valve front face and bottom
PY = VY + VALVE["port"]                     # valve port axis
BAR_R, BAR_I = 12.5, 11.0                   # stainless barrel tube 25 x 1.5
CL = 0.3                                    # proven PETG fit, per side
W = 2.6                                     # shell wall
CAM = (566.0, -8.0)
PIV = (512.0, -31.0)
GRIP_O, GRIP_A = (574.0, -34.0), -66.9
HINGE_C = AY - TO - 1.5
DOOR_A = math.radians(130)
CAN_KN = [(252.0, 15.6), (292.0, 15.6), (332.0, 15.6), (372.0, 15.6), (412.0, 15.6), (452.2, 15.6)]           # hinge knuckles on the can tube: x, length
CAN_DKN = [(268.2, 23.4), (308.2, 23.4), (348.2, 23.4), (388.2, 23.4), (428.2, 23.4)]                      # and on its door
TOP_KN = [(262.0, 15.6), (312.0, 15.6), (362.0, 15.6), (412.0, 15.6), (458.0, 15.6)]
TOP_DKN = [(278.1, 33.4), (328.1, 33.4), (378.1, 33.4), (428.1, 29.4)]
HINGE_L = (LY + 46.5 * math.sin(DOOR_A), 46.5 * math.cos(DOOR_A))
BOSSES = [(394.0, 24.0), (478.0, 28.0), (556.0, 26.0)]


def screw_z(x, y, z_head, z_tip):
    """Cutter for an M3 screw from the left (head at z_head) into an insert ending at z_tip."""
    return fuse([cz(1.7, 0, z_head + 1, x, y), cz(3.1, z_head - 3.4, z_head + 6, x, y), cz(2.0, z_tip, 0.01, x, y)])


# ================================================================ bought parts
def bought():
    v = VALVE
    can = fuse([cx(20, CX + 40, CX + 46, AY), cx(24, CX + 46, CX + 54, AY), cx(CAN_R, CX + 54, CX + 54 + CAN_L, AY)])
    head = fuse([cx(HEAD_R, CX, CX + HEAD_L, AY), cz(6, 19, 29, CX + 10, AY), cz(8, 29, 35, CX + 10, AY)])
    zc = v["w"] / 2
    valve = fuse([box(VX, VX + v["l"], VY, VY + 27, -zc, zc), box(VX, VX + v["l"], VY + 27, VY + v["h"], -v["coil_w"] / 2, v["coil_w"] / 2),
                  cx(FIT_R, VX - FIT_L, VX, PY), cx(FIT_R, VX + v["l"], VX + v["l"] + 13, PY)])
    g = pipe([(CX, AY, 0), (CX - 9, AY, 0), (CX - 9, AY + 27, 0), (236, AY + 27, -6), (236, -26, -6), (246, -14, -20), (472, -14, -20), (474, PY, -9), (474, PY, -6)], TUBE_R)
    out = pipe([(VX - FIT_L, PY, 0), (366, PY, 0), (330, 0, 0), (2, 0, 0)], TUBE_R)
    d, lx = GRIP_O, GRIP_A
    bat = rot_z(box(30, 30 + BAT[0], -20, -20 + BAT[1], -BAT[2] / 2, BAT[2] / 2), lx, 0, 0).translate(V(d[0], d[1], 0))
    return [
        ("B01 gas can 220 g", "can", can), ("B02 torch head", "steel", head), ("B03 gas valve 12 V", "brass", valve),
        ("B04 copper pipe, can to valve", "copper", g), ("B05 copper pipe, valve to tip", "copper", out),
        ("B06 fan core", "blue", cx(FAN_R, 503, 503 + FAN_L, FY)), ("B07 battery 2S", "violet", bat),
        ("B08 spark module", "red", box(262, 262 + SPARK[0], -30.5, -30.5 + SPARK[1], -9, 9)),
        ("B09 boards upper", "green", box(490, 548, 10, 23, -12, 12)), ("B10 boards lower", "green", box(490, 520, -10, 3, -12, 12)),
        ("B11 trigger switch", "green", box(524, 544, -20.3, -10.5, -3, 3)), ("B12 mode switches", "green", box(554, 578, -19.5, 4, 8, 22).cut(cz(4, 0, 30, *CAM))),
        ("B13 servo SG90", "blue", fuse([box(500, 523, LY + 14, LY + 26.2, -17.5, 5.5), cx(3, 494.6, 500, LY + 20, 0)])),
        ("B14 power switch", "green", box(488, 503, -28.5, -18.5, 14, 30.5)),
    ]


# ================================================================ steel
def steel():
    barrel = cut(cx(BAR_R, 24, 400).cut(cx(BAR_I, 23, 401)), box(326, 372, -13, -8, -3, 3), cz(2.2, -20, 20, 394, 0))
    ports = [f for a in (0, 90) for f in [rot_x(box(-10, -2, -20, 20, -2, 2), a, 0, 0)]]
    brake = cut(fuse([cx(12.5, -14, 24), cx(16, 22, 52)]), cx(8, -15, 24), cx(BAR_R + 0.1, 24, 53), *ports, cz(1.7, -20, 20, 46, 0))
    return [("S01 barrel tube 304, 25x1.5", "steel", barrel), ("S02 brake and collar", "steel", brake)]


# ================================================================ receiver
def receiver():
    outer = soft_box(384, 600, -39, 40, -28, 28, 8, 3.5).intersect(box(380, 604, -40, 33, -30, 30))
    hollow = box(389, 597.4, -36.4, 34, -25.4, 25.4)
    add = [box(388, 403, -15, 33, -16, 16), box(484, 487, -37, 33, -26, 26), box(596, 597.5, -37, 33, -26, 26)]
    add += [cz(4.5, -26, 26, x, y) for x, y in BOSSES]
    add += [cz(4.5, 4, 26, *PIV), cz(4.5, -26, -4, *PIV)]
    add += [cy(4.6, -38, -33, 412), cy(4.6, -38, -31, 490), cy(4.2, -38, -31, 540, 9), cy(4.2, -38, -31, 540, -9)]
    body = outer.cut(hollow).fuse(*add)
    grip_open = fuse([box(548.4, 597.4, -40, -20, -17.3, 17.3)])
    tools = [cx(BAR_R + 0.2, 380, 400.2), cx(TUBE_R + 0.8, 380, 390, -14, -20), cx(TUBE_R + 1.2, 380, 390, PY), box(595.8, 601, 3.7, 16.3, -16.3, 16.3),
             box(499, 522, -40, -30, -4, 4), grip_open, cx(4, 483, 488, 27, 12), cz(2.6, 5, 29, *CAM), cz(2.6, -29, -5, *CAM), cz(1.6, -26, 26, *PIV),
             cy(2.7, -40, -33.4, 412), cy(2.0, -40, -31.8, 490), cy(2.0, -40, -31.8, 540, 9), cy(2.0, -40, -31.8, 540, -9),
             box(487.7, 503.3, -28.8, -18.2, 20, 29), cz(1.5, 20, 29, 552, 12)]
    tools += [cz(3.4, 21.4, 29, *CAM), cz(3.4, -29, -21.4, *CAM)]
    tools += [box(406 + 10 * k, 411 + 10 * k, -40, -36, s * 14 - 5, s * 14 + 5) for k in range(6) for s in (1, -1)]     # gas drains
    for s in (1, -1):
        side = lambda x0, x1, y0, y1, d=0.8: box(x0, x1, y0, y1, *sorted((s * (28 - d), s * 29)))
        tools += [box(410, 436, y, y + 2.2, *sorted((s * 24, s * 29))) for y in (-24, -19)]                             # gas bay side vents
        tools += [side(466, 467.2, -31, 19), side(392, 594, 29.6, 30.8)]
        ring = extrude_z([(p[1], p[0]) for p in rrect(-28, 401, 9, 456, 5)], *sorted((s * 27.2, s * 29)))
        tools.append(ring.cut(extrude_z([(p[1], p[0]) for p in rrect(-26.5, 402.5, 7.5, 454.5, 4)], -30, 30)))
        for x, y in ((409, 28.5), (569, 28.5)):                                                                         # cover screws
            tools += [cz(1.7, *sorted((s * 20, s * 29)), x, y), cz(3.1, *sorted((s * 26.2, s * 29)), x, y)]
        for x in (560, 591):                                                                                            # grip screws
            tools += [cz(1.7, *sorted((s * 16, s * 29)), x, -29), cz(3.1, *sorted((s * 26.2, s * 29)), x, -29)]
        tools += [cx(1.7, 380, 392, y, s * z) for y, z in ((3, 20.8), (-31, 12))] + [cx(3.1, 389, 400, 3, s * 20.8)]
    tools += [screw_z(x, y, 28, -9) for x, y in BOSSES]
    tools += [cz(2.2, 0, 30, 394, 0), cz(3.8, 24, 30, 394, 0), cz(2.7, -24, 0, 394, 0)]
    tools += [cz(2.2, -30, 30, 588.5, y) for y in (12, 24)] + [cz(3.8, 25.6, 30, 588.5, y) for y in (12, 24)]
    body = body.cut(*tools)
    body = body.cut(box(424, 474, 4, 19, -29, -27.2), cz(3.15, -29, -24, 432, 11.5))
    handle = cz(3.0, -37, -25.6, 432, 11.5).fuse(cz(5, -42, -35, 432, 11.5))
    left = body.intersect(box(300, 700, -100, 100, 0.05, 40))
    right = body.intersect(box(300, 700, -100, 100, -40, -0.05))
    return [("P01 receiver left", "white", one(left)), ("P02 receiver right", "white", one(right)), ("P30 charging handle (dummy)", "black", one(handle))]


def cover():
    top = cq.Workplane("XY").box(210, 12, 51).edges("|X and >Y").fillet(5).edges("|Z and >Y").fillet(4).val().translate(V(492, 39.2, 0))
    rim = box(387, 597, 33.2, 35, -27.5, 27.5)
    shell = fuse([top, rim]).cut(box(389.5, 594.5, 33, 42.6, -23, 23))
    lugs = [box(x - 5, x + 5, 23.5, 34, *sorted((s * 17.5, s * 25.1))) for x in (409, 569) for s in (1, -1)]
    tools = [cz(2.0, *sorted((s * 17, s * 26)), x, 28.5) for x in (409, 569) for s in (1, -1)]
    tools += [cy(2.2, 41, 47, x) for x in (506, 520)] + [cy(5, 41, 47, 536)]
    tools += [box(x, x + 8, 37, 42, *sorted((s * 24.7, s * 27))) for x in range(400, 590, 16) for s in (1, -1)]
    return [("P03 cover", "black", one(shell.fuse(*lugs).cut(*tools)))]


# ================================================================ handguard
def handguard():
    lo = ex(rrect(-26, -36, 26, 40, 14), 226, 383.8).intersect(box(200, 400, -40, 9, -30, 30))
    lo = lo.cut(ex(rrect(-23.4, -33.4, 23.4, 40, 11.4), 229, 376))
    lo = lo.fuse(cy(5, -35, -27, 328))
    t = [cx(BAR_R + 0.2, 220, 390), cx(3.4, 220, 232, -17), cx(TUBE_R + 0.8, 370, 390, -14, -20), cx(TUBE_R + 1.2, 370, 390, PY),
         cy(TUBE_R + 1.4, -40, -20, 236, -6), cy(2.7, -40, -28, 328)]
    for s in (1, -1):
        t += [cx(2.0, 377, 390, y, s * z) for y, z in ((3, 20.8), (-31, 12))]
        t += [box(238, 372, y, y + 2.2, *sorted((s * 25.1, s * 27))) for y in (-20, -1)]
        for x in (246, 366):
            t += [cz(1.7, *sorted((s * 14, s * 27)), x, 4.5), cz(3.1, *sorted((s * 24.6, s * 27)), x, 4.5)]
    lo = one(lo.cut(*t))
    up = ex(rrect(-19, -20, 19, 32, 12), 226, 383.8).intersect(box(200, 400, 9.2, 40, -30, 30))
    up = up.fuse(box(226, 383.8, 9.2, 11.6, -26, 26)).cut(ex(rrect(-16.4, -20, 16.4, 29.4, 9.4), 229, 381), box(229, 381, 9, 12, -16.4, 16.4))
    lugs = [box(x - 5, x + 5, 0, 11, *sorted((s * 15.4, s * 23.1))) for x in (246, 366) for s in (1, -1)]
    block = box(238, 250, 27, 60, -12, 12).cut(cx(44.8, 200, 300, LY))
    t = [cx(BAR_R + 0.2, 220, 390), cy(2.2, 20, 60, 244), cy(4.0, 20, 32, 244)]
    t += [cz(2.0, *sorted((s * 15, s * 24)), x, 4.5) for x in (246, 366) for s in (1, -1)]
    t += [box(x, x + 16, 16, 21, *sorted((s * 14, s * 20))) for x in range(264, 366, 26) for s in (1, -1)]
    return [("P04 handguard lower", "white", lo), ("P05 handguard upper", "black", one(up.fuse(*lugs, block).cut(*t)))]


# ================================================================ can tube
def can_tube():
    front = cq.Workplane("YZ").circle(TO).extrude(56).faces("<X").edges().fillet(3).val().translate(V(184, AY, 0))
    front = front.fuse(box(230, 239.8, -50, -36.2, -9, 9)).cut(cx(TI, 187, 241, AY), cx(24, 180, 190, AY))
    bars = [box(184.5, 187, AY - 30, AY + 30, k * 8 - 1.2, k * 8 + 1.2).intersect(cx(27, 180, 190, AY)) for k in range(-2, 3)]
    t = [cz(13, 25, 45, CX + 10, AY), cy(TUBE_R + 1.4, -60, -30, 236, -6)]
    t += [tx(45, 38.7, x, x + 2, AY) for x in (194, 199, 204)]
    t += [rot_x(cy(1.7, TI - 4, TO + 3, 235), a, 0, 0).translate(V(0, AY, 0)) for a in (110, 180, 250)]
    housing = one(front.fuse(*bars).cut(*t))

    a0, a1 = 75.0, 269.0
    ring = tx(TI - CL, 34.0, 231, 250, AY)
    web = cx(35, 244, 249, AY).cut(cx(HEAD_R + 0.4, 243, 250, AY), *[cx(4, 243, 250, AY + 27 * math.sin(math.radians(a)), 27 * math.cos(math.radians(a))) for a in range(0, 360, 45)])
    shell = arc_x(TO, TI, a0, a1, 240, 470, AY)
    end = cx(TI - CL, 464, 470, AY)
    link = arc_x(TI + 0.5, TI - 1, a0, a1, 240, 250, AY), arc_x(TI + 0.5, TI - 1, a0, a1, 464, 470, AY)
    s2 = box(318, 338, AY + 38, -36.2, -9, 9)
    s3 = box(402, 422, AY + 38, -39.2, -9, 9)
    ribs = [arc_x(TO + 1.6, TO - 0.5, 118, 255, x, x + 6.5, AY) for x in range(266, 446, 11)]
    pad = [arc_x(TI + 0.4, 35.0, 150, 262, x, x + 8, AY) for x in (290, 430)]
    kn = [cx(3.2, x, x + w, HINGE_C) for x, w in CAN_KN]
    feet = [arc_x(TO + 2.5, TO - 1, 262, 268.6, x, x + w, AY) for x, w in CAN_KN]
    room = [cx(3.8, x - 0.3, x + w + 0.3, HINGE_C) for x, w in CAN_DKN]
    t = [cy(TUBE_R + 1.4, -60, -30, 236, -6), cy(2.2, -60, -30, 328), cy(2.2, -60, -30, 412), cy(4.0, -60, AY + 39.3, 328), cy(4.0, -60, AY + 39.3, 412),
         cx(1.1, 240, 480, HINGE_C), cx(CAN_R_MAX + 0.3, 250, 464, AY)]
    t += [rot_x(cy(2.0, TI - 6, TO + 3, 235), a, 0, 0).translate(V(0, AY, 0)) for a in (110, 180, 250)]
    t += [box(x, x + 18, AY - 42, AY - 34, -15, -9) for x in range(270, 440, 40)]                                       # drains
    t += [arc_x(TI + 0.1, TI - 1.6, 45, 65, x, x + 3, AY) for x in (246, 466)]                                          # snap pockets
    shell = one(shell.cut(*room).fuse(ring, web, end, s2, s3, *link, *ribs, *pad, *kn, *feet).cut(*t))
    return [("P06 can tube front", "black", housing), ("P07 can tube body", "black", shell), ("P08 can door", "black", can_door())]


def can_door():
    d = arc_x(TO, TI, -89, 74.4, 240.4, 469.6, AY)
    ribs = [arc_x(TO + 1.6, TO - 0.5, -62, 30, x, x + 6.5, AY) for x in range(266, 446, 11)]
    kn = [cx(3.2, x, x + w, HINGE_C) for x, w in CAN_DKN]
    feet = [arc_x(TO + 2.5, TO - 1, -88.6, -82, x, x + w, AY) for x, w in CAN_DKN]
    room = [cx(3.8, x - 0.3, x + w + 0.3, HINGE_C) for x, w in CAN_KN]
    bumps = [arc_x(TI + 0.3, TI - 1.2, 48, 62, x + 0.4, x + 2.4, AY) for x in (246, 466)]
    lip = arc_x(TO + 5, TO - 0.5, 60, 66, 340, 368, AY)
    t = [cx(1.25, 240, 480, HINGE_C)] + [box(x, x + 26, AY + 1, AY + 9, 30, 45) for x in (292, 340, 388)]
    return one(d.cut(*room).fuse(*ribs, *kn, *feet, *bumps, lip).cut(*t))


# ================================================================ launcher
def v_outline(r):
    """(z, y) outline of the confetti space above the V-walls."""
    k = math.tan(math.radians(60))
    y0 = CHAN_Y + 1.6
    b = k * SLOT
    dy = y0 - LY
    c = [1 + k * k, 2 * k * (dy - b), (dy - b) ** 2 - r * r]
    z1 = (-c[1] + math.sqrt(c[1] ** 2 - 4 * c[0] * c[2])) / (2 * c[0])
    y1 = dy + k * (z1 - SLOT)
    a = math.degrees(math.atan2(y1, z1))
    up = [(r * math.cos(math.radians(t)), LY + r * math.sin(math.radians(t))) for t in [a + (180 - 2 * a) * i / 40 for i in range(41)]]
    return [(SLOT, y0)] + up + [(-SLOT, y0)]


def channel_outline(r):
    """(z, y) outline of the air channel under the flat roof."""
    a = math.degrees(math.asin((CHAN_Y - LY) / r))
    return [(r * math.cos(math.radians(t)), LY + r * math.sin(math.radians(t))) for t in [180 - a + (180 + 2 * a) * i / 40 for i in range(41)]]


def logo(r0, r1):
    """AVENUE letters between two radii, on the left and right of the launcher."""
    txt = cq.Workplane("XY").text("AVENUE", 24, 30, kind="bold", halign="center", valign="center").val().translate(V(366, LY - 1, 20))
    left = txt.intersect(tx(r1, r0, 250, 490, LY))
    return left, left.rotate(V(366, 0, 0), V(366, 1, 0), 180)


def launcher():
    # nose: channel turns into the round outlet, tank runs over it behind a 50 deg ramp
    ch = channel_outline(LI)
    n = len(ch)
    cyo = LY - 19
    cen = (0.0, (max(p[1] for p in ch) + min(p[1] for p in ch)) / 2)
    ang = [math.atan2(p[1] - cen[1], p[0]) for p in ch]
    rnd = [(19.5 * math.cos(a), cyo + 19.5 * math.sin(a)) for a in ang]
    duct = cq.Solid.makeLoft([wire_x(ch, 236.0), wire_x(rnd, 202.0)], True)
    nose = fuse([cx(LR, X_NOSE, X_J1 - 0.1, LY), tx(LR + 2.6, LR - 1, 238, 249.9, LY), tx(LR + 2.6, LR + 0.2, 249.8, 258, LY)])
    ramp = extrude_z([(200, 200), (200, 98.5), (223, 98.5), (240, 78.4), (240, 70), (260, 70), (260, 200)], -50, 50)
    tank = ex(v_outline(LI), 199, 260).intersect(ramp)
    t = [duct, ex(ch, 235.9, 260), cx(19.5, 190, 202.2, cyo), tank, cy(2.8, 45, 52.3, 244)]
    t += [tx(LR + 3, LR - 0.8, x, x + 2, LY) for x in (214, 220, 226)]
    t += [box(245, 260, CHAN_Y + 1.6, CHAN_Y + 3, -SLOT, SLOT)]
    screws = [rot_x(cz(1.7, 30, 50, 254, LY), -a, LY, 0) for a in (-6, 186)]
    nose = one(nose.cut(*t, *screws))

    # body: tube, channel roof with the feed slot, 60 deg V-walls
    sleeve = [arc_x(LI + 0.2, 32.0, a - 6, a + 6, x - 4, x + 4, LY) for a in (-6, 186) for x in (254, 485)]
    solid = cx(LR, X_J1, X_J2 - 0.1, LY).cut(cx(LI, 200, 600, LY))
    vin = ex(v_outline(LI + 0.6), X_J1, X_J2 - 0.1)
    vee = cx(LI + 0.3, X_J1, X_J2 - 0.1, LY).intersect(box(200, 600, CHAN_Y, LY + 28, -50, 50)).cut(vin, box(200, 600, CHAN_Y - 1, CHAN_Y + 3, -SLOT, SLOT))
    k = math.tan(math.radians(60))
    for s in (1, -1):                                                                                                   # hollow out behind the V-walls
        y0 = CHAN_Y + 1.6
        void = ex([(s * (SLOT + 4.2), y0), (s * 60, y0), (s * 60, y0 + k * (60 - SLOT - 4.2))], 200, 600).intersect(cx(LI, X_J1, X_J2, LY))
        vee = vee.cut(void)
    floor = [box(X_J1, SLOT_X[0], CHAN_Y, CHAN_Y + 1.6, -SLOT - 1, SLOT + 1), box(SLOT_X[1], X_J2 - 0.1, CHAN_Y, CHAN_Y + 1.6, -SLOT - 1, SLOT + 1)]
    floor.append(cx(LI + 0.3, X_J1, X_J2 - 0.1, LY).intersect(fuse([box(X_J1, X_J2 - 0.1, CHAN_Y, CHAN_Y + 1.6, *sorted((s * SLOT, s * 50))) for s in (1, -1)])))
    kn = [cx(3.0, x, x + w, *HINGE_L) for x, w in TOP_KN]
    feet = [arc_x(LR + 3.5, LR - 1, 130.6, 136, x, x + w, LY) for x, w in TOP_KN]
    room = [cx(3.6, x - 0.3, x + w + 0.3, *HINGE_L) for x, w in TOP_DKN]
    t = [arc_x(60, 30, 54, 126, 262, 474, LY), cx(1.1, 250, 490, *HINGE_L), *logo(LR - 1.0, LR + 1)]
    t += [arc_x(LR + 3, LR - 0.8, a - 1, a + 1, 264, 474, LY) for a in (-44, -36, 36, 44, 144, 152)]
    t += [rot_x(cz(2.0, 30, 50, x, LY), -a, LY, 0) for a in (-6, 186) for x in (254, 485)]
    t += [arc_x(LR + 1, LR - 0.7, 48.6, 51.4, 354, 380, LY)]                                                            # snap groove
    body = one(solid.cut(*room).fuse(vee, *floor, *sleeve, *kn, *feet).cut(*t))

    # fill door
    d = arc_x(LR + 2.4, LR + 0.3, 47, 128.4, 259.6, 476.2, LY)
    d = d.cut(*[cx(3.6, x - 0.3, x + w + 0.3, *HINGE_L) for x, w in TOP_KN])
    dk = [cx(3.0, x, x + w, *HINGE_L) for x, w in TOP_DKN] + [arc_x(LR + 4.5, LR + 0.4, 124, 129.6, x, x + w, LY) for x, w in TOP_DKN]
    lip = [arc_x(LR + 5, LR + 1, 47, 51, 350, 384, LY), arc_x(LR + 1, LR - 0.4, 49.2, 50.8, 355, 379, LY)]
    door = one(d.fuse(*dk, *lip).cut(cx(1.25, 250, 490, *HINGE_L)))
    return [("P09 launcher nose", "black", nose), ("P10 launcher body", "black", body), ("P11 fill door", "white", door)] + fan_bay() + [(f"P{k} AVENUE letters {t}", "purple", q) for k, t, q in zip((28, 29), ("left", "right"), logo(LR - 0.95, LR + 0.3))]


def fan_bay():
    pad = box(500, 545, 45.2, 52, -12, 12).cut(cx(BI, 490, 600, LY))
    key = arc_x(BI + 0.5, BI - 1.6, 87.5, 92.5, 503, 589, LY)
    bay = fuse([tx(BR, BI, 493, 598, LY), tx(BR, LR + 0.2, 478, 493.1, LY), cx(BI + 0.5, X_J2, 493, LY), tx(BI + 0.5, BI - 1.6, 498, 500, LY), pad, key])
    # bulkhead openings: air channel below, burst window above; then screw holes, wire hole and air intake
    t = [ex(channel_outline(LI), 480, 493.5), box(480, 493.5, LY - 11, LY + 9, -9, 9), cy(2.7, 44, 52, 506), cy(2.7, 44, 52, 520), cy(4.5, 40, 53, 536)]
    t += [box(x, x + 5, LY - 14, LY + 14, *sorted((s * 35, s * 50))) for s in (1, -1) for x in range(522, 592, 10) if not 552 < x < 562]
    t += [tx(BR + 1, BR - 0.8, x, x + 2, LY) for x in (508, 513)]
    t += [rot_x(cz(1.7, 30, 50, 485, LY), -a, LY, 0) for a in (-6, 186)]
    t += [rot_x(cz(1.7, 40, 50, 594.5, LY), -a, LY, 0) for a in (30, 150, 270)]
    bay = one(bay.cut(*t))
    # carrier: slides in from the rear with the fan and servo, held by the rear cap
    r = BI - CL
    car = fuse([cx(r, 500.1, 503, LY), cx(r, 556, 561, LY)] + [arc_x(r, 39.0, a - 6, a + 6, 502, 589.8, LY) for a in (50, 130, 215, 325)])
    car = one(car.cut(cx(21, 499, 504, FY), cx(FAN_R + 0.4, 503, 600, FY), box(499, 525, LY + 13.6, LY + 26.6, -18, 6), arc_x(BI + 1, BI - 2.0, 86.8, 93.2, 499, 592, LY),
                      cx(5, 555, 562, 52, 14), *[cx(6.5, 555, 562, LY + 34 * math.sin(math.radians(a)), 34 * math.cos(math.radians(a))) for a in (-15, 10, 90, 170, 195)]))
    cap = cq.Workplane("YZ").circle(BR).extrude(15).faces(">X").edges().fillet(6).val().translate(V(598.2, LY, 0))
    cap = cap.fuse(tx(BI - CL, BI - 6, 590, 598.4, LY)).cut(cx(BI - 6, 597, 610.5, LY), *[rot_x(cz(2.0, 34, 50, 594.5, LY), -a, LY, 0) for a in (30, 150, 270)],
                                                            *[box(609, 614, LY - 24, LY + 24, k * 9 - 2.2, k * 9 + 2.2) for k in range(-3, 4)])
    sh = extrude_z([(-11, -32), (11, -32), (6, 4), (-6, 4)], 0, 1.8)                                                    # drawn in (z, y), then turned to face x
    shutter = sh.rotate(V(0, 0, 0), V(0, 1, 0), 90).translate(V(494.2, LY + 20, 0)).cut(cx(3.1, 490, 500, LY + 20))
    return [("P12 fan bay", "black", bay), ("P13 rear cap", "black", one(cap)), ("P14 burst shutter", "white", one(shutter)), ("P31 fan carrier", "white", car)]


# ================================================================ grip, trigger, mode switch
KEYS = [(-26, 34, -27, 16.6, 2.6), (6, 38, -26, 16.6, 2.8), (26, 36, -28, 18.6, 3.4), (42, 36, -25.5, 18.8, 3.4), (54, 36.5, -28, 18.8, 3.4), (68, 36.5, -25.5, 18.8, 3.4),
        (80, 36, -28, 18.8, 3.4), (94, 36, -25.5, 18.6, 3.4), (110, 36.5, -28, 18.6, 3.4), (124, 38.5, -30, 18.8, 3.2)]          # x along the grip, back, front, half width, squareness


def grip_loft(off):
    wires = []
    for x, top, bot, w, p in KEYS:
        yc, h, w = (top + bot) / 2, (top - bot) / 2 - off, w - off
        pts = []
        for i in range(28):
            a = 2 * math.pi * i / 28
            c, s = math.cos(a), math.sin(a)
            pts.append(V(x, yc + h * math.copysign(abs(s) ** (2 / p), s), w * math.copysign(abs(c) ** (2 / p), c)))
        wires.append(cq.Wire.assembleEdges([cq.Edge.makeSpline(pts, periodic=True)]))
    return cq.Solid.makeLoft(wires, True)


def to_gun(s):
    return rot_z(s, GRIP_A, 0, 0).translate(V(GRIP_O[0], GRIP_O[1], 0))


def grip():
    out = to_gun(grip_loft(0))
    inn = to_gun(grip_loft(W))
    low = out.intersect(box(500, 700, -200, -39.2, -30, 30))
    neck = out.intersect(box(549, 597, -39.3, -21, -16.9, 16.9))
    body = low.fuse(neck).cut(inn)
    boss = [cz(4, *sorted((s * 9, s * 16.4)), x, -29) for x in (560, 591) for s in (1, -1)]
    boss = [b.intersect(box(549, 597, -39, -21, -16.9, 16.9)) for b in boss]
    t = [box(540, 575, -34, -20, -5, 5)] + [cz(2.0, *sorted((s * 8, s * 18)), x, -29) for x in (560, 591) for s in (1, -1)]
    ribs = [to_gun(box(x, x + 3.4, 33.6, 40, -8, 8)) for x in range(46, 112, 8)] + [to_gun(box(x, x + 3, -32, -26.8 + (1.2 if x > 100 else 0), -7, 7)) for x in (52, 80, 108)]
    hexes = [to_gun(box(x, x + 3, -14, 22, *sorted((s * 17.8, s * 22)))) for s in (1, -1) for x in range(40, 112, 10)]                 # side finger grooves
    lugs = [to_gun(box(114, 123.9, y, y + 7, -4, 4)) for y in (-28, 31)]
    ins = [to_gun(cx(2.0, 115, 130, y, 0)) for y in (-24, 34.5)]
    body = one(body.fuse(*boss, *lugs).cut(*t, *ribs, *hexes, *ins))
    base = to_gun(grip_loft(-0.8)).intersect(to_gun(box(118, 124, -50, 60, -40, 40))).translate(V(*[6.3 * f(math.radians(GRIP_A)) for f in (math.cos, math.sin)], 0))
    base = base.cut(*[to_gun(cx(1.7, 110, 140, y, 0)) for y in (-24, 34.5)], *[to_gun(cx(3.1, 127, 140, y, 0)) for y in (-24, 34.5)], to_gun(box(110, 140, -5, 5, -2, 2)))
    return [("P15 grip", "black", body), ("P16 grip base", "black", one(base))]


def trigger():
    blade = extrude_z([(507, -35), (517, -35), (516, -46), (512, -58), (505, -64), (502, -61), (507.5, -48)], -3.2, 3.2)
    t = fuse([blade, cz(4.2, -3.2, 3.2, *PIV), box(508, 516, -36, -29, -3.2, 3.2), box(512, 571, -29.5, -25.6, -3, 3)]).cut(cz(1.6, -5, 5, *PIV))
    pts = [(486, -39.2), (486, -57), (497, -69), (520, -73), (537, -66), (545, -52), (545, -39.2)]
    inn = [(490, -39), (490, -55.5), (499, -65), (519.5, -68.8), (534, -62.8), (541, -51), (541, -39)]
    guard = extrude_z(pts, -5, 5).cut(extrude_z(inn, -6, 6)).fuse(box(484, 496, -43, -39.2, -5, 5), box(534.5, 545, -43, -39.2, -13, 13))
    guard = guard.cut(cy(1.7, -45, -38, 490), cy(3.1, -60, -41.8, 490), *[f(r, a, b, 540, z) for z in (9, -9) for f, r, a, b in ((cy, 1.7, -45, -38), (cy, 3.1, -60, -41.8))])
    return [("P17 trigger", "white", one(t)), ("P18 trigger guard", "black", one(guard))]


def mode_switch():
    x, y = CAM
    lobe = cz(17, -4, 4, x, y).intersect(extrude_z([(x, y)] + [(x + 40 * math.cos(math.radians(a)), y + 40 * math.sin(math.radians(a))) for a in (-100, -90, -80)], -4, 4))
    cam = fuse([cz(7, -4, 4, x, y), lobe, cz(3.1, -28.2, 28.2, x, y), box(x - 0.9, x + 0.9, y - 1.8, y + 1.8, -32, 32)])
    shaft_cut = [cz(10, 4.01, 21.4, x, y).cut(cz(2.4, 0, 30, x, y)), cz(10, -21.4, -4.01, x, y).cut(cz(2.4, -30, 0, x, y))]
    cam = one(cam.cut(*shaft_cut, cz(9, 21.4, 28.3, x, y).cut(cz(2.4, 0, 30, x, y)), cz(9, -28.3, -21.4, x, y).cut(cz(2.4, -30, 0, x, y))))
    bore = box(x - 1.1, x + 1.1, y - 2.0, y + 2.0, -40, 40)
    knob = fuse([cz(10, 28.3, 31, x, y), box(x - 15, x + 3, y - 3, y + 3, 30.9, 34)]).cut(bore)
    lever = fuse([cz(6, -31, -28.4, x, y), extrude_z([(x, y - 5), (x, y + 5), (x - 78, y + 3), (x - 86, y), (x - 78, y - 3)], -30.8, -28.8), box(x - 86, x - 76, y - 6, y, -34, -28.8)]).cut(bore)
    turn = lambda s: rot_z(s, -11, x, y)
    return [("P19 cam and shaft", "white", cam), ("P20 mode knob", "black", one(knob)), ("P21 side lever", "black", one(turn(lever.fuse(cz(3, -30, -28.9, x, y))).cut(bore)))]


# ================================================================ stock
def stock():
    sb = lambda x: -39 - (x - 600) * 0.2816
    top = [(600.3, 18), (700, 15), (800, 10), (862, 6)]
    prof = top + [(862, sb(862) + 5), (606, sb(606) + 5), (600.3, -33)]
    body = extrude_z(prof, -20, 20)
    try:
        body = cq.Workplane(obj=body).faces("<Z or >Z").edges().chamfer(5).val()
    except Exception:                                      # keep the square edge if the kernel refuses the chamfer
        pass
    hole = cq.Workplane("XY").polyline([(676, -7), (798, -13), (824, -27), (820, -66), (804, -75), (708, -50), (678, -33)]).close().extrude(80).translate((0, 0, -40)).edges("|Z").fillet(7).val()
    collar = soft_box(600.3, 619, -36, 17, -25.5, 25.5, 4, 3)
    cheek = cq.Workplane("XY").polyline([(706, 10), (840, 3), (836, 14), (822, 18), (724, 22), (710, 20)]).close().extrude(27).translate((0, 0, -13.5)).edges("|X or |Z").fillet(2).val()
    tang = box(579, 595.5, 4, 30, -16, 16).fuse(box(590, 602, 4, 16, -16, 16))
    root = box(598, 612, 4, 16, -16, 16)
    whole = body.cut(hole).fuse(collar, cheek, tang, root)
    t = [cz(2.2, -30, 30, 588.5, y) for y in (12, 24)]
    for s in (1, -1):
        t += [box(836, 852, y, y + 3, *sorted((s * 19.2, s * 21))) for y in range(-88, -14, 9)]
        t.append(extrude_z([(630, -8), (662, -10), (662, -34), (630, -28)], *sorted((s * 19.2, s * 21))).cut(extrude_z([(632, -10), (660, -12), (660, -31), (632, -26)], -30, 30)))
    whole = whole.cut(*t)
    front = whole.intersect(box(500, 729.9, -200, 100, -50, 50))
    rear = whole.intersect(box(730, 900, -200, 100, -50, 50))
    tg = [box(725, 756, -4, 5, -8, 8), rot_z(box(725, 756, -70, -63, -8, 8), -15.7, 744, -66.5)]
    sk = [box(729, 756.6, -4.3, 5.3, -8.3, 8.3), rot_z(box(728, 756.6, -70.3, -62.7, -8.3, 8.3), -15.7, 744, -66.5)]
    pins = [cz(1.7, -30, 30, 744, 0.5), cz(1.7, -30, 30, 744, -66.5), cz(3.1, 17, 30, 744, 0.5), cz(3.1, 17, 30, 744, -66.5), cz(2.0, -16, -8, 744, 0.5), cz(2.0, -16, -8, 744, -66.5)]
    front = one(front.fuse(*tg).cut(*[cz(1.7, -30, 30, 744, y) for y in (0.5, -66.5)]))
    rear = one(rear.cut(*sk, pins[0].intersect(box(700, 800, -90, 20, -8, 30)), pins[1].intersect(box(700, 800, -90, 20, -8, 30)), *pins[2:], cx(2.0, 850, 863, -10), cx(2.0, 850, 863, -85)))
    pad = extrude_z([(862.2, 6), (874, 6), (877, 0), (877, sb(862) + 10), (873, sb(862) + 5), (862.2, sb(862) + 5)], -19.5, 19.5)
    pad = pad.cut(*[box(875.5, 880, y, y + 3.6, -17, 17) for y in range(-96, 0, 8)], cx(1.7, 860, 880, -10), cx(1.7, 860, 880, -85), cx(3.2, 868, 880, -10), cx(3.2, 868, 880, -85))
    return [("P22 stock front", "white", front), ("P23 stock rear", "white", rear), ("P24 butt pad (TPU)", "TPU", one(pad))]


# ================================================================ sight and gas block
def front_end():
    sight = extrude_z([(90, -16), (128, -16), (127, 6), (122, 18), (120, 36), (115, 36), (114, 22), (105, 22), (104, 36), (99, 36), (97, 18), (91, 6)], -10, 10)
    sight = sight.fuse(cx(17.5, 90, 128), box(98, 122, -22, -14, -5, 5), cy(1.8, 16, 31, 109.5))
    keep = [rot_x(box(80, 140, 12.6, 16, -1.5, 1.5), a, 0, 0) for a in (45, 135, 225, 315)]                             # thin ribs hold the tube, air between
    bore = cx(15.2, 80, 140).cut(*keep)
    sight = sight.cut(bore, cx(3.4, 80, 140, -19.5), cz(1.7, -30, 30, 109, 60), rot_x(cy(2.0, 10, 30, 124), 90, 0, 0))
    sight = sight.cut(cx(BAR_R + 0.15, 80, 140))
    gas = extrude_z([(186, -16), (214, -16), (218, 6), (214, 26), (204, 26), (190, 14)], -10, 10).fuse(cx(16, 188, 216), cx(7, 208, 225.8, 19), box(190, 212, -24, -12, -5.5, 5.5))
    gas = gas.cut(cx(BAR_R + 0.15, 180, 230), cx(3.4, 180, 230, -19.5), rot_x(cy(2.0, 10, 30, 201), 90, 0, 0))
    rod = pipe([(66, -19.5, 0), (225, -19.5, 0)], 3.0).cut(cx(2.0, 60, 240, -19.5))
    return [("P25 front sight", "black", one(sight)), ("P26 gas block", "black", one(gas)), ("P27 spark lead sleeve", "PTFE", one(rod))]


def printed():
    out = []
    for f in (receiver, cover, handguard, can_tube, launcher, grip, trigger, mode_switch, stock, front_end):
        out += f()
    return out


# ================================================================ screws: (name, solid of the plain shank, parts it must pass)
def screws():
    r3, r4 = 1.45, 1.95
    pol = lambda r, a, x, y, r0, r1: rot_x(cz(r, r0, r1, x, y), -a, y, 0)
    out = [(f"M3 halves {x:.0f}", cz(r3, -8.5, 24, x, y), "P01 P02") for x, y in BOSSES]
    out += [("M4 barrel", cz(r4, -23, 24, 394, 0), "P01 P02 S01")] + [(f"M4 stock {y}", cz(r4, -27, 25, 588.5, y), "P01 P02 P22") for y in (12, 24)]
    for s, half in ((1, "P01"), (-1, "P02")):
        z = lambda a, b: sorted((s * a, s * b))
        out += [(f"M3 cover {x} {half}", cz(r3, *z(18, 26), x, 28.5), half + " P03") for x in (409, 569)]
        out += [(f"M3 grip {x} {half}", cz(r3, *z(9, 26), x, -29), half + " P15") for x in (560, 591)]
        out += [(f"M3 handguard rear {y} {half}", cx(r3, 378, 389, y, s * d), half + " P04") for y, d in ((3, 20.8), (-31, 12))]
        out += [(f"M3 handguard side {x} {half}", cz(r3, *z(16, 24.5), x, 4.5), "P04 P05") for x in (246, 366)]
        out.append((f"M3 guard rear {half}", cy(r3, -41.5, -32.5, 540, s * 9), half + " P18"))
    out += [("M4 launcher front", cy(r4, 30, 52, 244), "P05 P09")] + [(f"M4 launcher rear {x}", cy(r4, 42, 52, x), "P03 P12") for x in (506, 520)]
    out += [("M4 can tube front", cy(r4, -41, -29, 328), "P07 P04"), ("M4 can tube rear", cy(r4, -41, -34, 412), "P07 P01 P02"), ("M3 guard front", cy(r3, -41.5, -32.5, 490), "P18 P01 P02")]
    out += [(f"M3 can front {a}", rot_x(cy(r3, 34.4, TO, 235), a, 0, 0).translate(V(0, AY, 0)), "P06 P07") for a in (110, 180, 250)]
    out += [(f"M3 launcher joint {x} {a}", pol(r3, a, x, LY, 33, 44), p) for a in (-6, 186) for x, p in ((254, "P09 P10"), (485, "P10 P12"))]
    out += [(f"M3 rear cap {a}", pol(r3, a, 594.5, LY, 37.5, 45), "P12 P13") for a in (30, 150, 270)]
    out += [(f"M3 grip base {y}", to_gun(cx(r3, 116, 126, y)), "P15 P16") for y in (-24, 34.5)]
    out += [(f"M3 stock joint {y}", cz(r3, -15, 16, 744, y), "P22 P23") for y in (0.5, -66.5)]
    out += [(f"M3 butt pad {y}", cx(r3, 852, 867, y), "P23 P24") for y in (-10, -85)]
    return out
