#!/usr/bin/env python3
"""Make a sample empty/staged photo pair for the staging walkthrough: a simple empty living room drawn in perspective,
and the same room staged with the furniture kit (rug, wall art, sofa, coffee table, armchair, lamp, plant).

  sample_pair.py OUT_DIR   -> OUT_DIR/empty.jpg, OUT_DIR/staged.jpg (1536x1024, like a listing photo)
"""
import json, os, sys

import numpy as np
import cv2
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = [os.environ.get('FURNITURE_KIT', ''), os.path.join(HERE, '..', '..', '..', 'brand', 'furniture'), os.path.expanduser('~/.claude/brand/furniture')]
W, H = 1536, 1024


def kit_dir():
    for d in KIT:
        if d and os.path.isfile(os.path.join(d, 'kit.json')): return d
    sys.exit('No furniture kit found (brand/furniture in the repository, or ~/.claude/brand/furniture).')


def empty_room(seed=1):
    rng = np.random.default_rng(seed)
    img = np.zeros((H, W, 3), np.float32)
    hz = int(0.5 * H)                       # eye level
    # back wall and the floor line, side walls in perspective
    bw0, bw1, fl = int(0.16 * W), int(0.84 * W), int(0.64 * H)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    img[:] = np.float32([0.86, 0.84, 0.80]) * (0.94 + 0.06 * (yy / H))[..., None]
    left = np.float32([[0, 0], [bw0, int(0.08 * H)], [bw0, fl], [0, H]]); right = np.float32([[W, 0], [bw1, int(0.08 * H)], [bw1, fl], [W, H]])
    for q, shade in ((left, 0.88), (right, 0.93)):
        m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [q.astype(np.int32)], 1); img[m > 0] *= shade
    # wood floor: planks converging to the vanishing point
    floor = np.float32([[bw0, fl], [bw1, fl], [W, H], [0, H]])
    m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [floor.astype(np.int32)], 1)
    wood = np.float32([0.62, 0.47, 0.33]) * (0.9 + 0.1 * cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 3))[..., None]
    img[m > 0] = wood[m > 0]
    vp = (W / 2, hz)
    for k in np.linspace(-1.6, 1.6, 22):
        x_bot = W / 2 + k * W * 0.75; t = (fl - vp[1]) / (H - vp[1]); x_top = vp[0] + (x_bot - vp[0]) * t
        cv2.line(img, (int(x_top), fl), (int(x_bot), H), (0.45, 0.33, 0.23), 2, cv2.LINE_AA)
    # baseboard, a window with daylight, a door on the right wall
    cv2.line(img, (bw0, fl), (bw1, fl), (0.97, 0.96, 0.94), 6)
    cv2.rectangle(img, (int(0.60 * W), int(0.16 * H)), (int(0.78 * W), int(0.50 * H)), (0.95, 0.97, 1.0), -1)
    cv2.rectangle(img, (int(0.60 * W), int(0.16 * H)), (int(0.78 * W), int(0.50 * H)), (0.98, 0.98, 0.97), 10)
    cv2.line(img, (int(0.69 * W), int(0.16 * H)), (int(0.69 * W), int(0.50 * H)), (0.98, 0.98, 0.97), 6)
    door = np.int32([[int(0.89 * W), int(0.18 * H)], [int(0.97 * W), int(0.12 * H)], [int(0.97 * W), int(0.80 * H)], [int(0.89 * W), int(0.70 * H)]])
    cv2.fillPoly(img, [door], (0.80, 0.78, 0.74))
    img += rng.normal(0, 0.008, img.shape).astype(np.float32)
    return np.clip(img, 0, 1)


def paste(img, path, anchor, ppm_kit, x, y, ppm):
    """Paste a kit render with its floor anchor at (x, y), sized for `ppm` pixels per metre, with a contact shadow."""
    im = Image.open(path).convert('RGBA'); s = ppm / ppm_kit
    im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
    a = np.asarray(im, np.float32) / 255
    x0, y0 = int(x - anchor[0] * s), int(y - anchor[1] * s)
    h, w = a.shape[:2]
    sh = np.zeros((H, W), np.float32)
    cv2.ellipse(sh, (int(x), int(y - 4)), (int(w * 0.48), max(4, int(h * 0.07))), 0, 0, 360, 1.0, -1)
    sh = cv2.GaussianBlur(sh, (0, 0), max(2, h * 0.04)) * 0.45
    img *= (1 - sh)[..., None]
    X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    s_ = a[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]
    reg = img[Y0:Y1, X0:X1]; reg[:] = reg * (1 - s_[..., 3:4]) + s_[..., :3] * s_[..., 3:4]


def staged_room(empty):
    sys.path.insert(0, os.path.join(HERE, '..', 'scripts'))
    os.environ.setdefault('EFFECTS_DIR', os.path.join(HERE, '..', '..', 'effects'))
    sys.path.insert(0, os.path.join(os.environ['EFFECTS_DIR'], 'scripts'))
    import furnish
    img = empty.copy()
    d = kit_dir(); k = json.load(open(os.path.join(d, 'kit.json')))
    # wall art: a framed abstract print above the sofa
    x0, y0, x1, y1 = int(0.26 * W), int(0.22 * H), int(0.46 * W), int(0.43 * H)
    cv2.rectangle(img, (x0 + 6, y0 + 8), (x1 + 6, y1 + 8), (0.62, 0.60, 0.57), -1)
    cv2.rectangle(img, (x0, y0), (x1, y1), (0.12, 0.11, 0.10), -1)
    cv2.rectangle(img, (x0 + 14, y0 + 14), (x1 - 14, y1 - 14), (0.96, 0.94, 0.90), -1)
    cv2.circle(img, (int((x0 + x1) / 2 - 30), int((y0 + y1) / 2)), 52, (0.85, 0.45, 0.25), -1, cv2.LINE_AA)
    cv2.rectangle(img, (int((x0 + x1) / 2), y0 + 40), (x1 - 40, y1 - 40), (0.20, 0.35, 0.45), -1)
    # rug: a perspective quad on the floor
    rt = furnish.rug_texture('ivory', 2.6, 1.8); h_, w_ = rt.shape[:2]
    quad = np.float32([[0.30 * W, 0.70 * H], [0.70 * W, 0.70 * H], [0.80 * W, 0.93 * H], [0.20 * W, 0.93 * H]])
    M = cv2.getPerspectiveTransform(np.float32([[0, 0], [w_, 0], [w_, h_], [0, h_]]), quad)
    L = cv2.warpPerspective(rt, M, (W, H)); a = L[..., 3:4]
    img = img * (1 - a) + L[..., :3] * a
    # furniture, far to near
    def put(name, x, y, ppm):
        v = k[name]; paste(img, os.path.join(d, v['file']), v['anchor'], v['ppm'], x, y, ppm)
    put('floor_lamp_0', 0.22 * W, 0.70 * H, 300)
    put('sofa_0', 0.50 * W, 0.72 * H, 300)
    put('plant_0', 0.79 * W, 0.73 * H, 310)
    put('armchair_+60', 0.20 * W, 0.90 * H, 380)
    put('coffee_table_0', 0.52 * W, 0.86 * H, 360)
    # AI staging tools nudge the exposure a little
    return np.clip(img * np.float32([1.02, 1.01, 0.99]) + 0.005, 0, 1)


def main(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    e = empty_room(); s = staged_room(e)
    for name, im in (('empty.jpg', e), ('staged.jpg', s)):
        cv2.imwrite(os.path.join(out_dir, name), cv2.cvtColor((im * 255 + 0.5).astype(np.uint8), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 88])
    return os.path.join(out_dir, 'empty.jpg'), os.path.join(out_dir, 'staged.jpg')


if __name__ == '__main__':
    print(*main(sys.argv[1] if len(sys.argv) > 1 else 'walkthrough-sample'))
