"""sk-furnish: furniture flies into an empty room and lands on the floor - virtual staging on a walkthrough video,
on the CPU, no AI video model or graphics card.

How it works
  * the pieces are real 3D renders (the furniture kit, made once by furniture_kit.py with openhouse-3d), stored as
    transparent cut-outs from several angles;
  * the room is a floor plane seen by a phone camera: `horizon` (the eye-level line, a share of the frame height),
    camera height `cam_h` (metres) and the phone's lens give every floor spot a distance, so pieces are placed in metres
    and get the right size and angle for where they stand;
  * the floor is tracked through the clip (feature points below the horizon, a homography per frame), so a piece that
    has landed stays on its spot while the camera moves;
  * each piece flies in on an arc with motion blur, lands with a small squash, a soft contact shadow, a puff of dust
    and a thump; the rug unrolls first.

A plan entry:
  {"fx": "sk-furnish", "start": 1.0, "end": 9.0, "room": "living", "center": [0.5, 0.74], "horizon": 0.45}
options: room (living | bedroom | dining | office | none), center (where the arrangement's middle sits on the floor in
the first frame, shares of width/height), horizon, cam_h (1.5), scale (all sizes, 1.0), items (a list replacing the
room's: {"item": "sofa", "X": 0, "Z": 1.1, "face": 0} in metres from the centre, X right, Z away from the camera;
face = degrees the piece turns to face the viewer's right), add (items added to the room's), rug ({"w", "d", "look":
ivory | jute | charcoal | sage} or false), gap (seconds between pieces, 0.38), fly (seconds in the air, 0.55),
from (mix | left | right | top), shake (true), dust (true), track (true), behind (false: hide pieces behind a person
walking through).
"""
import hashlib, json, math, os

import numpy as np
import cv2
from PIL import Image

import fx
from fx import effect, clamp

KIT_DIRS = [os.environ.get('FURNITURE_KIT', ''), os.path.expanduser('~/.claude/brand/furniture')]
CACHE = os.path.expanduser('~/.cache/video-blueprint/track')
TRACK_VERSION = 2
BIG = {'sofa', 'bed', 'dining_set', 'console'}

ROOMS = {
    'living': {'rug': {'X': 0.0, 'Z': 0.2, 'w': 2.5, 'd': 1.8, 'look': 'ivory'}, 'items': [
        {'item': 'sofa', 'X': 0.0, 'Z': 1.2},
        {'item': 'coffee_table', 'X': 0.0, 'Z': 0.15},
        {'item': 'armchair', 'X': -1.2, 'Z': 0.5, 'face': 50},
        {'item': 'side_table', 'X': 1.42, 'Z': 1.2},
        {'item': 'floor_lamp', 'X': -1.42, 'Z': 1.35},
        {'item': 'plant', 'X': 1.55, 'Z': 1.75}]},
    'bedroom': {'rug': {'X': 0.0, 'Z': 0.2, 'w': 2.8, 'd': 2.1, 'look': 'jute'}, 'items': [
        {'item': 'bed', 'X': 0.0, 'Z': 0.9},
        {'item': 'nightstand', 'X': -1.2, 'Z': 1.75},
        {'item': 'nightstand', 'X': 1.2, 'Z': 1.75},
        {'item': 'floor_lamp', 'X': -1.75, 'Z': 1.8},
        {'item': 'plant', 'X': 1.85, 'Z': 1.3}]},
    'dining': {'rug': {'X': 0.0, 'Z': 0.0, 'w': 3.0, 'd': 2.4, 'look': 'charcoal'}, 'items': [
        {'item': 'dining_set', 'X': 0.0, 'Z': 0.0},
        {'item': 'plant', 'X': 1.95, 'Z': 1.1},
        {'item': 'floor_lamp', 'X': -1.9, 'Z': 1.0}]},
    'office': {'rug': {'X': 0.0, 'Z': 0.2, 'w': 2.2, 'd': 1.6, 'look': 'sage'}, 'items': [
        {'item': 'console', 'X': 0.0, 'Z': 1.2},
        {'item': 'armchair', 'X': -0.9, 'Z': 0.1, 'face': 30},
        {'item': 'side_table', 'X': -0.2, 'Z': -0.1},
        {'item': 'plant', 'X': 1.3, 'Z': 1.4},
        {'item': 'floor_lamp', 'X': -1.5, 'Z': 1.2}]},
    'none': {'rug': False, 'items': []},
}


# ======================================================================
# the kit
# ======================================================================
_kit = {}
def kit():
    if not _kit:
        for d in KIT_DIRS:
            if d and os.path.isfile(os.path.join(d, 'kit.json')):
                k = json.load(open(os.path.join(d, 'kit.json')))
                for v in k.values(): v['path'] = os.path.join(d, v['file'])
                _kit.update(k); break
        if not _kit:
            raise SystemExit('No furniture kit found. Make it once (CPU, ~20 min): bash ~/.claude/skills/openhouse-3d/setup.sh, then '
                             '~/.claude/skills/openhouse-3d/bin/blender -b --python ~/.claude/skills/video-styles/scripts/furniture_kit.py')
    return _kit


def sprite_for(item, yaw):
    """The kit render of `item` whose angle is closest to `yaw` (degrees)."""
    opts = [v for v in kit().values() if v['item'] == item]
    if not opts: raise SystemExit(f"No '{item}' in the furniture kit. Pieces: {', '.join(sorted({v['item'] for v in kit().values()}))}")
    return min(opts, key=lambda v: abs(v['yaw'] - yaw))


# ======================================================================
# the room: a floor plane seen by a phone held upright at cam_h metres
# ======================================================================
class Room:
    def __init__(self, W, H, horizon=0.45, cam_h=1.5, scale=1.0, lens=1.08):
        self.W, self.H, self.yh, self.h = W, H, horizon * H, cam_h / max(0.2, scale)
        self.f = lens * min(W, H)          # an iPhone main camera: 49 deg across the short side
        self.cx = W / 2

    def P(self, X, Z):
        """Floor point (metres) -> pixel."""
        return self.cx + self.f * X / Z, self.yh + self.f * self.h / Z

    def ppm(self, Z): return self.f / Z  # pixels per metre at distance Z

    def floor(self, x, y):
        """Pixel -> floor point (metres)."""
        Z = self.f * self.h / max(1.0, y - self.yh); return (x - self.cx) * Z / self.f, Z


def layout(o, W, H):
    """The pieces and rug for plan options `o`, in metres and pixels of the first frame (far pieces first)."""
    R = Room(W, H, float(o.get('horizon', 0.45)), float(o.get('cam_h', 1.5)), float(o.get('scale', 1.0)))
    room = ROOMS.get(o.get('room', 'living'), ROOMS['living'])
    items = [dict(i) for i in (o.get('items') or room['items'])] + [dict(i) for i in o.get('add', [])]
    cx, cy = o.get('center', [0.5, 0.74])
    Xc, Zc = R.floor(cx * W, max(cy * H, R.yh + 0.08 * H))
    rug = o.get('rug', room['rug'])
    if rug is not None and rug is not False and room['rug'] and isinstance(rug, dict): rug = {**room['rug'], **rug}
    elif rug is True or rug is None: rug = room['rug']
    out = []
    for n, it in enumerate(items):
        X, Z = Xc + float(it.get('X', 0)), max(0.8, Zc + float(it.get('Z', 0)))
        if o.get('fit', True):  # keep the whole piece inside the frame: pull it in towards the middle if it would be cut off
            half = R.cx / R.f * Z * 0.96 - 0.5 * max(sprite_for(it['item'], 0)['size_m'])
            X = max(-half, min(half, X)) if half > 0 else 0.0
        view = float(it.get('face', 0)) + math.degrees(math.atan2(X, Z))
        k = sprite_for(it['item'], view)
        x, y = R.P(X, Z); s = R.ppm(Z) / k['ppm']
        out.append({'n': n, 'item': it['item'], 'k': k, 'X': X, 'Z': Z, 'x': x, 'y': y, 's': s, 'w_px': k['size_m'][0] * R.ppm(Z),
                    'd_px': k['size_m'][1] * R.ppm(Z)})
    rq = None
    if rug:
        X, Z, w, d = Xc + float(rug.get('X', 0)), Zc + float(rug.get('Z', 0)), float(rug['w']), float(rug['d'])
        rq = {'look': rug.get('look', 'ivory'), 'w': w, 'd': d,
              'quad': [R.P(X - w / 2, Z + d / 2), R.P(X + w / 2, Z + d / 2), R.P(X + w / 2, max(0.6, Z - d / 2)), R.P(X - w / 2, max(0.6, Z - d / 2))]}
    return R, rq, out


def schedule(o, n_items, has_rug):
    """(launch, land) times, seconds from the effect's start: the rug first, then each piece in order."""
    gap, fly = float(o.get('gap', 0.38)), float(o.get('fly', 0.55))
    t = 0.0; rug = None
    if has_rug: rug = (0.0, 0.5); t = 0.35
    return rug, [(t + i * gap, t + i * gap + fly) for i in range(n_items)]


def sfx(d):
    """Sound events for a plan entry: a whoosh as each piece takes off, a thump (or a soft tap) as it lands."""
    o = {k: v for k, v in d.items() if k not in ('fx', 'start', 'end')}
    room = ROOMS.get(o.get('room', 'living'), ROOMS['living'])
    items = (o.get('items') or room['items']) + o.get('add', [])
    rug, sch = schedule(o, len(items), bool(o.get('rug', room['rug'])))
    t0 = float(d['start']); g = float(d.get('sfx_gain', 1.0)); ev = []
    if rug: ev.append((t0 + rug[0], 'paper', 0.5 * g))
    for it, (a, b) in zip(items, sch):
        ev.append((t0 + a, 'whoosh', 0.45 * g)); ev.append((t0 + b, 'thump', (0.9 if it['item'] in BIG else 0.5) * g))
    return ev


# ======================================================================
# floor tracking
# ======================================================================
def compute_track(src, t0, t1, horizon=0.45):
    """Per-frame homographies (normalised 0..1 coords) taking the floor in the frame at t0 to the frame at t; cached."""
    fr, fps, dur, sw, sh = fx.probe(src)
    aw = 540 if sw <= sh else int(round(540 * sw / sh / 2)) * 2; ah = int(round(aw * sh / sw / 2)) * 2
    st = os.stat(src)
    key = hashlib.sha1(json.dumps([os.path.abspath(src), st.st_size, int(st.st_mtime), round(t0, 3), round(t1, 3), round(horizon, 3), TRACK_VERSION]).encode()).hexdigest()[:16]
    os.makedirs(CACHE, exist_ok=True); path = os.path.join(CACHE, key + '.npy')
    if os.path.isfile(path): return path
    i0, i1 = int(round(t0 * fps)), int(round(t1 * fps)) + 1
    mask = np.zeros((ah, aw), np.uint8); mask[int((horizon + 0.03) * ah):int(ah * 0.98), int(aw * 0.02):int(aw * 0.98)] = 255
    Hs, prev, pts, anc, H = [], None, None, None, np.eye(3)
    feat = dict(maxCorners=600, qualityLevel=0.005, minDistance=7, blockSize=7)
    lk = dict(winSize=(21, 21), maxLevel=4, criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 30, 0.01))
    print(f'Tracking the floor {t0:.1f}-{t1:.1f}s...', flush=True)
    for i, rgb in enumerate(fx.read_frames(src, aw, ah, fr)):
        if i < i0: continue
        if i > i1: break
        g = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
        if prev is None:
            pts = cv2.goodFeaturesToTrack(g, mask=mask, **feat)
            pts = pts.reshape(-1, 2) if pts is not None else np.zeros((0, 2), np.float32); anc = pts.copy()
        elif len(pts):
            nx, s1, _ = cv2.calcOpticalFlowPyrLK(prev, g, pts.reshape(-1, 1, 2), None, **lk)
            bk, s2, _ = cv2.calcOpticalFlowPyrLK(g, prev, nx, None, **lk)
            ok = (s1.ravel() == 1) & (s2.ravel() == 1) & (np.linalg.norm(bk.reshape(-1, 2) - pts, axis=1) < 1.0)
            pts, anc = nx.reshape(-1, 2)[ok], anc[ok]
            if len(pts) >= 12:
                Hn, inl = cv2.findHomography(anc, pts, cv2.RANSAC, 2.0)
                if Hn is not None: H = Hn
            if len(pts) < 200:  # top up: new points in this frame, mapped back to the first frame
                m2 = mask.copy()
                for p in pts: cv2.circle(m2, (int(p[0]), int(p[1])), 9, 0, -1)
                new = cv2.goodFeaturesToTrack(g, mask=m2, **feat)
                if new is not None:
                    new = new.reshape(-1, 2); back = cv2.perspectiveTransform(new.reshape(-1, 1, 2), np.linalg.inv(H)).reshape(-1, 2)
                    pts, anc = np.vstack([pts, new]), np.vstack([anc, back])
        Hs.append(H.copy()); prev = g
    if not Hs: Hs = [np.eye(3)]
    # smooth: follow four floor points, average their paths over 5 frames, rebuild the homographies
    ref = np.float32([[0.2 * aw, (horizon + 0.15) * ah], [0.8 * aw, (horizon + 0.15) * ah], [0.9 * aw, 0.95 * ah], [0.1 * aw, 0.95 * ah]])
    tr = np.array([cv2.perspectiveTransform(ref.reshape(-1, 1, 2), h).reshape(-1, 2) for h in Hs])
    k = 2; sm = np.array([tr[max(0, j - k):j + k + 1].mean(0) for j in range(len(tr))])
    sm[0] = ref
    N = np.diag([1 / aw, 1 / ah, 1.0]); Ni = np.linalg.inv(N)
    out = np.array([N @ cv2.getPerspectiveTransform(ref, s.astype(np.float32)) @ Ni for s in sm], np.float64)
    np.save(path, out)
    mv = np.abs(tr[-1] - ref).max() / aw
    print(f'  floor tracked over {len(out)} frames (camera moved {mv * 100:.0f}% of the frame width)', flush=True)
    return path


def frame_h(e, c):
    """The homography (pixels) for this frame, or identity."""
    if 'H' not in e.state:
        p = e.o.get('track_file'); e.state['H'] = np.load(p) if p and os.path.isfile(p) else None
    Hs = e.state['H']
    if Hs is None: return np.eye(3)
    i = int(round(c.lt * c.fps)); h = Hs[max(0, min(len(Hs) - 1, i))]
    N = np.diag([1 / c.W, 1 / c.H, 1.0])
    return np.linalg.inv(N) @ h @ N


def tp(H, x, y):
    v = H @ np.array([x, y, 1.0]); return v[0] / v[2], v[1] / v[2]


def local_scale(H, x, y, r=20.0):
    a, b = tp(H, x - r, y), tp(H, x + r, y)
    return math.hypot(b[0] - a[0], b[1] - a[1]) / (2 * r)


# ======================================================================
# rugs (drawn here: a flat texture laid on the floor plane)
# ======================================================================
def rug_texture(look, w, d, ppm=220, seed=3):
    W_, H_ = int(w * ppm), int(d * ppm)
    rng = np.random.default_rng(seed)
    noise = cv2.GaussianBlur(rng.normal(0, 1, (H_, W_)).astype(np.float32), (0, 0), 1.2)
    fib = cv2.GaussianBlur(rng.normal(0, 1, (H_, W_)).astype(np.float32), (0, 0), 6)
    yy, xx = np.mgrid[0:H_, 0:W_].astype(np.float32)
    edge = np.minimum(np.minimum(xx, W_ - 1 - xx), np.minimum(yy, H_ - 1 - yy)) / ppm  # metres from the edge
    def band(a, b): return ((edge > a) & (edge < b)).astype(np.float32)
    if look == 'jute':
        base = np.float32([0.74, 0.62, 0.45]); img = np.ones((H_, W_, 3), np.float32) * base
        weave = 0.06 * np.sin(yy / ppm * 2 * math.pi * 55) * np.sin(xx / ppm * 2 * math.pi * 18)
        img *= (1 + weave + 0.05 * noise + 0.05 * fib)[..., None]
        img = img * (1 - 0.25 * band(0.0, 0.12)[..., None])
    elif look == 'charcoal':
        img = np.ones((H_, W_, 3), np.float32) * np.float32([0.21, 0.205, 0.2])
        img *= (1 + 0.06 * noise + 0.05 * fib)[..., None]
        img = img + (np.float32([0.86, 0.83, 0.77]) - img) * band(0.09, 0.105)[..., None]
    elif look == 'sage':
        img = np.ones((H_, W_, 3), np.float32) * np.float32([0.58, 0.62, 0.52])
        img *= (1 + 0.05 * noise + 0.05 * fib)[..., None]
        img = img + (np.float32([0.92, 0.9, 0.84]) - img) * band(0.07, 0.085)[..., None]
    else:  # ivory with a thin double charcoal border
        img = np.ones((H_, W_, 3), np.float32) * np.float32([0.90, 0.875, 0.83])
        img *= (1 + 0.035 * noise + 0.04 * fib)[..., None]
        ink = np.float32([0.25, 0.24, 0.23])
        for a, b in ((0.10, 0.115), (0.14, 0.148)): img = img + (ink - img) * band(a, b)[..., None]
    img = img * (1 - 0.18 * np.clip(1 - edge / 0.012, 0, 1))[..., None]  # a darker bound edge
    a = np.ones((H_, W_), np.float32)
    return np.dstack([np.clip(img, 0, 1), a])


# ======================================================================
# drawing helpers (premultiplied RGBA float32)
# ======================================================================
_spr = {}
def load_sprite(path):
    if path not in _spr:
        a = np.asarray(Image.open(path).convert('RGBA'), np.float32) / 255
        a[..., :3] *= a[..., 3:4]; _spr[path] = a
    return _spr[path]


def comp_pm(c, L, x0, y0, behind=False):
    """Composite premultiplied RGBA L with its top-left at (x0, y0)."""
    h, w = L.shape[:2]; X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(c.W, x0 + w), min(c.H, y0 + h)
    if X1 <= X0 or Y1 <= Y0: return
    L = L[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]; a = L[..., 3:4]; rgb = L[..., :3]
    if behind:
        m = c.m[Y0:Y1, X0:X1, None]; a = a * (1 - m); rgb = rgb * (1 - m)
    dst = c.img[Y0:Y1, X0:X1]; dst[:] = dst * (1 - a) + rgb


def warp_sprite(P, M, W, H, blur=None):
    """Warp a premultiplied sprite with the 2x3 affine M into the frame; returns (layer, x0, y0) cropped to its bbox."""
    h, w = P.shape[:2]
    cs = np.array([[0, 0, 1], [w, 0, 1], [w, h, 1], [0, h, 1]], np.float64) @ M.T
    pad = 2 + (int(blur[0]) if blur else 0)
    x0, y0 = int(max(0, cs[:, 0].min() - pad)), int(max(0, cs[:, 1].min() - pad))
    x1, y1 = int(min(W, cs[:, 0].max() + pad + 1)), int(min(H, cs[:, 1].max() + pad + 1))
    if x1 - x0 < 2 or y1 - y0 < 2: return None, 0, 0
    M2 = M.copy(); M2[0, 2] -= x0; M2[1, 2] -= y0
    L = cv2.warpAffine(P, M2, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    if blur and blur[0] >= 2:
        n = int(blur[0]) | 1; ker = np.zeros((n, n), np.float32); a = blur[1]
        cv2.line(ker, (int(n / 2 - math.cos(a) * n / 2), int(n / 2 - math.sin(a) * n / 2)), (int(n / 2 + math.cos(a) * n / 2), int(n / 2 + math.sin(a) * n / 2)), 1.0, 1)
        ker /= max(1e-6, ker.sum()); L = cv2.filter2D(L, -1, ker)
    return L, x0, y0


def affine(ax, ay, tx, ty, sx, sy, rot_deg):
    r = math.radians(rot_deg); c_, s_ = math.cos(r), math.sin(r)
    A = np.array([[c_ * sx, -s_ * sy], [s_ * sx, c_ * sy]])
    t = np.array([tx, ty]) - A @ np.array([ax, ay])
    return np.hstack([A, t[:, None]])


def shadow(c, x, y, w, h, alpha, color=(0.10, 0.08, 0.06)):
    if alpha <= 0.01 or w < 2: return
    pad = int(h * 1.2 + 6); x0, y0 = int(x - w / 2 - pad), int(y - h / 2 - pad)
    cw, ch = int(w + 2 * pad), int(h + 2 * pad)
    m = np.zeros((ch, cw), np.float32)
    cv2.ellipse(m, (cw // 2, ch // 2), (max(1, int(w / 2)), max(1, int(h / 2))), 0, 0, 360, 1.0, -1, cv2.LINE_AA)
    m = cv2.GaussianBlur(m, (0, 0), max(1.0, h * 0.35)) * alpha
    L = np.dstack([np.ones((ch, cw, 3), np.float32) * np.float32(color) * m[..., None], m])
    comp_pm(c, L, x0, y0)


def dust(c, x, y, w, k, seed):
    """A soft puff of dust spreading along the floor, k = 0..1 after landing."""
    if k >= 1: return
    rng = np.random.default_rng(seed); a = (1 - k) ** 1.6 * 0.5
    for j in range(14):
        ang = rng.uniform(0, 2 * math.pi); r0 = rng.uniform(0.35, 0.6) * w
        rr = r0 + (0.25 + 0.5 * rng.random()) * w * (1 - (1 - k) ** 2)
        px, py = x + math.cos(ang) * rr, y + math.sin(ang) * rr * 0.22 - k * w * 0.05 * rng.random()
        sz = w * (0.04 + 0.05 * k) * rng.uniform(0.7, 1.3)
        pad = int(sz * 2) + 2; m = np.zeros((2 * pad, 2 * pad), np.float32)
        cv2.circle(m, (pad, pad), max(1, int(sz)), 1.0, -1); m = cv2.GaussianBlur(m, (0, 0), max(1.0, sz * 0.6)) * a
        L = np.dstack([np.ones((2 * pad, 2 * pad, 3), np.float32) * np.float32([0.93, 0.91, 0.87]) * m[..., None], m])
        comp_pm(c, L, int(px - pad), int(py - pad))


# ======================================================================
# the effect
# ======================================================================
def _prep(c, e):
    o = e.o
    R, rug, items = layout(o, c.W, c.H)
    rug_s, sch = schedule(o, len(items), rug is not None)
    # light match: the floor's brightness and tint near the arrangement, measured on the first frame
    ys = int(clamp(np.mean([it['y'] for it in items]) if items else c.H * 0.75, 0, c.H - 1))
    patch = c.img[max(0, ys - int(c.H * 0.06)):ys + int(c.H * 0.06), int(c.W * 0.15):int(c.W * 0.85)].reshape(-1, 3)
    mean = patch.mean(0) if len(patch) else np.float32([0.6, 0.6, 0.6])
    gain = float(np.clip(mean.mean() / 0.55, 0.72, 1.12)); tint = np.clip(mean / max(1e-4, mean.mean()), 0.94, 1.06)
    sprites = []
    for it in items:
        P = load_sprite(it['k']['path']).copy(); P[..., :3] *= gain * tint
        sprites.append(P)
    rt = None
    if rug:
        rt = rug_texture(rug['look'], rug['w'], rug['d']); rt[..., :3] *= (0.6 + 0.4 * gain) * tint
    sides = {'left': 0, 'right': 1, 'top': 2}
    frm = o.get('from', 'mix')
    e.state.update(R=R, rug=rug, items=items, sch=sch, rug_s=rug_s, sprites=sprites, rt=rt, ready=True,
                   side=[sides[frm] if frm in sides else (0, 1, 2)[i % 3] for i in range(len(items))])


def draw_rug(c, e, H):
    rug, rt, (a, b) = e.state['rug'], e.state['rt'], e.state['rug_s']
    k = clamp((c.lt - a) / (b - a))
    if k <= 0: return
    ku = 1 - (1 - k) ** 3
    q = np.float32([tp(H, *p) for p in rug['quad']])           # far-left, far-right, near-right, near-left
    # unroll from the far edge towards the camera
    qn = q.copy(); qn[2] = q[1] + (q[2] - q[1]) * ku; qn[3] = q[0] + (q[3] - q[0]) * ku
    h_, w_ = rt.shape[:2]
    src = np.float32([[0, 0], [w_, 0], [w_, h_ * ku], [0, h_ * ku]])
    M = cv2.getPerspectiveTransform(src, qn)
    x0, y0 = int(max(0, qn[:, 0].min() - 2)), int(max(0, qn[:, 1].min() - 2)); x1, y1 = int(min(c.W, qn[:, 0].max() + 3)), int(min(c.H, qn[:, 1].max() + 3))
    if x1 - x0 < 2 or y1 - y0 < 2: return
    T = np.array([[1, 0, -x0], [0, 1, -y0], [0, 0, 1]], np.float64) @ M
    L = cv2.warpPerspective(rt, T, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    L[..., :3] *= L[..., 3:4]
    comp_pm(c, L, x0, y0, e.o.get('behind', False))
    if ku < 1:  # the roll itself: a soft cylinder along the leading edge
        p0, p1 = qn[3], qn[2]; th = max(2.0, np.linalg.norm(q[2] - q[3]) * 0.022 * (1 - ku) + 2)
        bx0, by0 = int(max(0, min(p0[0], p1[0]) - th * 2)), int(max(0, min(p0[1], p1[1]) - th * 3))
        bx1, by1 = int(min(c.W, max(p0[0], p1[0]) + th * 2)), int(min(c.H, max(p0[1], p1[1]) + th * 2))
        if bx1 > bx0 and by1 > by0:
            m = np.zeros((by1 - by0, bx1 - bx0), np.float32)
            cv2.line(m, (int(p0[0] - bx0), int(p0[1] - by0 - th / 2)), (int(p1[0] - bx0), int(p1[1] - by0 - th / 2)), 1.0, max(2, int(th)), cv2.LINE_AA)
            m = cv2.GaussianBlur(m, (0, 0), max(0.6, th * 0.15))[..., None]
            col = np.float32(rt[h_ // 2, w_ // 2, :3]) * 0.82  # the rolled-up rest of the rug, in its own colour
            d_ = c.img[by0:by1, bx0:bx1]; d_[:] = d_ * (1 - m) + col * m


@effect('sk-furnish', 'virtual staging: furniture flies into the empty room and lands on the tracked floor (room=living|bedroom|dining|office)')
def sk_furnish(c, e):
    if not e.state.get('ready'): _prep(c, e)
    S = e.state; H = frame_h(e, c) if e.o.get('track', True) else np.eye(3)
    if S['rug']: draw_rug(c, e, H)
    land_fx, fly = [], []
    for i, (it, (a, b)) in enumerate(zip(S['items'], S['sch'])):
        if c.lt < a: continue
        x, y = tp(H, it['x'], it['y']); ls = local_scale(H, it['x'], it['y'])
        k = clamp((c.lt - a) / (b - a))
        (fly if k < 1 else land_fx).append((i, it, k, x, y, ls, a, b))
    # shadows under everything that has landed (and growing under what is about to)
    for i, it, k, x, y, ls, a, b in land_fx + fly:
        al = 0.5 * k ** 2.5
        shadow(c, x, y + it['d_px'] * ls * 0.04, it['w_px'] * ls * 1.04, max(3, it['d_px'] * ls * 0.42), al * 0.55)
        shadow(c, x, y + it['d_px'] * ls * 0.08, it['w_px'] * ls * 0.86, max(2, it['d_px'] * ls * 0.16), al)
    shake = [0.0, 0.0]
    for i, it, k, x, y, ls, a, b in sorted(land_fx, key=lambda r: -r[1]['Z']):
        tau = c.lt - b; sq = 0.0
        if tau < 0.32: sq = math.sin(math.pi * tau / 0.32) * (1 - tau / 0.32) * 0.09
        k_ = it['k']; s = it['s'] * ls
        M = affine(k_['anchor'][0], k_['anchor'][1], x, y, s * (1 + sq * 0.6), s * (1 - sq), 0)
        L, x0, y0 = warp_sprite(S['sprites'][i], M, c.W, c.H)
        if L is not None: comp_pm(c, L, x0, y0, e.o.get('behind', False))
        if e.o.get('dust', True) and tau < 0.6: dust(c, x, y, it['w_px'] * ls, tau / 0.6, 31 + i)
        if e.o.get('shake', True) and it['item'] in BIG and tau < 0.18:
            amp = c.H * 0.006 * (1 - tau / 0.18); shake[0] += amp * math.sin(tau * 90); shake[1] += amp * math.cos(tau * 70)
    for i, it, k, x, y, ls, a, b in fly:  # in the air: on top of everything, on an arc, with motion blur
        side = S['side'][i]
        def pos(kk):
            u = 1 - (1 - kk) ** 2.2 if side != 2 else kk ** 1.7
            if side == 0: p0 = (-0.45 * c.W, y - 0.42 * c.H)
            elif side == 1: p0 = (1.45 * c.W, y - 0.42 * c.H)
            else: p0 = (x + (0.08 if i % 2 else -0.08) * c.W, -0.45 * c.H)
            ctl = ((p0[0] + x) / 2, min(p0[1], y) - 0.12 * c.H)
            return ((1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * ctl[0] + u * u * x, (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * ctl[1] + u * u * y)
        px, py = pos(k); qx, qy = pos(max(0.0, k - 1 / (c.fps * (b - a))))
        vx, vy = px - qx, py - qy; sp = math.hypot(vx, vy)
        grow = 1 + 0.35 * (1 - k) ** 1.5; rot = (1 - k) ** 2 * (14 if side == 0 else -14 if side == 1 else (8 if i % 2 else -8))
        k_ = it['k']; s = it['s'] * ls * grow
        M = affine(k_['anchor'][0], k_['anchor'][1], px, py, s, s, rot)
        L, x0, y0 = warp_sprite(S['sprites'][i], M, c.W, c.H, blur=(min(sp * 0.9, c.H * 0.05), math.atan2(vy, vx)))
        if L is not None: comp_pm(c, L, x0, y0)
    if shake[0] or shake[1]:
        Ms = np.float32([[1, 0, shake[0]], [0, 1, shake[1]]])
        c.img = cv2.warpAffine(c.img, Ms, (c.W, c.H), borderMode=cv2.BORDER_REFLECT)


# ======================================================================
# a check picture: horizon, a 1 m floor grid and the pieces' footprints on the first frame
# ======================================================================
def grid_preview(frame_rgb, o):
    Hh, Ww = frame_rgb.shape[:2]
    R, rug, items = layout(o, Ww, Hh)
    img = frame_rgb.copy()
    ov = img.copy()
    cv2.line(ov, (0, int(R.yh)), (Ww, int(R.yh)), (255, 90, 30), 3)
    for X in np.arange(-6, 6.01, 1.0):
        pts = [R.P(X, Z) for Z in np.arange(0.8, 14, 0.2)]
        cv2.polylines(ov, [np.int32(pts)], False, (255, 255, 255), 1, cv2.LINE_AA)
    for Z in np.arange(1, 14, 1.0):
        a, b = R.P(-8, Z), R.P(8, Z); cv2.line(ov, (int(a[0]), int(a[1])), (int(b[0]), int(b[1])), (255, 255, 255), 1, cv2.LINE_AA)
    if rug: cv2.polylines(ov, [np.int32(rug['quad'])], True, (255, 200, 0), 3, cv2.LINE_AA)
    for it in items:
        w, d = it['k']['size_m']; X, Z = it['X'], it['Z']
        q = [R.P(X - w / 2, Z + d / 2), R.P(X + w / 2, Z + d / 2), R.P(X + w / 2, Z - d / 2), R.P(X - w / 2, Z - d / 2)]
        cv2.polylines(ov, [np.int32(q)], True, (40, 255, 120), 3, cv2.LINE_AA)
        cv2.putText(ov, it['item'], (int(it['x']) - 40, int(it['y']) + 6), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (40, 255, 120), 2, cv2.LINE_AA)
    return cv2.addWeighted(ov, 0.85, img, 0.15, 0)
