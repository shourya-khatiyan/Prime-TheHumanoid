# Party blaster v14.1: audit before CAD

Checked against the numbers in the v14.1 concept page. Calculations: `audit_calc.py`. Every fix below keeps the outside shape and goes into the CAD.

**Verdict:** the shape works. Eight things had to change inside. Two earlier claims were wrong: the tank volume and the room around the valve.

## Problems found, and the fix used in CAD

1. **The gas valve was drawn too small.** Assumed 50 x 24 x 57 mm and no pipe fittings. Listings for the 2W-025-08 type give about 43 x 42 x 76 mm ([listing](https://www.desertcart.com.cy/products/170733277-tailonz-pneumatic-1-4-inch-npt-12v-24v-110v-220v)); a [datasheet](https://punchout.flowtech.co.uk/storage/app/media/TECHSHEETS/TS10163.pdf) gives 66 / 30.3 / 75 / 41.5 without saying which is which in the text I could read. Fix: valve moved to x 424-467, room for fittings at both ends, bulkhead moved to x 484. Spare height is only 3 mm. **Buy a valve no taller than 76 mm, and check it is BSP, not NPT.**
2. **The tank held 0.70 L as drawn, 0.66 L with real walls, not 0.74 L.** Fix: feed slot 36 mm wide (was 30), thinner walls, tank runs into the nose. The CAD measures the volume.
3. **The can bore was too tight for some brands.** Cans are listed at 65 mm ([Campingaz listing](https://www.camping-gas.com/find-a-stockist/search-results/search-results-products.php?size=227+g)) to 69 mm ([Dometic](https://www.dometic.com/en-gb/product/dometic-cadac-small-gas-cartridge-9610004178)). Bore was 70. Fix: thinner tube wall, bore 74.2, same outside. Foam strips take up the slack.
4. **Tilt limit.** The can lies level, so nose-down lets liquid butane reach the head: about 5 deg with a full can, 16 deg half full (estimate, assumes the inlet is 25 mm above centre). Liquid means a flare-up. Fix, firmware: flame works only level or aimed up, cut-off at 3 deg nose-down and 35 deg roll. This also stops flame being aimed at people below.
5. **Barrel heat.** With a mild steel tube the plastic front sight could reach about 113 C in heavy use; PETG softens near 80 C. With stainless 304 it is about 63 C (estimate, tip held at 335 C). Fix: **stainless tube, 25 mm OD, 1.5 mm wall**, plus an air gap under the sight.
6. **Fan starved of air.** Side slots were 1,260 mm2 against a fan mouth of 1,810 mm2. Fix: slots 28 mm tall, 1,960 mm2.
7. **Servo sat in the fan's air path, and the flap had no room to swing.** Fix: servo above the fan, turning a flat shutter.
8. **Gas pipe and spark lead.** The pipe was exposed between can tube and handguard, and the spark lead touched the metal cleaning rod, which could arc. Fix: pipe runs inside the front saddle; the cleaning rod becomes a plastic sleeve that carries the spark lead.

Also added: a finger window for the torch head's own gas knob. It is the second shut-off. Close it after every use.

## Use steps
- **Can:** open side door, close knob, quarter turn, pull back 12 mm, lift out left. Clear path measured in CAD.
- **Confetti:** 49 x 212 mm top opening, pour in, close.
- **Modes:** SAFE blocks the trigger with a cam. CONFETTI leaves the flame circuit open. FLAME cuts the fan.
- **New firmware rule:** 2 s wait between confetti and flame, so loose flakes clear the tip. The 5 s wait after flame stays, but the tip stays hot longer than that: use flame-retardant tissue only.
- **Launcher service:** four side screws free the top module.

## Risks that remain
- No flame sensor. If the spark fails, unlit gas can flow for up to 5 s.
- Support hand holds an 83 mm tube. It may feel large; judge on the first print.
- Launcher blocks the sights. They are decoration.
- Flame length, aim limit, heat and feed rate all need real tests outdoors.
- Can brands, torch head, fan, spark module and battery are still assumed sizes.
