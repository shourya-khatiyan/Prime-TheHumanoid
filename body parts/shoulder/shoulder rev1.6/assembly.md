# Shoulder Rev 1.6: assembly

**This order has been checked in the model.** `cad/gen_actuator_3mf.py` runs it as the `ASSEMBLY` table:

- **Sweep:** each step's parts are slid in along their insertion direction, every 0.5 mm, against everything already fitted. Any overlap above 0.05 mm³ fails.
- **Key check:** for every screw, a 40 mm hex key or bit is laid along its axis, and anything in the way fails.

All 40 steps are clear, and every key reaches. The lines are in `cad/checks.txt` under "assembly". If the order changes, change the table and re-run it. The generator will not export when a step is blocked.

**Not run:** a real build. Print the fit coupon (part 51) first, and see the end of this file.

## Before you start

1. **Print the fit coupon** (51.1–51.3) and try each bought part in it:
   - a 61813 outer ring in the Ø85.0 / 85.15 / 85.3 bore;
   - a 61813 bore on the Ø65.0 / 64.85 / 64.7 boss;
   - an HK0810 cup in the Ø12 holes, and a planet pin in the Ø8 holes.

   Write down which step fits. The printed parts are drawn at the metal sizes, except the plate plug and ring-2, which already have 0.30 mm per side.
2. **Rotor holes:** check that neighbouring M2 holes on the rotor hub are 26.9 mm apart (opposite holes are 38). Sun-1 is drilled at exactly 90°.
3. **Lead angle:** stand the motor on its stator face and note where the phase-lead cover leaves the rear face, measured from one stator hole. The plate has 8 stator positions, 45° apart, and the lead slot is an arc from 145° to 215°. Pick the position that puts the lead cover inside the arc. The model shows one always exists, with 1.4° to spare at the worst angle.
4. **Metal ring-1 only:** heat the housing to about 80 °C before step 13. The K6 fit is an interference at room temperature and a 44–81 µm clearance at 80 °C (calc §5). For the printed fit check, press it.

## Bench sub-assemblies

| # | Step | From | Tool, torque | Checked |
|---|---|---|---|---|
| 1 | Rear plate on the bench, motor face up | — | — | |
| 2 | Shim pack (8 holes) onto the plate | front | — | clear |
| 3 | Motor onto the shims, in the position from "Before you start" step 3 | front | — | clear |
| 4 | 4 × M4 × 12 countersunk, through the plate counterbores into the motor | **rear** | 2.5 hex, ≤ 2.0 N·m, Loctite 243 | key reaches |
| 5 | Sun-1 onto the rotor hub. The Ø2.9 stub goes into its bore | front | — | clear |
| 6 | 4 × M2 × 6 ISO 14581 into the rotor | front | T6, 0.35 N·m, Loctite 243 | key reaches |
| 7 | Carrier-1 rear half on the bench. Planet-1 gears with HK0810 and both washers onto it | front | — | clear |
| 8 | Planet-1 pins pressed through the planets into the rear half (R7) | front | press | clear |
| 9 | Carrier-1 front half (with sun-2) slides onto the pin ends (H7) | front | — | clear |
| 10 | 3 × M3 × 10 countersunk into the posts | front | 2.0 hex, 1.2 N·m, Loctite 243 | key reaches |
| 11 | Carrier-2 rear half: press the rear 61813-2Z onto the hub **from the rear**. Press the planet-2 pins in from the front onto the 1.0 shoulder. Add the planet-2 gears, needles and washers | as noted | press | clear |
| 12 | Carrier-2 front half, arm face down: press the front 61813-2RS1 onto the hub from the rear. The homing magnet goes in the rim | rear | press, epoxy | clear |
| 13 | Cartridge on the bench. Press the 2 × Ø4 cartridge dowels in from the rear. Slide ring-2 into the Ø85 bore from the front | front | — | clear |
| 14 | Ring-2 dowels: with ring-2 in place, **drill and ream Ø3 through the cartridge wall into the ring, 3 mm deep**, at the 2 marked places. Press in 2 × Ø3 × 5 | radial | drill, press | key reaches |
| 15 | Carrier-2 rear sub-assembly into the cartridge **from the rear**: the planets find ring-2 | rear | turn it slowly | clear |
| 16 | Carrier-2 front sub-assembly in **from the front**: it slides over the three pin ends (H7), and its bearing enters the Ø85 bore | front | — | clear |
| 17 | 3 × M4 × 16 socket head | front | 3.0 hex, **4.0 N·m exactly**, Loctite 243 | key reaches |

Step 14 drills both parts together, so the dowel holes always line up. Ring-2 is drawn with its holes for the print, but on the metal part, drill it in step 14.

## Into the housing

| # | Step | From | Tool, torque | Checked |
|---|---|---|---|---|
| 18 | Housing on the bench, front up | — | — | |
| 19 | Ring-1 with its 2 × Ø3 dowels: the dowels go into the two radial slots in the partition face | front | warm the housing (metal) | clear |
| 20 | Carrier-1 rear thrust washer Ø55/47 onto the partition face | front | grease | clear |
| 21 | Motor sub-assembly into the rear bore until the rim seats. Line up the cable groove (0°) and the lead groove (180°) with the housing notches | **rear** | — | clear |
| 22 | 8 × M3 × 8 countersunk, radial | outside | 2.0 hex, 0.8 N·m in PETG (1.2 in 6082), Loctite 243 | key reaches |
| 23 | Carrier-1 sub-assembly: the planets find sun-1 and ring-1. Both stages have (z_sun + z_ring) / 3 as an integer (36 and 30), so a slow turn of the motor lets them drop in. You can see this from the front | front | turn the rotor | clear |
| 24 | Carrier-1 front thrust washer Ø40/24 | front | grease | clear |
| 25 | **Wave spring onto ring-1, only now.** The planet-1 tips reach r 36.80 and the spring bore is r 36.58, so a spring fitted before carrier-1 gets scraped and dragged. The sweep shows this when the order is swapped | front | — | clear |
| 26 | Cartridge sub-assembly onto the housing. Sun-2 has to find the three planet-2 gears, which you cannot see: push lightly and turn the arm flange until it drops. The rear outer ring lands on the wave spring | front | turn the output | clear |
| 27 | 8 × M3 × 10 socket head, cartridge to housing | front | 2.5 hex, 1.2 N·m, Loctite 243 | key reaches |
| 28 | Front cover with the hall sensor. Its 8 × Ø6.2 holes line up over the cartridge screws | front | — | clear |
| 29 | 8 × M2.5 × 6 countersunk. Tighten them evenly in a cross pattern. They compress the wave spring 2.94 mm to its 2.65 mm work height, about 244 N in total, 31 N per screw (calc §11) | front | T8, 0.8 N·m, Loctite 222 | key reaches |
| 30 | Encoder board on its bosses | rear | — | clear |
| 31 | 4 × M3 × 5 button heads | rear | 2.0 hex, about 0.4 N·m | key reaches |
| 32 | Encoder lid | rear | — | clear |
| 33 | 4 × M2 × 4 countersunk | rear | T6 / PH0, hand tight | key reaches |

**Between steps 27 and 29,** the front 61813 outer ring is not held, and the wave spring pushes the carrier-2 stack forward. It moves 0.30 mm until the rear 61813 **outer** ring rests on the ring-2 face, then stops there. The rotating inner ring still has 0.50 mm of its 0.80 to ring-2. That is fine for a few minutes, but **do not run the motor before the cover is on.**

## With everything fitted (service)

The model checks these with the full assembly in place:

| Screws | Reachable? |
|---|---|
| Cartridge (34), through the cover holes | yes |
| Carrier-2 (43), from the arm face | yes |
| Cover (47) | yes |
| Radial plate (9) | yes |
| Lid (2) | yes |

To take the gearbox out of the housing, take off the 8 cartridge screws through the cover. The cover stays on and keeps the bearing preload.

## Not checked

- **Hand room around a part:** the model checks a 40 mm straight key, not a finger or a press tool.
- **Wire routing:** the phase leads and the encoder and hall cables are shown only as the slots they pass through.
- **Print shrink:** printed fits other than the plug and ring-2 are at metal size until the coupon is tried.
- **A real build:** none yet.
