# Party blaster v4.1: design

An AK-74-style handheld party effect device. It does two things: it **throws a yellow flame** from the barrel, and it **blows confetti** from an under-barrel launcher as a steady stream or a burst. This document covers the **prototype**. A product redesign follows after the prototype is proven (see §11).

- 3D concept (rotatable, x-ray, demos): https://claude.ai/artifact/19NrBKDwGn11NqAJmdJqNH
- Last audit (v4): https://claude.ai/artifact/Usg1yeBm6xs6UqrJSvStdo. Every finding is resolved in v4.1 or listed under accepted risks (§10).
- Old prototype (boxy, top-mounted can, top hopper): `body parts/gun/gun_stock_cad/` on the `bush-housing` working tree. It is not committed.

Coordinates in this document: **x** runs from the muzzle tip (0) toward the butt in mm, **y** is up with the barrel axis at 0, and **z** points to the gun's left side.

**Dimension source:** where this document gives no number, the v4.1 concept model is the reference, including part positions, the grip and magazine profiles, and the cradle start at x 640. Its source is `concept/model_v4.1.html`.

## 1. Intent

**What it's for:** a party and event effect that looks like a real AK and is genuinely cool to hold. It must be practical and **safe**. It will eventually be sold to **adults and event companies**, never as a toy.

**Why the redesign:** the first prototype was boxy and hard to assemble:
- Screws were too long, or unreachable with a screwdriver, so parts got glued.
- There were no USB-C mounts.
- The confetti flowed poorly.
- Gas was released by hand, and flame continued after the valve was closed.

## 2. Goals, non-goals, anti-goals

**Goals**
- It reads clearly as an AK-74 (modern tactical styling), black with orange accents, with an orange ring at the muzzle area.
- Flame: a big yellow flame, roughly 40–60 cm (to be tuned on the bench). It only flows while the trigger is held, with a 5 s maximum.
- Confetti: hold the trigger for a steady strong stream, tap it for a 1.5 s burst. The reservoir holds about 0.53 L and shows its level through a window.
- Assembly with short M3 screws from the outside only, into heat-set inserts. No glue.
- One battery and one USB-C port.
- Cheap parts that can be bought in India (Mohali/Chandigarh, or online).

**Non-goals for the prototype:** flame-failure sensing, tilt sensing, can temperature sensing, a phone app (the ESP firmware can add one later), metal front sight, launcher O-rings.

**Anti-goals** (failure even if it works):
- Gas ever flowing without the spark powered.
- Flame and confetti at the same time.
- Liquid butane feeding the flame.
- Gas joints inside the electronics bay.
- Any part that must be glued.

## 3. Constraints

- Print bed: **246 × 246 × 246 mm**, PETG (see `body parts/cad-tools/cadkit/env.py`).
- Parts the user already owns:
  - X-Jet cordless air duster, taken apart: jet core about Ø48 (taken from the old CAD cradle), its own control board, and a **hold-to-run** button input.
  - 2S 7.4 V pack, **80 × 50 × 20 mm**.
  - HV spark module (3.7–4.2 V class).
  - Vibration ("kick") motor.
- Gas: standard Indian **220 g butane stove cartridge**, **Ø65 × 180 mm** plus the valve collar. It gives gas only while lying flat with the **notch up**.
- Budget-sensitive. Prefer zero-cost design fixes over added parts.

## 4. Approaches considered

| Version | Idea | Why it was dropped |
|---|---|---|
| v1 | Can and torch head in a GP-25 launcher; flame from the launcher, confetti from the main barrel; "slide the can" valve | The flame sat **under** the confetti barrel, so hot gas rose into it. The sliding seal leaked inside the tube. SAFE didn't stop the gas. A flat battery still let gas out. |
| v2 | Same, plus a long open stainless cage at the launcher front | Too long (~1,030 mm) and too complex. |
| v3 / 3.1 | **Flame from the AK barrel (top)**, can inside a solid stock, two-mode confetti launcher | Kept the flame-on-top idea. Problems: loading the can blind, a 383 mm length of pull, two batteries, gas parts next to the electronics. |
| **v4.1 (chosen)** | Can in an **open cradle under a slim stock**, single battery, free safety fixes | Visible, tool-free can change, normal stock length, gas parts mostly in open air. |

Also rejected:
- A 1 m liquid-butane fireball (too dangerous in a handheld near guests).
- Blinkit-only sourcing (it didn't carry the parts).
- A thermocouple flame check, tilt sensor and temperature sensor (cost; deferred to the product version).

## 5. Layout (v4.1)

| Zone | x range (mm) | Contents |
|---|---|---|
| Muzzle brake (metal, AK-74 style) | 0–66 | Brass gas jet + flame holder inside; side ports feed air; orange ring at the rear of the brake (x 52–64), away from the flame |
| Barrel | 64–392 | Ø20 steel tube; the ¼" copper gas line runs inside it |
| Front sight | 90–130 | PETG for the prototype (watch for heat softening). Ø4 hole for the HV lead. |
| Gas block + gas tube | 188–392 | Cosmetic |
| Handguard | 224–386 | Rounded tactical, M-LOK-style blind slots. Holds the **spark module** below the barrel (x 250–300). |
| Receiver | 384–600 | Holds the ESP32-C3, 12 V boost, 4.2 V buck, flame microswitch, selector switch. Dust cover with rail, 3 WS2812 LEDs at the top rear (x ≈ 591). |
| Magwell + banana magazine | 406–474 + curve | 2S pack inside (20 mm across the gun, 50 front-to-back, 80 along the curve), USB-C in the floor plate. **Fixed by 2 hidden screws.** |
| Grip | 545–640 | **Separate**, on a dovetail under the receiver, 2 short side screws |
| Stock | 596–864 | Slim AK-74M style, **split front/rear at x 730**. Bottom line slope 0.2816 (15.7°). Lightening cut-out. Sealed front section holds the **12 V gas valve**, with drain vents underneath. |
| Can cradle | under the stock | See §6 |
| Confetti launcher (GP-25 style) | 12–392, axis y −76, Ø76 | See §7 |

Overall length is about 880 mm. Length of pull (trigger x 505 to butt x 864) is **359 mm**. Mass is about 3.0 kg with a can (2.7 kg without). The centre of mass is at x ≈ 432, between the support hand (~330) and the grip (~580).

## 6. Gas and flame

**Path:** can → torch-head body (bayonet adapter + flow knob) → ¼" flare copper with a **pigtail loop** (1½ turns, ~Ø14) → into the stock front → **12 V normally-closed valve** (¼" BSP, NBR or Viton seal; Zbotic ~₹661) → one continuous ¼" copper line through the receiver top, down into the barrel's rear end → brass jet in the brake.

**Cradle** (open, under the stock):
- **Tilt:** the can axis is tilted **15.7° front-up**, parallel to the stock's bottom line and 36 mm below it. The can's top clears the stock by 3.5 mm.
- **Half-pipe:** covers 100°–280° (right side and bottom), inner R34, outer R37.5, 186 mm long. The **left side is open**.
- **Spine:** runs along the top-right and screws to the stock bottom, **bridging the stock's split joint**.
- **Head clamp ring:** grips only the **rear half** of the torch-head body (local x 24–38), so the head's flow knob (local x ≈ 10, left side) stays free. The knob is set **fully open** under a clear cover, and flame size is set by the brass jet.
- **Clips:** two orange quick clips, hinged at the cradle's bottom-left edge (280°), close over the open side. The **rear clip carries a rim hook** over the can's bottom rim, positioned so it only closes when the can is fully twisted and seated.
- **Rear bumper:** rubber, on the cradle rear, protecting the can end and the shoulder.
- **Fitting a can:** notch up, push onto the head, twist to lock, close the clips. **Removing:** clips open, twist a quarter turn, pull back 12 mm, lift out to the left (1 mm clearance over the cradle lip).

**Gas joints:**
- Head seal and head-outlet flare: **open air**.
- Two flares at the valve: in the sealed stock front, which has drain vents.
- Jet flare: at the brake.
- **No joints in the receiver.**
- Gas-rated thread sealant on the BSP threads.
- Soap-bubble leak test at assembly and after every can change or knock.

**Spark:** the module runs **for the whole burn** so the flame re-lights if blown out. 5 s maximum, then a 3 s cool-down, and a firmware **spark budget** (e.g. ≤ 25 s per minute, to be tuned). The HV lead runs in a silicone sleeve at least 5 mm from the barrel. The return goes to the jet holder/brake.

**Orientation:** gas only, down to about −15° aim. Steeper down or rolled on its side can flare; this is accepted (§10).

## 7. Confetti launcher

- **Body:** Ø76 printed in **3 sections**, joined by bayonets: front cap x 12–44 (removable for cleaning, orange tab), front body 44–250, rear body 250–392.
- **Air channel + feed (revised after the v4.1 review; the concept model still shows the older slotted pipe):**
  - The air channel runs along the bottom of the tube: the circle segment below 12 mm under the launcher axis, about 1,190 mm², roughly a Ø39 equivalent, matching the X-Jet outlet.
  - It **narrows slightly just before the slot**, so the fast air there pulls confetti down (ejector effect).
  - **One open feed slot 30 mm wide × ~180 mm long** along the channel top. That's 1.5–3× the 10–20 mm flake size, because 3 mm slots would clog.
  - Above it, **V-walls at 60°** from the slot edges to the tube wall. There are **no dead pockets**: every flake can slide to the slot.
- **Reservoir:** the space above the V-walls, **≈0.53 L** (a reservoir 240 mm long). A **meshed vent** at the reservoir's top rear lets air in as confetti leaves. If a test shows tissue bridging over the slot, add a stirring paddle on an N20 gear motor (~₹150). **Smoked level window** on the left side (−18° to +8°, x 60–290). **Fill door** at the top-left (14°–78°, x 100–236, hinged along the top), with an orange funnel lip.
- **X-Jet core** at the rear (x 300–372), mesh after it, intake grille on the rear dome.
- **SG90 servo air-flap** at x 292–300: closed for **stream** (air only through the inner pipe; the slots suck confetti in), open for **burst** (air also goes through the reservoir).
- **Kick motor** in the launcher trigger housing: shakes the reservoir during stream and gives buzz feedback for both modes.
- **Exit:** silicone flaps with a cross slit on the inner pipe at the launcher face (x 12).
- **Trigger housing** x 292–364, confetti trigger at x ≈ 330, guard 14 mm from the magazine. Clamped to the handguard bottom (bracket x 240–360). The launcher top sits at y −38.

## 8. Electronics and behaviour

```
2S pack ─┬─ X-Jet board ← start input: ESP transistor IN SERIES WITH flame-trigger NC contact
         ├─ buck 3.3 V ─ ESP32-C3 ← confetti trigger (signal only), flame trigger (signal tap), selector, pack V, USB sense
         └─ flame trigger switch (NO, carries ~3 A) ─ ESP MOSFET ─┬─ boost 12 V ─ gas valve (+ flyback diode)
                                                                 └─ buck 4.2 V ─ spark module
```

- **Valve and spark share one switched line.** The ESP can only cut both together. If the ESP freezes, the valve and spark run only while the trigger is held. There is **no after-spark**: releasing the trigger stops both at once, and gas left in the line burns off on the flame that is still alight.
- **Trigger switches:** 3-pin lever microswitches rated 5 A. The flame switch's NO contact carries the valve and spark current (~3 A from 7.4 V). Its NC contact sits in the jet start line, so **flame wins in hardware**.
- **Confetti trigger:** a signal to the ESP only. The ESP times tap and hold (burst and stream) and drives the jet start through that NC contact.
- **ESP inputs:** both triggers, the selector, pack voltage, USB power present.
- **ESP outputs:** the shared flame line, jet enable, servo, kick motor, LEDs.
- Wiring: XT30 + 16 AWG from the pack to the jet (estimate 15–25 A); signals on a JST plug.
- **Charging:** the X-Jet board already charges the pack over USB-C, and the pack has its own BMS (confirmed by the user). The duster's USB-C is extended to the magazine floor plate, with no extra charger.
- **Confetti:** flame-retardant tissue, 10–20 mm flakes. Size the feed slots, inner pipe and exit flaps for that flake size.

| User action | Result |
|---|---|
| Power on | Self-test, battery % on the LEDs. Firing blocked if the battery is low. |
| Selector SAFE (2 positions: SAFE / ARMED) | Flame trigger blocked **mechanically** by the lever cam. The switch also cuts the flame line, and the ESP holds the jet off. ARMED enables both. |
| Flame trigger held | Spark and valve on together; jet off. Stops at 5 s, then 3 s cool-down. Spark budget enforced. |
| Release | Valve and spark stop together |
| Confetti tap (< 0.4 s) | Burst: flap open, jet runs 1.5 s |
| Confetti hold | Stream: jet on, flap closed, kick motor shaking |
| Both triggers | Flame wins |
| USB connected | Charging. All firing blocked. |

## 9. Printing and assembly

All splits fit the 246 mm bed:
- stock front and rear,
- receiver left and right halves (without the grip, 216 × 90),
- grip left and right halves,
- handguard,
- launcher: 3 sections printed standing, plus the door and trigger housing,
- cradle (240 along its axis, including the head clamp and bumper; the half-pipe alone is 186),
- clips,
- magazine halves,
- butt plate,
- front sight,
- gas block.

**Screws and inserts:** inserts go in the **right** halves, and **M3 × 10/12/16** screws enter from the **left**.

**Assembly order:**
1. Bench-assemble the gas parts (head, pigtail, valve, flares).
2. Soap test for 10 minutes.
3. Lay the copper line in the right receiver half's channel and thread it into the barrel.
4. Fit the electronics.
5. Fit the barrel, sight, gas block and brake.
6. Fit the handguard and spark module (HV lead in its sleeve, through the sight hole).
7. Assemble and mount the launcher.
8. Fit the magazine and pack.
9. Fit the grip on its dovetail.
10. Close the left halves.
11. Fit the stock halves and the cradle spine.
12. Run the self-test.

Bought parts: brass jet, ¼" copper, flare nuts and adapters, Ø20 steel barrel tube, metal brake (fabricated).

## 10. Accepted risks (prototype)

- **No flame-failure sensing.** A broken spark lead would let unlit gas out while the trigger is held, for at most 5 s. Mitigation: the spark and valve share one line, the self-test, and the operator looks at the muzzle.
- **No tilt sensing.** Aiming steeper than about 15° down, or rolling the gun, can flare.
- **No can temperature sensing.** The can is exposed. The manual says: never leave it in the sun or a car.
- **PETG front sight** may soften after many bursts.
- **Small air leaks** in the printed launcher.
- **Outdoor use only, adults only.** There must be a clear zone ahead.

## 11. Product version (later)

Before the product version:
- sourced blower module and a BIS CRS-registered battery pack (Li-ion IS 16046),
- legal and compliance review (not a toy; Indian toy rules apply to under-14s),
- flame-failure, tilt and temperature sensors,
- injection-mould-friendly shells,
- BLE app (settings and status only; it can never fire).

## 12. Before CAD: measurements and bench tests

1. **Torch head:** buy one whose nozzle tube unscrews. Measure its length, bayonet, knob position and outlet thread.
2. **Valve:** measure the real outline (the 2W-025-08 type is about 50 × 27 × 26 mm plus the coil) against the stock front space (x 612–662, y −34…+24).
3. **X-Jet core:** diameter and length; board size; current draw if a meter is available.
4. **Spark module:** size and current.
5. **Bench flame test:** brass jet size and flame-holder shape, giving a 40–60 cm stable flame in a light breeze, with continuous spark. Count bursts per can.
6. **Bench confetti test:** slot size and spacing for a steady stream; burst with the flap open.

## 13. Left to the builder

- Exact fillet radii and rib patterns.
- Dovetail and bayonet profiles.
- Insert boss placement, wire channels.
- LED blink codes.
- Firmware structure.
- The spark-budget numbers (within the limits above).
