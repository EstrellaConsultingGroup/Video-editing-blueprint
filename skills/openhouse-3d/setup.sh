#!/usr/bin/env bash
# Sets up the openhouse-3d skill: the pinned toolkit, its Python environment and Blender 5.2.1 as the bpy module.
set -euo pipefail
OH="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_URL=https://github.com/yunfanye/openhouse-3d.git
PIN=b6e5d9b40b9f1d2c12775d8fd5e6a370897cb907
if [ ! -d "$OH/repo/.git" ]; then git clone -q "$REPO_URL" "$OH/repo"; fi
git -C "$OH/repo" fetch -q origin "$PIN" 2>/dev/null || true
git -C "$OH/repo" checkout -q "$PIN"
cd "$OH/repo"
PYBIN="$(command -v python3.13 || true)"
[ -n "$PYBIN" ] || { echo "Python 3.13 is needed for bpy 5.2 (Blender's Python)"; exit 1; }
if [ ! -x .venv/bin/python ]; then
  if command -v uv >/dev/null; then uv venv -q -p "$PYBIN" .venv; else "$PYBIN" -m venv .venv; fi
fi
if command -v uv >/dev/null; then VIRTUAL_ENV="$PWD/.venv" uv pip install -q "bpy==5.2.1" -e '.[dev]'
else .venv/bin/python -m pip install -q --upgrade pip && .venv/bin/python -m pip install -q "bpy==5.2.1" -e '.[dev]'; fi
chmod +x "$OH/bin/blender"
export PATH="$OH/bin:$PATH" ARCHVIZ_PYTHON="$PWD/.venv/bin/python"
blender --version
blender -b --python-exit-code 1 --python run.py -- --house _template --cam hero --samples 16 --scale 25 --no-polish --device CPU >/dev/null 2>&1 \
  && echo "openhouse-3d ready: test render at $OH/repo/houses/_template/output/renders/hero.png" \
  || { echo "openhouse-3d: the test render failed"; exit 1; }
