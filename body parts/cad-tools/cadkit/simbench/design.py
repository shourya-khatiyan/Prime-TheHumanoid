"""The Design contract: one object every simbench model reads, loaded from a gear_fit_spec JSON."""

import json
from dataclasses import dataclass, field

from cadkit import materials

DEFAULT_MOTOR = {"name": "LA8308-KV90", "ratio": 30, "efficiency": 0.9}
# the steels and aluminium of cadkit.materials: the only materials that default to machining
_MACHINED = {"S235", "C45", "42CrMo4", "20MnCr5", "100Cr6", "304", "17-4PH", "6061-T6", "6082-T6", "7075-T6"}


@dataclass
class Part:
    """A physical part. process is "cnc-iso", "fdm:<printer>:<material>" or "bought"."""
    name: str
    material: str
    process: str


@dataclass
class Joint:
    """One fit between a hole part and a shaft part. kind: fit, pin, bearing, dowel or thread."""
    name: str
    hole: float
    shaft: float
    hole_part: str
    shaft_part: str
    hole_code: str = None
    shaft_code: str = None
    hole_band_um: list = None
    shaft_band_um: list = None
    length: float = None
    hub_od: float = None
    shaft_id: float = 0.0
    hole_bed_entry: bool = False
    shaft_bed_leads: bool = False
    kind: str = "fit"


@dataclass
class Stage:
    """One planetary gear stage and the ring joint that holds its ring gear."""
    name: str
    zs: int
    zp: int
    zr: int
    m: float
    n: int
    ds: float
    ring_joint: str
    ring_root_d: float
    housing_od: float
    steel_tol: dict = field(default_factory=dict)


@dataclass
class Step:
    """One assembly step: parts moved, alignments, whether blind, joints engaged, tool used."""
    label: str
    moves: list = field(default_factory=list)
    aligns: int = 0
    blind: bool = False
    joints: list = field(default_factory=list)
    tool: str = "hand"


@dataclass
class Design:
    """Everything a simbench model needs to judge one design."""
    name: str
    parts: dict
    joints: list
    stages: list
    steps: list
    motor: dict
    duty: dict
    requirements: dict


def _kind(name):
    """Guess a joint kind from its name."""
    low = name.lower()
    if "dowel" in low:
        return "dowel"
    if "pin" in low:
        return "pin"
    if "61813" in low or "HK" in name:
        return "bearing"
    return "fit"


def _default_process(material):
    """Process implied by a material when none is given: cnc-iso for steels and aluminium, else an unknown printer."""
    if materials.ALIASES.get(material, material) in _MACHINED:
        return "cnc-iso"
    return f"fdm:unknown:{material.lower()}"


def load_spec(path, process=None):
    """Read a spec JSON file, or a spec dict, into a Design.

    process sets the process of non-bought sides when the spec has no parts list; without it the spec's own
    "process" key is used, else the material's default.
    """
    if isinstance(path, dict):
        raw = path
    else:
        with open(path, encoding="utf-8") as f:
            raw = json.load(f)
    material = raw.get("material", "PLA")
    proc = process or raw.get("process") or _default_process(material)
    parts = {p["name"]: Part(p["name"], p["material"], p["process"]) for p in raw.get("parts", [])}
    joints = []
    for jt in raw["joints"]:
        name = jt["name"]
        hp, sp = jt.get("hole_part", f"{name}:hole"), jt.get("shaft_part", f"{name}:shaft")
        if proc == "cnc-iso":
            jt = {**jt, **jt.get("steel", {})}  # steel override only applies to machined parts
        for pname, side, mat_key in ((hp, "hole", "hole_mat"), (sp, "shaft", "shaft_mat")):
            if pname not in parts:
                bought = jt.get(f"{side}_bought")
                parts[pname] = Part(pname, jt.get(mat_key, material), "bought" if bought else proc)
        joints.append(Joint(
            name=name, hole=jt["hole"], shaft=jt["shaft"], hole_part=hp, shaft_part=sp,
            hole_code=jt.get("hole_code"), shaft_code=jt.get("shaft_code"),
            hole_band_um=jt.get("hole_band_um"), shaft_band_um=jt.get("shaft_band_um"),
            length=jt.get("length"), hub_od=jt.get("hub_od"), shaft_id=jt.get("shaft_id", 0.0),
            hole_bed_entry=jt.get("hole_bed_entry", False), shaft_bed_leads=jt.get("shaft_bed_leads", False),
            kind=jt.get("kind") or _kind(name)))
    keys = ("name", "zs", "zp", "zr", "m", "n", "ds", "ring_joint", "ring_root_d", "housing_od", "steel_tol")
    stages = [Stage(**{k: s[k] for k in keys if k in s}) for s in raw.get("stages", [])]
    steps = [Step(**s) for s in raw.get("assembly", [])]
    return Design(raw.get("name", str(path)), parts, joints, stages, steps,
                  raw.get("motor", dict(DEFAULT_MOTOR)), raw.get("duty", {"kind": "default-arm"}),
                  raw.get("requirements", {}))
