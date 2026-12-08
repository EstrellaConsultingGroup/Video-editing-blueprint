#!/usr/bin/env bash
# Installs the video editing skills into ~/.claude/skills:
#   effects (51 single effects, bundled from claude-video-effects), video-styles hub + 23 style-* skills,
#   video-quality-check, and 7 content-writing skills adapted from blotato/contentskills.
#   copy-video-style (from jasonc00person/claude-copy-style) + style-from-reference.
#   Saved brand files (brand/: brand brief, your video styles, graphics and style cards) are copied to ~/.claude/brand.
# Safe to run again. Never fails hard, so it can run from a cloud environment's setup script.
HERE="$(cd "$(dirname "$0")" && pwd)"
SK="$HOME/.claude/skills"; mkdir -p "$SK"

# 1. copy every skill (over any older version; the effects skill keeps its .venv)
n=0
for d in "$HERE"/skills/*/; do
  name="$(basename "$d")"; mkdir -p "$SK/$name"; cp -R "$d." "$SK/$name/" && n=$((n + 1))
done

# 1b. brand files saved in the repository: brand brief, your own video styles, the graphics and style cards learned
#     from reference videos (only over older local copies). Remember where this clone is, for save-to-repo.sh.
if [ -d "$HERE/brand" ]; then
  mkdir -p "$HOME/.claude/brand"; cp -Ru "$HERE"/brand/. "$HOME/.claude/brand/" 2>/dev/null || true
fi
echo "$HERE" > "$HOME/.claude/video-blueprint-repo" 2>/dev/null || true

# 2. Linux without a desktop: MediaPipe needs EGL/GLES
if [ "$(uname)" = "Linux" ] && ! ldconfig -p 2>/dev/null | grep -q libEGL.so.1; then
  if [ "$(id -u)" = "0" ] && command -v apt-get >/dev/null; then
    apt-get install -y -q libegl1 libgles2 >/dev/null 2>&1 || { apt-get update -q >/dev/null 2>&1 && apt-get install -y -q libegl1 libgles2 >/dev/null 2>&1; } || true
  fi
fi

# 3. the effects skill's Python environment (MediaPipe, OpenCV, Pillow)
[ -f "$SK/effects/scripts/setup.sh" ] && bash "$SK/effects/scripts/setup.sh" || true

# 4. speech-to-text for captions (av<16 keeps faster-whisper 1.2 working)
if [ -x "$SK/effects/.venv/bin/python" ]; then
  "$SK/effects/.venv/bin/python" -c "import faster_whisper" 2>/dev/null || "$SK/effects/.venv/bin/python" -m pip install -q faster-whisper "av<16" || true
fi

# 5. yt-dlp, so copy-video-style and style-from-reference can take a link (optional)
if ! command -v yt-dlp >/dev/null 2>&1; then
  python3 -m pip install -q --user yt-dlp >/dev/null 2>&1 || python3 -m pip install -q --user --break-system-packages yt-dlp >/dev/null 2>&1 || true
fi

# 6. openhouse-3d (optional, large): the 3D house toolkit + Blender as the bpy module
if [ "${INSTALL_OPENHOUSE:-0}" = "1" ]; then
  bash "$SK/openhouse-3d/setup.sh" || echo "openhouse-3d setup failed; rerun: bash $SK/openhouse-3d/setup.sh"
else
  echo "openhouse-3d: copied; to download its toolkit + Blender run: bash $SK/openhouse-3d/setup.sh"
fi

echo "Installed $n skills into $SK"
