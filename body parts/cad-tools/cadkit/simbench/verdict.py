"""Limits and pass/fail verdicts for simbench checks."""

from dataclasses import dataclass
from pathlib import Path

import yaml

LIMITS_DEFAULT = Path(__file__).resolve().parents[3] / "sim" / "limits_default.yaml"
# ordered scales for class-valued limits (push force, step grade)
_RANK = {n: i for i, n in enumerate(["hand", "press", "hammer"])}
_RANK.update({n: i for i, n in enumerate(["easy", "moderate", "hard", "blocked"])})


@dataclass
class Check:
    """One judged quantity: value vs limit, the margin left, the model gap, and the verdict."""
    name: str
    value: object
    limit: object
    sense: str  # "max": value must stay below limit; "min": above
    margin: float
    gap: float | None
    basis: str  # "measured", "prior" or "prior-iso"
    verdict: str  # PASS, PASS_PRIOR, UNCERTAIN or FAIL


def _num(x):
    """Map a class name to its rank; numbers pass through."""
    return _RANK[x] if isinstance(x, str) else x


def load_limits(design, design_dir=None):
    """Defaults, overlaid by design.requirements, overlaid by <design_dir>/requirements.yaml if present."""
    lim = yaml.safe_load(LIMITS_DEFAULT.read_text(encoding="utf-8")) or {}
    lim.update(design.requirements or {})
    if design_dir is not None:
        f = Path(design_dir) / "requirements.yaml"
        if f.exists():
            lim.update(yaml.safe_load(f.read_text(encoding="utf-8")) or {})
    return lim


def judge(name, value, limit, sense, gap, basis):
    """Judge a value (already at its 99.9 % quantile) against a limit.

    FAIL if margin < 0; PASS if measured and margin > 2*gap; PASS_PRIOR if prior-iso and margin > 0;
    otherwise UNCERTAIN.
    """
    v, l = _num(value), _num(limit)
    margin = l - v if sense == "max" else v - l
    if margin < 0:
        verdict = "FAIL"
    elif basis == "measured" and gap is not None and margin > 2 * gap:
        verdict = "PASS"
    elif basis == "prior-iso" and margin > 0:
        verdict = "PASS_PRIOR"
    else:
        verdict = "UNCERTAIN"
    return Check(name, value, limit, sense, margin, gap, basis, verdict)
