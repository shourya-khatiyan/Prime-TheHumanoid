# Rear mount plate review: shoulder (Rev 1.4) and shoulder v6

Date: 2026-11-28. Nothing was generated or changed. All numbers below come from running each generator's `build()` and measuring the solids, without writing any files. Scripts used: `measure_v1.py`, `measure_v6.py`, and v1's own `check()`.

The motor and encoder numbers come from `body parts/measurements/eaglepower-la8308.md` and `body parts/measurements/encoder-meukron.md`.

## Short answer

| Question | Answer |
|---|---|
| Is the v1 axial length wrong? | **No.** The 18.4 mm plug matches the measured motor exactly (see §1). The plate is bulky because it is about 93–95 % solid through most of its depth, not because it is too long. |
| Is the v6 plate right? | **No.** It is 16.3 mm thick only because its model shortens the magnet cover from the measured 6.5 mm to 2.95 mm. Against the measured motor, the cover goes 78 mm³ into the encoder board and 24 mm³ into the chip. |
| Which number is right, 13.2 or 9.65 behind the mount face? | The only recorded measurement is **13.2** (MEASURED, 2026-10-31). Nothing records the 9.65 that v6 uses. One depth-gauge reading settles it (§4). |
| What is wrong with v1 that must be fixed? | The stator-screw heads are buried under plate material, so the motor cannot be screwed on. The printed plug has zero clearance. Bed-face bridges are not named. Tapped holes are drawn at major diameter. The plate is 132 g solid in PETG. |
| What should the fixed plate look like? | v1's interfaces and length, with v6's ribbed, hollow construction, plus rear access to the stator screws (§5). |

## 1. Axial stack behind the motor mount face (v1)

Z = 0 is the plate's rear face. Values are from the v1 solids.

| Item | Z from | Z to | Length | Source |
|---|---|---|---|---|
| Encoder lid (recessed into the rim) | 0.0 | 2.0 | 2.0 (0.5 at the Ø32 centre) | model |
| Air behind the PCB | 2.0 | 2.5 | 0.5 | model |
| Meukron PCB | 2.5 | 4.1 | 1.6 | thickness ASSUMED |
| AS5047P chip | 4.1 | 5.2 | 1.1 | catalogue TSSOP-14 |
| Air, chip to cover face | 5.2 | 6.2 | 1.0 | measured on the solids: **1.000** |
| Magnet cover Ø10 | 6.2 | 12.7 | 6.5 | **MEASURED** |
| Hex cap, 17.3 across flats | 12.7 | 19.4 | 6.7 | **MEASURED** |
| Plate motor face | 18.4 | | | |
| Shim pack, nominal | 18.4 | 19.4 | 1.0 | design |
| Motor body, flat to flat | 19.4 | 46.9 | 27.5 | **MEASURED** |
| Front stub | 46.9 | 55.8 | 8.9 | **MEASURED**. The solid ends at 55.8 |

Check: 2.0 + 0.5 + 1.6 + 1.1 + 1.0 + 13.2 = 19.4 behind the mount face. Take away the 1.0 shim and the plate is 18.4. That is what v1 draws. The arithmetic is right.

Other axial numbers I checked:

- **Shim rule** `shim = 1.0 + (28.5 − reading)`. With the 1.0 pack fitted, the reading is 1.0 + L. The hub then lands at 18.4 + (28.5 − L) + L = 46.9 for any motor length L. Correct.
- **M4 × 16 stator-screw engagement.** The head is at Z 8, so the tip is at Z 24. Engagement is 24 − (18.4 + shim): 5.1, 4.6 and 4.1 mm at the 0.5, 1.0 and 1.5 packs. Matches calc §9.
- **Rotor to plate:** 0.49 mm. **Chip to cover:** 1.00 mm. **Rotor to housing:** 1.25 mm radial. **Sun-1 to carrier-1 front:** 1.50. **Labyrinth:** 0.50 radial. All are measured on the solids and all agree with the docs.
- **Sun-1 to carrier-1 rear** measures 1.04 mm. That is the radial gap between the tooth tips and the carrier bore. It is not an axial error. The axial gap is the 1.5 the docs give.

**How much length can be removed:** about 0.5 mm, by dropping the air behind the PCB. That needs the board's back side to be flat, and the board has not been measured. Everything else in the stack is a measured part. So the length stays 18.4 unless the 13.2 turns out to be wrong.

## 2. Shoulder (v1) rear plate: what is right and what is wrong

### Right

- The interface to the machined housing: Ø94.5 plug from Z 2 to 18.4, a Ø100 × 2 rim, and 8 radial M3 at Z 6 on 22.5° + 45° steps. The housing in milling pack A is cut for exactly this, so the fix keeps it.
- The bores: Ø21.1 over the hex (corners 20.1, 0.50 radial) and Ø11 over the cover (0.50 radial).
- The Meukron rhombus, with diagonals 24 and 19, matches the measurement. So do the lid's 4 × M2 on Ø54, the stator's 4 × M4 on Ø40 (FITTED), the cable groove at 0°, and the 15 mm phase-lead slot at 180°.
- The torso interface: 6 × M4 on Ø76 and 2 × Ø4 dowels.
- The shim rule, the screw engagement, and the encoder air gap (§1).

### Wrong

| # | Problem | Measured | Why it matters |
|---|---|---|---|
| A1 | **The stator-screw heads are buried.** The countersink seat is at Z 8. The PCB pocket floor is at Z 6.3, and outside that ±15.3 square the plate is solid down to the lid recess at Z 2. Nothing opens from the rear down to the heads. | **196 mm³** of plate inside a Ø8 cylinder over each of the 4 heads. The PCB corner also covers 32 mm³ of each head. | The M4 screws cannot be put in, so the motor cannot be bolted to the plate. The model's `check()` does not see this because it tests overlap, not access. |
| A2 | **The plate is bulky.** Only a 3 mm front pocket (r 26–40) is removed. | 103.7 cm³: **132 g PETG**, 280 g 6082. The section is 91–95 % solid from Z 6.5 to Z 14. | v6's hollow plate does the same job at 69 g. |
| A3 | **The printed plug has no clearance.** It is drawn at Ø94.5 for a metal H7/k6 fit. | Gap to the housing is **0.000**. | Milling pack A says the plate is 3D-printed for this build. A PETG plug at the nominal size will not enter a Ø94.5 H7 bore. The proven PETG clearance is 0.30 mm per side. The 8 radial screws then centre it. |
| A4 | **The bed face is not named, and either choice leaves an unnamed bridge.** | The rear face carries a Ø60.1 × 2 lid recess and the PCB pocket. The front face has the 3 mm lightening pocket. | Printed rear face down, the roof over the lid recess is a 60 mm bridge. Printed front face down, the pocket roof is the bridge. The gates require a named bed face and named bridges. |
| A5 | **The tapped holes are drawn at major diameter:** M2 at Ø2.0, radial M3 at Ø3.0, torso M4 at Ø5 for a helicoil in metal. | — | In PETG these do not cut a thread. Use a tap-drill size or heat-set inserts. The PCB bosses (Ø2.5) are already right. |
| A6 | **The M3 × 6 PCB screws run past the bottom of the hole.** | The tip is at Z 8.5 and the hole ends at 8.0. The overlap is 11.8 mm³ per screw. | Each screw bottoms out 0.5 mm before it clamps. Deepen the hole or use M3 × 5. |
| A7 | **The radial countersinks sit close to the housing's rear edge.** | The head reaches Z 3.0, and the housing ends at Z 2.0. | 1.0 mm of edge is acceptable in 6082. It is fragile on a PETG fit-check housing. The housing is not changed, so this is a note only. |
| A8 | **`cad/mass.txt` is stale.** It shows the plate at 124.6 g, a magnet holder, M4 × 10 stator screws, M2.5 PCB screws, and a 2,407 g total. | The live `check()` gives 2,568 g, with the plate at 280 g in 6082. | `parts.md` already uses 2,568. The mass file was never rewritten. |

### Outside the plate, but it blocks the build

- **B1. Sun-1 does not match the real rotor.** Sun-1 is drilled 4 × M3 on Ø31 and Ø25. The measured rotor holes are 4 × M2 on Ø38. `parts.md` says to "fit the pattern the rotor has", but the Ø40 sun-1 flange cannot hold an M2 countersink on Ø38: the head (Ø4) would run 1 mm off the edge. v6 uses the M2 / Ø38 pattern correctly. Sun-1 is a separate fix from this plate.

## 3. Shoulder v6 rear plate: what is right and what is wrong

v6 is a different actuator: a Ø104 cycloid. Its plate is face-bolted to the housing with 8 × M3 × 22 on Ø99, so it does not interchange with v1. It is worth reviewing because the user asked which one is right, and because its construction is better.

### Right

- **The hollow construction:** a 2.2 mm skin, a wall around the hex, 8 × 4 mm ribs at 22.5° + 45° (lined up with the housing screws), a 3 mm clamp ring, and bosses at every motor screw and housing screw. It is one solid, 54.5 cm³, **69 g PETG**, 27–42 % solid by section. This is the part to copy.
- The rotor bolt pattern is M2 on Ø38, which matches the measurement.
- It uses the same measured bores (Ø21.1 and Ø11), rhombus, lid circle, cable groove and phase slot.

### Wrong

| # | Problem | Measured | Why it matters |
|---|---|---|---|
| C1 | **The magnet cover is drawn 2.95 mm long. Measured, it is 6.5.** `COVER_FACE = LID_OUTER + ENC_Z + 0.35` sets the cover from the encoder pocket, not from the motor. The code comment calls the 13.2 "an october note". It is the MEASURED row of the motor sheet. | Drawn protrusion past the mount face is **9.65**. The measurement is **13.2**, a difference of 3.55 mm. | With the real cover, it hits the board by **78 mm³** and the chip by **24 mm³**. The cover face would sit at Z 3.1, inside the board, which spans Z 2.5–4.1. v6's "chip to magnet cover 1.45 mm" passes only because the envelope was shortened. The gate rule says "printing the constant that was typed is not a measurement". The v4/v5 plate was 19.4 mm thick, and that was correct. |
| C2 | **The stator-screw heads are buried**, the same as A1. | **196 mm³** over each head, and 32 mm³ of board. | The motor cannot be bolted on. The stator screws are not in the model at all, so the screw check never saw them. |
| C3 | **The M4 stator screws, M2 lid screws and M3 PCB screws are missing from the model and from `bom.md`.** | — | The BOM is incomplete, and these screws are not checked. |
| C4 | **The PCB boss holes are Ø3.4.** | `cyl(1.7, …)` | An M3 screw passes freely and does not bite. They need Ø2.5 tapped, or a nut. |
| C5 | **The bed face is the outer face, with the Ø60.1 × 2 lid recess and the PCB pocket on it.** | — | The roof over the lid recess is a 60 mm bridge, and it is not named. Same as A4. |
| C6 | **There is no torso interface.** There are no M4 inserts and no dowels. | — | That is fine on the stand. It is not fine on the torso. |

## 4. The one measurement that decides it

The two designs disagree only on how far the hex and the glued cover stand out behind the stator mounting face:

- **13.2** (6.7 hex + 6.5 cover), MEASURED 2026-10-31. Used by v1, v4 and v5.
- **9.65** (6.7 hex + 2.95 cover). Used only by v6, with no measurement behind it.

To check: put the vernier's depth rod on the flat stator mounting face and read the depth to the face of the Ø10 cover.

- If it reads about **13.2**, v1's 18.4 mm length is right, and v6's plate must go back to 19.4 mm or it crushes the encoder board.
- If it reads about **9.65**, v1's chip-to-magnet air becomes 4.55 mm. That is outside the AS5047P's 0.5–3 mm range, so the v1 plate should be 3.5 mm shorter, about 14.9.

The cover's wall thickness is still not measured. The real magnet-to-die gap is therefore the 1.0 mm air plus that wall.

## 5. Proposed fix: shoulder rear plate Rev 1.5

This is not built yet. It would go in a new folder, per the guide's rule that a printed design stays. It keeps everything the machined housing and the motor need, and changes only the plate.

| Keep from v1 (Rev 1.4) | Value |
|---|---|
| Plug and rim | Rim Ø100 × 2 (Z 0–2); plug Z 2–18.4, **printed at Ø93.9** (0.30 per side, the proven PETG plug fit); later metal plate Ø94.5 k6 |
| Radial screws | 8 × M3 at Z 6, 22.5° + 45°, 6 mm thread, through the existing housing countersinks |
| Motor | 4 × M4 CSK on Ø40, head seat at Z 8; shim pack and shim rule unchanged; bores Ø21.1 / Ø11 unchanged |
| Encoder | Meukron rhombus 24 / 19, PCB pocket, lid 4 × M2 on Ø54, cable groove 0°, phase slot 180° |
| Torso | 6 × M4 on Ø76, 2 × Ø4 dowels |
| Length | 18.4, unless §4 reads 9.65 |

| Change | How |
|---|---|
| Rear access to the stator screws (A1) | A Ø8.6 counterbore from the rear face down to the Z 8 head seat at each of the 4 screws. Measured gate: 0 mm³ of plate over each head. Build order: stator screws first, then the PCB, whose corner overlaps the heads. |
| Hollow body (A2), copied from v6 | Pockets open to the rear between 8 ribs (4 mm) lined up with the radial screws. A ≥ 2.4 mm floor at the motor face. A 3 mm outer wall, thickened to a boss at each radial screw so the 6 mm thread stays in plastic. A wall ≥ 2.65 mm around the Ø21.1 / Ø11 bores. Bosses at the stator screws and the torso inserts. Target ≤ 65 g PETG, against 132 g now. Every load wall ≥ 1.35 mm, as the gates require. |
| Bed face (A4) | Motor face down. The hex and cover bores then open at the bed, and the rear pockets and the lid recess open upward with no supports. Two short bridges would be named in `checks.txt`: the Ø11 → Ø21.1 step (about 5 mm) and the PCB pocket floor over the Ø11 hole. The front 3 mm pocket is removed. |
| Print holes (A5, A6) | M2 lid holes Ø1.7 pilot. Radial M3 Ø2.5 tapped. Torso M4 heat-set inserts, with a helicoil only on the later metal plate. PCB holes Ø2.5 × 6.5 deep, or M3 × 5 screws. |
| Report (A8) | Rewrite `mass.txt` and `checks.txt` from the new run. The new `checks.txt` gets: stator head access, cover-to-chip air at the 0.5, 1.0 and 1.5 shims (against the measured 13.2 envelope), rotor clash, solid count, bed size, solid mass, and a fit coupon for the Ø93.9 plug in the Ø94.5 bore. |
| BOM | Add the screws and inserts that are actually fitted. List the stator screws as M4 × 16 ISO 10642. |

**Not covered by this fix:** sun-1 (B1), and v6's own plate (C1–C6). Either can be done next. Fixing v6 means going back to 19.4 thick, adding the head access, adding the missing screws and Ø2.5 PCB bosses, and keeping its rib layout.

**Not run:** no finite-element check, and no print on the machine.
