"""Calibration store: fitted model parameters, predicted-vs-measured pairs, and build records."""

import json
from pathlib import Path

import numpy as np

# cadkit/simbench/ledger.py -> body parts/sim/calibration
DEFAULT_ROOT = Path(__file__).resolve().parents[3] / "sim" / "calibration"
_FILES = ("params", "ledger", "builds")


class Store:
    """JSON-backed calibration data. Files are created on save(); missing files mean empty.

    params(model, key) returns a dict or None, which is the contract the physics models rely on.
    """

    def __init__(self, root=DEFAULT_ROOT):
        """Load params.json, ledger.json and builds.json from root (missing = empty)."""
        self.root = Path(root)
        self._params = self._load("params", {})
        self._pairs = self._load("ledger", {})
        self.builds = self._load("builds", [])

    def _load(self, name, empty):
        p = self.root / f"{name}.json"
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else empty

    def params(self, model, key):
        """Return the stored parameter dict for (model, key), or None when absent."""
        return self._params.get(model, {}).get(key)

    def set_params(self, model, key, d):
        """Store a parameter dict for (model, key); call save() to persist."""
        self._params.setdefault(model, {})[key] = dict(d)

    def entries(self, model):
        """All stored parameter dicts of one model, {key: dict} (empty when none)."""
        return dict(self._params.get(model, {}))

    def drop_params(self, model, key):
        """Remove the stored parameter dict for (model, key) if there is one; call save() to persist."""
        got = self._params.get(model, {})
        got.pop(key, None)
        if not got:
            self._params.pop(model, None)

    def drop_pairs(self, build, names=None):
        """Remove the predicted/measured pairs of one build, so a refit replaces its pairs instead of repeating them.

        names (optional): only quantities with these names (the part before "@", e.g. "feel_rank") are cleared.
        """
        for quantities in self._pairs.values():
            for q in list(quantities):
                if names is None or q.split("@")[0] in names:
                    quantities[q] = [p for p in quantities[q] if p["build"] != build]
                    if not quantities[q]:
                        del quantities[q]

    def add_pair(self, model, quantity, predicted, measured, build):
        """Record one predicted/measured pair for a quantity, tagged with its build."""
        self._pairs.setdefault(model, {}).setdefault(quantity, []).append(
            {"predicted": predicted, "measured": measured, "build": build})

    def gap(self, model, quantity):
        """Model error size: None below 3 pairs (too little to trust, even exact matches),
        max |error| with 3-4 pairs, else the 95th percentile."""
        pairs = self._pairs.get(model, {}).get(quantity, [])
        if len(pairs) < 3:
            return None
        err = [abs(p["predicted"] - p["measured"]) for p in pairs]
        return float(max(err)) if len(err) < 5 else float(np.percentile(err, 95))

    def save(self):
        """Write all three files, creating the folder if needed."""
        self.root.mkdir(parents=True, exist_ok=True)
        for name, data in zip(_FILES, (self._params, self._pairs, self.builds)):
            (self.root / f"{name}.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
