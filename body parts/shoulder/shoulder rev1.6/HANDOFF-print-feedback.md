# Handoff: Rev 1.6 print and assembly feedback (2026-12-19)

Start the new chat by reading this file in full, then `agent-guide/README.md` and `body parts/cad-tools/README.md`.

## 1. How the user wants this handled

Their rules, which override every default:

- **Verify every reported problem. Never accept one just because it was reported.** Do not build evidence to fit a conclusion.
- **Take accountability for the earlier design work.** If the design is right, defend it with tests and measurements. Call something wrong only after real testing shows it is wrong, then say exactly what is wrong.
- **Find the root cause, not the symptom.** What the user felt during assembly may be a symptom, and the real cause may be somewhere else entirely. They said this twice.
- **A fix must not cause a regression anywhere.** Specifically:
  - no bigger envelope;
  - assembly gets easier, not harder;
  - no new parts to buy;
  - nothing else in the current design gets worse.
- **Any trade-off goes to the user before it is decided.**
- The user's global `CLAUDE.md` also applies:
  - ask before high-impact work;
  - compare at least two approaches;
  - cite sources;
  - end each reply with `Confidence: X/100`;
  - add a "What to check" list;
  - no commits without asking. The default branch is `main`.

## 2. The user's report, in their words (lightly cleaned)

> I printed rev 1.6 today and assembled it, and found some key issues.
>
> **Clearance / tolerance:** clearance was very poor. I don't know whether it was a design issue or a 3D printing issue, but the parts went together very hard. I had to use a hammer to put them in place. Of course I would not want them very free, but there should have been very little clearance.
>
> **Gears:** the gears were very locked after assembling. I fitted them by hammering, and they moved very hard, with a very rough motion, because they were very tight. This was not the case when I 3D printed the very first version of this actuator (only the gear issue; the rest of the issues were there then as well). So check whether this is really a clearance issue or a 3D printing issue.
>
> **Assembly:** it was very tough to assemble everything. It took me 5+ hours, with two more people working with me, to assemble this one actuator. A metal one will be harder. Think of the proper assembly according to the design, then simulate yourself how an easy assembly would be: just putting the parts in place in the right order. Order is important.
>
> **Sun gear plate on the motor:** the sun-gear plate attached to the motor shaft has the wrong holes for the motor. The four holes were too wide. Check the original design and see what the distance of the holes is. They should make a square with a diagonal of around 30.5 mm or something like that. Verify the exact distance with the very first design, and update the measurement sheet as well.
>
> **Also:** verify the gear dimensions and tolerances in the design. I guess there is no such check right now.

## 3. Tasks for the new chat, in order

1. **Ask the user these questions first.** Every one changes the diagnosis.
   - Which file was printed: `cad/actuator_print.zip` (1.2 MB, 2 Dec 03:34) or `cad/actuator_print (2).zip` (4.7 MB, 2 Dec 04:13)? Where did the second one come from?
   - Material (PLA or PETG), printer, nozzle, layer height, wall count, and slicer settings: XY hole compensation, elephant-foot compensation, flow, seam.
   - Was the fit coupon (parts 51.1–51.3) printed and tried first, as `assembly.md` asks? Which step fitted?
   - Which joints needed the hammer? Ask for the list in assembly order. Also: which gear pairs were tight; were they tight on the bench as a loose pair, or only once installed; and did tightness change with rotation (once per turn = runout or eccentricity; everywhere = centre distance or tooth size).
   - What "the very first version" means: `shoulder rev1.4` (the original `body parts/shoulder`), or an earlier print? What material and printer was it?
   - The rotor holes: did they measure the motor themselves? Ask for a caliper reading of the hole centres (neighbour to neighbour and opposite) and the hole diameter. See §4.4.
   - Do they have photos, or the parts in hand, to measure: bore diameters, gear outside diameters, ring inside diameter?
2. **Diagnose the fit and clearance problem** (§4.1). Separate design causes from print causes, with numbers.
3. **Diagnose the gear tightness** (§4.2). Compare with the very first print.
4. **Rebuild the assembly sequence for ease** (§4.3): fewest simultaneous alignments, no hammering, a clear tool for every press. Simulate it.
5. **Settle the rotor-hole circle** (§4.4) from the user's measurement and the first design. Then update `body parts/measurements/eaglepower-la8308.md`, `assembly.md`, the generator and the sun-1 part.
6. **Build a gear dimension and tolerance check**, which does not exist yet (§5). Run it on rev 1.6.
7. **Propose fixes** with trade-offs, and wait for the user's choice. Only then edit `gen_actuator_3mf.py` (the generator is the model) and re-run it, so `checks.txt` and the exports regenerate.

## 4. What is already known (facts, not conclusions)

Every path below is relative to `body parts/shoulder/shoulder rev1.6/`.

### 4.1 Fits and clearance

- `assembly.md` §"Before you start" says: **"The printed parts are drawn at the metal sizes, except the plate plug and ring-2, which already have 0.30 mm per side."**
  - The parts were therefore printed with metal fits: H7/k6/K6/R7 and press fits, not print clearances.
  - Verify this against the generator and the STL zip before believing it. If it holds, it is the first root-cause suspect for "everything needed a hammer".
- Clearance constants in `cad/gen_actuator_3mf.py`:
  - `CLEAR = 0.30` mm per side, used only where named. It comes from the proven PETG plug-in-pocket fit.
  - Project gates (`agent-guide/humanoid-cad-gates.md`): PETG plug 0.30/side, PLA slide 0.45/side, M3 through a printed part Ø3.4.
- `cad/checks.txt` lines:
  - plug radial clearance 0.30;
  - "ring-2 seated in the cartridge bore: 0.00";
  - ring-2 dowels 0.07;
  - C1 washer 0.50.
- `calc.py` §5 covers fits vs temperature:
  - ring-1 Ø85 K6/h5 is an interference at room temperature;
  - the cartridge is G7/h6;
  - the 61813 rings use selective fits;
  - the plate plug is H7/k6.
- The fit coupon exists for this reason (part 51): Ø85.0/85.15/85.3 bores, Ø65.0/64.85/64.7 bosses, Ø12 and Ø8 holes at −0.1/0/+0.1/+0.2.
- Earlier evidence in the same project:
  - `body parts/elbow/elbow v0/fit-failure.md`: a printed elbow jammed on assembly. Read it, as the cause may be the same.
  - `shoulder rev1.5/v1-end-to-end-review.md` may hold the first build's findings.
- FDM physics to check, with sources:
  - holes print undersize;
  - outer diameters print oversize;
  - elephant foot on the first layers;
  - the seam bump;
  - shrinkage differs between PLA and PETG.

  Quantify each against the drawn clearances.

### 4.2 Gears

- Rev 1.6 gears:
  - stage 1: sun-1 18T m0.8, planet-1 36T, ring-1 90T;
  - stage 2: sun-2 18T m1.0, planet-2 27T, ring-2 72T;
  - 3 planets per stage; ratio 30:1.
- Backlash: `BACKLASH_HALF = 0.025`, which is circular thinning per gear at the pitch circle, 0.05 mm per mesh.
  - This is the **same value in rev 1.4, 1.5 and 1.6**.
  - So if rev 1.4 printed gears ran freely and rev 1.6 did not, the cause is probably **not** the tooth backlash constant.
- Look at what changed around the gears between rev 1.4 and rev 1.6. Read `decisions.md` in rev1.5 and rev1.6.
  - Rev 1.6 made the carrier pins one-sided.
  - Rev 1.6 made ring-2 a separate Ø85 ring in the cartridge, held by 2 radial dowels.
  - Ring-1 is a K6 interference in the housing.
- Candidate causes to test:
  - Pressing a ring into an undersized printed bore shrinks the ring's teeth inward, which removes backlash.
  - Planet pins pressed (R7) into printed carriers can tilt.
  - Centre-distance error comes from printed carrier pin holes.
  - Sun-1 is off-centre on the rotor; this links to the hole issue in §4.4.
  - Printed tooth flanks are oversize: 0.05 mm per mesh is very little for FDM.
  - Elephant foot appears on gear faces.
  - The needles (HK0810) sit in printed bores.
- In the original calcs, `calc.py` §10 is "why the printed gearbox skipped near 10 N·m". It covers a printed-gear history; read it.

### 4.3 Assembly

- The model already runs an assembly check: the `ASSEMBLY` table in `cad/gen_actuator_3mf.py`.
  - It has 40 steps, a slide-in sweep every 0.5 mm, and a 40 mm key-reach test.
  - `checks.txt` reports every step "clear".
  - The real build still took 5+ hours with 3 people.
- So the check is too weak. It tests geometry only. It ignores:
  - fit force (interference vs clearance);
  - how many features must align at once (for example 3 planets meshing sun and ring together, many pins entering holes together);
  - blind insertion;
  - parts that need to be held while another goes in;
  - press tooling;
  - tolerance stack.

  A better simulation should score each step on those factors, not only on collisions.
- `assembly.md` is the written order (90 lines). Compare it with how the user actually built the actuator.

### 4.4 Rotor holes on sun-1

The project has three different answers:

| Source | Says |
|---|---|
| `body parts/measurements/eaglepower-la8308.md` row "Rotor hub holes" | **MEASURED: 4 × M2, opposite holes 38 apart** (Ø38 circle, neighbours 26.9) |
| The same file, row "Rotor bolts" | Rev 1.4 drew "M3 on Ø31 and on Ø25", labelled **"ASSUMED. Wrong."** |
| `shoulder rev1.4/cad/gen_actuator_3mf.py` line ~213 | `rotor_pcd = 15.5` (4 × M3 on Ø31, "eaglepower 83xx default") plus an alternate 4 × M3 on Ø25 at 45° |
| `shoulder rev1.6/cad/gen_actuator_3mf.py` line 104 | `ROTOR_R = 19.0` (4 × M2 on Ø38, "measured… angles not measured") |
| The user, now | The holes should form a square with a diagonal of about **30.5** mm. Ø38 is "too wide" |

- The user's ~30.5 is close to rev 1.4's Ø31, and rev 1.4 is the version they say worked.
- The 38 "measurement" (dated around 2026-10) may be wrong, or the rotor may have two hole circles.
- **Resolve this with a fresh caliper reading from the user before changing anything.** Then:
  - correct the measurement sheet, with the date and the method;
  - fix the generator;
  - fix `assembly.md` step 2, which says neighbouring holes are 26.9;
  - recheck the sun-1 flange, which is Ø45 sized for screws on r 19;
  - recheck the M2 vs M3 hole size.
- "Too wide" most likely means the hole spacing, but confirm that it is not the hole diameter.

## 5. Tools

The toolkit is in `body parts/cad-tools/`; its README is the index.

- **Python:** CAD work needs `D:/VAYN-CAD-env/venv/Scripts/python.exe`. The maths needs any Python with numpy.
- **Already useful here:**
  - `cli/step_inspect.py --features` lists each part's diameters and hole patterns.
  - `cli/step_holes.py --mate` checks whether hole patterns line up.
  - `cli/step_clash.py` and `cli/step_measure.py` cover gap, travel and coaxiality.
  - `cli/step_print.py` checks bed fit and overhangs.
  - `cli/calc.py` with the `fit`, `gear` and `planetary` subcommands; `cadkit/fits.py` and `cadkit/gears.py` cover span Wk, over/between pins and contact ratio.
- **Missing, and asked for:** a **gear check** that reads the STEP or the generator and reports, for every mesh:
  - centre distance as built vs theory;
  - tip and root diameters;
  - tooth thickness at the pitch circle;
  - backlash per mesh, both nominal and after print tolerance;
  - the ring-gear inside diameter after a press fit;
  - Wk / Mi inspection values the user can caliper on printed parts.

  Add it to `cadkit` and `cli`, following the toolkit rule in memory: no one-off scripts.
- **Also consider** a print-allowance model: a per-feature offset for holes, bosses and teeth, applied when making print STLs. Check it against the fit coupon results. The metal STEP stays at metal sizes.

## 6. Do not

- Do not change rev 1.6 files before the user answers §3.1 and approves a fix. If the fix is large, start a `shoulder rev1.7` folder; ask first.
- Do not assume the user's diagnosis, or this file's suspects, is correct. Test each one.
- Do not commit or push without asking.
