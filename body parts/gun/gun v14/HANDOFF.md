# Handoff: party blaster v14.1 (2026-12-26)

Start the new chat by reading this file in full, then `design.md` and `audit/audit.md` in this folder. Before touching CAD, also read `agent-guide/README.md` and `body parts/cad-tools/README.md`.

Paths are relative to `body parts/gun/gun v14/` unless they start with `body parts/`.

## 1. Where it stands

- Concept, audit and first CAD draft of v14.1 are done and merged to `main` (PR #2, merge commit `711e80b`). The default branch was renamed from `master` to `main` on 2026-12-26.
- The last check report (`cad/checks.txt`) says `PROBLEMS: none`.
- **The bought parts are drawn at assumed sizes. Nothing has been bought and measured, printed or fired, as far as the last chat knew.**
- Work is waiting on the user: print the fit sample and measure the real parts (section 4).

## 2. How the user wants this handled

- Verify every fact and measurement. Think independently, and suggest improvements with a recommendation.
- Ask through the question picker, recommended option first. They often dictate by voice, so ask when a word is unclear.
- Always leave spare room, "so that even if any component comes big, it fits easily".
- Keep the prototype minimal and cheap. Parts must be easy to buy in India (Mohali/Chandigarh). Prefer free design fixes over added parts.
- Both refills (can and confetti) must be easy.
- Do not change the shape just for looks. They dislike boxy, bulky or slanted barrels.
- Audits should be detailed. Say plainly when an earlier claim was wrong.
- Ask before each commit, push, PR or merge. Each approval covers only the delivery it was given for. Never work directly on `main`.

## 3. The agreed design

White and black AK-profile party gun for adults and event companies, outdoors only, never sold as a toy.

- **Layout:** confetti launcher on top like a scope; level butane can in a tube under the barrel; battery in the grip; no magazine; no RGB lights. Purple AVENUE wordmark, without the big "A" logo.
- **CAD axes (mm):** x from muzzle (0) to butt, y up from the flame barrel axis, z positive to the gun's left.

**Electronics.** `body parts/gun/gun v4/design.md` describes an older two-trigger version. These are the current rules:

- One 2S 7.4 V pack (assumed 80 x 50 x 20) and an ESP32-C3.
- One trigger plus a 3-position hardware switch:
  - SAFE blocks the trigger mechanically.
  - CONFETTI leaves the flame circuit physically open.
  - FLAME cuts the fan, and needs a press to enter.
- Confetti: tap for a burst, hold for a stream.
- Flame: a tap burns 1 s, a hold burns 5 s at most, then a 3 s cool-down. Spark leads the gas valve by 0.2 s, so the valve has its own MOSFET.
- Lockouts: 5 s from flame to confetti, 2 s from confetti to flame. The trigger must be released once after power-on or a mode change. No firing while charging.
- FLAME works only level or aimed up: cut off at 3 deg nose-down or 35 deg roll. An outdoor test sets the final value. The tilt sensor is therefore required.
- Approved extras: noise kit, power switch and 20 A fuse, 470 uF capacitor, kick driver, gate pull-downs and PC817.

No firmware exists yet.

**Dropped by the user. Do not reopen unless they do:** a big liquid fireball, two triggers, magazine or drum feeds, the can on top or in the stock, and v5 to v9 toy-blaster shapes.

## 4. What the user needs to do

1. Print `cad/fit_sample_stl.zip` (4 pieces: door latch, hinge, launcher joint). Report which joints are tight or loose. Do not print the full gun yet.
2. Buy and measure these. Assumed sizes are in mm.

| Part | Assumed | Watch for |
|---|---|---|
| Gas valve, 12 V | 43 x 42 x 76 tall, port 12 up | 76 tall at most (only about 3 spare); BSP, not NPT |
| Torch head | 40 diameter x 40 long | knob position, outlet thread |
| Fan core | 48 diameter x 72 | |
| Battery | 80 x 50 x 20 | |
| Spark module | 50 x 14 x 18 | |
| Butane can, 220 g | 65 diameter x 180 | total length with collar; 65 to 69 diameter fits |

## 5. Next tasks, in order

1. Create or switch to a work branch from the latest `main`. Do not reuse `origin/party-blaster`; it is merged and out of date.
2. Put the measured sizes at the top of `cad/parts.py`, under "bought parts, ASSUMED sizes".
3. Rebuild with `gen_gun.py --export` and fix whatever the checks report.
4. Draw the missing pieces listed in `design.md`, "Not in the CAD yet": brackets, torch head clamp, trigger spring, switch clicks and FLAME press-lock, outlet petals, fan mesh, door switch, brass jet and flame holder, noise kit, wire clips.
5. Rebuild, re-check, regenerate `cad/view.html` with `make_view.py`, and show the user.
6. Write a full priced parts list. Only the changes from v9.2 are listed today, and the stainless tube price is unchecked.
7. After the print: no-gas test, 10-minute soap leak test, then flame outdoors.

## 6. Rebuilding the CAD

`python gen_gun.py --export`, run from `cad/`. It exports nothing while a check fails. Without `--export` it only checks, and rewrites `checks.txt`.

- **Mac:** use `<repo root>/.venv/bin/python`. If `.venv` is missing, run `sh "body parts/cad-tools/setup_mac.sh"`. Tested 2026-12-26: `PROBLEMS: none`, about 20 s to check and 45 s to export. Only two informational overhang areas (P22, P23) differ slightly from the Windows report.
- **Windows:** use `D:/VAYN-CAD-env/venv/Scripts/python.exe`.
- **Headless simulator:** `simbench`, `body parts/cad-tools/cli/sim.py`, guide in `body parts/sim/README.md`. It runs on the Mac. It models geared actuators: joint fits, gears, assembly effort, motor duty and heat. It has no model for gas, flame, airflow or confetti, so the gun's checks are the ones in `gen_gun.py`.
- `cad/parts.py` is the model. Do not edit the STEP, 3MF or STL files by hand.

## 7. Results so far

| Item | Value | Kind |
|---|---|---|
| Confetti tank | 0.797 L | measured in CAD |
| Part overlaps, doors, trigger, can and battery removal | all clear | checked in CAD |
| Screws | 46 aligned | checked in CAD |
| Weight, full can | about 3.3 kg | estimate, 15% infill |
| Balance | x 425, y -13 | estimate |
| Front sight temperature | about 63 C stainless 304, 113 C mild steel | estimate |
| Nose-down limit before liquid gas | about 5 deg full can, 16 deg half full | estimate |

PETG softens near 80 C, so the barrel must be stainless 304.

**Earlier claims that were wrong:** the v14.1 concept tank was 0.70 L, not 0.74 L. The valve is about 43 x 42 x 76, not 50 x 24 x 57.

**Trap:** the overlap check has a list of allowed fits. It once hid a real hinge overlap. Do not add to that list just to clear a failure.

## 8. Open risks

- No flame sensor: if the spark fails, unlit gas can flow for up to 5 s.
- The tip stays hot longer than the 5 s lockout. Use flame-retardant tissue confetti only.
- Flame length, aim limit, heat and confetti feed all need real outdoor tests.
- The 83 mm can tube may feel large in the support hand.
- **The GitHub repo is public**, so this design is visible to anyone. The user was told; no decision is recorded.

## 9. Links (private to the user's account)

- CAD viewer: https://claude.ai/artifact/2UH5oDVj4Cvg4dsZv3nnbc (same model as `cad/view.html`)
- v14.1 concept page: https://claude.ai/artifact/19NrBKDwGn11NqAJmdJqNH. Two comment threads were left open there.
- v9.2 audit: https://claude.ai/artifact/H4AMJTnU3hUT9Zu7ZhJGvr

The concept page's source files were in a temporary folder on the Windows PC and are not in the repo. The published page is the copy to rely on.
