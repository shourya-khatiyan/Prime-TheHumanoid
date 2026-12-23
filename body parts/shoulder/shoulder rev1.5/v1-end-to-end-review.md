# Shoulder v1 (Rev 1.4 / 1.5): end-to-end review

**Date:** 2026-11-28.

**What was used:**

- the v1 generator and calc, run here;
- the new Rev 1.5 run (`cad/checks.txt`, `cad/calc.txt`, with the new §10);
- the measurement sheets;
- the published sources listed at the end.

**What changed:** only the rear end (Rev 1.5). The rest of this document is a proposal, so nothing in the gearbox has been regenerated.

## Contents

1. Why the printed actuator skipped at about 10 N·m
2. Will the metal actuator skip?
3. What to do about it
4. Making the milling simpler without losing performance
5. Other faults found end to end
6. Decisions for you

---

## 1. Why the printed actuator skipped at about 10 N·m

**Assumption:** I have assumed the gears were FDM-printed, which is how `actuator_print.zip` was set up. If the gears were resin or steel, tell me, because the answer changes.

At 10 N·m on the output the motor draws only about 4 A (2.48 N·m per A, calc §1). So the motor was not the limit. The gears were.

The loads come from calc §10. "Ideal" means all three planets share the load equally. "Factored" applies K_A 1.25, K_V 1.1, K_γ 1.2 and an assumed K_Hβ of 2.0 for printed teeth.

| At 10 N·m output | Stage 1 (m0.8, 18/36/90) | Stage 2 (m1.0, 18/27/72) |
|---|---|---|
| Tooth force per planet | 15 N | 74 N |
| Root bending (Lewis, ideal) | 5.9 MPa | 22.8 MPa |
| Flank contact, PLA (ideal to factored) | 23–41 MPa | **47–85 MPa** |
| Flank contact, PETG | 18–32 MPa | **37–67 MPa** |
| Elastic tooth deflection, PLA | — | 32 µm, against a 2,000 µm working depth |

**What this shows:**

- **Stage 2 is the likely place it skipped.** Its flank stress is about twice stage 1's. At 10 N·m it reaches the compressive strength of printed PLA or PETG (about 50–70 MPa in bulk, less across layers).
- **The teeth did not bend over elastically.** 32 µm is tiny next to the tooth depth. The flanks and tips crushed and wore round. That makes the backlash grow until a tip can climb over the next tooth, which is the skip.
- **The tooth size made it worse.** A 0.4 mm nozzle cannot draw the 0.3–0.5 mm tip land of an m0.8–m1.0 tooth, so the printed profile starts rounded and thin. This matches published results: FEA puts a PLA module-1 gear's tooth yield at about 2.2 N·m, and builders of printed planetaries stay at module 1.5 or larger because smaller teeth do not print a true profile.
- **No printed gear set this size can reach 30 N·m.** At 30 N·m the stage-2 flanks would need 81–148 MPa in PLA. No FDM polymer holds that. The P0 fit-check plan in `shoulder-bom.md` §6 already said so: "m0.8 and m1 teeth cannot be printed accurately by FDM".

**Please tell me** which stage skipped (rear, motor side, or front) and what the gears were printed in. Your 10 N·m reading is enough to calibrate the printed-flank model.

## 2. Will the metal actuator skip?

**No.** The same computation for case-hardened 20MnCr5 (calc §3 and §10):

| Stage-2 sun, steel | Value |
|---|---|
| Elastic tooth deflection at 10 N·m | 0.5 µm |
| Contact stress at 30 N·m continuous (all factors) | 1,350 MPa, against a σHlim of 1,500 |
| Torque at which contact reaches 1,500 continuously | **37 N·m** |
| Static contact limit (× Z_NT 1.6) | about 95 N·m |
| Static root limit (500 × Y_NT 2.5) | about 154 N·m |

Steel teeth are about 60 times stiffer than PLA, and their flanks carry about 20 times the stress, so the crush-and-climb failure cannot start below the 50 N·m proof load. The metal limit is different: **pitting life**. The stage-2 sun reaches its endurance limit at about 37 N·m continuous, so 30 N·m continuous has only an **11 % margin**.

Most of that margin goes to the face-load factor **K_Hβ = 2.81**: the load bunches at one end of the tooth because the carrier and the planets tilt. Calc §3 already shows the remedy. With C8 lead crowning, K_Hβ falls to 2.55 and the continuous stress to about 1,290 MPa (a 16 % margin).

**Three things would make the metal skip after all, and none of them is a tooth-strength problem:**

- **Ring distortion from carburizing.** A thin ring (Ø85, rim about 5.5 mm) that is quenched without fixturing goes out of round. The design allows only 0.05 mm of backlash per mesh and no tooth grinding, so an oval ring either binds or has to be cut with large backlash. That is the one way to build a metal gearbox that could ratchet. See 4.2.
- **A loose ring.** At 80 °C ring-1's K6 fit becomes a 44–81 µm clearance (calc §5). Only the two Ø3 dowels then hold it. If the dowel slots are cut wide, the ring rocks.
- **Sun-1 not bolted properly.** The rotor's holes are M2 on Ø38, but sun-1 is drilled M3 on Ø31 and Ø25 (§5.1). A sun held by friction, or by a makeshift adapter, can slip and look like a skip.

## 3. What to do about it

| Goal | Action |
|---|---|
| Test the printed build past 10 N·m now | Do not print gears for torque tests. Use the planned **P1 build**: steel gears in printed structure (`shoulder-bom.md` §6). This works much better if ring-2 is a separate ring (4.1), because then a steel ring-2 drops into a printed cartridge. With ring-2 cut into the cartridge, P1 needs the whole steel cartridge. |
| Fit check only | Printed gears are fine up to about 3–5 N·m (half the observed skip). Leave a printed gearbox at that. |
| Metal margin at 30 N·m | Ask for **C8 lead crowning** on the sun-2 and planet-2 hobs, and keep the 0.05 mm backlash. |
| Metal: no skip from distortion | Choose the ring heat treatment in 4.2. |
| Metal: no slip at the motor | Fix sun-1 to M2 on Ø38 (§5.1). |

## 4. Making the milling simpler without losing performance

The cost drivers in milling pack A are:

- two internal gears cut in the soft state and then carburized with masks;
- a 351 g cartridge with ring-2 cut into it, masked in four places and finished after heat treatment;
- pins pressed into both halves of each carrier;
- custom thrust washers.

The changes below are ordered by how much shop work they remove. None of them lowers a computed safety factor. One of them (4.3) raises the weakest one.

### 4.1 Split ring-2 out of the cartridge (large saving)

The cartridge is already one straight Ø85 bore from end to end. Ring-2 is cut inside that same bore, between the two 61813s: the teeth are at z 79.2–89.6 (Rev 1.4) and the bearings end 0.3 mm on either side.

**The change:**

- Make ring-2 a plain Ø85 × 10.4 ring, the same kind of part as ring-1.
- Pin it with 2 radial Ø3 dowels through the 2 mm cartridge wall. The housing bore captures the dowels.
- At the 39.5 N·m proof reaction, each dowel carries about 465 N: 66 MPa shear, and 78 MPa bearing on the wall.

**What the shop no longer does:**

- carburize, mask and post-finish the cartridge;
- finish Ø89 and Ø85 after heat treatment;
- tap M2.5 threads before carburizing.

The cartridge becomes a plain turned steel part that is never heat-treated. Both rings now share one blank (Ø85), one EDM program family and one heat-treat route. The ring rim stiffness is about the same (5.25 mm of ring plus the 2 mm cartridge wall).

### 4.2 Ring heat treatment: pick one route (removes the biggest metal risk)

As drawn, the plan is: wire-EDM soft, carburize, no grinding, grade 7–8 "accepted". Thin internal rings mostly fail by going out of round when quenched. Published fixes are quench fixturing, low-pressure carburizing with gas quench, or nitriding instead of carburizing.

| Route | Ring σH limit | Margin at 30 N·m (ring 675 MPa) | Distortion | Shop steps |
|---|---|---|---|---|
| A. As drawn: 20MnCr5, EDM soft, carburize | ~1,500 | 2.2 | **High, not ground** | EDM, mask, carburize, finish OD |
| B. 42CrMo4 QT (~300 HB), EDM after hardening, no surface treatment | ~750 (approx.) | **1.1** | None | EDM only |
| C. 42CrMo4 QT, EDM after hardening, then gas-nitride | ~1,000–1,200 (approx.) | 1.5–1.8 | Small (about 500 °C) | EDM, nitride |

**Recommendation: C for both rings.** It removes the distortion risk and keeps a margin of 1.5 or better at ring contact. The rings see half the sun's stress (calc §3), so they do not need carburizing. The external gears (suns and planets) stay 20MnCr5 carburized, which is standard for hobbed gears.

This breaks two rules of milling pack A, "one steel" and "no nitriding", so it is your decision (§6). The σH numbers for B and C are approximate class values. I could not reach the ISO 6336-5 tables, so the shop's heat-treat spec has to confirm them.

### 4.3 Carriers: press each planet pin into one half only (saving, and a stronger joint)

**Today:** each pin is an R7 press fit in both halves of carrier-1 and carrier-2. On carrier-2 the front holes are blind, with a 0.3 mm end gap and a ground vent flat on each pin. Pressing one pin into two separately machined parts needs the holes coaxial to within a few µm, or the halves will not close.

**The change:**

- Keep R7 in the rear half only. The rear half has the 1.0 mm shoulder and the Ø3 punch-out on carrier-2.
- Make the holes in the front half H7 slip fits, through. The pin cannot walk, because it is pressed in the rear half.
- Drop the vent flats and the blind reaming.

The **performance gain**: the pins now act as **shear keys** between the halves, so torque no longer depends on clamp friction. The carrier-2 joint is the actuator's weakest (slip SF 1.4 on 3 × M4, calc §6). Each Ø8 h6 hardened pin would carry about 740 N at the 50 N·m proof, which is trivial for its section.

### 4.4 Thrust washers from catalogue sizes (small saving)

The Ø48/42 and Ø40/24 × 0.3 washers are laser-cut specials. Move the faces they run on to the nearest DIN 988 shim-ring sizes and buy all 14 washers. The planet washers are already DIN 988 8 × 14 × 0.3. The exact sizes need a model run so the partition face and carrier faces still cover the ring.

### 4.5 Housing: one indexed setup for all radial features (no design change)

- **Radial features:** the 8 radial countersinks and the 12 cooling slots are all radial. Cut them in one rotary-indexer setup, not two. Keep the slots, because they are part of the 2.54 K/W thermal budget at 30 N·m.
- **Rear bore:** while the plate is printed with 0.30 mm clearance, the rear Ø94.5 bore only needs H9. Keep H7 if a 6082 plate with k6 is coming later.
- **Ring-1 fit:** move it from K6/h5 to J6/h6. The dowels hold it against rotation, and the fit already becomes a clearance at 80 °C, so h5 grinding gains nothing.

### 4.6 Things to keep as they are

- **Sun-2 cut into carrier-1 front.** It is hobbable. There is an 11 mm stem between the plate and the teeth for hob runout, and it is stiffer than a joint.
- **The selective Ø85 bearing bore.** Going to a plain H6 seat doubles the arm-tip deflection, from 0.87 to 1.67 mm at 670 mm (calc §2b). That would be a performance loss.
- **N6 planet bores ground after hardening.** The HK0810 needs them.
- **Two alloys for the aluminium family.** 6082 only.

**After 4.1–4.4, the metal order becomes:**

- **heat-treated:** the two rings, sun-1, the carrier-1 front (sun-2) and the six planets, all simple shapes;
- **never heat-treated:** the cartridge, carrier-1 rear and both carrier-2 halves, plus the aluminium housing;
- three aluminium parts;
- no masking anywhere except the planet bores.

## 5. Other faults found end to end

### 5.1 Sun-1 does not fit the motor (blocks assembly)

The measured rotor pattern is 4 × M2 on Ø38. Sun-1's flange is Ø40 and drilled M3 on Ø31 and Ø25. An M2 head on Ø38 runs off a Ø40 flange.

**Fix:**

- Flange to Ø44, with M2 countersunk or low-head screws on Ø38.
- Partition bore to Ø45 H8 (labyrinth 0.5 radial, as now).
- Carrier-1 rear thrust washer moves outward to clear the bigger bore. This joins 4.4.

v6 already uses M2 on Ø38 for its crank flange.

### 5.2 Rev 1.4 rear plate faults

These are fixed in Rev 1.5: buried stator-screw heads, zero plug clearance, PCB screw heads against the lid, and tapped holes drawn at major diameter. See `decisions.md`.

### 5.3 Stale files in `body parts/shoulder/shoulder rev1.4/cad`

`mass.txt` still lists the magnet holder, M4 × 10 screws, M2.5 PCB screws, a 124.6 g plate and a 2,407 g total. The live model gives 2,568 g. The milling pack is still Rev 1.4 geometry. **Re-issue the pack after the §6 decisions, not before.**

### 5.4 Metal mass

The Rev 1.5 model, with the plate counted as 6082, is 2,762 g with the motor, down from 2,904 g. The heaviest parts are still the cartridge (351 g), the housing (349 g), carrier-2 front (314 g) and carrier-2 rear (232 g). 4.1 makes the cartridge lighter as a turned tube.

## 6. Decisions for you

1. **Which stage skipped, and what were the gears printed in?** This confirms §1.
2. **Ring heat treatment:** A (as drawn), B, or C (recommended). C means a second steel (42CrMo4) and nitriding.
3. **Approve 4.1 (split ring-2), 4.3 (pins in one half) and 5.1 (sun-1 to M2 on Ø38)?** Each changes geometry. I would build them as Rev 1.6 with the same gate as Rev 1.5.
4. **Crowning C8 on stage 2:** yes or no. It costs a hob setting, not a part.

**Not run:** finite-element check, a print on the machine, a torque test of steel gears.

**Update, 2026-12-02:** Rev 1.6 (`../shoulder rev1.6`) is built with 4.1, 4.3 and 5.1. Its assembly is now checked in the model by a 40-step sweep and key test, and the problems that check found are fixed. See `../shoulder rev1.6/assembly.md` and `decisions.md` §4.

## Sources

- [3D printed gears, PLA module 1 FEA yield about 2.2 N·m (PMC9147857)](https://pmc.ncbi.nlm.nih.gov/articles/PMC9147857/)
- [Planetary gears tutorial, module 1.5 chosen because smaller does not print a true profile](https://www.mfgrobots.com/Article/mfg/it/51239.html)
- [FDM gearbox for an actuator test bench, polymer gears carry only low torque (Politecnico di Torino)](https://iris.polito.it/retrieve/handle/11583/2823846/362288/actuators-09-00035-v2.pdf)
- [PLA / ABS / PETG gear wear comparison (MDPI Polymers 14/10/2064)](https://mdpi.com/2073-4360/14/10/2064)
- [Thin-wall ring gear distortion, gas quench and low-pressure carburizing (Gear Technology)](https://ik.imagekit.io/agmamedia/gt/issues/1011x/heuer.pdf)
- [High-toughness nitriding to reduce annulus gear distortion (SAE 2013-01-1769)](https://saemobilus.sae.org/papers/a-development-high-toughness-nitriding-reduce-heat-treatment-distortion-annulus-gear-2013-01-1769)
- [Quenching a ring on a gear centre to hold it round (US3177563A)](https://patents.google.com/patent/US3177563)
- [42CrMo4 contact fatigue against ISO 6336 (Gear Technology)](https://ik.imagekit.io/agmamedia/gt/issues/0717x/contact-fatigue.pdf)
- [KHK stock internal gears m1: SI1-60 / 80 / 100, S45C, not hardened](https://khkgears.us/id/SI1-60). Stock rings neither match 72T or 90T nor carry 675 MPa, so they are not an option here.
