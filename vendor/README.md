# vendor/

This folder used to hold full copies of two upstream projects (about 115 MB). Nothing in `skills/` or `install.sh` loads
them: the skills here were rebuilt from what those projects teach, and each one links to the exact upstream file it came
from. The copies were removed to keep the repository small; the links below are pinned to the commits the skills were
built from, so the originals stay one click away.

## contentskills

[blotato/contentskills](https://github.com/blotato/contentskills) (MIT licence, by Blotato), pinned at commit
[`b8b6b0f`](https://github.com/blotato/contentskills/tree/b8b6b0fea1ab6678caaaebfa21e15ed43c4be5eb).

Used here:
- the 11 rebuilt `style-*` skills (from its themes' palettes, fonts and signature moves);
- `skills/video-styles/EDITING-RULES.md` (from its `docs/VIDEO-RULES.md`, rewritten for this engine);
- `video-quality-check`, `brand-brief`, `content-coach`, `post-writer`, `post-grader`, `viral-hooks`, `repurpose`,
  `post-scheduler` (adapted to run without its local server);
- the OFL fonts in `skills/video-styles/fonts/`.

Its gallery and example videos show the project's author: the MIT licence covers the code, not a person's likeness or
voice. Its UI kits and the `gta6` theme depict other companies' products and a game. None of that is used here.

To run the full upstream app (web studio, Node 22+, FFmpeg and uv), clone it directly:

```bash
git clone https://github.com/blotato/contentskills
```

## claude-copy-style

[jasonc00person/claude-copy-style](https://github.com/jasonc00person/claude-copy-style) (MIT licence, by Jason
Cooperson), pinned at commit
[`82e9a04`](https://github.com/jasonc00person/claude-copy-style/tree/82e9a04f3587c58cd98077c6ee17f72f25b3ecc5).

Used here:
- `skills/copy-video-style`: its skill, bundled unchanged with its licence. It studies a reference and makes a short
  sample clip with HyperFrames. The render loads GSAP from `cdn.jsdelivr.net`, so a cloud environment must allow that host.
- `skills/style-from-reference`: its study method and style card, rebuilt to turn a reference into a saved custom style
  that edits your own footage.
