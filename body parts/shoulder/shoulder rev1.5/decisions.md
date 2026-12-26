# Shoulder Rev 1.5

This is the Rev 1.4 planetary from `body parts/shoulder/shoulder rev1.4` with a new rear end. The gearbox, the bearings and the arm interface are unchanged. Every number below is from `cad/checks.txt` or `cad/calc.txt`.

The rotor turns sun-1. The planet-1 set rolls in ring-1 and turns carrier-1 and sun-2. The planet-2 set rolls in ring-2 and turns carrier-2, which is the arm flange. The torso load goes: carrier-2, the two 61813, the cartridge, the housing, 8 radial M3, the rear plate, the torso screws.

## Why the rear end changed

The glued Ø10 cover on the motor hex was sized from an online figure and has been removed. The magnet now sits bare on the hex face. The hex was re-measured at 6.7 mm past the stator mounting face.

The magnet itself is not measured. Meukron ships its AS5047P kit with a diametric magnet of Ø6 or Ø8 mm, depending on stock, and other AS5047P boards use 2.5 mm thick magnets. The model uses Ø8 × 2.5, the larger of the two. Caliper the real magnet and change `MAG_D` and `MAG_T`.

Behind the mounting face the stack is now 9.2 mm (6.7 hex + 2.5 magnet) instead of 13.2. Measured from the rim's rear face:

| Face | z (mm) |
|---|---|
| Lid | 0 – 2.0 |
| Board | 2.5 – 4.1 |
| Chip top | 5.2 |
| Magnet face | 6.2 |
| Hex face | 8.7 |
| Plate motor face | 14.4 (Rev 1.4: 18.4) |
| Stator mounting face | 15.4 |

The 0.5 mm of air behind the board stays. It is where the M3 screw heads sit, even though the board itself has nothing standing out.

The plate is 4.0 mm shorter. The housing's rear end is 4.0 mm shorter to match, so the motor and the gearbox keep their spacing. The actuator is **99.9 mm** long (Rev 1.4: 103.9). The radial screws stay at z 6 from the rim, and the housing countersinks are unchanged.

## Faults in Rev 1.4 that this fixes

| Rev 1.4 | Rev 1.5, measured |
|---|---|
| 196 mm³ of plate over each M4 stator-screw head. The motor could not be screwed on. | A Ø9.4 counterbore from the rear face to the head seat at z 8. **0.0 mm³** over each head. The ISO 10642 M4 head is Ø8.96 at most. |
| Solid plug, 132 g PETG | Hollow plug: 2.4 mm floor at the motor face, 3 mm outer wall, 12 ribs of 4 mm, bosses at every screw. **69.7 g** PETG, one solid. |
| Plug drawn at Ø94.5 in a Ø94.5 bore (the metal k6 fit) | Printed at Ø93.9: **0.30 mm** per side on the solids, the proven PETG plug fit. The 8 radial screws centre it. |
| M3 pan heads (k 2.4) in a 1.95 mm space, hitting the lid | ISO 7380 M3 × 5 button heads (k 1.65). **0.35 mm** to the lid. |
| PCB screw tip 0.5 mm past the bottom of its hole | Hole to z 7.7, tip at 7.5. The tip is **1.20 mm** from the rotor. |
| Tapped holes drawn at major diameter | Tap drill sizes: M3 Ø2.5, M2 Ø1.7. The torso holes are Ø5.6 for M4 heat-set inserts. |
| No bed face named | Motor face down. See the print section. |

## Clearances across the shim pack

The 0.5–1.5 mm shim moves only the motor and sun-1.

| Shim | Chip to magnet | Hex/magnet to plate | Sun-1 to carrier-1 front | M4 thread in motor |
|---|---|---|---|---|
| 0.5 | 0.50 | 0.35 | 1.69 | 5.32 |
| 1.0 | 1.00 | 0.50 | 1.50 | 4.82 |
| 1.5 | 1.50 | 0.56 | 1.00 | 4.32 |

The AS5047P wants 0.5–3 mm of air. The first run of the gate found the hex face touching the bore roof on the 0.5 shim (gap 0.00). The roof was moved back to z 7.85, which is the hex face on the thinnest shim, less 0.35.

## Printing the plate

- **Bed face:** the motor face. The cells, the lid recess, the board pocket and the counterbores all open upward, so none of them need support.
- **Rim:** the Ø100 rim is a ledge 3.05 mm wide, 12.4 mm above the bed. Use support under the rim only, because that face seats on the housing.
- **Named bridge:** the roof of the hex bore at z 7.85. It spans Ø21.1, with the Ø11 magnet hole in the middle.
- **Radial M3 holes:** horizontal Ø2.5. Only their top arch overhangs.
- **Torso threads:** M4 heat-set inserts, pressed from the rear face, 9 mm deep. A later 6082-T6 plate would use helicoils.

## Build order (rear end)

1. Fit the shim pack and screw the motor to the plate with 4 × M4 × 12, from the rear through the counterbores.
2. Put the board on its bosses with 4 × M3 × 5 button heads. The board corners overlap the counterbores, so the motor screws go in first.
3. Slide the plate and motor into the housing's rear bore until the rim seats. Fit 8 × M3 × 8 radially.
4. Fit the lid with 4 × M2 × 4.

## Reprint

Only **08 rear plate** and **15 housing** (rear end 4 mm shorter) change. The gears, carriers, cartridge, cover and lid are the Rev 1.4 parts, but they sit 4.0 mm further back.

## Open

- Caliper the magnet's diameter and thickness, and check whether it sits on the hex face or partly inside it.
- The board thickness of 1.6 mm is assumed.
- Sun-1 is still drilled M3 on Ø31 and Ø25, but the rotor holes are M2 on Ø38. This is in the end-to-end review.
- Not run: no finite-element check, and no print on the machine.
