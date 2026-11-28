#!/usr/bin/env bash
# Installs the video style skills (and the effects skill they build on) into ~/.claude/skills.
# Safe to run again. Never fails hard, so it can run from a cloud environment's setup script.
HERE="$(cd "$(dirname "$0")" && pwd)"
SK="$HOME/.claude/skills"; mkdir -p "$SK"

# 1. the effects skill (engine + fonts + face tracking models)
if [ ! -d "$SK/effects/.git" ]; then
  git clone --depth 1 https://github.com/Vibha-Ramprakash/claude-video-effects "$SK/effects" || echo "WARN: could not clone the effects skill"
fi
[ -f "$SK/effects/scripts/setup.sh" ] && bash "$SK/effects/scripts/setup.sh" || true

# 2. speech-to-text for captions (av<16 keeps faster-whisper 1.2 working)
if [ -x "$SK/effects/.venv/bin/python" ]; then
  "$SK/effects/.venv/bin/python" -c "import faster_whisper" 2>/dev/null || "$SK/effects/.venv/bin/python" -m pip install -q faster-whisper "av<16" || true
fi

# 3. Linux without a desktop: MediaPipe needs EGL/GLES
if [ "$(uname)" = "Linux" ] && ! ldconfig -p 2>/dev/null | grep -q libEGL.so.1; then
  if [ "$(id -u)" = "0" ] && command -v apt-get >/dev/null; then
    apt-get install -y -q libegl1 libgles2 >/dev/null 2>&1 || { apt-get update -q >/dev/null 2>&1 && apt-get install -y -q libegl1 libgles2 >/dev/null 2>&1; } || true
  fi
fi

# 4. the style skills (copied over any older version)
n=0
for d in "$HERE"/skills/*/; do
  name="$(basename "$d")"; mkdir -p "$SK/$name"; cp -R "$d." "$SK/$name/" && n=$((n + 1))
done
echo "Installed $n style skills into $SK"
