#!/usr/bin/env bash
# Saves everything learned from reference videos into the Video-editing-blueprint repository, so it comes back in every
# future session (install.sh copies brand/ into ~/.claude/brand):
#   ~/.claude/brand/video-styles.json   your custom styles (recipes)
#   ~/.claude/brand/graphics/           the graphics rebuilt from references (HyperFrames templates)
#   ~/.claude/brand/style-cards/        the one-page style cards
#   ~/.claude/brand/furniture/          the furniture kit for sk-furnish (3D renders made by furniture_kit.py)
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
for d in graphics style-cards furniture; do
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
# The canonical address (GitHub otherwise prints a "repository moved" notice on every push).
case "$(git remote get-url origin 2>/dev/null)" in
  *github.com/EstrellaConsultingGroup/[Vv]ideo-editing-blueprint) git remote set-url origin https://github.com/EstrellaConsultingGroup/Video-editing-blueprint.git ;;
  *github.com/EstrellaConsultingGroup/video-editing-blueprint*) git remote set-url origin https://github.com/EstrellaConsultingGroup/Video-editing-blueprint.git ;;
esac
BR="$(git rev-parse --abbrev-ref HEAD)"
# Catch up with the repository first (another session or a merged pull request may have changed it), so the push
# isn't rejected. Uncommitted work outside brand/ is kept aside and put back.
sync_up() {
  git fetch -q origin "$BR" || return 0
  if ! git merge-base --is-ancestor HEAD "origin/$BR" 2>/dev/null && ! git merge-base HEAD "origin/$BR" >/dev/null 2>&1; then
    echo "The repository's history was rewritten upstream and this clone no longer shares it."
    echo "Fix: git fetch origin && git checkout -B $BR origin/$BR, then run this again (brand files are copied in fresh)."
    exit 3
  fi
  git pull -q --rebase --autostash origin "$BR" || { git rebase --abort 2>/dev/null; echo "Could not catch up with origin/$BR (a conflict). Resolve it in $REPO and run this again."; exit 3; }
}
before="$(git rev-parse HEAD)"
sync_up
if [ "$before" != "$(git rev-parse HEAD)" ] && ! git diff --quiet "$before" HEAD -- skills install.sh; then
  echo "The repository had newer skills; refreshing this computer's copy (install.sh)."
  bash "$REPO/install.sh" >/dev/null 2>&1 || echo "Run: bash $REPO/install.sh"
fi
git add brand
if git diff --cached --quiet; then echo "Nothing new to save: the repository already has everything in $B."; exit 0; fi
git diff --cached --stat | tail -1
git commit -q -m "$MSG" || exit 1
for i in 1 2 3 4; do
  out="$(git push -q origin "$BR" 2>&1)" && { echo "Saved to $(git remote get-url origin | sed 's#https://[^@]*@#https://#') ($BR, $(git rev-parse --short HEAD))"; exit 0; }
  if echo "$out" | grep -q "rejected\|fetch first\|non-fast-forward"; then sync_up; continue; fi
  if echo "$out" | grep -qi "403\|denied\|permission\|authentication"; then
    echo "Committed locally, but this session has no push access to the repository:"; echo "$out" | tail -2; exit 2
  fi
  sleep $((2 ** i))
done
echo "Committed locally but the push failed:"; echo "$out" | tail -3; exit 2
