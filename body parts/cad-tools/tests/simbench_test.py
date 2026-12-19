"""simbench tests: plain functions named test_*, run with the CAD env python: python tests/simbench_test.py"""

import os
import sys
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from cadkit.simbench.design import load_spec  # noqa: E402

SPEC = os.path.join(HERE, "..", "..", "shoulder", "shoulder rev1.7", "checks", "gear_fit_spec.json")


def test_load_spec_rev17():
    """The rev 1.7 spec loads with its gear and spigot numbers."""
    d = load_spec(SPEC)
    assert len(d.stages) == 2
    s = d.stages[0]
    assert (s.zs, s.zp, s.zr, s.m) == (18, 36, 90, 0.8)
    assert s.ds == 0.04
    j = next(j for j in d.joints if j.name == "cartridge spigot in housing")
    assert j.hole == 88.0
    assert d.duty["kind"] == "default-arm"


def test_load_spec_steel_process():
    """cnc-iso applies the steel override; the default FDM process ignores it."""
    j = next(j for j in load_spec(SPEC, "cnc-iso").joints if j.name == "ring-2 in cartridge")
    assert j.shaft == 85.0 and j.shaft_band_um == [-5, 0]
    j = next(j for j in load_spec(SPEC).joints if j.name == "ring-2 in cartridge")
    assert j.shaft == 84.4


def main():
    """Run every test_* function; exit 1 if any fail."""
    bad = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print("ok", name)
            except Exception:
                bad += 1
                print("FAIL", name)
                traceback.print_exc()
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
