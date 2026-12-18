#!/usr/bin/env python3
"""Before-and-after staging walkthrough from two photos: an empty listing photo and a staged photo of the same room.

  walkthrough.py empty.jpg staged.jpg out.mp4                 vertical 1080x1920 video with sound
  walkthrough.py empty.jpg staged.jpg out.mp4 --check         out_check.png: the pieces it found, in order
  walkthrough.py empty.jpg staged.jpg out.mp4 --save-pieces   also writes out_pieces.json to edit and pass back with --pieces

The camera slowly pans the empty room, then the staging arrives piece by piece: the rug unrolls, wall art slides on,
and the furniture flies in from the side or drops from above, landing with a squash, dust and a thump. The camera
follows each piece, then settles on the finished room, which is exactly the staged photo.

No AI model or graphics card: the pieces are cut out of the staged photo itself (the parts that differ from the empty
photo, split by colour and position), and animated with the sk-furnish helpers (motion blur, dust, contact shadows)
and the house sound effects. Works on CPU in about a minute.

Pieces file (--pieces): a list of {"box": [x0, y0, x1, y1], "kind": "rug" | "wall" | "fly" | "drop"} in shares of the
staged photo's width and height (0-1), in the order they arrive; add "shape": "ellipse" for round things. Each piece
takes the changed pixels inside its box, and a later piece (on top) wins where boxes overlap. Changed pixels outside
every box appear in the final cross-fade.

Run it with the effects skill's Python: ~/.claude/skills/effects/.venv/bin/python
"""
import argparse, json, math, os, subprocess, sys, tempfile, types

import numpy as np
import cv2

HERE = os.path.dirname(os.path.abspath(__file__))
for d in (os.environ.get('EFFECTS_DIR', ''), os.path.join(HERE, '..', '..', 'effects'), os.path.expanduser('~/.claude/skills/effects')):
    if d and os.path.isfile(os.path.join(d, 'scripts', 'fx.py')):
        os.environ.setdefault('EFFECTS_DIR', os.path.abspath(d)); break
sys.path.insert(0, HERE)
import style  # noqa: E402  (fx, furnish, the house sound effects and mix)
import furnish  # noqa: E402
from fx import clamp, ease_out, ease_inout  # noqa: E402

KINDS = ('rug', 'wall', 'fly', 'drop')


# ======================================================================
# the two photos
# ======================================================================
def read_rgb(path):
    im = cv2.imread(path, cv2.IMREAD_COLOR)
    if im is None: sys.exit(f'Could not read the photo: {path}')
    return cv2.cvtColor(im, cv2.COLOR_BGR2RGB)


def align(empty, staged):
    """Warp the empty photo onto the staged one (AI staging often shifts or rescales the frame a little)."""
    H_, W_ = staged.shape[:2]
    empty = cv2.resize(empty, (W_, H_), interpolation=cv2.INTER_AREA) if empty.shape[:2] != (H_, W_) else empty
    g1, g2 = (cv2.cvtColor(x, cv2.COLOR_RGB2GRAY) for x in (empty, staged))
    orb = cv2.ORB_create(4000)
    k1, d1 = orb.detectAndCompute(g1, None); k2, d2 = orb.detectAndCompute(g2, None)
    if d1 is None or d2 is None or len(k1) < 20 or len(k2) < 20: return empty
    m = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True).match(d1, d2)
    if len(m) < 30: return empty
    a = np.float32([k1[x.queryIdx].pt for x in m]); b = np.float32([k2[x.trainIdx].pt for x in m])
    Hm, inl = cv2.findHomography(a, b, cv2.RANSAC, 3.0)
    if Hm is None or inl.sum() < 25: return empty
    corners = np.float32([[0, 0], [W_, 0], [W_, H_], [0, H_]]).reshape(-1, 1, 2)
    moved = np.abs(cv2.perspectiveTransform(corners, Hm) - corners).max()
    if moved > 0.08 * max(W_, H_): return empty     # not a small correction: trust the photos as they are
    return cv2.warpPerspective(empty, Hm, (W_, H_), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def match_colour(empty, staged):
    """Per-channel gain that brings the empty photo's unchanged areas to the staged photo's exposure."""
    e, s = empty.astype(np.float32), staged.astype(np.float32)
    d = np.abs(e - s).max(2); keep = d < np.percentile(d, 30)
    if keep.sum() < 100: return empty
    g = np.clip(s[keep].mean(0) / np.maximum(1.0, e[keep].mean(0)), 0.75, 1.33)
    return np.clip(e * g, 0, 255).astype(np.uint8)


def change_mask(empty, staged):
    """Where the staged photo differs from the empty one: the staging, as a clean binary mask."""
    a = cv2.GaussianBlur(cv2.cvtColor(empty, cv2.COLOR_RGB2LAB).astype(np.float32), (0, 0), 2)
    b = cv2.GaussianBlur(cv2.cvtColor(staged, cv2.COLOR_RGB2LAB).astype(np.float32), (0, 0), 2)
    d = np.linalg.norm((a - b) * np.float32([1.0, 1.6, 1.6]), axis=2)   # colour changes count more than shading
    bg = float(np.percentile(d, 25))               # the unchanged walls and floor
    thr = max(9.0, 3.0 * bg + 4.0)
    m = (d > thr).astype(np.uint8)
    s = max(3, int(min(m.shape) * 0.004)) | 1
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (s, s)))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (s * 3, s * 3)))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
    keep = np.zeros(n, bool); keep[1:] = st[1:, cv2.CC_STAT_AREA] > 0.0012 * m.size
    m = keep[lab].astype(np.uint8)
    # fill small holes (a cushion that happens to match the wall colour), not the wall framed between two pieces
    ff = np.pad(m, 1); cv2.floodFill(ff, None, (0, 0), 2); holes = (ff[1:-1, 1:-1] == 0).astype(np.uint8)
    n, cc, st, _ = cv2.connectedComponentsWithStats(holes, 8)
    small = np.zeros(n, bool); small[1:] = st[1:, cv2.CC_STAT_AREA] < 0.004 * m.size
    m = m | small[cc].astype(np.uint8)
    return m


# ======================================================================
# the pieces
# ======================================================================
def _fill_from_neighbours(lab, region):
    """Give unlabelled pixels of `region` the label of the nearest labelled pixel."""
    if not (lab > 0).any(): return lab
    _, idx = cv2.distanceTransformWithLabels((lab == 0).astype(np.uint8), cv2.DIST_L2, 3, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(lab > 0); table = np.zeros(idx.max() + 1, lab.dtype)
    table[idx[ys, xs]] = lab[ys, xs]
    out = lab.copy(); z = (lab == 0) & (region > 0); out[z] = table[idx[z]]
    return out


def _merge_small(lab, min_area, max_n):
    """Fold crumbs (and, past max_n pieces, the smallest pieces) into the neighbour they share the longest edge with."""
    while True:
        ids, areas = np.unique(lab[lab > 0], return_counts=True)
        if len(ids) <= 1: return lab
        i = int(np.argmin(areas))
        if areas[i] >= min_area and len(ids) <= max_n: return lab
        me = ids[i]
        # neighbours: label pairs across horizontal and vertical edges
        pairs = np.concatenate([np.stack([lab[:, :-1].ravel(), lab[:, 1:].ravel()], 1), np.stack([lab[:-1].ravel(), lab[1:].ravel()], 1)])
        nb = pairs[(pairs[:, 0] == me) ^ (pairs[:, 1] == me)]; nb = nb[(nb > 0).all(1)].ravel(); nb = nb[nb != me]
        if len(nb):
            v, c = np.unique(nb, return_counts=True); lab[lab == me] = v[np.argmax(c)]
        elif areas[i] < min_area * 0.25: lab[lab == me] = 0       # a lone speck
        elif len(ids) > max_n: lab[lab == me] = ids[np.argsort(areas)[1]]
        else: return lab


def segment(staged, m, max_n):
    """Label map of the changed pixels, one label per piece. Touching things (a rug, a sofa, a table) are split by
    colour and position, into compact chunks about the size of a piece of furniture."""
    H_, W_ = m.shape
    labc = cv2.GaussianBlur(cv2.cvtColor(staged, cv2.COLOR_RGB2LAB).astype(np.float32), (0, 0), 2)
    lab = np.zeros((H_, W_), np.int32)
    n, cc, st, _ = cv2.connectedComponentsWithStats(m, 8); nxt = 1
    for c_ in range(1, n):
        comp = cc == c_; ys, xs = np.nonzero(comp); area = len(xs)
        k = int(clamp(round(area / (0.07 * H_ * W_)) + 1, 1, max_n))
        if k <= 1: lab[comp] = nxt; nxt += 1; continue
        sz = math.sqrt(H_ * W_)
        f = np.column_stack([labc[ys, xs, 0] * 0.5, labc[ys, xs, 1] * 1.2, labc[ys, xs, 2] * 1.2,
                             xs / sz * 180, ys / sz * 180]).astype(np.float32)
        _, lbl, _ = cv2.kmeans(f, k, None, (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_MAX_ITER, 40, 0.5), 4, cv2.KMEANS_PP_CENTERS)
        img = np.zeros((H_, W_), np.uint8); img[ys, xs] = lbl.ravel() + 1
        img = cv2.medianBlur(img, 7); img[~comp] = 0
        sub = np.zeros((H_, W_), np.int32)
        for j in range(1, k + 1):
            nn, c2 = cv2.connectedComponents((img == j).astype(np.uint8), connectivity=8)
            sub[c2 > 0] = c2[c2 > 0] + nxt; nxt += nn
        sub = _fill_from_neighbours(sub, comp.astype(np.uint8))
        sub = _merge_small(sub, 0.012 * H_ * W_, max_n)
        lab[comp] = sub[comp]
    return lab


def classify(box, H_, W_, horizon, fill=1.0):
    """rug (flat and wide on the floor), wall (a rectangle above eye level: art, a mirror, a shelf), drop (big) or fly."""
    x0, y0, x1, y1 = box; w, h = x1 - x0, y1 - y0
    if y1 < horizon * H_ + 0.02 * H_ and fill > 0.7: return 'wall'
    if y0 > horizon * H_ and h < 0.42 * w and w > 0.18 * W_: return 'rug'
    return 'drop' if w > 0.24 * W_ else 'fly'


def find_pieces(empty, staged, horizon=0.5, max_split=10, boxes=None):
    """Pieces of staging, each {'kind', 'mask', 'box' (pixels)}, in the order they arrive."""
    H_, W_ = staged.shape[:2]
    m = change_mask(empty, staged)
    raw = []
    if boxes:
        claimed = np.zeros_like(m)
        for b in reversed(boxes):   # a later piece sits on top of an earlier one, so it claims shared pixels first
            x0, y0, x1, y1 = [float(v) for v in b['box']]
            if max(x0, y0, x1, y1) <= 1.0: x0, x1, y0, y1 = x0 * W_, x1 * W_, y0 * H_, y1 * H_
            x0, y0, x1, y1 = int(max(0, x0)), int(max(0, y0)), int(min(W_, x1)), int(min(H_, y1))
            p = np.zeros_like(m); p[y0:y1, x0:x1] = m[y0:y1, x0:x1] & (1 - claimed[y0:y1, x0:x1])
            if b.get('shape') == 'ellipse':  # round things (a coffee table on a rug): only the ellipse inside the box
                e = np.zeros_like(m); cv2.ellipse(e, ((x0 + x1) // 2, (y0 + y1) // 2), (max(1, (x1 - x0) // 2), max(1, (y1 - y0) // 2)), 0, 0, 360, 1, -1); p &= e
            claimed |= p
            if p.sum() > 50: raw.insert(0, (b.get('kind'), p))
    else:
        sc = min(1.0, 640 / max(H_, W_))         # find the pieces on a small copy: fast, and the shapes are smoother
        ms = cv2.resize(m, (int(W_ * sc), int(H_ * sc)), interpolation=cv2.INTER_NEAREST)
        ss = cv2.resize(staged, (int(W_ * sc), int(H_ * sc)), interpolation=cv2.INTER_AREA)
        lab = segment(ss, ms, max_split)
        lab = cv2.resize(lab.astype(np.float32), (W_, H_), interpolation=cv2.INTER_NEAREST).astype(np.int32)
        lab = _fill_from_neighbours(lab * m, m)
        for v in np.unique(lab[lab > 0]): raw.append((None, (lab == v).astype(np.uint8)))
    pieces = []
    for kind, p in raw:
        ys, xs = np.nonzero(p)
        box = (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)
        fill = len(xs) / max(1, (box[2] - box[0]) * (box[3] - box[1]))
        kind = kind if kind in KINDS else classify(box, H_, W_, horizon, fill)
        pieces.append({'kind': kind, 'mask': p, 'box': box})
    if boxes: return pieces
    # arrival order: rugs first (largest first), then the rest left to right so the camera sweeps one way;
    # a piece sitting on another (cushions on a sofa, a vase on a table) comes right after it
    for p in pieces: p['area'] = int(p['mask'].sum())
    rugs = sorted([p for p in pieces if p['kind'] == 'rug'], key=lambda p: -p['area'])
    rest = [p for p in pieces if p['kind'] != 'rug']
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
    for p in rest:
        cx = (p['box'][0] + p['box'][2]) / 2; ring = cv2.dilate(p['mask'], k) & (1 - p['mask']); p['on'] = None
        under = [q for q in rest if q is not p and q['kind'] != 'wall' and q['box'][0] <= cx <= q['box'][2] and q['box'][3] > p['box'][3]
                 and q['area'] > p['area'] and (ring & q['mask']).any()]
        if under and p['kind'] != 'wall': p['on'] = max(under, key=lambda q: q['area'])
    order = []
    def add(p):
        order.append(p)
        for q in sorted([q for q in rest if q['on'] is p], key=lambda q: (q['box'][0] + q['box'][2]) / 2):
            q['kind'] = 'drop' if q['kind'] == 'fly' and q['area'] < p['area'] * 0.25 else q['kind']; add(q)
    for p in sorted([p for p in rest if p['on'] is None], key=lambda p: (p['box'][0] + p['box'][2]) / 2): add(p)
    for p in rest:
        if not any(q is p for q in order): order.append(p)
    for p in order:  # a piece on the right half flies in from the right
        p['side'] = 1 if (p['box'][0] + p['box'][2]) / 2 > W_ / 2 else 0
    return rugs + order


def pieces_json(pieces, H_, W_):
    return [{'box': [round(p['box'][0] / W_, 4), round(p['box'][1] / H_, 4), round(p['box'][2] / W_, 4), round(p['box'][3] / H_, 4)],
             'kind': p['kind']} for p in pieces]


def check_picture(staged, pieces, horizon):
    img = staged.copy(); H_, W_ = img.shape[:2]
    cols = {'rug': (255, 200, 0), 'wall': (80, 180, 255), 'fly': (40, 255, 120), 'drop': (255, 80, 200)}
    ov = img.copy()
    for p in pieces: ov[p['mask'] > 0] = cols[p['kind']]
    img = cv2.addWeighted(ov, 0.35, img, 0.65, 0)
    cv2.line(img, (0, int(horizon * H_)), (W_, int(horizon * H_)), (255, 90, 30), 2)
    t = max(1, W_ // 700)
    for i, p in enumerate(pieces):
        x0, y0, x1, y1 = p['box']
        cv2.rectangle(img, (x0, y0), (x1, y1), cols[p['kind']], 2 * t)
        cv2.putText(img, f"{i + 1} {p['kind']}", (x0 + 6, y0 + 28 * t), cv2.FONT_HERSHEY_SIMPLEX, 0.8 * t, (0, 0, 0), 4 * t, cv2.LINE_AA)
        cv2.putText(img, f"{i + 1} {p['kind']}", (x0 + 6, y0 + 28 * t), cv2.FONT_HERSHEY_SIMPLEX, 0.8 * t, cols[p['kind']], 2 * t, cv2.LINE_AA)
    return img


# ======================================================================
# timeline and camera
# ======================================================================
def schedule(pieces, pan, gap, fly):
    """Each piece's (launch, land) in seconds; rugs and wall art take their own time."""
    t = pan; out = []
    for p in pieces:
        d = {'rug': 0.8, 'wall': 0.5}.get(p['kind'], fly)
        out.append((t, t + d)); t += {'rug': 0.55}.get(p['kind'], gap)
    return out


def camera_path(pieces, sch, cw, ch, W, H, pan, end, zoom_end):
    """Keyframes (time, centre x in canvas pixels) and a function t -> 2x3 canvas->output affine."""
    half = W / 2; lo, hi = half, max(half, cw - half)
    cx_mid = (sum((p['box'][0] + p['box'][2]) / 2 * p['mask'].sum() for p in pieces) / max(1, sum(p['mask'].sum() for p in pieces))) if pieces else cw / 2
    keys = [(0.0, lo if cx_mid > cw / 2 else hi)]
    for p, (a, b) in zip(pieces, sch): keys.append((b, (p['box'][0] + p['box'][2]) / 2))
    last = keys[-1][0]
    keys += [(last + 1.4, cw / 2), (end, cw / 2)]
    if len(keys) > 2: keys[1] = (max(keys[1][0], pan), keys[1][1])
    # smooth the path: drop keys that come too close together, then ease between them
    ks = [keys[0]]
    for k in keys[1:]:
        if k[0] - ks[-1][0] < 0.35: ks[-1] = (ks[-1][0], (ks[-1][1] + k[1]) / 2)
        else: ks.append(k)
    ks = [(t, float(np.clip(x, lo, hi))) for t, x in ks]

    def cam(t):
        x = ks[-1][1]
        for (t0, x0), (t1, x1) in zip(ks, ks[1:]):
            if t <= t1: x = x0 + (x1 - x0) * ease_inout((t - t0) / max(1e-6, t1 - t0)); break
        z = 1.0 + (zoom_end - 1.0) * ease_inout(t / max(1e-6, end))
        cy = ch / 2
        # output = z * (canvas - centre) + output centre
        return np.float64([[z, 0, W / 2 - z * x], [0, z, H / 2 - z * cy]])
    return cam


# ======================================================================
# drawing
# ======================================================================
def to3(A): return np.vstack([A, [0, 0, 1]])


def sprite_of(staged_f, p, feather):
    x0, y0, x1, y1 = p['box']; pad = int(math.ceil(feather * 3))
    X0, Y0, X1, Y1 = max(0, x0 - pad), max(0, y0 - pad), min(staged_f.shape[1], x1 + pad), min(staged_f.shape[0], y1 + pad)
    a = p['mask'][Y0:Y1, X0:X1].astype(np.float32)
    if feather > 0: a = np.minimum(a, cv2.GaussianBlur(a, (0, 0), feather) * 1.6).clip(0, 1)
    rgb = staged_f[Y0:Y1, X0:X1] * a[..., None]
    return np.dstack([rgb, a]).astype(np.float32), (X0, Y0)


def fill_hidden(stg, p, later):
    """The part of a piece hidden under pieces that arrive after it (the rug under the coffee table, the sofa behind
    its cushions) is not in the staged photo: paint it in from the piece's own edges, so no hole shows meanwhile."""
    x0, y0, x1, y1 = p['box']
    over = np.zeros((y1 - y0, x1 - x0), np.uint8)
    for q in later: over |= q['mask'][y0:y1, x0:x1]
    if not over.any(): return
    own = p['mask'][y0:y1, x0:x1]
    pts = cv2.findNonZero(own)
    if pts is None: return
    hull = np.zeros_like(own); cv2.fillConvexPoly(hull, cv2.convexHull(pts), 1)
    hole = hull & over & (1 - own)
    if hole.sum() < 20: return
    patch = stg[y0:y1, x0:x1]
    sc = min(1.0, 400 / max(patch.shape[:2]))           # inpaint on a small copy: fast, and smooth is fine here
    ps = cv2.resize(patch, None, fx=sc, fy=sc, interpolation=cv2.INTER_AREA)
    hs = cv2.dilate(cv2.resize(hole, (ps.shape[1], ps.shape[0]), interpolation=cv2.INTER_NEAREST), np.ones((3, 3), np.uint8))
    # only the piece's own pixels may feed the fill: everything else is blanked out with the hole
    ks = cv2.resize(own, (ps.shape[1], ps.shape[0]), interpolation=cv2.INTER_NEAREST)
    src = ps.copy(); known = (ks > 0) & (hs == 0)
    if known.sum() < 20: return
    # normalised blur of the piece's own pixels: a soft average of its colours, no streaks
    sig = max(4.0, 0.08 * max(ps.shape[:2]))
    gray = cv2.cvtColor(src, cv2.COLOR_RGB2GRAY).astype(np.float32)
    known = known & (gray >= 0.88 * np.median(gray[known]))   # leave out the shadows the later piece casts
    kf = known.astype(np.float32)
    num = cv2.GaussianBlur(src.astype(np.float32) * kf[..., None], (0, 0), sig)
    den = cv2.GaussianBlur(kf, (0, 0), sig)[..., None]
    filled = np.clip(num / np.maximum(den, 1e-3), 0, 255).astype(np.uint8)
    big = cv2.resize(filled, (patch.shape[1], patch.shape[0]), interpolation=cv2.INTER_LINEAR)
    img = p.setdefault('img', None)
    if img is None:
        img = p['img'] = stg.astype(np.float32) / 255
    reg = img[y0:y1, x0:x1]; reg[hole > 0] = big[hole > 0].astype(np.float32) / 255
    p['mask'] = p['mask'].copy(); p['mask'][y0:y1, x0:x1] |= hole


def draw(c, S, A, M_local, blur=None):
    """Draw premultiplied sprite S with local->canvas affine M_local, through the camera A, into the output."""
    M = (to3(A) @ to3(M_local))[:2]
    L, x0, y0 = furnish.warp_sprite(S, M, c.W, c.H, blur)
    if L is not None: furnish.comp_pm(c, L, x0, y0)


def render(empty, staged, pieces, out, W=1080, H=1920, fps=30, pan=2.6, gap=0.5, fly=0.6, hold=3.0, zoom_end=1.06,
           sound=True, still=None, fit_end=True):
    ph, pw = staged.shape[:2]
    s = max(W / pw, H / ph) * 1.0
    cw, ch = int(round(pw * s)), int(round(ph * s))
    emp = cv2.resize(empty, (cw, ch), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
    stg = cv2.resize(staged, (cw, ch), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
    stg_f = stg.astype(np.float32) / 255
    feather = max(1.0, 1.2 * s)
    P = []
    for p in pieces:
        q = dict(p); q['mask'] = cv2.resize(p['mask'], (cw, ch), interpolation=cv2.INTER_NEAREST)
        q['box'] = tuple(int(round(v * s)) for v in p['box'])
        P.append(q)
    for i, q in enumerate(P):
        fill_hidden(stg, q, P[i + 1:])
        q['S'], q['o'] = sprite_of(q.pop('img', stg_f), q, feather)
    sch = schedule(P, pan, gap, fly)
    last_land = max([b for a, b in sch], default=pan)
    fade0 = last_land + 0.35; fade1 = fade0 + 0.6
    end = fade1 + hold
    cam = camera_path(P, sch, cw, ch, W, H, pan, end, zoom_end)
    # the ending: pull back until the whole staged room fits the width, over a soft blurred copy of itself
    zf = min(W / cw, H / ch); A_fit = np.float64([[zf, 0, W / 2 - zf * cw / 2], [0, zf, H / 2 - zf * ch / 2]])
    fit_in = min(1.4, hold * 0.5)
    bg = None
    if fit_end and zf < 0.98:
        bs = max(W / pw, H / ph); bg = cv2.resize(staged, (int(round(pw * bs)), int(round(ph * bs))), interpolation=cv2.INTER_AREA)
        y_, x_ = (bg.shape[0] - H) // 2, (bg.shape[1] - W) // 2
        bg = cv2.GaussianBlur(bg[y_:y_ + H, x_:x_ + W].astype(np.float32) / 255, (0, 0), W * 0.03) * 0.72
    base = emp.astype(np.float32) / 255
    settled = [False] * len(P)
    BIG = 0.2 * cw
    events = []
    for p, (a, b) in zip(P, sch):
        k = p['kind']
        if k == 'rug': events.append((a, 'paper', 0.6))
        elif k == 'wall': events += [(a, 'whoosh', 0.35), (b, 'click', 0.6)]
        else: events += [(a, 'whoosh', 0.45), (b, 'thump', 0.9 if (p['box'][2] - p['box'][0]) > BIG else 0.55)]
    events.append((fade0, 'ding', 0.35))

    times = [i / fps for i in range(int(round(end * fps)))]
    if still: times = [float(t) for t in still]
    tmp = None; enc = None
    if not still:
        tmp = tempfile.mktemp(suffix='.mp4')
        enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(fps), '-i', '-',
                                '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp],
                               stdin=subprocess.PIPE)
    print(f'Rendering {len(P)} pieces, {end:.1f}s at {W}x{H}...', flush=True)
    stills = []
    for t in times:
        if still:  # a check frame: rebuild the base for this time
            base = emp.astype(np.float32) / 255; settled = [False] * len(P)
        # pieces that have settled go into the base canvas once
        for i, (p, (a, b)) in enumerate(zip(P, sch)):
            if not settled[i] and t >= b + 0.34:
                S, (ox, oy) = p['S'], p['o']; h_, w_ = S.shape[:2]
                reg = base[oy:oy + h_, ox:ox + w_]; reg[:] = reg * (1 - S[..., 3:4]) + S[..., :3]; settled[i] = True
        A = cam(t); g_fit = 0.0
        if bg is not None and t > fade1:
            g_fit = ease_inout((t - fade1) / fit_in); A = A * (1 - g_fit) + A_fit * g_fit
        frame = cv2.warpAffine(base, A, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        c = types.SimpleNamespace(img=frame, W=W, H=H, m=np.zeros((H, W), np.float32))
        z = A[0, 0]
        flying = []; shake = [0.0, 0.0]
        for i, (p, (a, b)) in enumerate(zip(P, sch)):
            if settled[i] or t < a: continue
            S, (ox, oy) = p['S'], p['o']; h_, w_ = S.shape[:2]
            x0, y0, x1, y1 = p['box']; bw = (x1 - x0) * z
            k = clamp((t - a) / (b - a))
            # where it lands, in output pixels (bottom centre of the piece)
            lx, ly = (A @ np.float64([(x0 + x1) / 2, y1, 1]))
            if p['kind'] == 'rug':
                ku = 1 - (1 - k) ** 3
                R = S.copy(); cut = int(round((y0 - oy) + (y1 - y0) * ku)) + 1
                R[cut:] = 0
                if ku < 1:  # the rolled-up rest of the rug, a soft cylinder along the leading edge
                    th = max(3, int((y1 - y0) * 0.06 * (1 - ku) + 3))
                    row = S[max(0, cut - 1)]; al = row[:, 3]
                    col = (S[..., :3].sum((0, 1)) / max(1e-6, S[..., 3].sum())) * 0.8
                    for dy in range(th):
                        yy = cut + dy - th // 2
                        if 0 <= yy < h_:
                            sh = 0.75 + 0.35 * math.sin(math.pi * dy / th)
                            R[yy, :, :3] = (col * sh)[None] * al[:, None]; R[yy, :, 3] = al
                draw(c, R, A, np.float64([[1, 0, ox], [0, 1, oy]]))
                continue
            if p['kind'] == 'wall':  # wall art slides on from the nearer side, overshoots a touch and settles
                side = -1 if (x0 + x1) / 2 < (-(A[0, 2]) + W / 2) / z else 1
                dist = (W / z) * 0.75
                u = style.ease_back(k) if k < 1 else 1.0
                dx = side * dist * (1 - u)
                alpha = clamp(k * 3)
                Sx = S * alpha
                spd = abs(dist * ((1 - style.ease_back(max(0, k - 1 / (fps * (b - a))))) - (1 - u))) * z if k < 1 else 0
                draw(c, Sx, A, np.float64([[1, 0, ox + dx], [0, 1, oy]]), blur=(min(spd * 0.9, W * 0.05), 0.0) if spd > 2 else None)
                continue
            ax, ay = (x0 + x1) / 2 - ox, y1 - oy          # anchor: bottom centre, in sprite pixels
            if k < 1:
                flying.append((i, p, k, a, b, lx, ly, bw, ax, ay))
            else:  # landed: squash and settle, dust, a little shake for big pieces
                tau = t - b; sq = math.sin(math.pi * tau / 0.32) * (1 - tau / 0.32) * 0.08 if tau < 0.32 else 0.0
                M = furnish.affine(ax, ay, (x0 + x1) / 2, y1, 1 + sq * 0.6, 1 - sq, 0)
                draw(c, S, A, M)
                if tau < 0.6: furnish.dust(c, lx, ly, bw, tau / 0.6, 31 + i)
                if (x1 - x0) > BIG and tau < 0.18:
                    amp = H * 0.006 * (1 - tau / 0.18); shake[0] += amp * math.sin(tau * 90); shake[1] += amp * math.cos(tau * 70)
        for i, p, k, a, b, lx, ly, bw, ax, ay in flying:
            x0, y0, x1, y1 = p['box']
            furnish.shadow(c, lx, ly, bw * 0.85, max(3, bw * 0.08), 0.45 * k ** 2.5)
            tx, ty = (x0 + x1) / 2, y1
            vw, vh = W / z, H / z
            if p['kind'] == 'drop':
                def pos(kk): return tx, ty - (1 - kk ** 1.8) * (vh * 0.9 + (y1 - y0))
                rot = (1 - k) ** 2 * (5 if i % 2 else -5); grow = 1.0
            else:
                side = p.get('side', i % 2)
                p0 = (tx - vw * 1.1, ty - vh * 0.35) if side == 0 else (tx + vw * 1.1, ty - vh * 0.35)
                ctl = ((p0[0] + tx) / 2, min(p0[1], ty) - vh * 0.1)
                def pos(kk, p0=p0, ctl=ctl):
                    u = 1 - (1 - kk) ** 2.2
                    return ((1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * ctl[0] + u * u * tx, (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * ctl[1] + u * u * ty)
                rot = (1 - k) ** 2 * (14 if side == 0 else -14); grow = 1 + 0.3 * (1 - k) ** 1.5
            px, py = pos(k); qx, qy = pos(max(0.0, k - 1 / (fps * (b - a))))
            sp = math.hypot(px - qx, py - qy) * z
            M = furnish.affine(ax, ay, px, py, grow, grow, rot)
            draw(c, p['S'], A, M, blur=(min(sp * 0.9, H * 0.05), math.atan2(py - qy, px - qx)) if sp > 2 else None)
        img = c.img
        if t >= fade0:  # the finished room: settle exactly on the staged photo
            f = ease_inout((t - fade0) / (fade1 - fade0))
            target = cv2.warpAffine(stg_f, A, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
            img = img * (1 - f) + target * f
        if g_fit > 0:
            cover = cv2.warpAffine(np.ones((ch, cw), np.float32), A, (W, H), flags=cv2.INTER_LINEAR, borderValue=0)[..., None]
            img = img * cover + bg * (1 - cover)
        if shake[0] or shake[1]:
            img = cv2.warpAffine(img, np.float32([[1, 0, shake[0]], [0, 1, shake[1]]]), (W, H), borderMode=cv2.BORDER_REFLECT)
        u8 = (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)
        if still: stills.append(u8)
        else: enc.stdin.write(u8.tobytes())
    if still:
        sheet = np.hstack([cv2.resize(x, (W // 2, H // 2), interpolation=cv2.INTER_AREA) for x in stills])
        cv2.imwrite(out, cv2.cvtColor(sheet, cv2.COLOR_RGB2BGR)); print('Check frames:', out); return out
    enc.stdin.close(); enc.wait()
    if enc.returncode: sys.exit('ffmpeg failed while encoding the video')
    if sound:
        style.mix_sfx(tmp, events, out, gain=0.6, lufs=-16.0); os.remove(tmp)
    else:
        os.replace(tmp, out)
    print(f'Wrote {out} ({end:.1f}s)'); return out


def main(argv=None):
    ap = argparse.ArgumentParser(description='Before-and-after staging walkthrough from an empty photo and a staged photo of the same room.')
    ap.add_argument('empty'); ap.add_argument('staged'); ap.add_argument('out')
    ap.add_argument('--size', default='1080x1920', help='output size WxH (default 1080x1920, vertical)')
    ap.add_argument('--fps', type=int, default=30)
    ap.add_argument('--pan', type=float, default=2.6, help='seconds of the empty room before the staging starts')
    ap.add_argument('--gap', type=float, default=0.5, help='seconds between pieces')
    ap.add_argument('--fly', type=float, default=0.6, help='seconds each piece is in the air')
    ap.add_argument('--hold', type=float, default=3.0, help='seconds on the finished room')
    ap.add_argument('--no-fit-end', action='store_true', help='stay close on the room at the end instead of pulling back to show the whole photo')
    ap.add_argument('--zoom', type=float, default=1.06, help='slow push-in over the whole video (1 = none)')
    ap.add_argument('--horizon', type=float, default=0.5, help='eye level as a share of the photo height: pieces wholly above it are wall art')
    ap.add_argument('--split', type=int, default=10, help='at most this many pieces from one touching group (1 = no splitting)')
    ap.add_argument('--pieces', help='JSON file of pieces (see --save-pieces) to use instead of the automatic ones')
    ap.add_argument('--save-pieces', action='store_true', help='write <out>_pieces.json with the pieces found')
    ap.add_argument('--check', action='store_true', help='only write <out>_check.png showing the pieces, then stop')
    ap.add_argument('--still', help='comma-separated times: write a check-frame sheet to <out> (a .png) instead of a video')
    ap.add_argument('--no-sfx', action='store_true', help='no sound effects')
    a = ap.parse_args(argv)
    W, H = (int(v) for v in a.size.lower().split('x'))
    staged = read_rgb(a.staged)
    empty = match_colour(align(read_rgb(a.empty), staged), staged)
    boxes = json.load(open(a.pieces)) if a.pieces else None
    pieces = find_pieces(empty, staged, a.horizon, a.split, boxes)
    if not pieces: sys.exit('The two photos look the same: nothing to stage. Check that the second one is the staged photo.')
    stem = os.path.splitext(a.out)[0]
    print(f'{len(pieces)} pieces: ' + ', '.join(f"{i + 1} {p['kind']}" for i, p in enumerate(pieces)))
    if a.save_pieces or a.check:
        json.dump(pieces_json(pieces, *staged.shape[:2]), open(stem + '_pieces.json', 'w'), indent=1); print('Pieces:', stem + '_pieces.json')
    if a.check:
        cv2.imwrite(stem + '_check.png', cv2.cvtColor(check_picture(staged, pieces, a.horizon), cv2.COLOR_RGB2BGR)); print('Check picture:', stem + '_check.png')
        return
    render(empty, staged, pieces, a.out, W, H, a.fps, a.pan, a.gap, a.fly, a.hold, a.zoom, not a.no_sfx,
           [float(x) for x in a.still.split(',')] if a.still else None, not a.no_fit_end)


if __name__ == '__main__':
    main()
