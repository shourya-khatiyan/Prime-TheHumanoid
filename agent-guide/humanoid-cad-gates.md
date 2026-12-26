# Gates

Source: `.cursor/skills/humanoid-cad/gates.md`

The generator keeps a `problems` list. Any line in that list stops the export. `checks.txt` is still written, so the failure is the measured number next to the band it missed.

## Print machine

The Bambu P2S build volume is 256 × 256 × 256 mm.

- https://bambulab.com/en/p2s/specs
- https://wiki.bambulab.com/en/p2s/manual/p2s-faq

This project keeps 5 mm clear on each side of the bed. A print piece fails when any side is over 246 mm. That limit is `BED` in `body parts/stand/stand v1/cad/gen_stand.py`.

Seat each print piece on Z = 0 in the STL and the 3MF. The STEP keeps the assembled position.

## Walls and overhangs

Nozzle on this machine is 0.4 mm. Prusa's default extrusion width for that nozzle is about 0.45 mm: one perimeter 0.45 mm, two about 0.9 mm, three about 1.35 mm. A wall thinner than one perimeter does not print. Perimeters carry the strength, more than infill.

- https://help.prusa3d.com/article/modeling-with-3d-printing-in-mind_164135
- https://help.prusa3d.com/article/layers-and-perimeters_1748

A wall that holds a screw, a slide, or a load is at least 1.35 mm. The script names that thickness and records it. A decorative rib may be two perimeters, about 0.9 mm, and the report says "decorative".

A face that leans more than 45° from a vertical wall, toward the horizontal, is an unsupported overhang. Prusa's modeling guide says a desktop FDM printer prints overhangs of about 45–60° from that convention, depending on cooling. PrusaSlicer measures its support threshold from the horizontal, and 90° there means a vertical wall.

- https://help.prusa3d.com/article/modeling-with-3d-printing-in-mind_164135
- https://help.prusa3d.com/article/support-material_1698

Name a bridge if one is intended. A fillet on the face that sits on the bed becomes a steep overhang; put a chamfer on that edge instead (same Prusa modeling guide). If the overhang cannot be removed, change the bed face or split the part. Do not hide it inside a solid mass number.

## Fits already proven here

Reuse these. A third clearance needs a fit coupon in the print zip and a line in `checks.txt`.

| Pair | Clearance | Where it was proven |
| --- | --- | --- |
| PETG plug in a pocket | 0.30 mm per side, plug smaller | `CLEAR` in `gen_stand.py` |
| PLA slide, claw mast in the carriage | 0.45 mm per side | `SLIDE` in `gen_claw.py` |
| M3 through a printed part | 3.4 mm hole | `M3_CLEAR` in `gen_claw.py` |

The plug is in the pocket before the screw is added. The stand script refuses the export when a plug misses, two printed parts collide, a brace misses the frame, or a screw misses a hole.

## Motion and fasteners

Sample the real poses, not only the pose that was drawn. The claw samples closed, halfway, and open.

Each pair has a low and a high gap in millimetres, measured with the distance between the two solids. A pair that must sit together uses a high near 0.2 mm, as `carriage on stop` does. A clash is a gap under the low band, or an overlap of more than a few mm³ on a pair that was not named as a fit.

Every screw is listed with the parts it joins and the hole count. The count in the model matches that list.

Each printed part is one solid with volume over 10 mm³. The claw's `solid_count` is the check.

## Mass

Solid grams = volume in mm³ / 1000 × density in g/cm³.

| Material | Density | Already used in |
| --- | --- | --- |
| PLA | 1.24 g/cm³ | `PLA` in `gen_claw.py` |
| PETG | 1.27 g/cm³ | `RHO` in `gen_stand_lite.py` |

Write the solid mass and, on its own line, any infill estimate. The claw's "about 15 percent" line is an estimate. It is not the solid mass. Bought hardware and the payload are separate lines when a lift limit exists.

## Report lines

`checks.txt` starts with the motion or load sentence, then the measured gaps, the solid mass, the infill estimate if any, and the bed result for each print piece. Failures are the same file, as `name: measured, wanted low to high`.
