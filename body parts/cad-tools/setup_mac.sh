#!/bin/sh
# Creates .venv at the repo root with every CAD and simulation package, then checks it. Safe to run again.
set -eu
cd "$(dirname "$0")/../.."

command -v uv >/dev/null || { echo "uv is missing. Install it first: brew install uv" >&2; exit 1; }
[ -x .venv/bin/python ] || uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r "body parts/cad-tools/requirements.txt"

# the first import is slow: macOS scans the new libraries once
echo "checking (up to 3 minutes the first time)"
.venv/bin/python -c "import cadquery, manifold3d, lib3mf, ezdxf, mujoco, yaml, zstandard; assert cadquery.Workplane().box(1, 2, 3).val().Volume() > 5.99"
.venv/bin/python "body parts/cad-tools/tests/smoke.py"
echo "ready: $PWD/.venv/bin/python"
