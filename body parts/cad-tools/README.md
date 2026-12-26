# cad-tools: shared CAD, audit and design toolkit

One place for the scripts every body part needs, so nobody writes them again. `cadkit/` is the library. `cli/` holds ready commands that answer one question each. `templates/` holds starting files for a new generator or audit doc. `tests/smoke.py` checks the library against known answers.

## Which Python

| Job | Interpreter | Why |
|---|---|---|
| Anything that opens a STEP, builds solids, or exports | `D:/VAYN-CAD-env/venv/Scripts/python.exe` | CadQuery 2.8, OCP, manifold3d, matplotlib |
| `calc.py`, `md_table.py`, `bom_md.py`, pure-maths modules | any Python 3 with numpy (`python`) | no kernel needed |
| `f3d_tool.py` | `C:/Users/Sheshank Gahlawat/anaconda3/python.exe` | has `zstandard` for .f3d |

Paths are also in `cadkit/env.py`. In PowerShell, set `$py` to the OCP python before running the recipes below:

```powershell
$py = "D:/VAYN-CAD-env/venv/Scripts/python.exe"
```

**On a Mac** (Apple silicon), one environment does all three jobs. Set it up once from the repo root; it needs `uv` (`brew install uv`):

```sh
sh "body parts/cad-tools/setup_mac.sh"
.venv/bin/python "body parts/gun/gun v14/cad/gen_gun.py"
```

The script creates `.venv` (ignored by git) from `requirements.txt`. In the recipes below, use `.venv/bin/python` in place of `& $py`. The first run of a new environment is slow, because macOS scans the libraries once.

## Recipes

**Audit a STEP someone sent** (first pass, about 5–15 min on 140 parts):

```powershell
& $py "body parts/cad-tools/cli/audit_step.py" "body parts/hip/hip v1/full_actuator_assembly.step" --material "100Cr6:9-34,42-49;PLA:rest" --skip-depth 35,36,51,52
```

It writes `audit/parts.md` (every part: size, mass, diameters, hole patterns), `section_xz_0.png` and `section_yz_0.png`, `clash.md` (gaps, penetration depths), `mating.md` (do bolt patterns line up?) and `summary.md`. Then dig in:

```powershell
& $py "body parts/cad-tools/cli/cycloid_check.py" "<step>" --disc 35 --pins 9-34 --out-pins 42-49 --torque 27.5 --pin-arm 14.5
```

```powershell
& $py "body parts/cad-tools/cli/step_overlap.py" "<step>" 40-37,50-37
```

```powershell
& $py "body parts/cad-tools/cli/step_measure.py" "<step>" gap 38 8
```

Fill `body parts/cad-tools/templates/audit_specs_template.md` from those files.

**Size a reducer before drawing it:**

```powershell
python "body parts/cad-tools/cli/calc.py" cycloid --ratio 25 --R 50
```

```powershell
python "body parts/cad-tools/cli/calc.py" planetary --ratio 6 --m 0.8 --planets 3 --ring-od 90 --torque 30
```

```powershell
python "body parts/cad-tools/cli/calc.py" actuator --stage cycloid,25,0.8 --torque 50
```

```powershell
python "body parts/cad-tools/cli/calc.py" joint --joint "hip pitch" --body 35
```

**Start a new part:** copy `body parts/cad-tools/templates/gen_part_template.py` to `body parts/<part>/<part> <version>/cad/gen_<part>.py`. It already writes `checks.txt`, a section picture, and STEP/STL/3MF only when no check fails.

**Drawings for a machine shop:** copy the sheet functions in `body parts/shoulder/shoulder rev1.6/cad/gen_milling_pack.py`. Each part is a function that places dimensions on a front view and a section A-A; every dimension is also looked up on the solid (`Checks`), and a miss stops the pack.

**Will the gears run and the parts go together, as printed or machined?** Describe the stages and joints in a JSON spec (example: `body parts/shoulder/shoulder rev1.6/print-feedback/gear_fit_spec.json`), then:

```powershell
python "body parts/cad-tools/cli/gear_check.py" <spec.json>
```

It prints, per process (FDM ideal/good/typical/poor, and steel on ISO codes): backlash and tip clearance per mesh with the ring squeezed by its press fit, the flank growth that locks the gears, and each joint's clearance, entry lip (elephant foot on the bed face) and push force next to what the build reported. The FDM deviations are assumed until a fit coupon is measured.

**Test drawings before they go out:** the shoulder rev 1.7 pack (`body parts/shoulder/shoulder rev1.7/cad/gen_milling_pack.py`) fails a sheet when a dimension is not on the solid, when a face that touches another part (found by matching coaxial equal cylinders with overlapping length) has no tolerance or thread class, when a NOTE reference is dangling, or when `Sheet.overlaps()` finds text on the part. Copy its `Checks.toleranced`; the mating-face search is `cadkit.features.mating_cylinders`.

**Check print files:** `& $py "body parts/cad-tools/cli/step_print.py" <step> --parts 0-8 --overhang --3mf out.3mf --lay`

**Compare two revisions:** `& $py "body parts/cad-tools/cli/step_diff.py" old.step new.step --out diff.md`

**Approve a design before building it** (headless; MuJoCo and the cadkit models, no UI). Needs the CAD env python:

```
& $py "body parts/cad-tools/cli/sim.py" approve "body parts/shoulder/shoulder rev1.7/cad/gen_actuator_3mf.py" --out approval/
& $py "body parts/cad-tools/cli/sim.py" build <design> --tag R17-A --axis 0     # after you build it: tag it for odrive reports
& $py "body parts/cad-tools/cli/sim.py" observe observation.yaml                # how the fits and gears felt
& $py "body parts/cad-tools/cli/sim.py" calibrate                               # refit from reports and observations, re-run the hindcast
```

Calibration flow and the current hindcast result: `body parts/sim/README.md`.

`approve` takes a spec JSON, a generator that has `simbench_spec()` (rev 1.7: `gen_actuator_3mf.py`) or a STEP (`--spec x.yaml` gives process, parts, motor, duty). It writes `approval.md` and `approval.json` and exits 1 on any FAIL. Each check shows its value, limit, margin, model gap and basis; PASS needs a measured basis, and everything else says `PASS_PRIOR` or `UNCERTAIN`. A STEP gives guesses (gears from the mid-height section, fits line to line); every guess is listed under "Inferred".

## Commands (`cli/`)

Times are for the 138-solid hip STEP on this PC.

| Command | Answers | Python | Time |
|---|---|---|---|
| `audit_step.py <step>` | Everything below in one go, into `audit/` | OCP | 5–15 min |
| `step_inspect.py <step> [--features] [--material ...]` | Parts table: size, z range, volume, grams, OD/ID, hole patterns, spline parts | OCP | 10 s |
| `step_section.py <step> [--plane xz] [--at 0] [--highlight 3,50]` | Filled, numbered section picture | OCP | 15 s |
| `step_clash.py <step> [--jobs 10] [--skip-depth ...] [--allow f]` | Every pair within 0.3 mm: gap, penetration depth, verdict | OCP | minutes, parallel |
| `step_overlap.py <step> a-b,c-d` | Exact overlap volume of chosen pairs | OCP | s to min per pair |
| `step_holes.py <step> --parts 1,2 / --mate 1-2,6-2 / --mate auto` | Hole patterns; do two parts' patterns line up, and at what rotation | OCP | 10 s |
| `step_measure.py <step> gap/travel/radius/levels/coax/wall/cyl ...` | One measurement: gap, free axial travel, section radius, z levels, axis offset, wall | OCP | s |
| `step_print.py <step> [--overhang] [--3mf] [--stl-zip] [--lay]` | Bed fit, best face down, overhang area, one-solid check, grams; exports | OCP | s per part |
| `step_diff.py old new` | Parts added, removed, moved, resized between revisions | OCP | 40 s |
| `cycloid_check.py <step> --disc i --pins a-b [--out-pins ...]` | Disc vs ideal profile, undercut, meshing sweep, output-hole play, loads | OCP | 40–90 s |
| `gear_check.py <spec.json>` | Do the meshes keep backlash and the joints go together, per FDM level and in steel? | any | instant |
| `sim.py approve/build/observe/calibrate` | Design approval before a build: joints, gears, assembly, duty and winding temperature judged against limits; build tagging, calibration and the hindcast | CAD env (OCP, MuJoCo) | approve: seconds (spec, generator), about 2 min (STEP); calibrate: about 1 min |
| `calc.py <topic>` | Bearings, bolts, fits, pins, Hertz, gears, planetary, cycloid, actuator, joint, motor, press fits, tables | any | instant |
| `f3d_tool.py list/counts/extract <f3d>` | What is in a Fusion archive; body count vs STEP solids | anaconda | s |
| `md_table.py <csv/json>` | Markdown table from data | any | instant |
| `bom_md.py <bom.csv>` | Grouped BOM with mass and cost totals | any | instant |

`calc.py` topics: `bearing` (catalogue or ISO 281 estimate, life, s0, pair loads), `bolt` (VDI preload, torque, slip and separation SF, thread strip, screw length), `fit` (ISO 286, bearing seats, thermal change), `pin` (bending, shear, deflection, force limit), `hertz` (line contact, force limit by material), `gear` (dims, contact ratio, span, Lewis, σH), `planetary` (all valid tooth sets for a ratio), `cycloid` (design table, or loads and DXF profile), `actuator` (spec table from motor and stages), `joint` (humanoid joint torque estimate), `motor`, `press`, `materials`, `bearings`, `screws`.

## Library (`cadkit/`)

| Module | Kernel | Contents | Ported from |
|---|---|---|---|
| `env.py` | – | Python paths, bed 246, wall 1.35, fits proven here | `agent-guide/humanoid-cad-gates.md` |
| `materials.py` | – | Density, E, ν, α, strengths, bending and Hertz allowables, bolt grades | gates, hip `calc.py`, rev1.6 `calc.py` |
| `report.py` | – | `Report.want()` writes `name: measured, wanted lo to hi`; md and text tables | all `checks.txt` writers |
| `contact.py` | – | Hertz line and point contact, force for an allowable | hip `calc.py`, elbow `cycloid.py` |
| `beams.py` | – | Pin cases, shafts, torsion, keys, D-flats | hip and rev1.6 `calc.py` |
| `bearings.py` | – | Catalogue rows already cited, ISO 281/76 estimates, e/Y, life, pairs, tilt | rev1.6 `calc.py`, hip audit |
| `fasteners.py` | – | M2–M8 hole table, VDI preload and torque, joint slip/separation, strip, dowels, lengths | rev1.6 `calc.py`, claw/stand |
| `fits.py` | – | ISO 286 holes and shafts, bearing ring tolerances, thermal fit, Lamé press fit, stacks | rev1.6 `calc.py` |
| `gears.py` | – | Involute, contact ratio, Lewis, ISO σH, KHβ model, Wk, over/between pins, planetary search, outline | rev1.6 `calc.py` and generators |
| `cycloid.py` | – | Disc profile, Reducer kinematics and loads, K1, undercut, design table, drawn-vs-ideal, meshing sweep, DXF/CSV | elbow `cycloid.py`, hip `mesh_check.py` |
| `gearcheck.py` | – | Backlash and tip clearance as made, ring press shrink, joint clearance / entry lip / push force per process | `cli/gear_check.py` |
| `motor.py` | – | Motor data (LA8308 measured), Kt, copper loss, speed, thermal | `body parts/measurements/`, arm and rev1.6 `calc.py` |
| `actuator.py` | – | Motor + stages → spec table; humanoid joint demand (assumptions printed) | hip `calc.py` |
| `stepio.py` | OCP | STEP load with names/colours (XCAF), named coloured STEP write | v6 `gen_actuator_occ.py` |
| `occ.py` | OCP | Exact primitives, holes, csk/cbore, involute gears, bearings, gap, overlap, travel; manifold-style `Solid` wrapper | v6 and rev1.6 `gen_actuator_occ.py` |
| `features.py` | OCP | Cylinders with hole/boss and axis end points (`ends`), hole stacks, bolt patterns, levels, mate check | hip audit scripts |
| `clash.py` | OCP | Pair scan with gap and vertex penetration (shell distance), exact overlaps | hip `contacts.py`, `pairs_check.py` |
| `section.py` | OCP | Section polygons, radial extent, numbered section picture | hip `section.png`, v6 `radii_at` |
| `export.py` | OCP | Binary STL, STL zip, 3MF with names and colours (no lib3mf) | v6 `write_stl_zip`, `write_3mf` |
| `printing.py` | OCP | Bed fit and orientation, overhang area, one-solid check, grams, shelf pack | claw, hand, stand, v6 `pack` |
| `mesh.py` | manifold3d | Fast mesh primitives, intersection volume, slice radii, travel and insertion sweeps | v6 and rev1.6 `gen_actuator_3mf.py` |
| `drawing.py` | OCP, matplotlib | Vendor-style A3 drawing sheets: HLR views, hatched full/half sections, ISO dimensions with tolerances, leaders, zone frame, title block, revision table, notes, tables; `Sheet.save(..., dxf=)` writes DXF R2010 (layers PART/THIN/HIDDEN/CENTRE/HATCH/TEXT); `Sheet.overlaps()` lists text that sits on part edges or section hatching | shoulder rev1.6 `gen_milling_pack.py` |
| `f3d.py` | zstandard | Read and extract Fusion archives (zstd members), body counts | hip audit |
| `simbench/` | OCP, MuJoCo | Approval models: `design` (spec to Design), `process`, `joints`, `gearstack`, `assembly`, `dynamics`, `thermal`, `ledger`/`verdict`/`ingest` (calibration, limits, reports), `step_design` (Design from a STEP or a generator), `approval` (report) | `cli/sim.py` |

Use from any script:

```python
import sys; sys.path.insert(0, r"F:/Projects/Prime-TheHumanoid/body parts/cad-tools")
from cadkit import occ, stepio, features, clash, bearings, fasteners
from cadkit.report import Report
```

## Rules the tools follow

- Problems read `name: measured, wanted lo to hi`. `checks.txt` is written every run; exports only when there are no problems.
- Never invent a catalogue rating. Add a cited row to `bearings.CATALOGUE`, or use `estimate_ball` / `estimate_needle` and call the number an estimate.
- Material allowables in `materials.py` are design values. Printed-plastic values are estimates at 100 % infill.
- Penetration depth is measured to the other part's boundary shell; the distance from an inside point to a solid is 0.
- In a named STEP, a pair with a screw/bolt/insert name and depth ≤ 0.45 mm is tagged "screw thread in its hole?" and not counted as a clash (a screw at nominal Ø in a tap-drill hole). Deliberate overlaps (nut in its slot, press fits) go in an `--allow` file: one `a-b reason` per line.
- An odd-lobed cycloid disc's bounding box is not centred on the disc; `cycloid_check.py` uses the bearing bore centre.

## Not ported yet (candidates)

| Idea | Where it lives now |
|---|---|
| Assembly-sequence sweep with tool access (keys reach each screw) | `shoulder/shoulder rev1.6/cad/gen_actuator_3mf.py` `check_assembly`; port to `mesh.py` + a CLI |
| Machining drawings in the vendor style, milled-parts STEP | `shoulder/shoulder rev1.6/cad/gen_milling_pack.py` (rev1.4 one was rejected: views without dimensions) |
| MuJoCo arm load check | `sim/check_arm.py` |
| Fit coupons for printed bores | `shoulder/shoulder rev1.6/cad/gen_actuator_3mf.py` `fit_coupon` |
