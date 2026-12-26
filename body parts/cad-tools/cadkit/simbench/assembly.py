"""Assembly model: scores how hard each build step is from alignments, blindness, joint feel and tools."""

from dataclasses import dataclass, field

WEIGHTS = {"align": 0.6, "blind": 1.0, "press": 1.0, "hammer": 3.0, "tool": 0.5}
_RANK = {"hand": 0, "press": 1, "hammer": 2}


@dataclass
class StepResult:
    """Score, grade (easy | moderate | hard | blocked) and the reasons for one step."""
    label: str
    score: float
    grade: str
    reasons: list = field(default_factory=list)


@dataclass
class AssemblyResult:
    """All step results, total effort (sum of scores) and the label of the hardest step."""
    steps: list
    effort: float
    hardest: str


def _grade(score):
    """Map a score to a grade: <2 easy, <3.5 moderate, <5 hard, else blocked."""
    return "easy" if score < 2 else "moderate" if score < 3.5 else "hard" if score < 5 else "blocked"


def score_assembly(design, joint_results, weights=None):
    """Score every step of design.steps using joint_results ({name: JointResult}).

    weights optionally overrides the default coefficients. Unknown joints are listed
    in reasons and treated as hand.
    """
    w = {**WEIGHTS, **(weights or {})}
    out = []
    for st in design.steps:
        score, reasons, worst, worst_joint = 1.0, [], "hand", None
        if st.aligns > 1:
            score += w["align"] * (st.aligns - 1)
            reasons.append(f"{st.aligns} features align at once")
        if st.blind:
            score += w["blind"]
            reasons.append("blind")
        for name in st.joints:
            jr = joint_results.get(name)
            if jr is None:
                reasons.append(f"unknown joint: {name}")
            else:
                if not jr.force_known:
                    reasons.append(f"{name}: no engaged length, scored as press")
                if _RANK[jr.feel] > _RANK[worst]:
                    worst, worst_joint = jr.feel, name
        if worst == "hammer":
            score += w["hammer"]
            reasons.append(f"hammer: {worst_joint}")
        elif worst == "press":
            score += w["press"]
            reasons.append(f"press: {worst_joint}")
        if st.tool not in ("", "hand"):
            score += w["tool"]
            reasons.append(f"needs tool: {st.tool}")
        out.append(StepResult(st.label, score, _grade(score), reasons))
    hardest = max(out, key=lambda r: r.score).label if out else ""
    return AssemblyResult(out, sum(r.score for r in out), hardest)
