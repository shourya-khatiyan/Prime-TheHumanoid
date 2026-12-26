# Agent guide — CAD / humanoid design

Any agent working on a body part, actuator, print file, STEP, STL, 3MF, or BOM: **read every `.md` file in this folder before writing geometry.**

| File | Source | What it is |
| --- | --- | --- |
| [model-design-guide.md](model-design-guide.md) | `.cursor/rules/model-design-guide.mdc` | Always-on output and check rules |
| [humanoid-cad-skill.md](humanoid-cad-skill.md) | `.cursor/skills/humanoid-cad/SKILL.md` | How to build CadQuery generators |
| [humanoid-cad-gates.md](humanoid-cad-gates.md) | `.cursor/skills/humanoid-cad/gates.md` | Fits, walls, bed, mass, checks |
| [cad-tools/README.md](../body%20parts/cad-tools/README.md) | `body parts/cad-tools/` | Shared library and commands: STEP audit, clash, sections, hole patterns, cycloid/gear/bearing/bolt/fit calculators, exports. Use these before writing a new script |

These copies are for agents that only open `agent-guide/`. The live Cursor rule and skill still live under `.cursor/`.
