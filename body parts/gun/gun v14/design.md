# Party blaster v14.1: design and CAD

Replaces `gun v4`. White and black AK-profile party gun: confetti launcher on top, butane can in the tube under the barrel, one trigger, SAFE / CONFETTI / FLAME switch. For adults and event companies, outdoors only. Not a toy.

**Status:** first CAD draft with **assumed** sizes for the bought parts. Print only the fit sample until those are measured. Findings behind the changes: `audit/audit.md`.

## Files (`cad/`)
- `parts.py`: all sizes (top of the file) and shapes. `gen_gun.py`: builds, checks, exports. `lib.py`: shape helpers.
- `checks.txt`: latest check report. `party_blaster_v14.step`, `.3mf`, `_stl.zip`: the model.
- `fit_sample_stl.zip`: small first print (door latch, hinge, launcher joint).
- `view.html`: the CAD in a browser, made by `make_view.py`.

Rebuild after changing a size: `D:/VAYN-CAD-env/venv/Scripts/python.exe gen_gun.py --export` on Windows, `<repo root>/.venv/bin/python gen_gun.py --export` on a Mac (set up with `body parts/cad-tools/setup_mac.sh`). Nothing is exported while a check fails.

## Measure these, then update the top of `parts.py`
1. Gas valve: length, width, height, port height, thread (must be BSP). Assumed 43 x 42 x 76.
2. Torch head: diameter, length, knob position, outlet thread. Assumed 40 x 40.
3. Fan core. Assumed 48 x 72.
4. Battery. Assumed 80 x 50 x 20.
5. Spark module. Assumed 50 x 14 x 18.
6. Can: diameter and length with collar. Fits 65 to 69 mm across.

## Not in the CAD yet
Drawn after measuring, because they depend on the real part:
- brackets for the valve, boards, trigger switch, mode switches, spark module and torch head clamp;
- trigger return spring, click stops and the press-to-enter-FLAME lock on the mode switch;
- petals at the confetti outlet, mesh in front of the fan, door switch, foam strips for the can;
- brass jet and flame holder inside the brake;
- noise kit, wire clips, grommets.

## Assembly order
1. Pipe, valve and torch head on the bench. Soap leak test for 10 minutes.
2. Barrel and handguard lower on the receiver right half. Feed both pipes.
3. Can tube body up into handguard and receiver (2 x M4 from inside the tube), then the can tube front.
4. Boards, switches, cam, trigger. Then grip, stock tang, receiver left half.
5. Trigger guard, sight, gas block, brake.
6. Launcher: nose, body, bay. Slide in the fan carrier, then the rear cap.
7. Bolt launcher to cover and handguard upper. Set this module on top: 4 side screws in the receiver, 4 in the handguard.
8. Battery from below, grip base. No-gas test first, then leak test, then flame outdoors.

## Buy list changes from v9.2
- Tilt sensor MPU6050 type (about Rs 120). Now required.
- Stainless 304 tube 25 mm OD x 1.5 mm, 376 mm long. Price not checked.
- 1/8 inch copper for the whole gas line, about 1 m with bends.
- M3 screws and heat-set inserts (38 places plus spares), M4 screws and inserts (8 places).
- 3 mm heat-safe foam strip for the can; 2.2 mm steel wire for both hinges.

## Firmware rules added by the audit
- FLAME only when level or aimed up: cut off at 3 deg nose-down or 35 deg roll. Set the final value from the outdoor test.
- 2 s wait from confetti to flame; 5 s from flame to confetti.
