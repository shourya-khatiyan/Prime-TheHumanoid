# Hip actuator: bill of materials

Parts for one actuator, as drawn in `full_actuator_assembly.step`. The verdict column answers whether the part can be bought and whether it suits a hip. Part numbers are STEP solid indices (see `actuator_specs.md` §9). Prices were not checked.

## Motor and electronics

| Qty | Part | Size | Status | Verdict |
|---|---|---|---|---|
| 1 | EaglePower LA8308 KV90 (137) | Ø92 × 27.5, 336 g, Kt 0.0919 N·m/A | In stock (shoulder/elbow motor) | Fine for the prototype. For a 30–40 kg hip at 25–30:1, continuous needs 1.2–1.8 N·m at the motor, above its 0.70–0.99 N·m thermal estimate. Peak is fine at 40 A. Plan a larger stator for the final build |
| 1 | Motor encoder, AS5047P board | On 4 × M2.5, Ø24 circle, cover 7 | Project part | OK. Reads the motor's rear magnet. No output encoder is drawn |
| 1 | Driver, ODESC class | ≥ 20 A phase | Project part | Set the current limit to 3.4 A peak as drawn (1.0 A for PLA). Above that the output pins bend |

## Bearings

| Qty | Part | Size | Catalogue? | Rating | Verdict |
|---|---|---|---|---|---|
| 1 | Output bearing, 61816 (135) | 80 × 100 × 10 | Yes (SKF, NTN, FAG) | C 12.7 kN, C0 11.2 kN | Replace. A single deep-groove row has no moment rating, and a hip loads it mostly in moment. Use IKO CRBS808 crossed roller (80 × 96 × 8, C 6.13 kN, C0 9.59 kN) or a back-to-back angular-contact pair |
| 2 | Stage-2 disc bearing (38, 39) | 65 × 75 × 6 | No. The 67xx series has 60 × 75 × 7 (6712), not this size | Est. C 6.4 kN, C0 7.4 kN | Cannot be bought. Redesign around a catalogue part |
| 1 | Stage-2 cam bearing (40) | 58 × 70 × 7 | No | — | Cannot be bought. It also clashes with the cam, and a second bearing is missing |
| 2 | Crank bearing, 688-2Z (90–109) | 8 × 16 × 5 | Yes. The open 688 is 4 wide, so order the shielded one | C0 0.59 kN (Schaeffler) | Good part. The lower seat is 0.4 too shallow and the upper one has no bore |
| 32 | Needle roller, stage 1 (55–88) | Ø1.6 × 4 | No. ISO 3096 has 1.5 and 2 | Est. C 2.7 kN per set of 16 | Replace with a catalogue needle cage (K 12 × 16 × 8 class) on a hardened lobe. The modelled set clashes with its race |
| 2 | Needle cage (71, 89) | Ø14.8 × Ø13.2 × 4 | No | — | As above |
| 2 | Needle outer race (54, 72) | Ø16 × Ø14.2 × 5 | No | — | As above |

## Pins and rollers

| Qty | Part | Size | Catalogue? | Verdict |
|---|---|---|---|---|
| 26 | Stage-2 ring pin (9–34) | Ø5 × 24 | Yes: ISO 8734 hardened dowel, m6 | Good |
| 8 | Stage-2 output pin (42–49) | Ø3.5 × 32 | Not an ISO 8734 diameter. DIN 5402 needle rollers come in Ø3.5 | Too thin and cantilevered. This pin sets the whole actuator rating. Go to Ø6–8 with needle sleeves, held at both ends |
| 11 | Stage-1 ring pin (112–122) | Ø3.333 × 12 | No | Make Ø3 or Ø3.5 needle rollers, or remove stage 1 |
| 6 | Stage-1 output pin (123–128) | Ø2.667 × 16 | No | Make Ø2.5 or Ø3, or remove stage 1 |
| 6 | Stage-1 pin roller (129–134) | Ø4 × Ø2.667 × 10.8 | No. Custom sleeve | Turned and hardened, or remove stage 1 |
| 2 | Output dowel | Ø4 × 12 | Yes: ISO 8734 | Good. Holes Ø4 × 8 on Ø68 at 22.5° / 202.5° |
| 1 | Retaining ring, DIN 471 | 80 × 2.5 | Yes | Good. Groove Ø76.5 × 2.65 on flange 0 holds the bearing inner ring |

## Screws

No hole in the STEP is threaded: each is clearance size. The thread column is what the hole must become.

| Qty | Joint | Holes as drawn | Metal build | PLA build |
|---|---|---|---|---|
| 8 | Front cap 1 to housing 2, Ø120 | Ø4.5 + Ø7.8 × 4.2 counterbore / Ø4.2 × 12 blind | M4 × 12 ISO 4762 12.9; tap M4 (Ø3.3 drill) | M3 × 12 into M3 heat-set inserts (Ø4.2 fits) |
| 6 | Inner plate 3 to housing shelf, Ø86 | Ø4.5 / Ø4.2 through a 3 thick shelf | M4 × 8 into a shelf thickened to ≥ 6 and tapped | M4 × 10 + nut. The nut sits 0.3 from disc B, so check it |
| 8 | Motor plate 6 to housing 2, Ø102 | Ø3.4 + Ø6 × 3.2 counterbore / Ø3.3 × 10 blind | M3 × 12 ISO 4762; tap M3 (Ø2.5 drill) | M3 × 12 into inserts (open the hole to Ø4.0–4.2) |
| 4 | Rear cover 7 to plate 6, Ø102 at 22.5° | Ø3.4 / Ø3.3 × 6 | M3 × 8, tap M3 | M3 × 8 into inserts |
| 4 | Plate 6 to motor stator, Ø40 at 45° | Ø4.5 through 5 | M4 × 10 ISO 4762 (motor thread > 6 deep) | Same |
| 4 | Rotor adapter 5 to rotor, Ø38 | Ø2.4 + Ø4.4 × 1.2 counterbore | M2 × 8 DIN 7984 low head. A standard head stands 0.8 proud, 0.2 from plate 3 | Same |
| 4 | Encoder board to cover 7, Ø24 | Ø2.05 (M2.5 tap drill) | M2.5 × 5 | M2.5 thread-forming |
| 8 | Output flange to the thigh, Ø68 | Ø4.2 × 11 blind | M5, tap M5 (Ø4.2 is the tap drill); length = bracket + 8 | M3 into inserts |
| 8 | Housing to the pelvis, Ø120 at 22.5° | Ø4.2 × 13 blind | M5, tap M5; length = bracket + 10 | M3 into inserts |
| — | Not drawn, needed | — | Keys or dowels: rings 8 and 110, cam drive, input shaft, plate 41 to flange 0 (`actuator_specs.md` §7, rows 1, 3, 15, 18) | Same |

Use one grade for steel screws: 12.9. M2 screws go into the rotor at the motor maker's torque.

## Made parts: material and stock

| Part | Prototype | Final material | Stock (one part) | Process |
|---|---|---|---|---|
| 2 Main housing | PLA | 6082-T6 | Ø135 × 67 bar | Turn + mill windows |
| 1 Front cap | PLA | 6082-T6 | Ø135 × 22 | Turn |
| 3 Inner plate | PLA | 6082-T6 | Ø100 × 25 | Turn |
| 6 Motor plate | PLA | 6082-T6 | Ø112 × 10 | Turn + drill |
| 7 Rear cover | PLA | 6082-T6 or PA12 | Ø112 × 15 | Turn |
| 0 Output flange | PLA | 7075-T6 | Ø95 × 20 | Turn, groove for DIN 471 |
| 41 Output pin plate | PLA | 7075-T6 | Ø95 × 8 | Turn + jig-bore Ø84 holes |
| 8 Stage-2 pin ring | PLA | 7075-T6 | Ø115 × 27 | Turn + jig-bore 26 holes |
| 35, 36 Stage-2 discs | PLA | 52100, 58–62 HRC | 2 × Ø100 × 10 | Rough, harden, wire-EDM or grind the profile |
| 37 Stage-2 cam | PLA | 20MnCr5, case hardened | Ø72 × 30 | Turn, harden, grind journals |
| 110 Stage-1 ring | PLA | 7075-T6 | Ø55 × 15 | Turn + bore |
| 51, 52 Stage-1 discs | PLA | 52100, 58–62 HRC | 2 × Ø42 × 7 | As discs above |
| 53 Crank | PLA | 20MnCr5, case hardened | Ø16 × 25 | Turn, harden, grind |
| 111 Stage-1 carrier | PLA | Steel | Ø45 × 7 | Turn |
| 50 Coupling ring | PLA | Steel | Ø60 × 6 | Merge into the cam (§7, row 2) |
| 4 Input shaft | PLA | 42CrMo4 | Ø16 × 22 | Turn, add a flat or key |
| 5 Rotor adapter | PLA | 7075-T6 | Ø50 × 14 | Turn + mill dog |

Stage-1 parts (110, 51–53, 111, 50 and its pins) go away if the single-stage change in `actuator_specs.md` §8 is taken.

## Totals

| Item | Value |
|---|---|
| PLA, solid | 673 g (all made parts) |
| Bought steel (pins, bearings, needles) | 539 g as modelled; about 400 g with catalogue bearing masses |
| Actuator, PLA build | 1.55 kg with motor |
| Actuator, metal build | 2.76 kg with motor (about 2.6 kg with catalogue bearing masses) |

## Sources

- 61816: [RS 2076987](https://uk.rs-online.com/web/p/ball-bearings/2076987)
- CRBS808: [Applied](https://www.applied.com/c-iko-international-inc--crbs808auuc1/p/116093337), [Lily](https://www.lily-bearing.com/products/crbs808/)
- 688-2Z: [Schaeffler](https://medias-at.schaeffler.com/en/produit/rotary/roulements-et-paliers-lisses/roulements-a-billes/roulements-rigides-a-billes/688-2z>n/p/1750505)
- 67xx 60 × 75 × 7: [Bearings Canada](https://bearingscanada.com/products/60x75x7mm-extra-thin-section-bearing)
- DIN 471 80: [PGB](https://pgb-europe.com/en-gb/264167/retaining-ring-for-shafts-din-471-80)
- AK80-64 comparison: [RobotShop](https://robotshop.com/products/cubemars-cubemars-ak80-64kv80-bldc-motor-robot-w-integrated-encoder-driver)
