"""Ingest of odrive reports, post-build observations and build tags into the simbench store."""

import json
import os
import re
import time

import yaml

_FEEL = ("hand", "press", "hammer")
_COUPON_FEEL = _FEEL + ("loose",)
_STAMP = re.compile(r"^(\d{8}-\d{6})_(.*)$")
_COUPON = re.compile(r"^(hole|boss) d(\d+(?:\.\d+)?) ([+-]\d+(?:\.\d+)?)$")


def tag_build(store, tag, design_path, axis=0, when=None):
    """Record that design_path was built and fitted on odrive axis at time when (epoch s, default now).

    Saves the store. Raises ValueError if the tag already exists.
    """
    if any(b["tag"] == tag for b in store.builds):
        raise ValueError(f"build tag {tag!r} already exists")
    store.builds.append({"tag": tag, "design": str(design_path), "axis": axis,
                         "time": time.time() if when is None else when})
    store.save()


def read_reports(folder):
    """Read every *.json report in folder -> (reports, log).

    Each report is {"kind", "axis", "time", "body", "file"}. Time comes from the YYYYMMDD-HHMMSS_ file-name
    prefix (local time); kind and axis come from the body, else from the name (axis defaults to 0).
    Unreadable or unparseable files are skipped and named in log (the second return value).
    """
    out, log = [], []
    for name in sorted(os.listdir(folder)):
        if not name.endswith(".json"):
            continue
        m = _STAMP.match(name)
        try:
            if not m:
                raise ValueError("no timestamp prefix")
            t = time.mktime(time.strptime(m.group(1), "%Y%m%d-%H%M%S"))
            with open(os.path.join(folder, name), encoding="utf-8") as f:
                body = json.load(f)
            if not isinstance(body, dict):
                raise ValueError("not a JSON object")
        except (ValueError, OSError, OverflowError) as e:
            log.append(f"skipped {name}: {e}")
            continue
        rest = m.group(2)[:-5]
        ax = re.search(r"_axis(\d+)$", rest)
        out.append({"kind": body.get("kind", rest[:ax.start()] if ax else rest),
                    "axis": body["axis"] if "axis" in body else int(ax.group(1)) if ax else 0,
                    "time": t, "body": body, "file": name})
    return out, log


def attribute(store, reports):
    """Group reports by the latest build tag on the same axis with tag time <= report time.

    Returns (by_tag, log). Health reports, reports before any tag and reports on an axis with no tag
    are left out, each with a log line. Nothing crosses axes.
    """
    by, log = {}, []
    for r in reports:
        if r["kind"].startswith("health"):
            log.append(f"skipped {r['file']}: health report")
            continue
        tags = [b for b in store.builds if b["axis"] == r["axis"] and b["time"] <= r["time"]]
        if not tags:
            log.append(f"skipped {r['file']}: no build tag on axis {r['axis']} at or before its time")
            continue
        by.setdefault(max(tags, key=lambda b: b["time"])["tag"], []).append(r)
    return by, log


def _check(name, mapping, allowed):
    """Raise ValueError naming the key if mapping is not a dict of allowed values."""
    if mapping is None:
        return {}
    if not isinstance(mapping, dict) or any(v not in allowed for v in mapping.values()):
        raise ValueError(f"{name}: values must be one of {allowed}")
    return mapping


def load_observation(path):
    """Load and validate an observation YAML file; returns its dict.

    Keys: tag (required), process, joints {name: hand|press|hammer}, gears {stage: free|tight},
    build_hours, people, notes, coupon {key: hand|press|hammer|loose}. Raises ValueError naming the bad key.
    """
    with open(path, encoding="utf-8") as f:
        o = yaml.safe_load(f)
    if not isinstance(o, dict) or not o.get("tag"):
        raise ValueError("tag: required")
    o["tag"] = str(o["tag"])
    o["joints"] = _check("joints", o.get("joints"), _FEEL)
    o["gears"] = _check("gears", o.get("gears"), ("free", "tight"))
    o["coupon"] = _check("coupon", o.get("coupon"), _COUPON_FEEL)
    bh = o.get("build_hours")
    if bh is not None and (isinstance(bh, bool) or not isinstance(bh, (int, float)) or bh < 0):
        raise ValueError("build_hours: must be a non-negative number")
    return o


def to_process_observations(obs, design):
    """Turn an observation dict into fit() observations for process.fit.

    Joints become {"joint", "feel"}. A coupon key "hole d8 +0.1" is a hole drawn at 8 + 0.1; "boss d65 -0.15"
    is a boss drawn at 65 - 0.15; both give {"coupon", "kind", "d" (drawn size), "offset", "feel"}.
    "loose" counts as "hand". Raises ValueError for an unknown joint or a malformed coupon key.
    """
    by_name = {j.name: j for j in design.joints}
    out = []
    for name, feel in obs.get("joints", {}).items():
        if name not in by_name:
            raise ValueError(f"joints: unknown joint {name!r}")
        out.append({"joint": by_name[name], "feel": feel})
    for key, feel in obs.get("coupon", {}).items():
        m = _COUPON.match(key)
        if not m:
            raise ValueError(f"coupon: bad key {key!r}, expected 'hole d8 +0.1' or 'boss d65 -0.15'")
        off = float(m.group(3))
        out.append({"coupon": key, "kind": m.group(1), "d": float(m.group(2)) + off, "offset": off,
                    "feel": "hand" if feel == "loose" else feel})
    return out
