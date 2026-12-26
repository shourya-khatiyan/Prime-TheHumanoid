# Hip actuator: specs and audit

Audit of `full_actuator_assembly.step` (build123d export, 2026-12-03, 138 solids). This STEP is the master. The two `.f3d` files are later Fusion edits of the same assembly. Only their previews could be read, not their geometry. They show the same layout; f3d 2 has a different rear cover (centre boss, key, two large holes) and different housing windows.

All lengths are mm. Z is the actuator axis: the output face is Z −24 and the rear cover is Z +77.5. Part numbers are the solid index in the STEP. Scripts and raw output are in [`audit/`](audit): `calc.py` (loads, torque), `mesh_check.py` (cycloid profiles), `pairs_check.py` (exact overlap volumes on 78 interfaces), `contacts.py` (gaps and penetration), `clash.md` / `clash.json` (all 425 pairs within 0.3 mm, from `body parts/cad-tools/cli/step_clash.py`: 112 clashes by vertex depth, all inside the findings below or modelling artefacts of the bought-part models — the 688 balls in their races and the motor model), `section.png` (section Y = 0).

Final build: steel discs, pins and cams, aluminium housing. The first build is PLA, for prototyping only.

## 1. Verdict

| Question | Answer |
|---|---|
| Does the gear geometry work? | Yes. Both cycloid profiles are the exact theoretical curve (within 0.02 mm), neither undercuts, and all ring pins touch through a full turn. |
| Will it work as drawn? | No. Five defects stop assembly or torque transfer (§7, rows 1–5). |
| Is it a usable hip actuator? | No. It is 250:1. At 24 V the output peaks at 0.9 rad/s, against about 6 rad/s needed. The rotor inertia reflected to the output is 17 kg·m², so the joint is not backdrivable and a foot impact goes straight into the gear teeth. |
| Torque as drawn, steel | 53 N·m peak, 22 N·m rated. The limit is the 3.5 mm output pins bending. The motor could push 312 N·m into it, so the current limit must stay at or below 3.4 A. |
| PLA prototype | 16 N·m peak, 3 N·m rated. Use it for fit and motion checks only. |
| Feasible in metal? | Yes, as a single 25–30:1 stage with pins supported at both ends, a two-bearing cam and a crossed-roller output bearing (§8). |

## 2. Physical stats

| Item | Value |
|---|---|
| Envelope | Ø130 flange, Ø108 body, length 101.5 (Z −24 to 77.5) |
| Output face | Ø80 face, 8 × Ø4.2 blind × 11 on Ø68, 2 × Ø4 dowel × 8 on Ø68 at 22.5° / 202.5°, Ø55 centre bore |
| Robot mount | 8 × Ø4.2 blind × 13 on Ø120, in the Z 24 flange face, at 22.5° + 45° steps |
| Motor | EaglePower LA8308 KV90, inside the housing (Ø96 bore, 2.0 radial gap to the rotor) |
| Ratio | 250:1 (10 × 25). The output turns the same way as the motor |
| Mass, metal build | 2.42 kg without the motor, 2.76 kg with it. Bearings were modelled as solid rings, so the real figure is about 0.15 kg less |
| Mass, PLA build | 1.21 kg without the motor, 1.55 kg with it (solid; infill would be lighter) |
| Solid count | 138: 20 made parts, 51 pins, 32 needles, 4 bearing models, 2 ball sets, 1 motor model, 1 duplicate body (136) |
| Peak torque / mass, metal | 19 N·m/kg as drawn. CubeMars AK80-64, a commercial actuator in the same motor class, lists 120 N·m and about 0.85 kg, which is 141 N·m/kg |

## 3. Motor (LA8308 KV90, from `body parts/measurements/eaglepower-la8308.md`)

| Item | Value |
|---|---|
| Size | Ø92 × 27.5 flat to flat, Ø2.9 × 8.9 front stub |
| Mass | 336 g (catalogue) |
| Kt | 0.0919 N·m/A |
| Phase resistance | 0.0846 Ω (measured) |
| Continuous torque | 0.70–0.99 N·m (project thermal estimate; 0.85 used here) |
| Peak torque | 1.84 N·m at 20 A, the project's ODESC limit. 3.68 N·m at 40 A, which is not a catalogue rating |
| No-load speed | 2160 rpm at 24 V, 4320 rpm at 48 V |
| Rotor fixings | 4 × M2 on Ø38 (adapter 5); stator 4 × M4 on Ø40 (plate 6) |

## 4. Reducer specs

| Item | Stage 1 (input) | Stage 2 (output) | Total |
|---|---|---|---|
| Type | Pin cycloid, ring fixed, output through pins | Pin cycloid, ring fixed, output through pins | 2 stages in series. Stage 1 sits inside the stage-2 cam |
| Ratio | 10:1 | 25:1 | 250:1 |
| Ring pins | 11 × Ø3.333 × 12 on Ø40 | 26 × Ø5 × 24 on Ø100 | |
| Ring | Part 110, Ø50 × Ø40 × 12 | Part 8, Ø110 × Ø100 × 24 | |
| Disc lobes | 10 | 25 | |
| Eccentricity e | 0.667 | 1.000 | |
| Short-width coefficient K1 = e·Zp/Rp | 0.367, below the usual 0.5–0.8 range | 0.520 | |
| Discs | 2 × 5 thick at 180°. Tip Ø38.0, root Ø35.3, bore Ø16 | 2 × 8 thick at 180°. Tip Ø97.0, root Ø93.0, bore Ø75 | |
| Disc profile vs ideal | ±0.004 / ±0.013 | ±0.004 / ±0.019 | |
| Profile relief (backlash) | 0. No offset or equidistant relief | 0 | |
| Undercut | None. Smallest convex radius 7.4, larger than the 1.67 pin radius | None. 7.9, larger than 2.5 | |
| Output pins | 6 × Ø2.667 with Ø4 rollers, on Ø24.67, in Ø5.333 holes | 8 × Ø3.5, no rollers, on Ø84, in Ø5.5 holes | |
| Hole clearance (hole − pin − 2e) | 0 | 0 | |
| Pin support | Cantilever from carrier 111 | Cantilever from plate 41 + flange 0 | |
| Eccentric bearing | 16 needles Ø1.6 × 4 per disc on the Ø12 crank lobe | 65 × 75 × 6 ball (parts 38, 39); not a catalogue size | |
| Cam support | 2 × 688 (8 × 16 × 5) on the crank | 1 × 58 × 70 × 7 (part 40); not a catalogue size | |
| Disc wall, hole to bore / hole to root | 1.67 / 2.67 | 1.75 / 1.75 | |
| Efficiency (assumed) | 0.85 | 0.80 (bare sliding pins) | 0.68 |
| Input speed limit | Motor speed | Stage 1 output | |

## 5. Output performance

| Item | 24 V | 48 V |
|---|---|---|
| Output no-load speed | 8.6 rpm = 0.90 rad/s | 17.3 rpm = 1.81 rad/s |
| Motor-limited torque, continuous (0.85 N·m) | 144 N·m | 144 N·m |
| Motor-limited torque, 20 A | 312 N·m | 312 N·m |
| Motor-limited torque, 40 A | 625 N·m | 625 N·m |
| Reflected rotor inertia (rotor about 150 g at r 43, estimate) | 17.3 kg·m² | |
| Backdrivable | No | |

Rough hip target for a 30–40 kg humanoid. These are scaled from human gait, not measured on this robot: about 1 N·m/kg walking and 2.5–3 N·m/kg for stairs, squats and jumps.

| Item | Target | As drawn (steel) |
|---|---|---|
| Peak torque | 90–120 N·m | 53 N·m |
| Continuous torque | 30–45 N·m | 22 N·m |
| Peak speed | ≥ 6 rad/s | 0.9–1.8 rad/s |
| Reflected inertia | < 0.5 kg·m² | 17.3 kg·m² |

## 6. Torque capacity, element by element

Output torque in N·m. The worse disc takes 55 % of each stage's torque. Peak uses yield or static load; rated uses fatigue or bearing life (5000 h at 20 rpm output). Steel pin bending: 1200 MPa peak, 500 MPa rated. Hardened contact: 2500 / 1500 MPa. PLA contact: 60 / 25 MPa.

| Stage | Element | Load per output N·m | Peak, steel | Rated, steel | Peak, PLA | Rated, PLA |
|---|---|---|---|---|---|---|
| 2 | **Output pin bending** (Ø3.5, cantilever 14.5) | 6.55 N, 22.6 MPa | **53** | **22** | — | — |
| 2 | Output pin in disc hole (contact) | 79 MPa at 1 N·m | 1001 | 360 | 17 | 3 |
| 2 | Ring pin on disc lobe (contact) | 3.25 N, 77 MPa at 1 N·m | 1046 | 376 | 18 | 3 |
| 2 | Eccentric bearing 65 × 75 × 6 (C ≈ 6.4 kN, C0 ≈ 7.4 kN est.) | 37.2 N | 199 | 32 | 199 | 32 |
| 1 | Output pin bending (Ø2.667, cantilever 8.8) | 1.49 N, 7.0 MPa | 171 | 71 | — | — |
| 1 | Output roller in disc hole (contact) | 39 MPa at 1 N·m | 4121 | 1484 | 69 | 12 |
| 1 | Ring pin on disc lobe (contact) | 1.36 N, 82 MPa at 1 N·m | 936 | 337 | 16 | 3 |
| 1 | Needle set, 16 × Ø1.6 × 4 (C ≈ 2.7 kN, C0 ≈ 3.6 kN est.) | 6.60 N | 545 | 44 | 545 | 44 |
| 1 | 688-2Z crank bearings (C0 0.59 kN) | 4.73 N | 125 | — | 125 | — |
| — | **Actuator, as drawn** | | **53** | **22** | **16** | **3** |
| — | Motor current at that torque | | 3.4 A | 1.4 A | 1.0 A | 0.2 A |

The rated torque of 22 N·m is about half the walking target, and every gear element except the output pins has more margin than the motor can use. The output pins are the bottleneck.

## 7. Audit findings

Severity: **Blocker** means it will not assemble or cannot carry torque. **High** means it fails early or rules out a hip. **Medium** is wear, cost or quality.

| # | Severity | Finding | Evidence | Fix |
|---|---|---|---|---|
| 1 | Blocker | The stage-1 to stage-2 link has no drive feature. Carrier 111 (Ø40) sits in ring 50 (bore Ø40) with no key, pin or screw | Round in round; contact only | Make 111, 50 and cam 37 one part, or bolt them with 6 × M3 plus 2 dowels |
| 2 | Blocker | Ring 50 (Ø58 OD) sits in the cam bore (Ø55) | 1065 mm³ overlap with 37 | As in row 1 |
| 3 | Blocker | Input shaft 4 to crank 53 is Ø4.96 round in a Ø5 round bore. Nothing carries motor torque | No flat, key or pin | Add a D-flat or key, or make 4 and 53 one part |
| 4 | Blocker | The upper crank bearing (688, part 101) sits in a Ø20 bore, 2.0 mm radial gap. The crank is centred only by the motor rotor through the Ø5 slip shaft | Gap 101 to 3 = 0 axial, 2.0 radial | Bore 3 to Ø16 with a K6/H7 seat |
| 5 | Blocker | The needle set does not fit its race. Rollers on a Ø14 pitch reach Ø15.6, but the race bore is Ø14.2 | 0.7 overlap per roller; cage clashes 24 mm³ | Use a catalogue cage (K 12 × 16 × 8 class) and a hardened lobe, or a 6801-class ball bearing |
| 6 | High | The stage-2 cam rides on one bearing (40) at its bottom end. The two disc forces act 9.5 apart and form a couple, which tilts the cam and edge-loads both discs | Nothing at the Z 17.5–20 journal; the 1.0 gap to plate 3 is the only stop | Add a second bearing above disc B and seat it in plate 3 |
| 7 | High | Bearing 40 clashes with the cam lobe. It is 0.5 taller than the Ø58 journal | 338 mm³ overlap | Shorten the journal step or use a 6 wide bearing |
| 8 | High | Lower 688 (part 91): the seat in carrier 111 is 4.1 deep for a 5 wide bearing, so it runs into the Ø9 lip | 0.4 overlap, 22 mm³ | Seat depth 5.0 |
| 9 | High | Stage-2 output pins: Ø3.5 cantilevered 14.5 to the far disc. They set the whole actuator rating | 22.6 MPa per N·m, 53 / 22 N·m | Add an output carrier plate above disc B, tied by spacers, so each pin is held at both ends. Pins Ø6–8 with needle sleeves. The space comes from removing stage 1, which lets the cam bore shrink from Ø55 |
| 10 | High | Ratio 250:1 is too high for a leg. Speed is 0.9–1.8 rad/s, reflected inertia is 17 kg·m², and the joint is not backdrivable | §5 | One stage at 25–30:1, 48 V bus. Reaches about 78–94 N·m peak at 40 A and 15–18 rad/s no-load |
| 11 | High | Output bearing: one 61816 deep-groove bearing takes all the hip moment and thrust | Single row, 12.7 kN / 11.2 kN, no moment rating | IKO CRBS808 crossed roller, 80 × 96 × 8 (C 6.13 kN, C0 9.59 kN), fits the same space with a Ø96 bore, or a back-to-back angular-contact pair |
| 12 | High | The 61816 outer ring is free toward +Z. Only the Ø92 lip below holds it. Thrust into the joint goes through the discs | Bore Ø100 runs from Z −21 to −3.6 above the ring | Add a shoulder or a DIN 472 ring above the bearing |
| 13 | High | No relief anywhere. Profiles are exact and each output hole is exactly pin + 2e. Any machining or print error binds the gearbox | mesh_check gap −0.001 to −0.004 | Relief 0.02–0.04 for metal and 0.15–0.25 for PLA. Make holes pin + 2e + 0.03 for metal and + 0.3 for PLA |
| 14 | High | Fixed stage-1 ring pins (Z −0.6) overlap the rotating carrier 111 (top Z −0.5). Ring 110 also rubs 111 at Ø40 | 0.43 mm³ overlap; 0.1 axial | Raise the ring and pins 0.5 |
| 15 | High | Neither pin ring is locked against turning. Ring 8 takes the full output torque through friction only, and ring 110 sits in a slip bore in plate 3 | No key, dowel or screw | 3–4 dowels or screws per ring |
| 16 | High | No hole is threaded. Every screw hole is clearance size (Ø3.3/3.4 for M3, Ø4.2/4.5 for M4). The blind holes in 2, 6 and 0 have nothing to bite on | Hole table, `audit/` | Metal: tap M3 (Ø2.5 drill), M4 (Ø3.3) and M5 (Ø4.2). PLA: heat-set inserts (M3 Ø4.0–4.2, M4 Ø5.6) |
| 17 | High | Plate 3 carries the stage-1 reaction and the crank bearing, but it is held by 6 screws in a 3 mm shelf. A nut under the shelf would sit 0.3 from disc B | Shelf Z 21–24 | Thicken the shelf to at least 6 and tap M4 |
| 18 | Medium | Plate 41 and flange 0 are joined only by the 8 pressed pins | No screws | 4 × M3 through 41 into 0 |
| 19 | Medium | Disc walls are 1.75 between the output holes and both the bore and the tooth root | §4 | Grows once stage 1 is removed (row 10) |
| 20 | Medium | Stage-2 ring pins and output pins are bare, so they slide instead of rolling. Expect lower efficiency and wear | No sleeves | Needle sleeves on the output pins; let the ring pins turn in their grooves |
| 21 | Medium | Stage-1 K1 is 0.367, below the usual 0.5–0.8. That means high pressure angles and more sliding | §4 | Goes away with a single stage |
| 22 | Medium | The M2 heads in adapter 5 stick out 0.8 from a 1.2 deep counterbore, leaving 0.2 to plate 3 at motor speed | Gap 5 to 3 = 1.0 | Counterbore 2.2 deep, or DIN 7984 low heads |
| 23 | Medium | Part 136 (Ø86 × 24) sits inside the motor model | 68 763 mm³ overlap with 137 | Delete it |
| 24 | Medium | No output encoder, no seals and no grease retention | — | Output absolute encoder, a lip seal on the Ø80 flange, grease grooves |
| 25 | OK | Motor fixings match the measured motor: M2 on Ø38, M4 on Ø40, Ø24 hole over the rear hex (20.1 across corners). Rotor-to-housing gap is 2.0 | `contacts.py` | — |
| 26 | OK | Hole patterns line up on every joint: 1/2 Ø120, 3/2 Ø86, 6/2 and 7/6 Ø102 | Angle check | — |
| 27 | OK | Disc tip to ring bore is 0.51 on both discs. Discs clear the plates by 0.5–1.0 axially | `contacts.py` | — |

## 8. What must change for the metal build

| Priority | Change | Result |
|---|---|---|
| 1 | Remove stage 1. Drive the cam from the rotor adapter with one stage of 25:1 (26 pins) or about 30:1 (31 pins on Ø100) | 15–18 rad/s no-load at 48 V, reflected inertia 0.17–0.25 kg·m², backdrivable |
| 2 | Cam on two catalogue bearings straddling the discs. Disc bearings from a catalogue: a 6810/6812-class ball bearing or NK needle cage with a hardened cam | Fixes rows 5–7; real load ratings |
| 3 | Output pins Ø6–8 held at both ends by an output carrier, with needle sleeves | Pin bending stops being the limit. Re-run `calc.py` with the new sizes |
| 4 | Crossed-roller output bearing (CRBS808 or larger) with both rings retained | Takes the hip moment and thrust |
| 5 | Relief: 0.02–0.04 on the profile and +0.03 on the output holes | No binding |
| 6 | Positive drive at every torque joint: keys or dowels on both rings, cam, shaft and output plates | Fixes rows 1–3, 15, 18 |
| 7 | Threads defined on every hole | Fixes row 16 |
| 8 | Materials: discs and cam 20MnCr5 case-hardened or 52100 at 58–62 HRC, ground. Pins ISO 8734 hardened dowels. Housing, plates and output flange 7075-T6 or 6082-T6. Pin ring 7075 or steel | Matches the stresses in §6 |
| 9 | Driver current limit no higher than the gearbox allows (3.4 A peak as drawn) until 1–3 are done | Protects the pins |

## 9. Part measurements

Metal material is the proposed final build. "Proto" is PLA (1.24 g/cm³) for made parts. Bought parts keep their real material.

| Part | Name | Qty | Size | Key features | Metal | Mass metal (g) | Mass proto (g) |
|---|---|---|---|---|---|---|---|
| 0 | Output flange | 1 | Ø92 × 17 (Z −24…−7) | Ø80 × 10 bearing journal, DIN 471 groove Ø76.5 × 2.65, Ø55 bore, 8 × Ø3.5 × 4 pin holes on Ø84, 8 × Ø4.2 × 11 + 2 × Ø4 × 8 on Ø68 | 7075-T6 | 137 | 60 |
| 1 | Front cap | 1 | Ø130 × 19.5 (Z −22.5…−3) | Ø100 × 17.4 bearing bore, Ø92 × 1.5 lip, Ø112 body, 8 × Ø4.5 with Ø7.8 × 4.2 counterbore on Ø120, Ø105.6 × 0.6 face recess | 6082-T6 | 168 | 77 |
| 2 | Main housing | 1 | Ø130 × 27 flange + Ø108 body, 62.5 long (Z −3…59.5) | Ø110 × 24 ring bore, Ø96 × 35.5 motor bore, Ø76 × 3 shelf, 8 side windows Z 30–53, holes: 8 × Ø4.2 × 12 (bottom, Ø120), 8 × Ø4.2 × 13 (top, Ø120), 6 × Ø4.2 shelf (Ø86), 8 × Ø3.3 × 10 (Ø102) | 6082-T6 | 439 | 201 |
| 3 | Inner plate | 1 | Ø95.8 × 2.5 flange + Ø53 sleeve, 22.1 long (Z 4.4…26.5) | Ø50 × 7 ring seat, Ø20 bearing bore (Z 11.4–16.2), Ø13.6 × 1 lip, 6 × Ø4.5 on Ø86, 6 × Ø11 × 2.5 pockets on Ø62 | 6082-T6 | 112 | 51 |
| 4 | Input shaft | 1 | Ø14 × 17.7 (Z 4.8…22.5) | Ø4.96 × 12 shaft, Ø12/Ø14 collar, 3-lobe dog (3 × Ø7 on Ø12.36), Ø2.5 axial hole | 42CrMo4 | 5 | 1 |
| 5 | Rotor adapter | 1 | Ø46 × 12.2 (Z 19.8…32) | 4 × Ø2.4 with Ø4.4 × 1.2 counterbore on Ø38 (M2 to rotor), Ø2.95 stub hole, 3-lobe dog socket | 7075-T6 | 23 | 10 |
| 6 | Motor plate | 1 | Ø108 × 7.5 (Z 58…65.5) | Ø95.8 × 1.5 spigot, Ø24 centre hole, Ø48 × 1 recess, 4 × Ø4.5 on Ø40 (M4 stator), 8 × Ø3.4 with Ø6 × 3.2 counterbore + 4 × Ø3.3 on Ø102 | 6082-T6 | 122 | 56 |
| 7 | Rear cover | 1 | Ø108 × 12 (Z 65.5…77.5) | Ø108 × 3.5 rim, Ø84 dome, Ø76 inside, 4 × Ø3.4 on Ø102, Ø30 × 1.6 encoder recess, 4 × Ø2.05 on Ø24 (M2.5) | 6082-T6 | 100 | 46 |
| 8 | Stage-2 pin ring | 1 | Ø110 × Ø100 × 24 | 26 half-holes Ø5 on Ø100 | 7075-T6 | 94 | 41 |
| 9–34 | Stage-2 ring pin | 26 | Ø5 × 24 | 0.3 end float | Hardened steel | 96 | 96 |
| 35, 36 | Stage-2 disc | 2 | Tip Ø97.0 × 8 | 25 lobes, root Ø93.0, bore Ø75 at e 1.0, 8 × Ø5.5 on Ø84 | 52100, 60 HRC | 315 | 50 |
| 37 | Stage-2 cam | 1 | Ø68 × 26 (Z −6…20) | Bore Ø55, journals Ø58 (Z −6…0, 17.5…20), lobes Ø65 × 8 at e 1.0 and 180°, Ø68 × 1.5 collar | 20MnCr5, case hardened | 151 | 24 |
| 38, 39 | Cam bearing | 2 | 65 × 75 × 6 | Not a catalogue size | — | 104 (solid model) | same |
| 40 | Cam support bearing | 1 | 58 × 70 × 7 | Not a catalogue size | — | 66 (solid model) | same |
| 41 | Output pin plate | 1 | Ø93 × Ø70 × 6 | 8 × Ø3.5 on Ø84 | 7075-T6 | 48 | 21 |
| 42–49 | Stage-2 output pin | 8 | Ø3.5 × 32 | 10 pressed, 22 free | Hardened steel | 19 | 19 |
| 50 | Coupling ring | 1 | Ø58 × Ø40 × 4 | Overlaps the cam bore (row 2) | Steel | 44 | 7 |
| 51, 52 | Stage-1 disc | 2 | Tip Ø38.0 × 5 | 10 lobes, root Ø35.3, bore Ø16 at e 0.667, 6 × Ø5.333 on Ø24.67 | 52100, 60 HRC | 58 | 9 |
| 53 | Crank | 1 | Ø13.5 × 21.8 (Z −5…16.8) | Ø8 journals × 5 and × 6, 2 lobes Ø12 × 5 at e 0.667 and 180°, Ø13.5 × 0.8 collar, Ø5 bore | 20MnCr5, case hardened | 11 | 2 |
| 54, 72 | Needle race | 2 | Ø16 × Ø14.2 × 5 | Ø12 lips 0.4 thick | Bearing steel | 4 | 4 |
| 55–70, 73–88 | Needle roller | 32 | Ø1.6 × 4 | Not an ISO 3096 diameter | Bearing steel | 3 (with cages) | 3 |
| 71, 89 | Needle cage | 2 | Ø14.8 × Ø13.2 × 4 | Clashes with the race | — | in row above | |
| 90–109 | 688 bearing | 2 | 8 × 16 × 5 | 8 × Ø2 balls each | Bearing steel | 8 | 8 |
| 110 | Stage-1 ring | 1 | Ø50 × Ø40 × 12 | 11 half-holes Ø3.333 on Ø40 | 7075-T6 | 22 | 10 |
| 111 | Stage-1 carrier | 1 | Ø40 × 4.5 | Ø16 × 4.1 bearing seat, Ø9 lip, 6 × Ø2.667 on Ø24.67 | Steel | 37 | 6 |
| 112–122 | Stage-1 ring pin | 11 | Ø3.333 × 12 | | Hardened steel | 9 | 9 |
| 123–128 | Stage-1 output pin | 6 | Ø2.667 × 16 | 4.5 pressed | Hardened steel | 4 | 4 |
| 129–134 | Pin roller | 6 | Ø4 × Ø2.667 × 10.8 | One roller spans both discs | Hardened steel | 4 | 4 |
| 135 | Output bearing 61816 | 1 | 80 × 100 × 10 | Catalogue part; catalogue mass about 150 g | Bearing steel | 222 (solid model) | same |
| 136 | Duplicate body | 1 | Ø86 × 24 | Inside the motor model | — | — | — |
| 137 | Motor LA8308 | 1 | Ø92 × 27.5 + stub | | — | 336 | 336 |

## 10. Clearances checked

From `audit/contacts.py` and `audit/mesh_check.py`.

| Pair | Gap |
|---|---|
| Motor rotor to housing bore | 2.0 radial |
| Rear cover to motor | 3.1 |
| Stage-2 disc tip to ring bore | 0.51 |
| Disc A to plate 41 | 1.0 axial |
| Stage-1 disc to ring 110 | 0.33–0.36 |
| Stage-1 disc to carrier / plate 3 | 0.5 / 0.6 axial |
| Cam bore to plate 3 sleeve | 1.0 radial |
| Ring 110 to cam bore | 2.5 radial |
| Rotor adapter to plate 3 | 1.0 (0.2 with the M2 heads) |
| Input shaft to plate 3 | 0.3 |
| Crank lobe to lower 688 outer ring | 0.13 |
| Output flange to front cap | 4.0 radial |
| Ring pins, end float | 0.3 |
| Ring pins / output pins to disc profile, over a full turn | −0.001 to −0.004 (line contact, no relief) |

The all-pairs sweep (425 touching pairs) finds no clash beyond rows 2, 5, 7, 8, 14 and 23 of §7. It also flags two model shortcuts that are not design faults: the 688 balls sit 0.2 into races drawn without grooves, and the needles sit 0.3 into cages drawn without pockets. The vertex test cannot see two coaxial cylinders overlapping (row 2), so `pairs_check.py` gives the exact volumes.
