# Humanoid CAD

Source: `.cursor/skills/humanoid-cad/SKILL.md`

Designs and revises this humanoid's printed and machined parts as CadQuery scripts that measure fits, motion, screws, bed size, and mass, and that write STEP, print STL, and 3MF only after those checks pass. Use when creating or editing a body part, actuator, claw, stand, bracket, gear, STEP, STL, 3MF, BOM, or print file.

The Python generator is the model. STEP, STL, and 3MF are what a passing run writes. Edit the generator.

Run it with `D:/VAYN-CAD-env/venv/Scripts/python.exe`. The kernel is CadQuery and OCP in that environment. Keep the part on that kernel.

## Before any solid

Write these in the script, as named constants, before the first box or cylinder:

1. One sentence for the motion or the load path. Name which part moves which part. The claw's first line in `checks.txt` is the pattern.
2. Every bought part as an envelope: the size, where that size came from, and the face that mates. A vernier reading replaces a catalogue length that the build already disproved. The shoulder motor uses the measured 27.5 mm body.
3. PLA or PETG for each printed part, and any mass or load limit the user gave.
4. Which face of each print piece sits on the bed.

Read [humanoid-cad-gates.md](humanoid-cad-gates.md) before a screw boss, a slide, a snap, a thin wall, or a split joint. Those sizes are chosen before the shape exists.

A redesign of a part that has been printed or machined goes in a new folder. `stand` and `shoulder` stay. `stand-lite` and `shoulder v5` are the pattern.

## Build

Copy the generator that already does this job.

| Job | Copy |
| --- | --- |
| Printed mechanism | `body parts/claw/claw v1/cad/gen_claw.py` |
| Printed frame with plugs | `body parts/stand/stand v1/cad/gen_stand.py` |
| Gear, cycloid, or machined actuator | `body parts/shoulder/shoulder rev1.4/cad/gen_actuator_occ.py` and `calc.py` |

- Units are millimetres. The module docstring names the zero face.
- A bought part is a solid for clash and hole checks. It is not a print body.
- A split joint has a plug inside its pocket. The screw comes after that plug fits.
- A gear, a cam, or a spring rate is computed in the script or in `calc.py`. The formula's source sits beside it. A torque or a force that was not computed is labeled as an assumption.
- An image with no scale sets no size. Ask, or write the assumption into `checks.txt`.

## Gate

The script measures the solids and appends failures to `problems`. It writes `cad/checks.txt` either way. It writes STEP, STL, and 3MF only when `problems` is empty. Bands and report lines are in [humanoid-cad-gates.md](humanoid-cad-gates.md).

A size the user asked for is measured on the solid. Printing the constant that was typed is not a measurement.

The same script saves one picture of what changed. Read that image. The picture can show a missing feature. A gap, a mass, or a tooth contact comes from the measurement.

## Files, after the gate

Match `body parts/shoulder/shoulder rev1.4/` for a mechanism and `body parts/claw/claw v1/` for a printed part.

- `cad/<name>.step` — named assembly, bought parts included
- `cad/<name>.3mf` — print bodies only, each on the bed, spaced so they do not overlap
- `cad/<name>_print.zip` — one STL per piece that is printed, in the print orientation
- `cad/checks.txt` — the script's own report
- `bom.md` — parts to buy or that are already on hand, including filament. A printed body is not a line
- `parts.md` or `decisions.md` when a ratio, a material, or a load needs a reason someone else can check

A metal quote follows `body parts/shoulder/shoulder rev1.4/cad/milling/`: drawings and a STEP of the machined parts. A PLA or PETG part does not get a milling pack.

## Reply

Give the motion or load sentence, the measured gaps and mass, the files written, and the checks that did not run. A finite-element result, and a print on the machine, stay unrun until they exist.
