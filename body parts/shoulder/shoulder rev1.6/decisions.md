# Shoulder Rev 1.6

This is Rev 1.5 (`body parts/shoulder/shoulder rev1.5`) plus three gearbox changes from `../shoulder rev1.5/v1-end-to-end-review.md`: §4.1, §4.3 and §5.1. The rear end, the ratios (6:1 × 5:1 = 30:1), the bearings and the arm interface are unchanged. The numbers are from `cad/checks.txt` and `cad/calc.txt`.

The rotor turns sun-1. The planet-1 set rolls in ring-1 and turns carrier-1 and sun-2. The planet-2 set rolls in ring-2 and turns carrier-2, which is the arm flange.

## 1. Sun-1 bolts to the real rotor pattern (review §5.1)

The measured rotor holes are 4 × M2 on Ø38. Rev 1.4 and 1.5 drilled sun-1 M3 on Ø31 and Ø25, which this motor does not have.

| | Rev 1.5 | Rev 1.6, measured on the solids |
|---|---|---|
| Sun-1 flange | Ø40 | **Ø45**, 1.60 mm of steel outside each M2 head |
| Screws | 4 × M3 × 5 CSK | **4 × M2 × 6 CSK, ISO 14581**, 3.00 mm of thread in the rotor, tip 1.50 mm from the stator |
| Partition labyrinth | Ø41 H8 | **Ø46 H8**, 0.50 mm radial (unchanged gap) |
| Carrier-1 rear thrust washer | Ø48 / 42 | **Ø55 / 47**, 0.50 mm outside the labyrinth bore, 1.41 mm from the sun-1 flange |

Slip at the 50 N·m proof: the four M2 screws at 0.35 N·m hold about 10 N·m against 1.85 N·m of motor torque, a safety factor of 5.4 (calc §6). The M2 preload uses T = K F d with K = 0.20. That is an assumption, because the VDI table in calc has no M2 row.

The angular position of the rotor holes is not measured. The model puts them at 0°, 90°, 180° and 270°. Sun-1 is symmetric, so any start angle works, but check that the holes are really 90° apart.

The motor envelope changed to carry those screws: the hub disc is 4 mm thick and the stator envelope stops 4.5 mm behind the hub face. Both are assumed. The real holes are measured deeper than 6 mm.

## 2. Ring-2 is its own ring (review §4.1)

The cartridge was always one straight Ø85 bore, with ring-2 cut inside it between the two 61813s. Ring-2 is now a separate **Ø85 × 10.4 ring**, the same kind of part as ring-1.

| | Measured / computed |
|---|---|
| Ring-2 in the cartridge bore | seated, 0.00 gap |
| Gap to each 61813 outer ring | 0.30 mm both sides |
| Planet-2 to ring-2 mesh | 0.02 mm (the 0.05 per-mesh backlash) |
| 2 radial dowels, ISO 8734 Ø3 × 5, at 22.5° and 202.5° | 2.97 mm into the ring rim (root at r 37.25). The outer end is 0.07 mm inside the Ø89 spigot, so the housing bore captures it |
| Dowel load at the 40 N·m proof reaction | 471 N each: shear 67 MPa, bearing 78 MPa on the 2 mm cartridge wall, 52 MPa in the ring |

**What this saves the shop:** the cartridge is now a turned 20MnCr5 part with **no heat treatment**. No masking, no tapping before carburizing, and no finishing of Ø89 and Ø85 after heat treatment. The selective Ø85 bore (measured bearing OD +3/+10 µm) is cut once. The ring OD is ground to that same bore, from 0 to −5 µm.

**Fitting:** slide ring-2 into the bore, line up the holes, and press the two dowels in from outside. The dowels are m6 in an H7 hole in the ring, and a slip fit in the cartridge wall. Then the cartridge goes into the housing, whose bore traps them.

**For the printed fit check,** the ring-2 STL is Ø84.4 (0.30 mm per side, the proven PETG fit). The STEP keeps the steel Ø85.

## 3. Planet pins pressed into one carrier half (review §4.3)

| | Rev 1.5 | Rev 1.6 |
|---|---|---|
| Carrier-1 | R7 in both 3 mm plates | **R7 in the rear plate, H7 slip in the front plate** |
| Carrier-2 | R7 in the rear half (on its 1.0 shoulder) and R7 in a blind front hole with a 0.3 mm end gap and a ground vent flat on each pin | **R7 in the rear half only. Front-half holes H7, through to the arm face. No vent flats, no blind reaming** |

The pins still cannot walk. The rear half presses them, and carrier-2 also has its shoulder. The front half now slides onto the three pins and is located by them.

The pins become **shear keys** between the halves: 741 N per pin at 50 N·m, which is 15 MPa of shear and 15 MPa of bearing over the 6.00 mm in the front half. The carrier-2 M4 clamp, which had the lowest slip margin in the actuator (SF 1.4), no longer carries the torque. Keep the 4.0 N·m.

There is no geometry change here apart from carrier-2's through holes. R7 and H7 both draw as Ø8.0 nominal. The fit goes on the drawings.

A finding while checking: v1 `parts.md` says carrier-1 pins have "6 mm of press in each" plate. The model plates are 3 mm thick, so it is 3 mm. 3 mm of R7 holds at least about 590 N axially (at the 4 µm minimum interference). Spur gears put no axial load on the pins.

## 4. Assembly verification and fixes (2026-12-02)

The gates used to check only the finished pose. The generator now also runs the whole build order (`ASSEMBLY`, 40 steps). It slides every part in along its insertion direction, every 0.5 mm, with an overlap limit of 0.05 mm³, and lays a 40 mm hex key along every screw. The steps and torques are in `assembly.md`. All steps are clear and every key reaches.

Each fix was tested by switching it off in memory: the check then fails, so the check is real.

| Found | Fix | Measured now | With the fix off |
|---|---|---|---|
| The 8 cartridge screws sat under the front cover. The cover could not stay on while they were tightened, and the gearbox could not come out without releasing the bearing preload | 8 × Ø6.2 access holes in the cover over the screws. The lip still clamps the front outer ring | key through the cover: 0.0 mm³; lip on the outer ring: 0.00 | 19.6 mm³ in the key's path |
| The rotating 61813 inner rings ran 0.30 mm from the fixed ring-2 faces, against up to 0.27 mm of C3 axial play. The model also used d1 70 instead of SKF's 71.4 | Bearings drawn at the SKF lands, d1 71.4 / D2 80.3. Ring-2 gets a 45° tooth-end chamfer from r 36.2 to the tip at r 35.0, on both faces. The pitch circle is touched only within 0.2 mm of each face | axial room to ring-2: 0.80 rear and front | 0.30 |
| The phase leads leave the motor at an unmeasured angle, and the motor had only 4 positions | 8 stator holes in the plate and the shims, 45° apart, so the motor has 8 positions. The lead slot is now an arc, r 26.1–32.0, from 145° to 215°. The rear lead groove starts at r 26.1 | slot clear at r 30 from 145.5° to 214.5°; margin at the worst lead angle +1.4°; wall to the 180° counterbore 1.40 | −41.6° margin |
| With the wave spring fitted before carrier-1, the planet-1 tips (r 36.80) scrape the spring bore (r 36.58) for 12 mm | Order: carrier-1 first, then the spring (`assembly.md` step 25) | sweep clear | 0.56 mm³ per sample (this is why the limit is 0.05) |
| Ring-2 dowels needed two blind holes to line up | Drill and ream through the cartridge into the fitted ring (step 14) | — | — |
| Printed bores that take steel parts are at metal size | Fit coupon, parts 51.1–51.3: Ø85 / Ø65 in steps of 0.15, Ø12 / Ø8 at −0.1 to +0.2. Print offsets stay as they are until the coupon has been tried | — | — |

Both stages meet the planetary assembly condition: (18 + 90) / 3 = 36 and (18 + 72) / 3 = 30 (calc §11).

The plate is 71.9 g of PETG, up from 69.7, because of the 4 extra stator bosses. It is still one solid.

## Still open

These are from review §6, and none of them changes geometry:

- **Ring heat treatment:** A (as drawn, carburized), B, or C (42CrMo4 QT, EDM after hardening, nitrided). The drawings stay at A until you choose.
- **C8 lead crowning** on the stage-2 hobs.
- **DIN 988 thrust washers** (review §4.4): not done. The washers are still laser-cut specials, now Ø55/47 for carrier-1 rear.
- **Which stage skipped on the printed build, and what it was printed in.**

## Reprint, from Rev 1.5

| Part | Why |
|---|---|
| 15 Housing | Labyrinth Ø46 |
| 18 Sun-1 | Ø45 flange, M2 on Ø38 |
| 33 Cartridge | No ring inside, 2 radial dowel holes |
| 49 Ring-2 | New separate ring (print at Ø84.4) |
| 42 Carrier-2 front | Through pin holes |
| 08 Rear plate | 8 stator positions, arc lead slot (2026-12-02) |
| 45 Front cover | 8 access holes (2026-12-02) |
| 51 Fit coupon | New, print first |

The lid, ring-1, carriers 21, 22 and 32 and the planets are unchanged from Rev 1.5. Ring-2 (49) also gets its tooth-end chamfers.

**Not run:** finite-element check, a print on the machine, a torque test of steel gears.
