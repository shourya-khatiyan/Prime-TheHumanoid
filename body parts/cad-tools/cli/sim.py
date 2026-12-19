"""Approve a design in simulation before building it, and feed build results back (headless).

  python sim.py approve <spec.json | gen.py | file.step> [--spec x.yaml] [--process P] [--out DIR] [--store DIR]
  python sim.py build <design> --tag T [--axis N] [--store DIR]
  python sim.py observe <observation.yaml> [--store DIR]
  python sim.py calibrate [--reports DIR] [--store DIR]

approve writes approval.md and approval.json and exits 1 when any check FAILs.
"""

import argparse
import sys
from pathlib import Path

import _common as C  # noqa: F401  (puts cadkit on sys.path)
from cadkit.simbench import ingest
from cadkit.simbench.approval import approve, overall_verdict, write_approval
from cadkit.simbench.design import load_spec
from cadkit.simbench.ledger import Store
from cadkit.simbench.step_design import design_from_generator, design_from_step


def _store(path):
    """Calibration store at path, or the default one."""
    return Store(path) if path else Store()


def cmd_approve(a):
    """Load the design by file type, run every model, write the report; returns the exit code."""
    src = Path(a.design)
    ext = src.suffix.lower()
    if ext == ".json":
        design = load_spec(str(src), a.process)
    elif ext == ".py":
        design = design_from_generator(src)
    elif ext in (".step", ".stp"):
        design = design_from_step(str(src), a.spec)
    else:
        raise SystemExit(f"cannot read {src}: expected .json, .py or .step")
    checks, results = approve(design, _store(a.store), design_dir=src.parent)
    mp, jp = write_approval(design, checks, results, a.out or src.parent / "approval")
    overall = overall_verdict(checks)
    print(f"{design.name}: {overall} ({len(checks)} checks)")
    for n in results["notes"]:
        print(f"  note: {n}")
    print(f"wrote {mp}\nwrote {jp}")
    return 1 if overall == "FAIL" else 0


def cmd_build(a):
    """Record that a design was built, fitted on an odrive axis, under a tag."""
    st = _store(a.store)
    ingest.tag_build(st, a.tag, a.design, axis=a.axis)
    print(f"tagged build {a.tag} (axis {a.axis}) for {a.design}")
    return 0


def cmd_observe(a):
    """Load a post-build observation YAML and keep it in the store under its tag."""
    obs = ingest.load_observation(a.observation)
    st = _store(a.store)
    st.set_params("observation", obs["tag"], obs)
    st.save()
    print(f"stored observation for build {obs['tag']}")
    return 0


def cmd_calibrate(a):
    """Read odrive reports, attribute them to builds and print what was done."""
    st = _store(a.store)
    folder = Path(a.reports or st.root / "reports")
    if not folder.is_dir():
        print(f"no reports folder at {folder} (give one with --reports DIR)")
        return 2
    reports, log = ingest.read_reports(folder)
    by_tag, log2 = ingest.attribute(st, reports)
    for line in [*log, *log2]:
        print(line)
    print(f"{len(reports)} reports, {len(by_tag)} builds with data")
    try:
        from cadkit.simbench import hindcast  # fitting lives in the calibration module
    except ImportError:
        print("fitting: see Task 11")
        return 0
    return hindcast.run(st, by_tag) or 0


def main():
    """Parse the sub-command and run it."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("approve")
    p.add_argument("design")
    p.add_argument("--spec", help="yaml for a STEP input: process, material, parts, motor, duty, requirements")
    p.add_argument("--process", help="process for a spec json (cnc-iso or fdm:<printer>:<material>)")
    p.add_argument("--out")
    p.add_argument("--store")
    p.set_defaults(fn=cmd_approve)
    p = sub.add_parser("build")
    p.add_argument("design")
    p.add_argument("--tag", required=True)
    p.add_argument("--axis", type=int, default=0)
    p.add_argument("--store")
    p.set_defaults(fn=cmd_build)
    p = sub.add_parser("observe")
    p.add_argument("observation")
    p.add_argument("--store")
    p.set_defaults(fn=cmd_observe)
    p = sub.add_parser("calibrate")
    p.add_argument("--reports")
    p.add_argument("--store")
    p.set_defaults(fn=cmd_calibrate)
    a = ap.parse_args()
    sys.exit(a.fn(a))


if __name__ == "__main__":
    main()
