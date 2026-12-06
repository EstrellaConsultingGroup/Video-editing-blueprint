# vendor/

## contentskills

A reference copy of [blotato/contentskills](https://github.com/blotato/contentskills) (MIT licence, by Blotato) at
upstream commit `b8b6b0f`. The native skills in `skills/` were rebuilt from what this project teaches; this copy is
kept so the original code, themes, docs and rules stay available next to them.

Changed from upstream, on purpose:

| Left out or renamed | Why |
| --- | --- |
| `gallery/`, `examples/` | These videos and voice clips show the project's author. The MIT licence covers the code, not a person's likeness or voice (see `THIRD_PARTY_NOTICES.md`). The app's lite install doesn't need them. |
| `.github/workflows/` | Upstream's daily maintenance job would otherwise run in this repository. |
| `.gitattributes` -> `gitattributes.upstream` | Its Git LFS rules. Videos and painted theme art are LFS placeholder files here, as in any clone without LFS; the app's own setup downloads the real files. |
| `.claude/` -> `dot-claude.upstream/` | It links upstream's 13 skills into any session opened in this repository. They expect upstream's local server, and the native skills replace them. Rename it back to use them. |

To run the full app as upstream intends (web studio at `http://localhost:3000`, Node 22+, FFmpeg and uv required),
clone upstream directly, or from this folder rename `dot-claude.upstream` back to `.claude` and run
`npm run setup && npm start` (`setup lite` without the gallery and examples).

The UI kits in `library/ui/` and the `gta6` theme depict other companies' products and a game; their names and looks
belong to their owners. The native skills don't use them.

## claude-copy-style

A reference copy of [jasonc00person/claude-copy-style](https://github.com/jasonc00person/claude-copy-style) (MIT licence,
by Jason Cooperson) at upstream commit `82e9a04`.

| Renamed | Why |
| --- | --- |
| `.claude/` -> `dot-claude.upstream/` | Keeps its skill from loading twice: the same skill is installed from `skills/copy-video-style`. |
| `CLAUDE.md` -> `CLAUDE.upstream.md` | Its instructions are for a session opened in that repository, not this one. |

Used here:
- `skills/copy-video-style`: its skill, unchanged (with its licence). It studies a reference and makes a short sample clip
  with HyperFrames. The render loads GSAP from `cdn.jsdelivr.net`, so a cloud environment must allow that host.
- `skills/style-from-reference`: its study method and style card, rebuilt to turn a reference into a saved custom style
  that edits your own footage (`style.py measure`, custom styles in `~/.claude/brand/video-styles.json`).
