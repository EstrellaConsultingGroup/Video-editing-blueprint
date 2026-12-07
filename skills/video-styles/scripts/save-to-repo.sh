#!/usr/bin/env bash
# Saves everything learned from reference videos into the Video-editing-blueprint repository, so it comes back in every
# future session (install.sh copies brand/ into ~/.claude/brand):
#   ~/.claude/brand/video-styles.json   your custom styles (recipes)
#   ~/.claude/brand/graphics/           the graphics rebuilt from references (HyperFrames templates)
#   ~/.claude/brand/style-cards/        the one-page style cards
# Usage: save-to-repo.sh "<commit message>" [path to the repository clone]
# The repository is public: everything saved here can be seen by anyone.
MSG="${1:-Save learned video styles and graphics}"
REPO="$2"
if [ -z "$REPO" ]; then
  for c in "$(cat "$HOME/.claude/video-blueprint-repo" 2>/dev/null)" "$PWD" "$HOME/video-editing-blueprint" "/home/user/video-editing-blueprint" "$HOME/.cache/video-editing-blueprint"; do
    [ -n "$c" ] && [ -f "$c/install.sh" ] && [ -d "$c/skills/video-styles" ] && { REPO="$c"; break; }
  done
fi
[ -z "$REPO" ] && { echo "No clone of Video-editing-blueprint found. Clone it (git clone https://github.com/EstrellaConsultingGroup/Video-editing-blueprint) and pass its path."; exit 1; }
B="$HOME/.claude/brand"; mkdir -p "$REPO/brand"
[ -f "$B/video-styles.json" ] && cp "$B/video-styles.json" "$REPO/brand/"
for d in graphics style-cards; do
  [ -d "$B/$d" ] && { mkdir -p "$REPO/brand/$d"; cp -R "$B/$d/." "$REPO/brand/$d/"; find "$REPO/brand/$d" -name .hyperframes -type d -prune -exec rm -rf {} +; }
done
# Fonts are stored once in skills/video-styles/fonts and skills/effects/fonts; the engine fills them into a graphic at
# render time. Drop any graphic's copy that is identical to a shared one, so the repository doesn't grow with duplicates.
for f in "$REPO"/brand/graphics/*/assets/*; do
  [ -f "$f" ] || continue
  b="$(basename "$f")"
  for s in "$REPO/skills/video-styles/fonts/$b" "$REPO/skills/effects/fonts/$b"; do
    [ -f "$s" ] && cmp -s "$f" "$s" && { rm -f "$f"; break; }
  done
done
find "$REPO/brand/graphics" -type d -name assets -empty -delete 2>/dev/null
cd "$REPO" || exit 1
git add brand
if git diff --cached --quiet; then echo "Nothing new to save: the repository already has everything in $B."; exit 0; fi
git diff --cached --stat | tail -1
git commit -q -m "$MSG" || exit 1
BR="$(git rev-parse --abbrev-ref HEAD)"
for i in 1 2 3 4; do
  git -c core.hooksPath=/dev/null push -q origin "$BR" && { echo "Saved to $(git remote get-url origin | sed 's#https://[^@]*@#https://#') ($BR, $(git rev-parse --short HEAD))"; exit 0; }
  sleep $((2 ** i))
done
echo "Committed locally but the push failed: this session may not have push access to the repository."; exit 2
