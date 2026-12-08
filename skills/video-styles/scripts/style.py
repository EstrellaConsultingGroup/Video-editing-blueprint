#!/usr/bin/env python3
"""Creator-style edits for talking-head videos, built on top of the `effects` skill.

  style.py list                                   the styles (yours too, from ~/.claude/brand/video-styles.json)
  style.py graphic list|new <name>|test <name> [--vars '{}'] [--over my.mp4]   your graphics library
  style.py measure ref.mp4 [--against mine.mp4]   pace, grade and colours of a reference; a starting recipe for yours
  style.py prep  in.mp4 [--jumpcut]               transcribe (and optionally cut the pauses) -> in_cut.mp4
  style.py plan  <style> in.mp4 [options]         write an editable plan: in_<style>.json
  style.py render plan.json in.mp4 out.mp4        render (adds sound effects unless --no-sfx)
  style.py render plan.json in.mp4 check.png --still 3.2,8.5     quick check frames

Run it with the effects skill's Python: ~/.claude/skills/effects/.venv/bin/python
"""
import argparse, hashlib, json, math, os, random, re, shutil, subprocess, sys, tempfile, wave

import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
FXDIR = os.environ.get('EFFECTS_DIR', os.path.expanduser('~/.claude/skills/effects'))
sys.path.insert(0, os.path.join(FXDIR, 'scripts'))
import fx  # noqa: E402
from fx import (effect, clamp, ease_out, ease_inout, ease_back, font, text_img, fit_text, rrect, shadowed,  # noqa: E402
                to_np, comp, place, face_cam, cached, heart, hand_path, arrow_pts, arrow_head, above_head)

fx.CARD_FX = tuple(fx.CARD_FX) + ('sk-photo', 'sk-cutaway')
import furnish  # noqa: E402  (registers sk-furnish: furniture flying into an empty room)
STYLES_JSON = os.path.join(os.path.dirname(HERE), 'styles.json')
CUSTOM_JSON = os.path.expanduser('~/.claude/brand/video-styles.json')   # the user's own styles (e.g. learned from a reference)


def all_styles():
    S = json.load(open(STYLES_JSON))
    if os.path.exists(CUSTOM_JSON):
        for k, v in json.load(open(CUSTOM_JSON)).items(): S[k] = {**v, 'custom': True}
    return S


def hexcol(v):
    """'#rrggbb' or '#rrggbbaa' or a list -> tuple (keeps alpha when given)."""
    if isinstance(v, (list, tuple)): return tuple(int(x) for x in v)
    if isinstance(v, str) and v.startswith('#') and len(v) in (7, 9): return tuple(int(v[i:i + 2], 16) for i in range(1, len(v), 2))
    return v


def cap_cfg(base, over):
    out = dict(base)
    for k, v in (over or {}).items(): out[k] = hexcol(v) if k in ('fill', 'hl', 'box', 'stroke_fill', 'outline', 'tape_color') else v
    return out
FONTS_DIR = os.path.join(os.path.dirname(HERE), 'fonts')  # OFL fonts from blotato/contentskills themes
for _k, (_f, _w) in {'comic': ('Bangers-Regular.ttf', None), 'comicb': ('ComicNeue-Bold.ttf', None), 'chalk': ('Caveat-Variable.ttf', (700,)),
                     'bebas': ('BebasNeue-Regular.ttf', None), 'elite': ('SpecialElite-Regular.ttf', None), 'spray': ('RubikSprayPaint-Regular.ttf', None),
                     'stencil': ('BlackOpsOne-Regular.ttf', None), 'oldstd': ('OldStandardTT-Bold.ttf', None), 'orbit': ('Orbitron-Variable.ttf', (800,)),
                     'techmono': ('ShareTechMono-Regular.ttf', None), 'tight': ('InterTight-Variable.ttf', (800,)), 'tightl': ('InterTight-Variable.ttf', (480,)), 'brush': ('KaushanScript-Regular.ttf', None)}.items():
    if os.path.exists(os.path.join(FONTS_DIR, _f)):
        fx.FONT[_k] = os.path.join(FONTS_DIR, _f)
        if _w: fx.WGHT[_k] = _w


# ======================================================================
# small helpers
# ======================================================================
def col(v, default=(255, 255, 255)):
    return fx.rgb(v, default)


def fade_io(c, e, t_in=0.15, t_out=0.15):
    return clamp(c.lt / t_in if t_in else 1) * clamp((e.d - c.lt) / t_out if t_out else 1)


def load_words(path):
    if not path or not os.path.exists(path): return []
    return normalize_words(json.load(open(path)))


def stickerize(im, border=10, color=(255, 255, 255), shadow=True):
    """White die-cut sticker border + soft shadow around any RGBA image."""
    b = max(2, int(border)); pad = b + 2
    base = Image.new('RGBA', (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0)); base.alpha_composite(im, (pad, pad))
    a = base.split()[3]
    k = 2 * b + 1
    grown = a.filter(ImageFilter.MaxFilter(k if k <= 41 else 41))
    if k > 41: grown = grown.filter(ImageFilter.MaxFilter(min(41, k - 40) | 1))
    out = Image.new('RGBA', base.size, color + (0,)); out.putalpha(grown)
    out.alpha_composite(base)
    return shadowed(out, blur=max(4, b), dy=max(3, b // 2), alpha=110) if shadow else out


def torn_mask(w, h, inset, jag, seed=1, outer=False):
    """L mask, 255 inside a rectangle whose edges are torn (jagged)."""
    rnd = random.Random(seed); pts = []
    x0, y0, x1, y1 = inset[0], inset[1], w - inset[2], h - inset[3]
    step = max(6, int(jag * 1.3))
    def j(): return rnd.uniform(-jag, jag)
    for x in range(int(x0), int(x1), step): pts.append((x, y0 + j()))
    for y in range(int(y0), int(y1), step): pts.append((x1 + j(), y))
    for x in range(int(x1), int(x0), -step): pts.append((x, y1 + j()))
    for y in range(int(y1), int(y0), -step): pts.append((x0 + j(), y))
    m = Image.new('L', (w, h), 0); ImageDraw.Draw(m).polygon(pts, fill=255)
    return m


def paper_tex(w, h, base=(242, 234, 218), seed=3, amount=10):
    rng = np.random.default_rng(seed)
    n = rng.normal(0, 1, (h // 4 + 1, w // 4 + 1)).astype(np.float32)
    n = cv2.resize(cv2.GaussianBlur(n, (0, 0), 1.2), (w, h))
    fine = rng.normal(0, 0.5, (h, w)).astype(np.float32)
    arr = np.clip(np.float32(base)[None, None] + (n * amount + fine * amount * 0.4)[..., None], 0, 255).astype(np.uint8)
    return Image.fromarray(arr, 'RGB').convert('RGBA')


def tape_strip(w, h, color=(236, 226, 196), alpha=210, seed=0):
    rnd = random.Random(seed)
    im = Image.new('RGBA', (int(w), int(h)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    pts = []
    for y in np.linspace(0, h, 7): pts.append((rnd.uniform(0, w * 0.04), y))
    for y in np.linspace(h, 0, 7): pts.append((w - rnd.uniform(0, w * 0.04), y))
    d.polygon(pts, fill=color + (alpha,))
    return im


def cover(im, w, h):
    im = im.convert('RGB'); s = max(w / im.width, h / im.height)
    im = im.resize((max(w, int(im.width * s + 0.5)), max(h, int(im.height * s + 0.5))), Image.LANCZOS)
    l, t = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((l, t, l + w, t + h))


def polaroid(im, w, caption=None, tape=False, seed=0):
    pw = int(w); bw = int(pw * 0.06); ph = int(pw * 1.05); inner = pw - 2 * bw
    photo = cover(im, inner, int(inner * 1.0))
    card = Image.new('RGBA', (pw, ph + int(pw * 0.14)), (250, 248, 243, 255))
    card.paste(photo, (bw, bw))
    if caption:
        t = fit_text(caption, inner * 0.92, 'hand', int(pw * 0.11), fill=(40, 40, 46))
        card.alpha_composite(t, ((pw - t.width) // 2, bw + inner + int(pw * 0.01)))
    if tape:
        tp = tape_strip(pw * 0.42, pw * 0.11, seed=seed).rotate(random.Random(seed).uniform(-8, 8), Image.BICUBIC, expand=True)
        big = Image.new('RGBA', (card.width, card.height + tp.height // 2), (0, 0, 0, 0)); big.alpha_composite(card, (0, tp.height // 2))
        big.alpha_composite(tp, ((card.width - tp.width) // 2, 0)); card = big
    return shadowed(card, blur=max(6, pw // 25), dy=pw // 30, alpha=130)


# ======================================================================
# colour grades + film finish
# ======================================================================
GRADES = {
    # sat, contrast, lift, crush, warm, shadow tint, highlight tint
    'retro':     dict(sat=0.72, con=0.92, lift=0.07, crush=0.04, warm=1.0, sh=(0.02, 0.0, -0.03), hi=(0.05, 0.02, -0.04), halation=0.35),
    'film-warm': dict(sat=0.88, con=1.10, lift=0.03, crush=0.0, warm=0.7, sh=(-0.01, 0.015, 0.03), hi=(0.04, 0.015, -0.03), halation=0.18),
    'editorial': dict(sat=0.78, con=1.04, lift=0.035, crush=0.02, warm=0.45, sh=(0.0, 0.0, 0.0), hi=(0.03, 0.02, 0.0)),
    'tech':      dict(sat=0.92, con=1.10, lift=0.0, crush=0.0, warm=-0.6, sh=(-0.02, 0.02, 0.05), hi=(0.0, 0.01, 0.02)),
    'ugc':       dict(sat=1.05, con=1.02, lift=0.0, crush=0.0, warm=0.1, sh=(0, 0, 0), hi=(0, 0, 0)),
    'punchy':    dict(sat=1.18, con=1.12, lift=0.0, crush=0.0, warm=0.2, sh=(0, 0, 0.01), hi=(0.01, 0.0, -0.01)),
    'clean':     dict(sat=1.06, con=1.05, lift=0.0, crush=0.0, warm=0.15, sh=(0, 0, 0), hi=(0, 0, 0)),
    'paper':     dict(sat=0.9, con=1.0, lift=0.04, crush=0.0, warm=0.55, sh=(0.01, 0.0, -0.01), hi=(0.03, 0.02, -0.02)),
    'mono':      dict(sat=0.0, con=1.2, lift=0.02, crush=0.0, warm=0.0, sh=(0, 0, 0), hi=(0, 0, 0)),
    # looks rebuilt from the blotato/contentskills themes
    'comic':     dict(sat=1.35, con=1.22, lift=0.0, crush=0.03, warm=0.15, sh=(0, 0, 0.02), hi=(0.02, 0.01, -0.02)),
    'chalk':     dict(sat=0.9, con=1.04, lift=0.02, crush=0.0, warm=0.1, sh=(-0.02, 0.025, 0.0), hi=(0.01, 0.01, -0.01)),
    'grunge':    dict(sat=0.55, con=1.32, lift=0.0, crush=0.05, warm=0.25, sh=(0.01, 0.0, -0.01), hi=(0.03, 0.02, -0.01)),
    'horror':    dict(sat=0.35, con=1.18, lift=0.0, crush=0.07, warm=-0.7, sh=(-0.02, 0.02, 0.035), hi=(0.0, 0.01, 0.01)),
    'archive':   dict(sat=0.0, con=1.28, lift=0.05, crush=0.02, warm=0.0, sh=(0, 0, 0.01), hi=(0.02, 0.015, 0.0)),
    'scifi':     dict(sat=0.85, con=1.16, lift=0.0, crush=0.03, warm=-1.0, sh=(-0.03, 0.03, 0.06), hi=(0.0, 0.02, 0.03)),
    'glass':     dict(sat=1.05, con=1.06, lift=0.02, crush=0.0, warm=-0.15, sh=(0, 0, 0.01), hi=(0.01, 0.01, 0.01)),
    'fashion':   dict(sat=0.82, con=1.14, lift=0.0, crush=0.02, warm=0.05, sh=(0, 0, 0), hi=(0.01, 0.01, 0.0)),
    'airy':      dict(sat=0.95, con=0.93, lift=0.06, crush=0.0, warm=0.35, sh=(0.0, 0.02, 0.0), hi=(0.03, 0.025, 0.0)),
    'minimal':   dict(sat=0.88, con=1.08, lift=0.0, crush=0.04, warm=0.0, sh=(0, 0, 0), hi=(0, 0, 0)),
}
LUMA = np.float32([0.299, 0.587, 0.114])


def apply_grade(img, p, amount=1.0):
    src = img
    lum = img @ LUMA
    o = lum[..., None] + (img - lum[..., None]) * p['sat']
    o = 0.5 + (o - 0.5) * p['con']
    w = p['warm']
    if w: o = o * np.float32([1 + 0.06 * w, 1 + 0.01 * w, 1 - 0.07 * w])
    l2 = np.clip(lum, 0, 1)[..., None]
    o = o + (1 - l2) ** 2 * np.float32(p['sh']) + l2 ** 2 * np.float32(p['hi'])
    if p['lift'] or p['crush']: o = p['lift'] + o * (1 - p['lift'] - p['crush'])
    if p.get('expo'): o = o * (1 + p['expo'])  # exposure: brighter (+) or darker (-)
    if p.get('halation'):
        H, W = img.shape[:2]
        small = cv2.resize(src, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
        hl = np.clip(small.max(axis=2) - 0.72, 0, 1) * 3.5
        hl = cv2.GaussianBlur(hl, (0, 0), 6)
        hl = cv2.resize(hl, (W, H))[..., None]
        o = o + hl * np.float32([0.55, 0.18, 0.06]) * p['halation']
    o = np.clip(o, 0, 1)
    if amount < 1: o = src + (o - src) * amount
    return o


@effect('sk-grade', 'a colour grade for the whole clip (look=retro, film-warm, editorial, tech, ugc, punchy, clean, paper, mono, comic, chalk, grunge, horror, archive, scifi, glass, fashion, airy, minimal)')
def sk_grade(c, e):
    p = GRADES.get(e.o.get('look', 'clean'), GRADES['clean'])
    if e.o.get('params'): p = {**p, **e.o['params']}  # a custom grade, e.g. measured from a reference video
    c.img = apply_grade(c.img, p, float(e.o.get('amount', 1.0)) * clamp(c.lt / 0.2 if e.start > 0.05 else 1))


@effect('sk-finish', 'film finish: grain, vignette, light leaks, dust, scanlines')
def sk_finish(c, e):
    o = e.o; W, H = c.W, c.H
    vg = float(o.get('vignette', 0))
    if vg: fx.vignette(c, vg)
    leak = float(o.get('leak', 0))
    if leak:
        sw, sh = W // 6, H // 6
        yy, xx = np.mgrid[0:sh, 0:sw].astype(np.float32)
        t = c.t
        cx = sw * (0.15 + 0.7 * (0.5 + 0.5 * math.sin(t * 0.37))); cy = sh * (0.1 + 0.25 * (0.5 + 0.5 * math.sin(t * 0.23 + 1)))
        r = sw * 0.9
        g = np.exp(-(((xx - cx) / r) ** 2 + ((yy - cy) / (r * 1.2)) ** 2)) * (0.6 + 0.4 * math.sin(t * 0.9) ** 2)
        g = cv2.resize(g, (W, H))[..., None] * leak
        lc = np.float32(col(o.get('leak_color'), (255, 140, 60))) / 255
        c.img = 1 - (1 - c.img) * (1 - g * lc)
    ht = float(o.get('halftone', 0))
    if ht:  # comic Ben-Day dots in the shadows
        k = ('ht', W, H)
        if k not in e.state:
            sp = W / 95; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); u, v = (xx + yy) * 0.7071 / sp, (xx - yy) * 0.7071 / sp
            e.state[k] = (0.5 + 0.5 * np.cos(2 * np.pi * u) * np.cos(2 * np.pi * v)).astype(np.float32)
        lum = c.img @ LUMA
        c.img *= (1 - ht * np.clip((e.state[k] - lum * 1.25) * 3, 0, 1))[..., None]
    fl = float(o.get('flicker', 0))
    if fl:  # a failing lamp: random dips in brightness
        rnd = random.Random(int(c.t * c.fps) // 2)
        if rnd.random() < 0.14: c.img *= 1 - fl * rnd.uniform(0.3, 1.0)
    if o.get('scan'):
        k = ('scan', W, H)
        if k not in e.state:
            s = np.ones((H, 1, 1), np.float32); s[::3] = 0.86; e.state[k] = s
        c.img = c.img * e.state[k]
    gr = float(o.get('grain', 0))
    if gr:
        k = ('grain', W, H)
        if k not in e.state:
            rng = np.random.default_rng(7)
            tiles = []
            for _ in range(6):
                n = rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32)
                tiles.append(cv2.resize(n, (W, H), interpolation=cv2.INTER_LINEAR))
            e.state[k] = tiles
        tiles = e.state[k]; n = tiles[int(c.t * c.fps) % len(tiles)]
        lum = (c.img @ LUMA)[..., None]
        c.img = c.img + (n[..., None] * gr * (0.55 + 0.9 * lum * (1 - lum)))
    if o.get('dust'):
        rnd = random.Random(int(c.t * c.fps))
        if rnd.random() < 0.35:
            for _ in range(rnd.randint(1, 3)):
                x, y, r = rnd.randint(0, W - 1), rnd.randint(0, H - 1), rnd.uniform(1.0, 3.2) * W / 1080
                v = rnd.choice((0.95, 0.08))
                cv2.circle(c.img, (x, y), max(1, int(r)), (v, v, v), -1, lineType=cv2.LINE_AA)
            if rnd.random() < 0.25:
                x = rnd.randint(0, W - 1); cv2.line(c.img, (x, 0), (x + rnd.randint(-8, 8), H), (0.9, 0.9, 0.85), 1, cv2.LINE_AA)
    np.clip(c.img, 0, 1, out=c.img)


# ======================================================================
# camera
# ======================================================================
@effect('sk-punch', 'camera move on the face: snap punch-in (mode=snap) or slow push (mode=smooth)')
def sk_punch(c, e):
    z = float(e.o.get('zoom', 1.15)); mode = e.o.get('mode', 'snap'); z0 = float(e.o.get('from', 1.0))
    if mode == 'snap': k = ease_out(c.lt / 0.07)
    elif mode == 'out': k = 1 - ease_inout(c.lt / e.d)
    else: k = ease_inout(c.lt / e.d)
    face_cam(c, z0 + (z - z0) * k, float(e.o.get('head', 0.40)))


@effect('sk-whip', 'a whip transition: the frame streaks with motion blur and punches in, peaking at the cut (direction=v|h, strength)')
def sk_whip(c, e):
    k = 1 - abs(c.lt / e.d * 2 - 1)  # 0 -> 1 at the cut -> 0
    k = k ** 1.5 * float(e.o.get('strength', 1.0))
    if k < 0.03: return
    n = max(3, int(c.H * 0.09 * k)) | 1; ker = np.zeros((n, n), np.float32)
    if e.o.get('direction', 'v') == 'h': ker[n // 2, :] = 1.0 / n
    else: ker[:, n // 2] = 1.0 / n
    z = 1 + 0.12 * k; M = cv2.getRotationMatrix2D((c.W / 2, c.H / 2), 0, z)
    img = cv2.warpAffine(c.img, M, (c.W, c.H), borderMode=cv2.BORDER_REFLECT)
    c.img = cv2.filter2D(img, -1, ker, borderType=cv2.BORDER_REFLECT)
    c.img = c.img + (1 - c.img) * 0.12 * k  # a touch of exposure on the streak


@effect('sk-flash', 'a quick flash of light (color, strength)')
def sk_flash(c, e):
    a = (1 - clamp(c.lt / e.d)) ** 2 * float(e.o.get('strength', 0.8))
    cc = np.float32(col(e.o.get('color'), (255, 250, 240))) / 255
    c.img = c.img * (1 - a) + cc * a


# ======================================================================
# captions
# ======================================================================
CAP = {
    # kind, size (x W), fill, hl, stroke(x size), upper, box, line gap
    'pop':     dict(kind='anton', size=0.105, fill=(255, 255, 255), hl=(255, 214, 10), stroke=0.09, upper=True, words=3, grow=1.12, shadow=6),
    'clean':   dict(scrim=0.42, kind='montb', size=0.068, fill=(255, 255, 255), hl=(255, 255, 255), stroke=0.0, upper=False, words=4, grow=1.08, shadow=10, dim=0.62),
    'box':     dict(kind='uib', size=0.056, fill=(18, 18, 20), hl=(18, 18, 20), stroke=0, upper=False, words=7, box=(255, 255, 255, 255), shadow=0, sentence=True),
    'type':    dict(scrim=0.42, kind='mono', size=0.058, fill=(250, 240, 220), hl=(250, 240, 220), stroke=0, upper=False, words=6, shadow=8, type=True),
    'serif':   dict(scrim=0.42, kind='didonei', size=0.075, fill=(250, 246, 238), hl=(255, 214, 160), stroke=0, upper=False, words=5, shadow=10, lower=True),
    'hand':    dict(kind='hand', size=0.068, fill=(28, 28, 32), hl=(205, 40, 56), stroke=0, upper=False, words=4, tape=True, shadow=0),
    'sticker': dict(kind='bold', size=0.078, fill=(255, 255, 255), hl=(255, 226, 60), stroke=0.16, stroke_fill=(255, 64, 129), upper=True, words=3, grow=1.15, shadow=6, tilt=True),
    'mono':    dict(kind='mono', size=0.052, fill=(235, 240, 245), hl=(80, 220, 255), stroke=0, upper=False, words=5, box=(14, 16, 20, 225), shadow=0),
    # styles rebuilt from the blotato/contentskills themes
    'comic':   dict(kind='comicb', size=0.062, fill=(22, 18, 28), hl=(226, 36, 44), stroke=0, upper=True, words=4, box=(255, 246, 205, 255), outline=(22, 18, 28), hard=True, radius=0.12, shadow=0, grow=1.08),
    'chalk':   dict(kind='chalk', size=0.09, fill=(245, 242, 230), hl=(247, 217, 91), stroke=0, upper=False, words=4, box=(31, 58, 48, 235), shadow=0, grow=1.06),
    'grunge':  dict(kind='anton', size=0.09, fill=(11, 10, 9), hl=(242, 68, 15), stroke=0, upper=True, words=3, tape=True, tape_color=(236, 230, 216), shadow=0, tilt=True),
    'horror':  dict(scrim=0.5, kind='bebas', size=0.078, fill=(233, 230, 223), hl=(224, 85, 107), stroke=0, upper=True, words=4, shadow=10),
    'archive': dict(kind='bebas', size=0.076, fill=(245, 242, 235), hl=(232, 190, 110), stroke=0, upper=True, words=5, box=(11, 16, 23, 235), radius=0.06, shadow=0),
    'hud':     dict(kind='techmono', size=0.056, fill=(233, 252, 255), hl=(62, 240, 255), stroke=0, upper=True, words=4, box=(4, 7, 12, 210), outline=(62, 240, 255), radius=0.1, shadow=0),
    'glass':   dict(kind='tight', size=0.064, fill=(10, 15, 28), hl=(61, 123, 255), stroke=0, upper=False, words=4, box=(255, 255, 255, 150), frost=True, radius=0.5, shadow=0),
    'fashion': dict(kind='montb', size=0.105, fill=(255, 255, 255), hl=(255, 255, 255), stroke=0, upper=True, words=1, one=True, shadow=8),
    'lifestyle': dict(kind='tight', size=0.068, fill=(43, 34, 28), hl=(216, 105, 74), stroke=0, upper=False, words=4, box=(245, 248, 233, 240), radius=0.6, shadow=6),
    'minimal': dict(scrim=0.35, kind='tightl', size=0.058, fill=(205, 205, 208), hl=(255, 255, 255), stroke=0, upper=False, words=7, reveal=True, shadow=8, sentence=True),
    'ransom':  dict(kind='bold', size=0.072, fill=(0, 0, 0), hl=(0, 0, 0), words=3, upper=True, ransom=True),
}


def groups_from_words(words, maxw, sentence=False, max_chars=26):
    gs, cur = [], []
    for i, w in enumerate(words):
        if cur:
            gap = w['s'] - cur[-1]['e']; end_p = re.search(r'[.!?]$', cur[-1]['w'])
            full = len(cur) >= maxw or sum(len(x['w']) + 1 for x in cur) + len(w['w']) > max_chars
            if gap > 0.45 or (end_p and not sentence) or (end_p and sentence) or full or re.search(r',$', cur[-1]['w']):
                gs.append(cur); cur = []
        cur.append(w)
    if cur: gs.append(cur)
    return gs


def clean_word(s, upper, lower=False, keep_punct=False):
    s = s.strip()
    if not keep_punct: s = re.sub(r'^[\"“(]+|[\"”),.;:!?]+$', '', s) or s
    if upper: return s.upper()
    if lower and not re.match(r"^I(['’][a-z]+)?$", s): return s.lower()
    return s


def render_caption(tokens, cfg, W, nchars=None):
    """tokens: list of (text, state) state: 0 future, 1 active, 2 spoken. Returns RGBA."""
    S = int(W * cfg['size'] * cfg.get('scale', 1.0)); kind = cfg['kind']
    f = font(kind, S); space = f.getlength(' ')
    maxw = W * 0.84
    em_i = cfg.get('_em_i')  # the punchline word: its own line, in its own font (caption_cfg em_kind / em_scale / em_fill)
    kinds = [cfg['em_kind'] if i == em_i else kind for i in range(len(tokens))]
    sizes = [int(S * (cfg.get('em_scale', 1.9) if i == em_i else (cfg.get('grow', 1) if st == 1 else 1))) for i, (_, st) in enumerate(tokens)]
    widths = [font(k, sz).getlength(t) for (t, _), sz, k in zip(tokens, sizes, kinds)]
    lines, cur, cw = [], [], 0
    for i, wd in enumerate(widths):
        if cur and (cw + space + wd > maxw or i == em_i): lines.append(cur); cur, cw = [], 0
        cw += (space if cur else 0) + wd; cur.append(i)
    if cur: lines.append(cur)
    stroke = int(S * cfg.get('stroke', 0)); asc, desc = f.getmetrics()
    lh = int((asc + desc) * 1.02) + 2 * stroke + (int(S * 0.36) if cfg.get('box') or cfg.get('tape') else 0)
    lhs = [lh if em_i not in ln else int(sum(font(kinds[em_i], sizes[em_i]).getmetrics()) * 0.92) for ln in lines]
    pad = int(S * 0.5) + stroke
    lw = [sum(widths[i] for i in ln) + space * (len(ln) - 1) for ln in lines]
    im = Image.new('RGBA', (int(max(lw) + 2 * pad), int(sum(lhs) + 2 * pad)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    shown = nchars if nchars is not None else 10 ** 9
    for li, ln in enumerate(lines):
        x = (im.width - lw[li]) / 2; y = pad + sum(lhs[:li])
        if cfg.get('box') or cfg.get('tape'):
            bx0, by0, bx1, by1 = x - S * 0.32, y, x + lw[li] + S * 0.32, y + lh - S * 0.06
            if cfg.get('tape'):
                tp = tape_strip(bx1 - bx0, by1 - by0, color=tuple(cfg.get('tape_color', (255, 226, 77))), alpha=235, seed=li + len(tokens))
                im.alpha_composite(tp, (int(bx0), int(by0)))
            else:
                r = int(S * cfg.get('radius', 0.28)); r = min(r, int((by1 - by0) / 2))
                if cfg.get('hard'): d.rounded_rectangle([bx0 + S * 0.1, by0 + S * 0.12, bx1 + S * 0.1, by1 + S * 0.12], r, fill=tuple(cfg.get('outline', (0, 0, 0))) + (255,))
                d.rounded_rectangle([bx0, by0, bx1, by1], r, fill=tuple(cfg['box']),
                                    outline=tuple(cfg['outline']) + (255,) if cfg.get('outline') else None, width=max(2, int(S * 0.07)) if cfg.get('outline') else 0)
        ty = y + (lh - (asc + desc)) / 2
        for i in ln:
            t, st = tokens[i]; sz = sizes[i]; ff = font(kinds[i], sz)
            if shown <= 0: break
            if st == 0 and cfg.get('reveal'): x += widths[i] + space; continue
            if len(t) > shown: t = t[:shown]
            shown -= len(t) + 1
            fill = cfg['hl'] if st == 1 else cfg['fill']
            if i == em_i: fill = tuple(cfg.get('em_fill', fill))
            if st == 0 and cfg.get('dim'): fill = tuple(int(v * cfg['dim']) for v in fill)
            yo = ty - (sz - S) * 0.8 if i != em_i else y - sz * 0.06
            d.text((x, yo), t, font=ff, fill=tuple(fill) + (255,), stroke_width=int(sz * cfg.get('stroke', 0)),
                   stroke_fill=tuple(cfg.get('stroke_fill', (0, 0, 0))) + (255,))
            if cfg.get('type') and shown <= 0:
                cx = x + ff.getlength(t) + S * 0.08
                d.rectangle([cx, ty + S * 0.12, cx + S * 0.5, ty + asc + desc * 0.3], fill=tuple(cfg['fill']) + (220,))
            x += widths[i] + space
    if cfg.get('glow'):  # neon edge: a coloured halo hugging the letters (caption_cfg glow, glow_size)
        g_ = tuple(hexcol(cfg['glow'])[:3]) if isinstance(cfg['glow'], str) else tuple(cfg['glow'][:3]); r_ = max(2, int(S * cfg.get('glow_size', 0.22)))
        a_ = im.split()[3]; pad_ = r_ * 2
        big = Image.new('L', (im.width + 2 * pad_, im.height + 2 * pad_), 0); big.paste(a_, (pad_, pad_))
        halo = big.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(r_ * 0.45))
        halo2 = big.filter(ImageFilter.GaussianBlur(r_))
        al_ = Image.fromarray(np.clip(np.asarray(halo, np.float32) * 1.6 + np.asarray(halo2, np.float32) * 0.9, 0, 255).astype(np.uint8))
        out_ = Image.new('RGBA', big.size, g_ + (0,)); out_.putalpha(al_); out_.alpha_composite(im, (pad_, pad_)); im = out_
    if cfg.get('shadow'): im = shadowed(im, blur=int(cfg['shadow'] * W / 1080), dy=int(cfg['shadow'] * 0.6 * W / 1080), alpha=150)
    return im


RANSOM_TILES = [((243, 234, 218), (43, 33, 24)), ((43, 33, 24), (243, 234, 218)), ((242, 69, 45), (255, 255, 255)), ((255, 214, 10), (22, 18, 28)),
                ((250, 250, 250), (242, 69, 45)), ((143, 182, 220), (22, 18, 28))]
RANSOM_FONTS = ['anton', 'bold', 'didoneb', 'mono', 'comic', 'stencil', 'bebas']


def render_ransom(tokens, W, size=0.072, maxw=0.84):
    """Collage captions: every word cut from a different magazine (its own paper tile, font and tilt)."""
    S = int(W * size); tiles = []
    for i, (t, st) in enumerate(tokens):
        h = sum(map(ord, t)) + i
        bg, fg = RANSOM_TILES[h % len(RANSOM_TILES)]; kind = RANSOM_FONTS[(h // 3) % len(RANSOM_FONTS)]
        if kind not in fx.FONT: kind = 'anton'
        sz = int(S * (1.12 if st == 1 else 1.0))
        ti = text_img(t, sz, kind, fill=fg)
        tile = Image.new('RGBA', (ti.width + int(sz * 0.2), ti.height + int(sz * 0.1)), bg + (255,))
        tile.putalpha(torn_mask(tile.width, tile.height, (2, 2, 2, 2), max(2, sz * 0.04), seed=h))
        tile.alpha_composite(ti, (int(sz * 0.1), int(sz * 0.05)))
        tiles.append(tile.rotate(((h % 9) - 4) * 1.4, Image.BICUBIC, expand=True))
    lines, cur, cw, gap = [], [], 0, int(S * 0.08)
    for tl in tiles:
        if cur and cw + gap + tl.width > W * maxw: lines.append(cur); cur, cw = [], 0
        cw += (gap if cur else 0) + tl.width; cur.append(tl)
    if cur: lines.append(cur)
    lw = [sum(t.width for t in ln) + gap * (len(ln) - 1) for ln in lines]; lh = [max(t.height for t in ln) for ln in lines]
    im = Image.new('RGBA', (max(lw) + 8, sum(lh) + 8), (0, 0, 0, 0)); y = 4
    for ln, w_, h_ in zip(lines, lw, lh):
        x = (im.width - w_) // 2
        for t in ln: im.alpha_composite(t, (x, y + (h_ - t.height) // 2)); x += t.width + gap
        y += h_
    return shadowed(im, blur=max(4, S // 10), dy=max(3, S // 14), alpha=140)


def frost(c, im, cx, cy, sigma=0.022, lift=0.0):
    """Frosted glass: blur the picture under the opaque part of `im` (placed centred on cx, cy)."""
    a = np.asarray(im.split()[3], np.float32) / 255
    h, w = a.shape; x0, y0 = int(cx - w / 2), int(cy - h / 2)
    X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(c.W, x0 + w), min(c.H, y0 + h)
    if X1 <= X0 or Y1 <= Y0: return
    reg = c.img[Y0:Y1, X0:X1]; m = (a[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0] > 0.2).astype(np.float32)[..., None]
    b = cv2.GaussianBlur(reg, (0, 0), c.W * sigma)
    if lift: b = b + (1 - b) * lift
    c.img[Y0:Y1, X0:X1] = reg * (1 - m) + b * m


@effect('sk-captions', 'burned-in captions synced to your words (style=pop, clean, box, type, serif, hand, sticker, mono, comic, chalk, grunge, horror, archive, hud, glass, fashion, lifestyle, minimal, ransom; hide=[[t0,t1],...])')
def sk_captions(c, e):
    if getattr(c, 'caption_hold', False) or any(a <= c.t < b for a, b in CAPTION_BLOCKS): return  # a graphic is using the caption space
    cfg = cached(e, 'cfg', lambda: {**cap_cfg(CAP.get(e.o.get('style', 'pop'), CAP['pop']), e.o.get('cfg')), **({'hl': col(e.o['color'])} if e.o.get('color') else {}),
                                     **({'scale': float(e.o['scale'])} if e.o.get('scale') else {})})
    def mk():
        ws = [w for w in load_words(e.o.get('words')) if w['e'] > e.start and w['s'] < e.end]
        gs = groups_from_words(ws, int(e.o.get('max_words', cfg['words'])), cfg.get('sentence', False))
        out = []
        for gi, g in enumerate(gs):
            nxt = gs[gi + 1][0]['s'] if gi + 1 < len(gs) else 1e9
            out.append((g[0]['s'] - 0.04, min(nxt - 0.02, g[-1]['e'] + 0.6), g))
        return out
    gs = cached(e, 'groups', mk); t = c.t
    if any(float(h0) <= t < float(h1) for h0, h1 in e.o.get('hide', [])): return
    gi = next((i for i, (a, b, _) in enumerate(gs) if a <= t < b), None)
    if gi is None: return
    a, b, g = gs[gi]
    act = max([j for j, w in enumerate(g) if w['s'] <= t] or [0])
    upper, lower = cfg.get('upper'), cfg.get('lower')
    words = [clean_word(w['w'], upper, lower, keep_punct=cfg.get('type') or cfg.get('sentence')) for w in g]
    if cfg.get('title'): words = [x[:1].upper() + x[1:] for x in words]
    if cfg.get('ransom'):
        im = cached(e, (gi, act), lambda: render_ransom([(x, 1 if j == act else 2) for j, x in enumerate(words) if j <= act], c.W, cfg['size'] * cfg.get('scale', 1)))
    elif cfg.get('one'):  # one word at a time, letters coming out of a soft blur
        w = g[act]; cw = words[act]; p = clamp((t - w['s']) / 0.22); n = max(1, int(math.ceil(len(cw) * p))); bl = int((1 - p) * 4)
        def mk1():
            im1 = render_caption([(cw, 1)], cfg, c.W, nchars=n)
            return im1.filter(ImageFilter.GaussianBlur(bl * c.W / 540)) if bl else im1
        im = cached(e, (gi, act, n, bl), mk1)
    elif cfg.get('type'):
        done = sum(len(x) + 1 for x in words[:act]); cw = words[act]; w = g[act]
        frac = clamp((t - w['s']) / max(0.08, (w['e'] - w['s']) * 0.7))
        n = done + int(math.ceil(len(cw) * frac))
        key = (gi, 'n', n)
        im = cached(e, key, lambda: render_caption([(x, 2) for x in words], cfg, c.W, nchars=n))
    else:
        key = (gi, act); cf = cfg
        if cfg.get('em_kind'):  # the last word of a line that ends a sentence or clause, or before a pause, is the punchline
            nxt = gs[gi + 1][2][0]['s'] if gi + 1 < len(gs) else 1e9; raw = g[-1]['w'].strip()
            if re.search(r'[.,!?]$', raw) or nxt - g[-1]['e'] > 0.35:
                cf = {**cfg, '_em_i': len(g) - 1}; words = words[:-1] + [clean_word(raw, upper, lower, keep_punct=True)]
        im = cached(e, key, lambda: render_caption([(x, 1 if j == act else (2 if j < act else 0)) for j, x in enumerate(words)], cf, c.W))
    pos = e.o.get('pos', 'low')
    y = {'low': 0.74, 'mid': 0.6, 'top': 0.2, 'lower': 0.8}.get(pos, 0.74) * c.H if not isinstance(pos, (int, float)) else float(pos) * c.H
    if pos in ('low', 'mid', 'lower'): y = clamp(max(y, c.fy + c.fw * 1.25 + im.height / 2), c.H * 0.5, c.H * 0.86 - im.height / 2 + im.height * 0.3)
    k = ease_back((t - a) / 0.16) if cfg.get('grow') or cfg.get('tilt') else ease_out((t - a) / 0.12)
    sc = 0.82 + 0.18 * k if cfg.get('grow') or cfg.get('tilt') else 1.0
    rot = (((gi * 37) % 7) - 3) * 1.2 if cfg.get('tilt') or cfg.get('tape') else 0
    al = clamp((t - a) / 0.08) * clamp((b - t) / 0.08)
    if cfg.get('scrim'):
        hh = int(c.H * 0.2); y0 = int(y - hh / 2); prof = cached(e, ('scrim', hh), lambda: (np.sin(np.linspace(0, math.pi, hh)) ** 1.5).astype(np.float32))
        a0, a1 = max(0, y0), min(c.H, y0 + hh)
        if a1 > a0: c.img[a0:a1] *= (1 - prof[a0 - y0:a1 - y0] * cfg['scrim'] * clamp((t - a) / 0.15 + 0.6))[:, None, None]
    if cfg.get('frost') and al > 0.5: frost(c, im, c.W / 2, y, lift=0.12)
    place(c, im, c.W / 2, y + (1 - k) * c.H * 0.012 * (0 if sc != 1 else 1), sc, rot, al, guard=True)
    # sticky one-time evals in e.state can grow large in long videos: drop old groups
    if len(e.state) > 400:
        for kk in [kk for kk in e.state if isinstance(kk, tuple) and kk and isinstance(kk[0], int) and kk[0] < gi - 1]: del e.state[kk]


@effect('sk-hook', 'big hook text at the top of the frame for the first seconds (text, style=box|pop|serif)')
def sk_hook(c, e):
    st = e.o.get('style', 'box')
    cfg = dict(CAP.get(st, CAP['box'])); cfg['size'] = cfg['size'] * float(e.o.get('scale', 1.15)); cfg['upper'] = cfg.get('upper', False)
    txt = e.o.get('text', 'Watch this')
    im = cached(e, 'im', lambda: render_caption([(w.upper() if cfg.get('upper') else w, 2) for w in txt.split()], cfg, c.W))
    k = ease_back(c.lt / 0.25); al = fade_io(c, e, 0.12, 0.2)
    room = (c.fy - c.fw * 0.95) - c.H * 0.05          # space between the top of the frame and the top of the head
    sc = clamp(room / im.height, 0.55, 1.0) if room > 0 else 0.55
    y = c.H * 0.05 + im.height * sc / 2 if 'y' not in e.o else float(e.o['y']) * c.H
    place(c, im, c.W / 2, y, sc * (0.85 + 0.15 * k), 0, al)


# ======================================================================
# stickers, photos, cutaways
# ======================================================================
def star_pts(cx, cy, r1, r2, n=5, rot=-90):
    pts = []
    for i in range(n * 2):
        r = r1 if i % 2 == 0 else r2; a = math.radians(rot + i * 180 / n)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def make_sticker(kind, S, color, text=None, seed=0):
    S = int(S); im = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); C = tuple(color) + (255,)
    if kind == 'star': d.polygon(star_pts(S / 2, S / 2 + S * 0.04, S * 0.48, S * 0.21), fill=C)
    elif kind == 'sparkle':
        d.polygon(star_pts(S / 2, S / 2, S * 0.48, S * 0.11, 4, -90), fill=C)
        d.polygon(star_pts(S * 0.82, S * 0.2, S * 0.15, S * 0.04, 4, -90), fill=C)
    elif kind == 'heart': im = heart(S, tuple(color))
    elif kind == 'smiley':
        d.ellipse([S * 0.04, S * 0.04, S * 0.96, S * 0.96], fill=C)
        ink = (30, 30, 30, 255)
        d.ellipse([S * 0.32, S * 0.3, S * 0.42, S * 0.46], fill=ink); d.ellipse([S * 0.58, S * 0.3, S * 0.68, S * 0.46], fill=ink)
        d.arc([S * 0.26, S * 0.3, S * 0.74, S * 0.76], 20, 160, fill=ink, width=max(3, S // 16))
    elif kind == 'burst':
        d.polygon(star_pts(S / 2, S / 2, S * 0.5, S * 0.38, 14, 0), fill=C)
        if text:
            t = fit_text(text.upper(), S * 0.62, 'bold', int(S * 0.3), fill=(255, 255, 255), stroke=max(2, S // 40), stroke_fill=(20, 20, 20))
            im.alpha_composite(t, ((S - t.width) // 2, (S - t.height) // 2))
    elif kind == 'arrow':
        pts = arrow_pts(S * 0.1, S * 0.2, S * 0.85, S * 0.75, 0.35)
        hand_path(d, pts, C, max(4, S // 14), 1.0); arrow_head(d, pts, C, max(4, S // 14), S * 0.2)
        return im
    elif kind == 'label':
        t = text_img((text or 'NEW').upper(), int(S * 0.24), 'bold', fill=(255, 255, 255))
        im = Image.new('RGBA', (t.width + S // 6, t.height + S // 12), (0, 0, 0, 0))
        ImageDraw.Draw(im).rounded_rectangle([0, 0, im.width - 1, im.height - 1], im.height // 2, fill=C)
        im.alpha_composite(t, (S // 12, S // 24))
    elif kind == 'doodle-star':
        pts = star_pts(S / 2, S / 2, S * 0.45, S * 0.2) ; pts.append(pts[0])
        d.line(pts, fill=C, width=max(4, S // 16), joint='curve'); return im
    elif kind == 'doodle-circle':
        rnd = random.Random(seed); pts = []
        for a in np.linspace(0, 2 * math.pi * 1.12, 60):
            r = S * (0.42 + rnd.uniform(-0.015, 0.015)); pts.append((S / 2 + r * math.cos(a), S / 2 + r * 0.8 * math.sin(a)))
        d.line(pts, fill=C, width=max(4, S // 18), joint='curve'); return im
    return stickerize(im, max(4, S // 16))


STICKER_COLORS = [(255, 196, 0), (255, 64, 129), (64, 196, 255), (120, 220, 110), (255, 120, 50), (170, 110, 255)]


@effect('sk-sticker', 'a die-cut sticker pops in beside your head (kind=star, sparkle, heart, smiley, burst, arrow, label, doodle-star, doodle-circle)')
def sk_sticker(c, e):
    kind = e.o.get('kind', 'star'); S = c.W * float(e.o.get('size', 0.2))
    clr = col(e.o.get('color'), STICKER_COLORS[hash(kind) % len(STICKER_COLORS)])
    im = cached(e, 'im', lambda: make_sticker(kind, S, clr, e.o.get('text'), int(e.start * 10)))
    x, y, sgn, sc = beside_head(c, e, im.width, im.height)
    if 'y' not in e.o: y = c.fy - c.fw * float(e.o.get('dy', 0.55))
    k = ease_back(c.lt / 0.25); wob = math.sin(c.lt * 6) * 4 * (1 - clamp(c.lt / 1.2))
    rot = float(e.o.get('rot', 12 * sgn)) + wob
    place(c, im, x, y, max(0.01, sc * k), rot, fade_io(c, e, 0.02, 0.15), guard=True)


@effect('sk-photo', 'a polaroid of your photo pops into the frame (images, index, caption, side, tape)')
def sk_photo(c, e):
    i = int(e.o.get('index', 0)); W = c.W
    def mk():
        src = e.cards[i % len(e.cards)] if e.cards else Image.new('RGB', (400, 400), (200, 200, 200))
        return polaroid(src, W * float(e.o.get('size', 0.32)), e.o.get('caption'), bool(e.o.get('tape', False)), seed=i)
    im = cached(e, 'im', mk)
    side = e.o.get('side', 'right'); sgn = 1 if side == 'right' else -1
    if 'x' in e.o: x = float(e.o['x']) * c.W
    else:
        x = c.fx + sgn * (c.fw * 0.75 + im.width * 0.5)
        x = clamp(x, im.width * 0.38, c.W - im.width * 0.38)
    y = float(e.o['y']) * c.H if 'y' in e.o else c.fy - c.fw * (0.35 + 0.25 * ((i % 3) - 1))
    rot = float(e.o.get('rot', -sgn * (6 + (i * 5) % 7)))
    k = ease_back(c.lt / 0.3)
    yo = (1 - ease_out(c.lt / 0.3)) * c.H * 0.08
    place(c, im, x, y + yo, 0.6 + 0.4 * k, rot + (1 - k) * 10 * sgn, fade_io(c, e, 0.05, 0.15), behind=bool(e.o.get('behind', False)),
          guard=not e.o.get('behind', False))


@effect('sk-cutaway', 'a full-screen cutaway to one of your images or clips (mode=full, torn, polaroid)')
def sk_cutaway(c, e):
    i = int(e.o.get('index', 0)); mode = e.o.get('mode', 'full'); W, H = c.W, c.H
    src = e.cards[i % len(e.cards)] if e.cards else None
    if src is None: return
    if mode == 'full':
        base = cached(e, 'full', lambda: np.asarray(cover(src, int(W * 1.1), int(H * 1.1)), np.float32) / 255)
        z = 1.0 + 0.08 * (c.lt / e.d)
        hh, ww = base.shape[:2]; cw, ch = ww / z / 1.1 * 1.0, hh / z / 1.1 * 1.0
        x0, y0 = (ww - cw) / 2, (hh - ch) / 2
        M = np.float32([[W / cw, 0, -x0 * W / cw], [0, H / ch, -y0 * H / ch]])
        im = cv2.warpAffine(base, M, (W, H), flags=cv2.INTER_LINEAR)
        a = clamp(c.lt / 0.04) * clamp((e.d - c.lt) / 0.04)
        c.img = c.img * (1 - a) + im * a
        if e.o.get('grade'): c.img = apply_grade(c.img, GRADES.get(e.o['grade'], GRADES['film-warm']))
    else:
        def mk():
            if mode == 'polaroid': return polaroid(src, W * 0.78, e.o.get('caption'), True, seed=i)
            w, h = int(W * 0.86), int(W * 0.86 * 1.2)
            ph = cover(src, w, h).convert('RGBA')
            pad = int(W * 0.03); card = paper_tex(w + 2 * pad, h + 2 * pad, (248, 244, 236), seed=i)
            card.putalpha(torn_mask(card.width, card.height, (0, 0, 0, 0), W * 0.008, seed=i + 5))
            card.alpha_composite(ph, (pad, pad))
            return shadowed(card, blur=14, dy=10, alpha=140)
        im = cached(e, 'card', mk)
        k = ease_back(c.lt / 0.28)
        place(c, im, W / 2, H * 0.45 + (1 - ease_out(c.lt / 0.28)) * H * 0.2, 0.7 + 0.3 * k, float(e.o.get('rot', -3 if i % 2 else 3)),
              fade_io(c, e, 0.05, 0.1))


# ======================================================================
# motion type, notifications, callouts, wipes
# ======================================================================
def kinetic_letters(c, e, txt, clr, kind, mode):
    S = int(c.W * float(e.o.get('size', 0.3))); f = font(kind, S)
    if f.getlength(txt) > c.W * 0.84: S = int(S * c.W * 0.84 / f.getlength(txt)); f = font(kind, S)
    n = len(txt); order = list(range(n))
    if mode == 'random': random.Random(sum(map(ord, txt))).shuffle(order)
    m = int(clamp(c.lt / max(0.05, 0.045 * n)) * n + 0.999)
    vis = frozenset(order[:m])
    def mk():
        sp = S * float(e.o.get('tracking', 0.06)); w = sum(f.getlength(ch) for ch in txt) + sp * (n - 1)
        bb = f.getbbox('A'); im = Image.new('RGBA', (int(w + S * 0.4), int(bb[3] + S * 0.3)), (0, 0, 0, 0)); d = ImageDraw.Draw(im); x = S * 0.2
        for i, ch in enumerate(txt):
            if i in vis: d.text((x, S * 0.1), ch, font=f, fill=clr + (255,))
            x += f.getlength(ch) + sp
        return shadowed(im, max(4, S // 14), max(2, S // 24), 140)
    im = cached(e, ('L', vis), mk)
    out = clamp((c.lt - (e.d - 0.3)) / 0.3)
    if out > 0: im = im.resize((im.width, int(im.height * (1 + 2.5 * out ** 2))), Image.BILINEAR)
    pos = e.o.get('pos', 'behind')
    y = above_head(c, im.height) if pos == 'behind' else (c.H * 0.72 if pos == 'low' else c.H * 0.5)
    if 'y' in e.o: y = float(e.o['y']) * c.H
    y = max(y, c.H * SAFE_TOP + im.height / 2)
    place(c, im, c.W / 2, y, 1, 0, clamp(c.lt / 0.05) * (1 - out), behind=pos == 'behind', guard=pos != 'behind')


@effect('sk-kinetic', 'one big word slams in (behind you by default) with a motion blur (text, color, pos=behind|front|low, y=0-1, font, size, stroke=colour, reveal=stagger|random)')
def sk_kinetic(c, e):
    txt = str(e.o.get('text', 'WOW')).upper(); clr = col(e.o.get('color'), (250, 244, 230))
    kind = e.o.get('font', 'anton')
    stroke = e.o.get('stroke'); rv = e.o.get('reveal')
    if rv:  # letters switch on one by one (stagger) or in random order, then leave as vertical streaks
        return kinetic_letters(c, e, txt, clr, kind, rv)
    im = cached(e, 'im', lambda: fit_text(txt, c.W * 0.84, kind, int(c.W * float(e.o.get('size', 0.42))), fill=clr, shadow=10,
                                          **({'stroke': max(2, int(c.W * 0.008)), 'stroke_fill': col(stroke)} if stroke else {})))
    p = ease_out(c.lt / 0.2); s = 1.55 - 0.55 * p + 0.04 * (c.lt / e.d)
    pos = e.o.get('pos', 'behind')
    y = above_head(c, im.height) if pos == 'behind' else (c.H * 0.72 if pos == 'low' else c.H * 0.5)
    if 'y' in e.o: y = float(e.o['y']) * c.H
    y = max(y, c.H * SAFE_TOP + im.height * s / 2)  # keep the word under the app's top bar
    al = fade_io(c, e, 0.06, 0.15)
    behind = pos == 'behind'
    if p < 1:
        for j, extra in enumerate((0.18, 0.09)):
            place(c, im, c.W / 2, y, s + extra * (1 - p), 0, al * 0.25 * (1 - p), behind=behind, guard=not behind)
    place(c, im, c.W / 2, y, s, 0, al, behind=behind, guard=not behind)


NOTIF_COLORS = [(52, 199, 89), (10, 132, 255), (255, 149, 0), (255, 59, 48), (175, 82, 222), (90, 200, 250)]


def notif_card(W, app, title, body, color, theme='light'):
    w = int(W * 0.88); S = W / 1080; pad = int(34 * S); icon = int(84 * S)
    dark = theme == 'dark'
    bg = (36, 36, 40, 238) if dark else (250, 250, 252, 240); ink = (245, 245, 247) if dark else (20, 20, 22); sub = (160, 160, 168) if dark else (110, 110, 118)
    fb = font('uib', int(38 * S)); fr = font('uim', int(36 * S)); fs = font('uim', int(28 * S))
    # wrap body to two lines
    words, lines, cur = body.split(), [], ''
    maxw = w - pad * 3 - icon
    for wd in words:
        t = (cur + ' ' + wd).strip()
        if fr.getlength(t) > maxw and cur: lines.append(cur); cur = wd
        else: cur = t
    if cur: lines.append(cur)
    if len(lines) > 2: lines = lines[:2]; lines[1] = lines[1].rstrip('.,') + '…'
    h = int(pad * 2 + 34 * S + 46 * S + 44 * S * len(lines))
    im = rrect(w, h, int(44 * S), bg); d = ImageDraw.Draw(im)
    ix, iy = pad, (h - icon) // 2
    d.rounded_rectangle([ix, iy, ix + icon, iy + icon], int(icon * 0.24), fill=tuple(color) + (255,))
    letter = text_img(app[:1].upper(), int(icon * 0.5), 'uib', fill=(255, 255, 255))
    im.alpha_composite(letter, (ix + (icon - letter.width) // 2, iy + (icon - letter.height) // 2))
    tx = ix + icon + pad
    d.text((tx, pad), app.upper(), font=fs, fill=sub + (255,))
    d.text((w - pad - fs.getlength('now'), pad), 'now', font=fs, fill=sub + (255,))
    d.text((tx, pad + 40 * S), title, font=fb, fill=ink + (255,))
    for li, ln in enumerate(lines): d.text((tx, pad + 88 * S + li * 44 * S), ln, font=fr, fill=ink + (255,))
    return shadowed(im, blur=int(22 * S), dy=int(14 * S), alpha=120)


@effect('sk-notify', 'notification cards drop in and stack up under your chin, physically bouncing (items: [{at, app, title, body}])')
def sk_notify(c, e):
    items = e.o.get('items') or [{'at': 0, 'app': 'Messages', 'title': 'New message', 'body': e.o.get('text', 'You have to see this')}]
    keep = int(e.o.get('keep', 2)); theme = e.o.get('theme', 'light')
    vis = [(j, it) for j, it in enumerate(items) if float(it.get('at', 0)) <= c.lt]
    if not vis: return
    cards = {j: cached(e, ('n', j), lambda j=j, it=it: notif_card(c.W, it.get('app', 'Messages'), it.get('title', ''), it.get('body', ''),
                                                                   NOTIF_COLORS[j % len(NOTIF_COLORS)], theme)) for j, it in vis}
    al_all = clamp((e.d - c.lt) / 0.2)
    pos = e.o.get('pos', 'chin')
    y0 = (float(e.o['y']) * c.H) if 'y' in e.o else (clamp(c.fy + c.fw * 0.95, c.H * 0.45, c.H * 0.62) if pos == 'chin' else c.H * 0.06)
    step = lambda j: cards[j].height * 0.80
    for j, it in vis:
        at = float(it.get('at', 0)); age = c.lt - at
        # pushed down by every newer card, each push eased in over 0.35s
        off = sum(step(k) * ease_out((c.lt - float(items[k].get('at', 0))) / 0.35) for k, _ in vis if k > j)
        rank = sum(1 for k, _ in vis if k > j)
        fade_old = 1.0 if rank < keep else clamp(1 - (c.lt - float(items[[k for k, _ in vis if k > j][keep - 1]].get('at', 0))) / 0.25)
        if fade_old <= 0: continue
        k = ease_back(age / 0.38)
        drop = (1 - k) * -c.H * 0.12
        rot = (1 - ease_out(age / 0.5)) * (-6 if j % 2 else 6) + math.sin(age * 14) * 1.5 * (1 - clamp(age / 0.6))
        im = cards[j]
        place(c, im, c.W / 2, y0 + im.height / 2 + off + drop, 1.0 - 0.03 * min(rank, 2), rot, al_all * clamp(age / 0.06) * fade_old)


@effect('sk-callout', 'a code-style chip types itself out beside your head (text, side, color)')
def sk_callout(c, e):
    txt = '> ' + str(e.o.get('text', 'hook()')); acc = col(e.o.get('color'), (80, 220, 255))
    n = int(len(txt) * clamp(c.lt / 0.35)) + 1
    S = int(c.W * 0.045)
    def mk(nn):
        t = text_img(txt[:nn] + ('_' if nn < len(txt) else ''), S, 'mono', fill=(235, 242, 248))
        im = rrect(t.width + S * 0.6, t.height + S * 0.2, S * 0.5, (14, 16, 20, 235), outline=acc + (255,), width=max(2, S // 12))
        im.alpha_composite(t, (int(S * 0.3), int(S * 0.1)))
        return shadowed(im, 10, 6, 120)
    im = cached(e, ('c', n), lambda: mk(n))
    side = e.o.get('side', 'right'); sgn = 1 if side == 'right' else -1
    full = cached(e, 'full', lambda: mk(len(txt)))
    x = clamp(c.fx + sgn * (c.fw * 0.75 + full.width / 2), full.width / 2 + c.W * 0.02, c.W - full.width / 2 - c.W * 0.02)
    xl = x - full.width / 2 + im.width / 2
    place(c, im, xl, c.fy - c.fw * float(e.o.get('dy', 0.9)), 1, 0, fade_io(c, e, 0.05, 0.15), guard=True)


@effect('sk-wipe', 'a sticker-style transition sweeps across the frame (kind=stripes, blob, paper; colors)')
def sk_wipe(c, e):
    kind = e.o.get('kind', 'stripes'); W, H = c.W, c.H; p = clamp(c.lt / e.d)
    cols = [col(x) for x in e.o.get('colors', [])] or [(255, 214, 10), (255, 64, 129), (64, 196, 255)]
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    if kind == 'stripes':
        bw = W * 1.0; sl = H * 0.35
        for i, cc in enumerate(cols):
            q = ease_inout(clamp((p - i * 0.08) / 0.76))
            x = -bw - sl + q * (W + 2 * bw + 2 * sl)
            d.polygon([(x, 0), (x + bw, 0), (x + bw - sl, H), (x - sl, H)], fill=cc + (255,))
    elif kind == 'blob':
        R = math.hypot(W, H) * 0.62
        for i, cc in enumerate(cols[:2]):
            q = clamp((p - i * 0.1) / 0.9); r = R * math.sin(math.pi * q) * (1 - 0.12 * i)
            cx = W * (0.1 + 0.8 * q); cy = H * (0.75 - 0.5 * q)
            if r > 1: d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=cc + (255,))
    else:  # paper: a torn paper sheet slides across
        k = cached(e, 'paper', lambda: (lambda pt: (pt.putalpha(torn_mask(pt.width, pt.height, (0, 0, 0, 0), W * 0.012, 9)), pt)[1])(paper_tex(int(W * 1.3), int(H * 1.1))))
        x = -k.width + ease_inout(p) * (W + k.width)
        lay.alpha_composite(k, (int(x), int(-H * 0.05)))
    comp(c, to_np(lay), 0, 0)


# ======================================================================
# frames / overlays
# ======================================================================
def spaced(s, size, kind, fill, sp):
    return fx.tracked(s, size, kind, tuple(fill), sp)


@effect('sk-frame', 'a frame over the whole video (kind=paper, retro, vhs, editorial, tech, progress, hud, chalk, grunge, archive)')
def sk_frame(c, e):
    kind = e.o.get('kind', 'paper'); W, H = c.W, c.H; S = W / 1080
    if kind == 'paper':
        def mk():
            pt = paper_tex(W, H, (243, 235, 219), seed=11, amount=9)
            hole = torn_mask(W, H, (int(W * 0.05), int(H * 0.05), int(W * 0.05), int(H * 0.09)), W * 0.006, 4)
            a = Image.eval(hole, lambda v: 255 - v); pt.putalpha(a)
            # soft shadow of the paper onto the video
            sh = Image.new('RGBA', (W, H), (0, 0, 0, 0)); sh.putalpha(a.filter(ImageFilter.GaussianBlur(14 * S)).point(lambda v: int(v * 0.55)))
            out = Image.alpha_composite(sh, pt)
            for i, (x, y, r) in enumerate(((W * 0.1, H * 0.045, -32), (W * 0.9, H * 0.045, 30), (W * 0.12, H * 0.915, 28), (W * 0.88, H * 0.915, -26))):
                tp = tape_strip(W * 0.26, W * 0.075, seed=i).rotate(r, Image.BICUBIC, expand=True)
                out.alpha_composite(tp, (int(x - tp.width / 2), int(y - tp.height / 2)))
            lab = e.o.get('text')
            if lab:
                t = fit_text(lab, W * 0.8, 'hand', int(W * 0.06), fill=(40, 40, 46))
                out.alpha_composite(t, (int((W - t.width) / 2), int(H * 0.955 - t.height / 2)))
            return to_np(out)
        comp(c, cached(e, 'lay', mk), 0, 0)
    elif kind in ('retro', 'vhs'):
        def mk():
            m = Image.new('L', (W, H), 255); ImageDraw.Draw(m).rounded_rectangle([int(W * 0.025), int(W * 0.025), W - int(W * 0.025), H - int(W * 0.025)], int(W * 0.06), fill=0)
            lay = Image.new('RGBA', (W, H), (12, 10, 8, 255)); lay.putalpha(m.filter(ImageFilter.GaussianBlur(2)))
            return to_np(lay)
        comp(c, cached(e, 'lay', mk), 0, 0)
        stamp = e.o.get('date', "NOV 28 '26")
        orange = (255, 158, 48)
        ds = cached(e, 'date', lambda: text_img(stamp, int(W * 0.05), 'mono', fill=orange, glow=(orange, 6)))
        comp(c, ds, W * 0.95 - ds.width, H * 0.935 - ds.height)
        if kind == 'vhs':
            if int(c.t * 1.5) % 2 == 0:
                pl = cached(e, 'play', lambda: text_img('PLAY', int(W * 0.05), 'mono', fill=(240, 240, 240), glow=((255, 255, 255), 4)))
                comp(c, pl, W * 0.06, H * 0.04)
            tc = text_img(f'SP  {int(c.t // 3600):01d}:{int(c.t // 60) % 60:02d}:{int(c.t) % 60:02d}', int(W * 0.04), 'mono', fill=(240, 240, 240))
            comp(c, tc, W * 0.94 - tc.width, H * 0.045)
    elif kind == 'editorial':
        def mk():
            lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); cr = (250, 246, 238, 235); m = W * 0.06
            for y in (H * 0.07, H * 0.94): d.line([(m, y), (W - m, y)], fill=cr, width=max(1, int(2 * S)))
            L = spaced(str(e.o.get('title', 'THE STORY')).upper(), int(W * 0.026), 'uim', cr[:3], int(W * 0.006))
            R = spaced(str(e.o.get('handle', '@yourname')).upper(), int(W * 0.026), 'uim', cr[:3], int(W * 0.006))
            lay.alpha_composite(L, (int(m - 4), int(H * 0.07 - L.height - W * 0.008)))
            lay.alpha_composite(R, (int(W - m - R.width + 4), int(H * 0.07 - R.height - W * 0.008)))
            B = spaced(str(e.o.get('issue', 'VOL. 01  ·  ESSAY')).upper(), int(W * 0.022), 'uim', cr[:3], int(W * 0.006))
            lay.alpha_composite(B, (int(m - 4), int(H * 0.94 + W * 0.01)))
            return to_np(shadowed(lay, 6, 2, 90))
        lay = cached(e, 'lay', mk); comp(c, lay, (W - lay.shape[1]) / 2, (H - lay.shape[0]) / 2, clamp(c.lt / 0.4))
        pg = text_img(f'{int(c.t) + 1:02d}', int(W * 0.024), 'uim', fill=(250, 246, 238))
        comp(c, pg, W * 0.94 - pg.width + 4, H * 0.94 + W * 0.004)
    elif kind == 'tech':
        def mk():
            lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); wc = (255, 255, 255, 210); m = W * 0.05; L = W * 0.08; lw = max(2, int(4 * S))
            for (x, y, sx, sy) in ((m, m, 1, 1), (W - m, m, -1, 1), (m, H - m, 1, -1), (W - m, H - m, -1, -1)):
                d.line([(x, y + sy * L), (x, y), (x + sx * L, y)], fill=wc, width=lw)
            lab = spaced(str(e.o.get('text', 'TUTORIAL 01')).upper(), int(W * 0.026), 'mono', (255, 255, 255), int(W * 0.004))
            lay.alpha_composite(lab, (int(m + W * 0.02), int(H - m - lab.height - W * 0.012)))
            return to_np(lay)
        comp(c, cached(e, 'lay', mk), 0, 0)
        if int(c.t * 2) % 2 == 0:
            dot = cached(e, 'dot', lambda: text_img('● REC', int(W * 0.032), 'mono', fill=(255, 59, 48)))
            comp(c, dot, W * 0.07, W * 0.065)
        fr = int((c.t % 1) * c.fps)
        tc = text_img(f'{int(c.t // 3600):02d}:{int(c.t // 60) % 60:02d}:{int(c.t) % 60:02d}:{fr:02d}', int(W * 0.032), 'mono', fill=(255, 255, 255))
        comp(c, tc, W * 0.93 - tc.width, W * 0.065)
    elif kind in ('hud', 'chalk', 'grunge', 'archive'):
        _frame_extra(c, e, kind)
    elif kind == 'progress':
        total = float(e.o.get('total', e.end)) or 1
        h = max(4, int(H * 0.006)); w = int(W * clamp(c.t / total))
        if w > 0:
            clr = np.float32(col(e.o.get('color'), (255, 214, 10))) / 255
            c.img[:h, :w] = c.img[:h, :w] * 0.15 + clr * 0.85


@effect('sk-lower-third', 'an editorial name title slides in (text, sub)')
def sk_lower_third(c, e):
    W, H = c.W, c.H
    def mk():
        t = text_img(str(e.o.get('text', 'Your Name')), int(W * 0.085), 'didonei', fill=(250, 246, 238), shadow=8)
        s = spaced(str(e.o.get('sub', 'Creator')).upper(), int(W * 0.026), 'uim', (250, 246, 238), int(W * 0.006))
        im = Image.new('RGBA', (max(t.width, s.width) + 20, t.height + s.height + int(W * 0.03)), (0, 0, 0, 0))
        im.alpha_composite(t, (0, 0)); d = ImageDraw.Draw(im)
        d.line([(int(W * 0.02), t.height - int(W * 0.01)), (int(W * 0.02 + W * 0.2), t.height - int(W * 0.01))], fill=(250, 246, 238, 230), width=max(1, W // 540))
        im.alpha_composite(s, (int(W * 0.015), t.height + int(W * 0.005)))
        return im
    im = cached(e, 'im', mk); k = ease_out(c.lt / 0.45)
    comp(c, im, W * 0.07 - (1 - k) * W * 0.05, H * float(e.o.get('y', 0.085)), fade_io(c, e, 0.3, 0.3), guard=True)


# ======================================================================
# layers rebuilt from the blotato/contentskills themes
# ======================================================================
def beside_head(c, e, w, h, dx=0.95):
    """Centre for a graphic of size w x h beside the head, on the side with room (shrunk to fit). Returns x, y, sign, scale."""
    m = c.W * 0.035; gap = c.fw * 0.62
    room = {1: c.W - m - (c.fx + gap), -1: (c.fx - gap) - m}
    want = 1 if e.o.get('side', 'right') == 'right' else -1
    sgn = want if room[want] >= w * 0.8 or room[want] >= room[-want] else -want
    sc = clamp(room[sgn] / w, 0.55, 1.0)
    if 'x' in e.o: x, sc = float(e.o['x']) * c.W, 1.0
    else: x = c.fx + sgn * (gap + w * sc / 2)
    y = float(e.o['y']) * c.H if 'y' in e.o else c.fy - c.fw * float(e.o.get('dy', 0.45))
    x = clamp(x, w * sc * 0.5 + m, c.W - m - w * sc * 0.5)
    return x, clamp(y, c.H * SAFE_TOP + h * sc * 0.5, c.H * 0.76 - h * sc * 0.5), sgn, sc


@effect('sk-burst', 'a comic-book burst with a shouted word pops in beside your head (text, color, side, size)')
def sk_burst(c, e):
    txt = str(e.o.get('text', 'POW')).upper(); clr = col(e.o.get('color'), (255, 214, 30)); ink = (22, 18, 28)
    def mk():
        S = int(c.W * float(e.o.get('size', 0.34))); im = Image.new('RGBA', (S, int(S * 0.86)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        rnd = random.Random(sum(map(ord, txt))); n = 13; cx, cy = S / 2, im.height / 2; pts = []
        for i in range(n * 2):
            a = math.pi * 2 * i / (n * 2) + 0.1; r = 0.47 if i % 2 == 0 else rnd.uniform(0.29, 0.35)
            pts.append((cx + S * r * math.cos(a), cy + S * r * 0.8 * math.sin(a)))
        d.polygon([(x + S * 0.03, y + S * 0.035) for x, y in pts], fill=ink + (255,))
        d.polygon(pts, fill=clr + (255,)); d.line(pts + pts[:1], fill=ink + (255,), width=max(3, S // 55), joint='curve')
        t = fit_text(txt, S * 0.56, 'comic' if 'comic' in fx.FONT else 'anton', int(S * 0.3), fill=(226, 36, 44), stroke=max(2, S // 70), stroke_fill=ink)
        im.alpha_composite(t, (int(cx - t.width / 2), int(cy - t.height / 2)))
        return im
    im = cached(e, 'im', mk); x, y, sgn, sc = beside_head(c, e, im.width, im.height)
    k = ease_back(c.lt / 0.18); boil = math.sin(c.t * 25) * 1.5
    place(c, im, x, y, max(0.01, sc * k * (1 + 0.02 * math.sin(c.lt * 9))), sgn * 8 + boil, fade_io(c, e, 0.02, 0.12), guard=True)


@effect('sk-stamp', 'a rubber stamp slams onto the frame (text, color, side, x, y, rot)')
def sk_stamp(c, e):
    txt = str(e.o.get('text', 'APPROVED')).upper(); clr = col(e.o.get('color'), (242, 68, 15))
    def mk():
        S = int(c.W * float(e.o.get('size', 0.075))); t = text_img(txt, S, 'stencil' if 'stencil' in fx.FONT else 'anton', fill=clr)
        pad = int(S * 0.35); im = Image.new('RGBA', (t.width + 2 * pad, t.height + 2 * pad), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        lw = max(3, S // 10)
        d.rectangle([lw, lw, im.width - lw, im.height - lw], outline=clr + (255,), width=lw)
        d.rectangle([lw * 3, lw * 3, im.width - lw * 3, im.height - lw * 3], outline=clr + (255,), width=max(1, lw // 2))
        im.alpha_composite(t, (pad, pad))
        rng = np.random.default_rng(len(txt)); n = cv2.GaussianBlur(rng.random((im.height, im.width)).astype(np.float32), (0, 0), 1.6)
        a = np.asarray(im.split()[3], np.float32) * (n > np.quantile(n, 0.22))
        im.putalpha(Image.fromarray(a.astype(np.uint8)))
        return im
    im = cached(e, 'im', mk); x, y, sgn, sc = beside_head(c, e, im.width, im.height)
    if 'y' not in e.o: y = clamp(c.fy + c.fw * 1.5, c.H * 0.3, c.H * 0.7)
    k = clamp(c.lt / 0.12); s = sc * (1.7 - 0.7 * ease_out(k))
    place(c, im, x, y, s, float(e.o.get('rot', -sgn * 9)), clamp(c.lt / 0.05) * fade_io(c, e, 0, 0.15) * 0.92, guard=True)


def card_bg(kind, w, h, r):
    if kind == 'glass': return rrect(w, h, r, (255, 255, 255, 120), outline=(255, 255, 255, 230), width=3)
    if kind == 'dark': return rrect(w, h, r, (22, 22, 24, 235))
    if kind == 'comic':
        im = Image.new('RGBA', (int(w + 14), int(h + 16)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rectangle([12, 14, w + 12, h + 14], fill=(22, 18, 28, 255)); d.rectangle([0, 0, w, h], fill=(255, 246, 205, 255), outline=(22, 18, 28, 255), width=5)
        return im
    pt = paper_tex(int(w), int(h), (246, 240, 226), seed=int(w) % 17, amount=6); pt.putalpha(torn_mask(int(w), int(h), (2, 2, 2, 2), 5, seed=3)); return pt


QUOTE_INK = {'glass': ((10, 15, 28), (61, 123, 255)), 'dark': ((245, 245, 244), (255, 214, 10)), 'comic': ((22, 18, 28), (226, 36, 44)), 'paper': ((43, 33, 24), (216, 105, 74))}


@effect('sk-quote', 'a quote card with what you are saying slides up below your chin (text, by, theme=glass|dark|paper|comic, y)')
def sk_quote(c, e):
    th = e.o.get('theme', 'glass'); ink, acc = QUOTE_INK.get(th, QUOTE_INK['glass'])
    def mk():
        W = c.W; cw = int(W * 0.8); S = int(W * 0.052); kind = 'comicb' if th == 'comic' else ('tight' if 'tight' in fx.FONT else 'uib')
        words = str(e.o.get('text', '')).split(); lines, cur = [], ''
        for w in words:
            if cur and font(kind, S).getlength(cur + ' ' + w) > cw - S * 1.6: lines.append(cur); cur = w
            else: cur = (cur + ' ' + w).strip()
        if cur: lines.append(cur)
        lines = lines[:4]; lh = int(S * 1.22)
        by = e.o.get('by'); h = int(S * 1.3 + lh * len(lines) + (S * 1.3 if by else 0) + S * 0.9)
        card = card_bg(th, cw, h, S * 0.9); d = ImageDraw.Draw(card)
        q = text_img('“', int(S * 1.8), 'didoneb', fill=acc); card.alpha_composite(q, (int(S * 0.5), int(-S * 0.25)))
        for i, ln in enumerate(lines): d.text((S * 0.8, S * 1.25 + i * lh), ln, font=font(kind, S), fill=ink + (255,))
        if by: d.text((S * 0.8, S * 1.25 + len(lines) * lh + S * 0.35), '— ' + str(by), font=font('uim', int(S * 0.62)), fill=ink + (200,))
        return card if th == 'glass' else shadowed(card, 14, 8, 110)
    im = cached(e, 'im', mk)
    y = float(e.o['y']) * c.H if 'y' in e.o else clamp(c.fy + c.fw * 1.25 + im.height / 2, c.H * 0.45, c.H * 0.765 - im.height / 2)
    k = ease_out(c.lt / 0.3); al = fade_io(c, e, 0.1, 0.2); yy = y + (1 - k) * c.H * 0.04
    if th == 'glass' and al > 0.4: frost(c, im, c.W / 2, yy, lift=0.18)
    place(c, im, c.W / 2, yy, 1, 0, al, guard=True)


@effect('sk-card', 'fashion-film card: the shot shrinks to a clean card over a blurred, enlarged copy of itself (scale, radius)')
def sk_card(c, e):
    W, H = c.W, c.H; k = ease_inout(clamp(c.lt / 0.35)) * ease_inout(clamp((e.d - c.lt) / 0.35))
    s = 1 - (1 - float(e.o.get('scale', 0.8))) * k
    if s > 0.998: return
    bg = cv2.resize(c.img[int(H * 0.12):int(H * 0.88), int(W * 0.12):int(W * 0.88)], (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    bg = cv2.resize(cv2.GaussianBlur(bg, (0, 0), W / 160), (W, H)) * (1 - 0.25 * k)
    fw, fh = int(W * s), int(H * s); x0, y0 = (W - fw) // 2, (H - fh) // 2
    def mk():
        m = Image.new('L', (fw, fh), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, fw - 1, fh - 1], int(W * float(e.o.get('radius', 0.045))), fill=255)
        return np.asarray(m, np.float32)[..., None] / 255
    m = cached(e, ('m', fw), mk)
    sh = np.zeros((H, W), np.float32); sh[y0 + int(W * 0.015):y0 + fh + int(W * 0.015), x0:x0 + fw] = 0.5
    bg *= (1 - cv2.GaussianBlur(sh, (0, 0), W / 60))[..., None]
    fg = cv2.resize(c.img, (fw, fh), interpolation=cv2.INTER_AREA)
    bg[y0:y0 + fh, x0:x0 + fw] = fg * m + bg[y0:y0 + fh, x0:x0 + fw] * (1 - m)
    c.img = bg.astype(np.float32)
    mm = np.zeros_like(c.m); mm[y0:y0 + fh, x0:x0 + fw] = cv2.resize(c.m, (fw, fh)); c.m = mm
    c.fx, c.fy, c.fw = x0 + c.fx * s, y0 + c.fy * s, c.fw * s


def _frame_extra(c, e, kind):
    """sk-frame kinds hud, chalk, grunge, archive."""
    W, H = c.W, c.H; S = W / 1080
    if kind == 'hud':
        cy_ = (62, 240, 255)
        def mk():
            lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); m = W * 0.045; L = W * 0.1; lw = max(2, int(3 * S))
            top, bot = H * SAFE_TOP + W * 0.01, H * 0.765
            for (x, y, sx, sy) in ((m, top, 1, 1), (W - m, top, -1, 1), (m, bot, 1, -1), (W - m, bot, -1, -1)):
                d.line([(x, y + sy * L), (x, y + sy * L * 0.25), (x + sx * L * 0.12, y), (x + sx * L, y)], fill=cy_ + (230,), width=lw)
            for i in range(9): d.line([(W * 0.42 + i * W * 0.018, top), (W * 0.42 + i * W * 0.018, top + W * (0.012 if i % 4 else 0.024))], fill=cy_ + (200,), width=max(1, lw // 2))
            lab = text_img(str(e.o.get('text', 'SYS.ONLINE  //  CH-01')).upper(), int(W * 0.026), 'techmono' if 'techmono' in fx.FONT else 'mono', fill=cy_)
            lay.alpha_composite(lab, (int(m + W * 0.02), int(bot - lab.height - W * 0.012)))
            glow = lay.filter(ImageFilter.GaussianBlur(6 * S)); return to_np(Image.alpha_composite(glow, lay))
        comp(c, cached(e, 'lay', mk), 0, 0, clamp(c.lt / 0.4))
        fr = int((c.t % 1) * c.fps)
        tc = text_img(f'T+{int(c.t // 60):02d}:{int(c.t) % 60:02d}.{fr:02d}', int(W * 0.03), 'techmono' if 'techmono' in fx.FONT else 'mono', fill=cy_)
        comp(c, tc, W * 0.955 - tc.width - W * 0.02, H * SAFE_TOP + W * 0.03)
        ys = int((H * SAFE_TOP) + ((c.t * 0.35) % 1) * H * (0.765 - SAFE_TOP))
        c.img[ys:ys + max(1, int(2 * S))] = c.img[ys:ys + max(1, int(2 * S))] * 0.6 + np.float32(cy_) / 255 * 0.4
    elif kind == 'chalk':
        def mk():
            b = int(W * 0.04); pt = Image.new('RGBA', (W, H), (31, 58, 48, 255))
            rng = np.random.default_rng(4); n = cv2.GaussianBlur(rng.normal(0, 1, (H // 6, W // 6)).astype(np.float32), (0, 0), 2)
            n = cv2.resize(n, (W, H)); arr = np.clip(np.float32([31, 58, 48])[None, None] + n[..., None] * 10, 0, 255).astype(np.uint8)
            pt = Image.fromarray(arr, 'RGB').convert('RGBA')
            m = Image.new('L', (W, H), 255); ImageDraw.Draw(m).rounded_rectangle([b, b, W - b, H - b], int(W * 0.02), fill=0); pt.putalpha(m)
            d = ImageDraw.Draw(pt); rnd = random.Random(2)
            for _ in range(3):  # chalk lines around the board edge
                o = b + rnd.uniform(-3, 3) * S
                d.rounded_rectangle([o, o, W - o, H - o], int(W * 0.02), outline=(245, 242, 230, rnd.randint(60, 110)), width=max(1, int(2 * S)))
            lab = e.o.get('text')
            if lab:
                t = fit_text(str(lab), W * 0.7, 'chalk' if 'chalk' in fx.FONT else 'hand', int(W * 0.06), fill=(245, 242, 230))
                bx = Image.new('RGBA', (t.width + int(W * 0.04), t.height), (31, 58, 48, 235)); bx.alpha_composite(t, (int(W * 0.02), 0))
                pt.alpha_composite(bx, (int((W - bx.width) / 2), int(H * 0.79)))
            return to_np(shadowed(pt, int(8 * S), 0, 120))
        lay = cached(e, 'lay', mk); comp(c, lay, (W - lay.shape[1]) / 2, (H - lay.shape[0]) / 2)
    elif kind == 'grunge':
        def mk():
            lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ink = (11, 10, 9, 255)
            for top in (True, False):
                hh = int(H * (0.07 if top else 0.06)); band = Image.new('RGBA', (W, hh + int(W * 0.04)), ink)
                band.putalpha(torn_mask(band.width, band.height, (-10, 0 if top else int(W * 0.04), -10, int(W * 0.04) if top else 0), W * 0.012, seed=7 if top else 8))
                lay.alpha_composite(band, (0, 0 if top else H - band.height))
            for i, (x, y, r) in enumerate(((W * 0.16, H * 0.075, -14), (W * 0.84, H * 0.935, 10))):
                tp = tape_strip(W * 0.22, W * 0.06, color=(236, 230, 216), alpha=225, seed=i + 3).rotate(r, Image.BICUBIC, expand=True)
                lay.alpha_composite(tp, (int(x - tp.width / 2), int(y - tp.height / 2)))
            lab = e.o.get('text')
            if lab:
                t = text_img(str(lab).upper(), int(W * 0.04), 'stencil' if 'stencil' in fx.FONT else 'anton', fill=(185, 242, 39))
                lay.alpha_composite(t, (int(W * 0.06), int(H * 0.955 - t.height / 2)))
            return to_np(lay)
        comp(c, cached(e, 'lay', mk), 0, 0)
    elif kind == 'archive':
        rnd = random.Random(int(c.t * c.fps)); dx, dy = rnd.uniform(-1.5, 1.5) * S, rnd.uniform(-2, 2) * S  # gate weave
        c.img = cv2.warpAffine(c.img, np.float32([[1, 0, dx], [0, 1, dy]]), (W, H), borderMode=cv2.BORDER_REFLECT)
        def mk():
            lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
            m = Image.new('L', (W, H), 255); ImageDraw.Draw(m).rounded_rectangle([int(W * 0.03), int(W * 0.03), W - int(W * 0.03), H - int(W * 0.03)], int(W * 0.035), fill=0)
            edge = Image.new('RGBA', (W, H), (8, 10, 14, 255)); edge.putalpha(m.filter(ImageFilter.GaussianBlur(3 * S))); lay.alpha_composite(edge)
            lab = str(e.o.get('text', 'FROM THE ARCHIVE')).upper(); date = str(e.o.get('date', '') or '')
            t = text_img(lab, int(W * 0.04), 'bebas' if 'bebas' in fx.FONT else 'anton', fill=(245, 242, 235))
            x0, y0 = int(W * 0.07), int(H * 0.125)
            d.rectangle([x0 - W * 0.015, y0 + t.height * 0.72, x0 + t.width + W * 0.02, y0 + t.height * 0.95], fill=(168, 30, 45, 235))
            lay.alpha_composite(t, (x0, y0))
            if date:
                dt = text_img(date, int(W * 0.032), 'elite' if 'elite' in fx.FONT else 'mono', fill=(245, 242, 235))
                bx = rrect(dt.width + W * 0.02, dt.height, 4, (11, 16, 23, 235)); bx.alpha_composite(dt, (int(W * 0.01), 0))
                lay.alpha_composite(bx, (x0, int(y0 + t.height * 1.05)))
            return to_np(lay)
        comp(c, cached(e, 'lay', mk), 0, 0)


# ======================================================================
# graphics library: HTML graphics (HyperFrames) rendered as transparent frames and laid over the video.
# Your own graphics live in ~/.claude/brand/graphics/<name>/ (index.html + graphic.json); built-in ones in ../graphics/.
# ======================================================================
GRAPHICS_DIRS = [os.path.expanduser('~/.claude/brand/graphics'), os.path.join(os.path.dirname(HERE), 'graphics')]
GCACHE = os.path.expanduser('~/.cache/video-blueprint/graphics')
GFPS = 30
HF = 'hyperframes@0.9.40'   # the version these graphics are tested on: never upgrade it
HF_ENV = {'npm_config_before': '2026-11-13T00:45:00Z', 'HYPERFRAMES_SKIP_SKILLS': '1', 'HYPERFRAMES_NO_TELEMETRY': '1'}


def find_graphic(name):
    if os.path.isfile(os.path.join(str(name), 'index.html')): return os.path.abspath(name)
    for d in GRAPHICS_DIRS:
        g = os.path.join(d, str(name))
        if os.path.isfile(os.path.join(g, 'index.html')): return g
    sys.exit(f"No graphic called '{name}'. `style.py graphic list` shows them.")


def graphic_info(gdir):
    html = open(os.path.join(gdir, 'index.html')).read()
    meta = json.load(open(os.path.join(gdir, 'graphic.json'))) if os.path.exists(os.path.join(gdir, 'graphic.json')) else {}
    m = re.search(r"data-composition-variables='(.*?)'", html, re.S)
    try: decl = json.loads(m.group(1)) if m else []
    except ValueError: decl = []
    root = re.search(r'<[^>]*data-composition-id="[^"]*"[^>]*>', html)
    dur = float(re.search(r'data-duration="([\d.]+)"', root.group(0)).group(1)) if root and 'data-duration' in root.group(0) else 2.5
    return {'name': os.path.basename(gdir), 'dir': gdir, 'duration': dur, 'variables': decl, **meta}


# Fonts are stored once, here, instead of inside every graphic's assets/ folder. A graphic that names a font file in
# assets/ that it doesn't carry gets it filled in from these folders at render time.
SHARED_FONT_DIRS = [os.path.join(os.path.dirname(HERE), 'fonts'), os.path.join(os.path.dirname(os.path.dirname(HERE)), 'effects', 'fonts')]


def shared_font(fname):
    for d in SHARED_FONT_DIRS:
        p = os.path.join(d, fname)
        if os.path.isfile(p): return p
    return None


def stage_graphic(gdir):
    """Return a folder to render: the graphic itself, or a temporary copy with its missing shared fonts filled in."""
    html = open(os.path.join(gdir, 'index.html')).read()
    missing = sorted({f for f in re.findall(r"""url\(\s*['"]?assets/([^'")]+)""", html) if not os.path.isfile(os.path.join(gdir, 'assets', f))})
    fill = [(f, shared_font(f)) for f in missing if shared_font(f)]
    if not fill: return gdir
    tmp = os.path.join(tempfile.mkdtemp(prefix='graphic-'), os.path.basename(gdir))
    shutil.copytree(gdir, tmp, ignore=shutil.ignore_patterns('.hyperframes'))
    os.makedirs(os.path.join(tmp, 'assets'), exist_ok=True)
    for f, src in fill: shutil.copy(src, os.path.join(tmp, 'assets', f))
    return tmp


def render_graphic(name, vars_=None, quiet=False):
    """Render a graphic with these values to transparent PNG frames (cached). Returns the folder."""
    gdir = stage_graphic(find_graphic(name)); vars_ = vars_ or {}
    h = hashlib.sha1()
    for root_, _, files in sorted(os.walk(gdir)):
        for f in sorted(files):
            if f != 'graphic.json': h.update(f.encode()); h.update(open(os.path.join(root_, f), 'rb').read())
    h.update(json.dumps(vars_, sort_keys=True).encode()); h.update(str(GFPS).encode())
    out = os.path.join(GCACHE, h.hexdigest()[:16])
    if os.path.exists(os.path.join(out, '.done')): return out
    os.makedirs(out, exist_ok=True)
    if not quiet: print(f"Rendering graphic '{os.path.basename(gdir)}' {json.dumps(vars_)[:80]} ...")
    r = subprocess.run(['npx', '-y', HF, 'render', gdir, '--format', 'png-sequence', '--fps', str(GFPS), '--variables', json.dumps(vars_),
                        '-o', out, '--quiet'], capture_output=True, text=True, stdin=subprocess.DEVNULL, env={**os.environ, **HF_ENV})
    if r.returncode or not any(f.endswith('.png') for f in os.listdir(out)):
        sys.exit(f"The graphic '{name}' failed to render (run `node ~/.claude/skills/copy-video-style/kit/style.mjs check`):\n" + (r.stderr + r.stdout)[-1500:])
    open(os.path.join(out, '.done'), 'w').close()
    return out


def graphic_frame(gdir_frames, i, W):
    files = sorted(f for f in os.listdir(gdir_frames) if f.endswith('.png'))
    if not files: return None, 0
    im = cv2.imread(os.path.join(gdir_frames, files[min(i, len(files) - 1)]), cv2.IMREAD_UNCHANGED)
    if im is None or im.ndim < 3: return None, len(files)
    im = cv2.cvtColor(im, cv2.COLOR_BGRA2RGBA if im.shape[2] == 4 else cv2.COLOR_BGR2RGBA)  # fully opaque frames are saved without alpha
    if im.shape[1] != W: im = cv2.resize(im, (W, int(round(im.shape[0] * W / im.shape[1]))), interpolation=cv2.INTER_AREA)
    return im, len(files)


CAPTION_BLOCKS = []  # (t0, t1) spans where a graphic uses the caption space: captions pause there


def _graphic_union(d, W):
    """Where a graphic ever draws, over all its frames: (x0, y0, x1, y1) in frame pixels."""
    box = None
    for f in sorted(x for x in os.listdir(d) if x.endswith('.png')):
        im = cv2.imread(os.path.join(d, f), cv2.IMREAD_UNCHANGED)
        if im is not None and im.ndim == 3 and im.shape[2] == 3: im = cv2.cvtColor(im, cv2.COLOR_BGR2BGRA)
        if im is None or im.shape[2] < 4: continue
        k = W / im.shape[1]; ys, xs = np.nonzero(im[..., 3] > 8)
        if not len(ys): continue
        bb = (xs.min() * k, ys.min() * k, (xs.max() + 1) * k, (ys.max() + 1) * k)
        box = bb if box is None else (min(box[0], bb[0]), min(box[1], bb[1]), max(box[2], bb[2]), max(box[3], bb[3]))
    return box


def _make_room(c, box):
    """Keep a graphic off the face: returns (scale, dy, anchor_x, anchor_y) or None to skip it.
    Tries where it is, then above the head, then below the chin, shrinking to no less than 55 %."""
    x0, y0, x1, y1 = box; w, h = x1 - x0, y1 - y0
    if w * h > 0.6 * c.W * c.H: return (1.0, 0.0, x0, y0)  # full-frame graphic: it's meant to cover the shot
    fx0, fx1 = c.fx - c.fw * 1.0, c.fx + c.fw * 1.0
    ft, fb = c.fy - c.fw * 1.45, c.fy + c.fw * 1.25
    if x1 < fx0 or x0 > fx1 or y1 < ft or y0 > fb: return (1.0, 0.0, x0, y0)  # already clear
    m = c.H * 0.012; top, low = c.H * SAFE_TOP, c.H * 0.765  # the safe zone; captions pause if a card has to use their space
    opts = []
    above = ft - m - top
    if above > 0: s_ = min(1.0, above / h); opts.append((s_, ft - m - h * s_))
    below = low - (fb + m)
    if below > 0: s_ = min(1.0, below / h); opts.append((s_, fb + m))
    if not opts: return None
    s_, ny = max(opts, key=lambda o: o[0])
    if s_ < 0.55: return None
    return (s_, ny - y0, x0, y0)


@effect('sk-graphic', 'one of your saved graphics (HTML, rendered transparent) plays over the video (graphic, vars, behind, guard, hold, dx, dy, room, follow=face, silhouette=#hex)')
def sk_graphic(c, e):
    d = cached(e, 'dir', lambda: render_graphic(e.o['graphic'], e.o.get('vars'), quiet=True))
    i = int(c.lt * GFPS)
    n = cached(e, 'n', lambda: len([f for f in os.listdir(d) if f.endswith('.png')]))
    if i >= n and not e.o.get('hold'): return
    behind = bool(e.o.get('behind'))
    if e.o.get('follow') == 'face':  # drawn around a face centred at (540, 960), 300 px wide: it tracks and scales with the face
        key = ('f', min(i, n - 1))
        if e.state.get('last_key') != key:
            im, _ = graphic_frame(d, i, c.W)
            if im is None: return
            ys, xs = np.nonzero(im[..., 3] > 2)
            e.state['last'] = None if not len(ys) else (im[ys.min():ys.max() + 1, xs.min():xs.max() + 1].astype(np.float32) / 255, xs.min(), ys.min())
            e.state['last_key'] = key
        L = e.state.get('last')
        if L is None: return
        k = clamp(c.fw / (300 * c.W / 1080), 0.45, 2.2)
        k = min(k, c.W * 0.94 / max(1, L[0].shape[1]), max(0.3, (c.fy - c.H * SAFE_TOP) / max(1, c.H / 2 - L[2])))  # stay inside the frame
        im_ = cv2.resize(L[0], (max(1, int(L[0].shape[1] * k)), max(1, int(L[0].shape[0] * k))), interpolation=cv2.INTER_AREA)
        gx = clamp(c.fx + (L[1] - c.W / 2) * k, c.W * 0.03, c.W * 0.97 - im_.shape[1])
        comp(c, im_, gx, c.fy + (L[2] - c.H / 2) * k, float(e.o.get('alpha', 1)))
        return
    if e.o.get('silhouette') and behind and i < n:  # the person becomes a flat cut-out shape over the card
        sc_ = np.array(hexcol(e.o['silhouette'])[:3], np.float32) / 255; m_ = np.clip((c.m[..., None] - 0.25) / 0.35, 0, 1)
        c.img[:] = c.img * (1 - m_) + sc_ * m_
    if 'fit' not in e.state:  # decided once, at the start, from where the face is
        box = _graphic_union(d, c.W)
        e.state['fit'] = (1.0, 0.0, 0, 0) if (behind or box is None or e.o.get('room') is False) else _make_room(c, box)
        f_ = e.state['fit']
        if f_ is not None and box is not None and not behind:
            top = box[1] + f_[1] + float(e.o.get('dy', 0)) * c.H; bot = top + (box[3] - box[1]) * f_[0]
            if bot > c.H * 0.62 and top < c.H * 0.765: CAPTION_BLOCKS.append((c.t - c.lt, c.t - c.lt + e.d))
    fit = e.state['fit']
    if fit is None: return  # no clean room for it next to the face this time: skip rather than crowd
    s_, dy_, ax, ay = fit
    key = ('f', min(i, n - 1))
    if e.state.get('last_key') != key:
        im, _ = graphic_frame(d, i, c.W)
        if im is None: return
        a = im[..., 3]; ys, xs = np.nonzero(a > 2)
        if not len(ys): e.state['last'] = None
        else:
            y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
            L = im[y0:y1, x0:x1].astype(np.float32) / 255
            if s_ < 0.999:  # shrink around the graphic's own top-left corner, centred on its column
                L = cv2.resize(L, (max(1, int(L.shape[1] * s_)), max(1, int(L.shape[0] * s_))), interpolation=cv2.INTER_AREA)
                cx = (x0 + x1) / 2; x0 = cx - (x1 - x0) * s_ / 2; y0 = ay + (y0 - ay) * s_
            e.state['last'] = (L, x0, y0 + dy_)
        e.state['last_key'] = key
    L = e.state.get('last')
    if L is None: return
    gy = L[2] + float(e.o.get('dy', 0)) * c.H
    if not behind and gy + L[0].shape[0] > c.H * 0.62 and gy < c.H * 0.765: c.caption_hold = True  # never stack a card on the captions
    comp(c, L[0], L[1] + float(e.o.get('dx', 0)) * c.W, gy, float(e.o.get('alpha', 1)),
         behind=behind, guard=bool(e.o.get('guard', not behind)))
    if e.o.get('silhouette') and behind:  # dark ink that crosses the cut-out prints in the card colour, so words stay readable over you
        G_ = L[0]; x, y = int(round(L[1])), int(round(gy)); h, w = G_.shape[:2]
        X0, Y0, X1, Y1 = max(0, x), max(0, y), min(c.W, x + w), min(c.H, y + h)
        if X1 > X0 and Y1 > Y0:
            g_ = G_[Y0 - y:Y1 - y, X0 - x:X1 - x]; lum = g_[..., :3] @ np.array([0.3, 0.59, 0.11], np.float32)
            ink = np.clip((0.5 - lum) / 0.3, 0, 1) * g_[..., 3] * np.clip((c.m[Y0:Y1, X0:X1] - 0.25) / 0.35, 0, 1)
            paper = np.array(hexcol(e.o.get('silhouette_ink', '#F1EDE4'))[:3], np.float32) / 255
            dst = c.img[Y0:Y1, X0:X1]; dst[:] = dst * (1 - ink[..., None]) + paper * ink[..., None]


WORDNUM = {'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5, 'six': 6, 'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10,
           'hundred': 100, 'thousand': 1000, 'million': 1000000, 'billion': 1000000000}
LIST_WORDS = {'first', 'second', 'third', 'fourth', 'fifth', 'next', 'finally', 'lastly', 'step', 'one', 'two', 'three', 'number'}


def word_number(w):
    t = re.sub(r'[^0-9.kKmM]', '', w.replace(',', '')).strip('.')
    m = re.match(r'^(\d+(?:\.\d+)?)([kKmM]?)$', t)
    if m: return float(m.group(1)) * {'': 1, 'k': 1e3, 'm': 1e6}[m.group(2).lower()]
    return WORDNUM.get(clean_word(w, False).lower())


GWEAK = {'a', 'an', 'the', 'and', 'or', 'but', 'to', 'of', 'in', 'on', 'it', 'is', 'when', 'even', 'my', 'your', 'that', 'so', 'by', 'for', 'with', 'from', 'up'}


def _isnum(w):
    return bool(re.search(r'\d', w['w'])) or clean_word(w['w'], False).lower() in WORDNUM


def _clause(ws, n, numstop=True):
    """Up to n words that stop at a comma/full stop (or a number), minus weak words at the end."""
    out = []
    for x in ws[:n]:
        if numstop and out and _isnum(x): break
        out.append(x)
        if re.search(r'[,.;:!?]$', x['w']): break
    while len(out) > 1 and clean_word(out[-1]['w'], False).lower() in GWEAK: out.pop()
    return ' '.join(clean_word(x['w'], False) for x in out).strip()


def graphic_fill(src, words, i, sents):
    sn = next((x for x in sents if x[0]['s'] <= words[i]['s'] <= x[-1]['e']), [words[i]])
    k = next((j for j, x in enumerate(sn) if x is words[i]), 0)
    if src == 'word': return clean_word(words[i]['w'], True)
    if src == 'word_lower': return clean_word(words[i]['w'], False).lower()
    if src == 'number':
        v = word_number(words[i]['w']); return int(v) if v is not None and float(v).is_integer() else v
    if src == 'after':
        a = _clause(sn[k + 1:], 4)
        if a: return a
        # "went from 2,000 to 200,000": no words after the number, so say where it came from
        if k >= 2 and clean_word(sn[k - 1]['w'], False).lower() == 'to' and _isnum(sn[k - 2]):
            return 'up from ' + clean_word(sn[k - 2]['w'], False)
        b = [x for x in sn[max(0, k - 4):k] if not _isnum(x)]
        return _clause(b, 4)
    if src == 'before':  # the words leading up to it, starting after the last comma or full stop
        b = sn[max(0, k - 4):k]
        cut = max([j + 1 for j, x in enumerate(b) if re.search(r'[,.;:!?]$', x['w'])] or [0])
        return _clause(b[cut:], 4) if b[cut:] else ''
    if src == 'phrase': return _clause(sn[k:], 6, False)
    if src == 'sentence': return _clause(sn, 6, False)
    if src == 'rest': return _clause(sn[k + 1:], 9, False)
    return src  # a fixed value


def clauses(words):
    """Sentences, also split at commas: the beats of a line."""
    out, cur = [], []
    for s_ in sentences(words):
        for w in s_:
            cur.append(w)
            if re.search(r'[,;:]$', w['w']): out.append(cur); cur = []
        if cur: out.append(cur); cur = []
    return out


def keyword(ws):
    """The word a viewer would file this beat under: the longest word that isn't filler."""
    c = [clean_word(x['w'], False).lower() for x in ws]
    c = [t for t in c if t and t not in STOP and t not in GWEAK] or [t for t in c if t]
    return max(c, key=len) if c else ''


def beat_text(ws):
    """A beat as written: its own punctuation and case, first letter capitalised, no trailing comma."""
    t = ' '.join(x['w'].strip() for x in ws).strip().rstrip(',;:')
    return t[:1].upper() + t[1:]


def plan_graphics(R, words, sents, emp, used, END, hide):
    """Places the recipe's graphics. A style can have any number of graphics, but the frame is never crowded:
    one graphic on screen at a time (always-on ones like a counter chip don't count), a new one at most every
    `graphic_gap` seconds (default 2.5), never on top of another moment. When several want the same slot, the one
    tied to something specific wins (a number, a named word, the opening or the close); key-word headlines fill gaps."""
    out, cands = [], []
    gap = float(R.get('graphic_gap', 2.5)); room = float(R.get('graphic_room', 0.35))
    PRI = {'start': 0, 'last': 0, 'number': 1, 'words': 1, 'list': 1, 'sentence': 2, 'clause': 2, 'emphasis': 3}
    for k, spec in enumerate(R.get('graphics', [])):
        info = graphic_info(find_graphic(spec['graphic']))
        on = spec.get('on', info.get('on', 'emphasis')); fills = {**info.get('fills', {}), **spec.get('fills', {})}
        beats = clauses(words) if on in ('clause', 'last') else sents
        if on == 'start': idx = [0] if words else []
        elif on == 'number':
            idx = [i for i, w in enumerate(words) if re.search(r'\d', w['w'])]
            idx = [i for i in idx if not (i + 2 < len(words) and i + 2 in idx and clean_word(words[i + 1]['w'], False).lower() in ('to', 'into', '->'))]
        elif on in ('sentence', 'clause'): idx = [words.index(s_[0]) for s_ in beats][::int(spec.get('every', 1))]
        elif on == 'list': idx = [words.index(s_[0]) for s_ in sents if clean_word(s_[0]['w'], False).lower() in LIST_WORDS]
        elif on == 'words':  # fire on any of these spoken words (graphic.json or recipe "words")
            ws = {w.lower() for w in spec.get('words', info.get('words', []))}
            idx = [i for i, w in enumerate(words) if clean_word(w['w'], False).lower() in ws]
        elif on == 'last': idx = [words.index(beats[-1][0])] if beats else []  # the closing line (last clause)
        else: idx = list(emp)
        if on == 'last' and spec.get('word'):  # fire on a word in the last line, e.g. "follow"
            hit = [i for i, w in enumerate(words) if clean_word(w['w'], False).lower() == spec['word']]
            idx = hit[-1:] or idx
        durv = spec.get('duration', info['duration']); lead = float(spec.get('lead', info.get('lead', 0.1)))
        beat_of = (lambda bs: lambda i: next((b_ for b_ in bs if b_[0]['s'] <= words[i]['s'] <= b_[-1]['e']), [words[i]]))(beats)
        ctx = dict(k=k, spec=spec, info=info, fills=fills, beat_of=beat_of, pri=PRI.get(on, 3))
        if durv == 'next':  # always-on element that advances (counter chip, checklist): small, placed as is
            sel = [(i, max(0.0, words[i]['s'] - lead)) for i in idx][:int(spec.get('max', 99))]
            sel = [x for x in sel if x[1] + 0.5 <= END]
            for n, (i, t0) in enumerate(sel):
                t1 = sel[n + 1][1] if n + 1 < len(sel) else END
                out.append(_graphic_layer(ctx, words, sents, i, t0, t1, n, sel, hide, hold=True))
            continue
        for i in idx:
            t0 = max(0.0, words[i]['s'] - lead)
            if t0 + 0.5 <= END: cands.append(dict(ctx, i=i, t0=t0, dur=float(durv)))
    # one at a time, spaced out; specific triggers first, then the least-used graphic
    cands.sort(key=lambda c: c['t0']); acc, uses = [], {}
    def ok(c):
        if uses.get(c['k'], 0) >= int(c['spec'].get('max', 99)): return False
        if any(abs(c['t0'] - u) < 1.2 for u in used): return False
        c['t1'] = min(END, c['t0'] + c['dur'])
        for a_ in acc:
            if abs(c['t0'] - a_['t0']) < gap: return False
            if c['t0'] < a_['t1'] + room and a_['t0'] < c['t1'] + room:  # overlap
                if a_['t0'] > c['t0'] and a_['t0'] - room - c['t0'] >= 1.5: c['t1'] = a_['t0'] - room  # end early, before the next one
                else: return False
        return True
    # pass 1: specific triggers claim their moments; pass 2: key-word graphics fill what's left
    for tier in (lambda c: c['pri'] == 0, lambda c: c['pri'] == 1, lambda c: c['pri'] > 1):
        pool = [c for c in cands if tier(c)]
        j = 0
        while j < len(pool):
            c = pool[j]
            if not ok(c): j += 1; continue
            near = [x for x in pool[j:] if x['t0'] <= c['t0'] + 0.6 and ok(x)]
            best = min(near, key=lambda x: (x['pri'], uses.get(x['k'], 0), x['k']))
            ok(best); acc.append(best); uses[best['k']] = uses.get(best['k'], 0) + 1
            j = pool.index(best) + 1
    acc.sort(key=lambda c: c['t0'])
    # always-on side elements that "yield" (the checklist) step aside while another graphic is on screen
    busy = [(c['t0'], c['t1']) for c in acc]
    kept = []
    for e in out:
        g = graphic_info(find_graphic(e['graphic']))
        if not (e.get('hold') and g.get('yield')): kept.append(e); continue
        segs = [(e['start'], e['end'])]
        for b0, b1 in busy:
            segs = [x for s0, s1 in segs for x in ((s0, min(s1, b0)), (max(s0, b1), s1)) if x[1] - x[0] > 0.8]
        for s0, s1 in segs: kept.append({**e, 'start': round(s0, 2), 'end': round(s1, 2)})
    out[:] = kept
    per = {}
    for c in acc: per.setdefault(c['k'], []).append(c)
    for k, lst in per.items():
        sel = [(c['i'], c['t0']) for c in lst]
        for n, c in enumerate(lst):
            out.append(_graphic_layer(c, words, sents, c['i'], c['t0'], c['t1'], n, sel, hide))
            used.add(c['t0'])
    return out


def _graphic_layer(ctx, words, sents, i, t0, t1, n, sel, hide, hold=False):
    spec, info, beat_of = ctx['spec'], ctx['info'], ctx['beat_of']
    keys = [keyword(beat_of(x)) for x, _ in sel]
    special = {'count': f'{n + 1:02d}', 'total': f'{len(sel):02d}', 'keyword': keys[n], 'index': n,
               'items': '|'.join(keys), 'slug': '/' + keys[n].replace(' ', '-'), 'beat': beat_text(beat_of(i))}
    vars_ = {k: (special[v] if v in special else graphic_fill(v, words, i, sents)) for k, v in ctx['fills'].items()}
    vars_.update(spec.get('vars', {})); vars_ = {k: v for k, v in vars_.items() if v is not None}
    e = fx_('sk-graphic', t0, t1, graphic=info['name'], vars=vars_, behind=spec.get('behind', info.get('behind')),
            sfx=spec.get('sfx', info.get('sfx', 'pop')))
    for k_ in ('follow', 'silhouette', 'room', 'dy', 'dx'):
        v_ = spec.get(k_, info.get(k_))
        if v_ is not None: e[k_] = v_
    if hold: e['hold'] = True
    if spec.get('hide_captions', info.get('hide_captions')): hide.append([round(t0, 2), round(t1, 2)])
    return e


def graphic_sheet(name, vars_, out, over=None, at=1.0):
    d = render_graphic(name, vars_)
    files = sorted(f for f in os.listdir(d) if f.endswith('.png'))
    if over:
        r = subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-ss', str(at), '-i', over, '-frames:v', '1', '-f', 'image2pipe', '-vcodec', 'png', '-'], capture_output=True)
        bg = cv2.cvtColor(cv2.imdecode(np.frombuffer(r.stdout, np.uint8), cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)
    else: bg = None
    pick = [files[round(k * (len(files) - 1) / 7)] for k in range(8)]
    tiles = []
    for f in pick:
        im = cv2.imread(os.path.join(d, f), cv2.IMREAD_UNCHANGED); im = cv2.cvtColor(im, cv2.COLOR_BGRA2RGBA if im.shape[2] == 4 else cv2.COLOR_BGR2RGBA).astype(np.float32) / 255
        H, W = im.shape[:2]
        base = cv2.resize(bg, (W, H)).astype(np.float32) / 255 if bg is not None else np.dstack([np.full((H, W), v, np.float32) for v in (0.35, 0.36, 0.4)])
        o = base * (1 - im[..., 3:]) + im[..., :3] * im[..., 3:]
        o = (np.clip(o, 0, 1) * 255).astype(np.uint8); k = H / 1920
        cv2.rectangle(o, (35, int(220 * k)), (W - 35, int(1470 * k)), (0, 255, 0), 3)
        cv2.putText(o, f'{int(f.split("_")[-1].split(".")[0]) / GFPS:.1f}s', (40, H - 50), cv2.FONT_HERSHEY_SIMPLEX, 3, (255, 255, 255), 8)
        tiles.append(cv2.resize(o, (270, int(270 * H / W))))
    cv2.imwrite(out, cv2.cvtColor(np.hstack(tiles), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 85])
    return out


# ======================================================================
# sound effects (synthesised, no files needed)
# ======================================================================
SR = 44100


def _env(n, a=0.002, r=0.1):
    t = np.arange(n) / SR; return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / max(r, 1e-4))


def _lp(x, alpha):
    y = np.empty_like(x); acc = 0.0
    al = np.broadcast_to(alpha, x.shape)
    for i in range(len(x)): acc += al[i] * (x[i] - acc); y[i] = acc
    return y


def synth(kind, rng):
    if kind == 'pop':
        n = int(SR * 0.12); t = np.arange(n) / SR; f = 700 * np.exp(-t * 28) + 160
        return 0.55 * np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(n, 0.001, 0.035)
    if kind == 'whoosh':
        n = int(SR * 0.42); t = np.arange(n) / SR; x = rng.normal(0, 1, n)
        alpha = 0.02 + 0.25 * np.sin(np.pi * t / t[-1]) ** 2
        y = _lp(x, alpha); y = y - _lp(y, np.full(n, 0.01))
        return 0.9 * y * np.sin(np.pi * t / t[-1]) ** 1.5 / (np.abs(y).max() + 1e-6) * 0.6
    if kind == 'thump':
        n = int(SR * 0.35); t = np.arange(n) / SR
        return 0.8 * np.sin(2 * np.pi * (55 + 60 * np.exp(-t * 30)) * t) * _env(n, 0.002, 0.09) + 0.12 * rng.normal(0, 1, n) * _env(n, 0.0005, 0.008)
    if kind == 'ding':
        n = int(SR * 0.9); t = np.arange(n) / SR
        return 0.25 * (np.sin(2 * np.pi * 1318.5 * t) + 0.6 * np.sin(2 * np.pi * 1975.5 * t) + 0.3 * np.sin(2 * np.pi * 2637 * t)) * _env(n, 0.002, 0.22)
    if kind == 'click':
        n = int(SR * 0.04); t = np.arange(n) / SR
        return 0.35 * (np.sin(2 * np.pi * 3200 * t) * _env(n, 0.0005, 0.006) + rng.normal(0, 1, n) * _env(n, 0.0002, 0.002))
    if kind == 'shutter':
        n = int(SR * 0.16); y = np.zeros(n); b = rng.normal(0, 1, int(SR * 0.03)) * _env(int(SR * 0.03), 0.0005, 0.008)
        y[:len(b)] += b; y[int(SR * 0.07):int(SR * 0.07) + len(b)] += b * 0.8; return 0.5 * y
    if kind == 'paper':
        n = int(SR * 0.3); x = rng.normal(0, 1, n) * (rng.random(n) < 0.3)
        return 0.35 * (x - _lp(x, np.full(n, 0.2))) * np.sin(np.pi * np.arange(n) / n)
    if kind == 'riser':
        n = int(SR * 0.8); t = np.arange(n) / SR; x = rng.normal(0, 1, n); y = _lp(x, 0.02 + 0.4 * t / t[-1])
        return 0.5 * y / (np.abs(y).max() + 1e-6) * (t / t[-1]) ** 2
    return np.zeros(1)


DEFAULT_SFX = {'sk-sticker': 'pop', 'sk-photo': 'pop', 'sk-cutaway': 'whoosh', 'sk-wipe': 'whoosh', 'sk-kinetic': 'thump',
               'sk-callout': 'click', 'sk-flash': 'shutter', 'sk-hook': 'pop',
               'sk-burst': 'pop', 'sk-stamp': 'thump', 'sk-quote': 'whoosh', 'sk-card': 'whoosh'}


SFX_NAMES = ('pop', 'whoosh', 'thump', 'ding', 'click', 'shutter', 'paper', 'riser')
SFX_ALIAS = {'boom': 'thump', 'bass': 'thump', 'hit': 'thump', 'impact': 'thump', 'slam': 'thump', 'drop': 'thump', 'land': 'thump',
             'swoosh': 'whoosh', 'swish': 'whoosh', 'swipe': 'whoosh', 'whip': 'whoosh', 'woosh': 'whoosh', 'bell': 'ding',
             'chime': 'ding', 'notification': 'ding', 'tick': 'click', 'tap': 'click', 'camera': 'shutter', 'snap': 'shutter',
             'rustle': 'paper', 'tear': 'paper', 'rise': 'riser', 'build': 'riser', 'bubble': 'pop', 'blip': 'pop'}


def sfx_name(s):
    """A sound-effect name the synth knows (aliases like 'boom' -> 'thump'), or None with a warning."""
    if not s: return None
    k = str(s).strip().lower(); k = SFX_ALIAS.get(k, k)
    if k in SFX_NAMES: return k
    print(f"Warning: unknown sound effect '{s}' (left silent). Use one of: {', '.join(SFX_NAMES)}.", flush=True)
    return None


def sfx_events(plan):
    ev = []
    for d in plan:
        if d['fx'] == 'sk-furnish':
            if d.get('sfx', True): ev += [(t, sfx_name(n), g) for t, n, g in furnish.sfx(d)]
            continue
        s = sfx_name(d.get('sfx', DEFAULT_SFX.get(d['fx'])))
        if d['fx'] == 'sk-notify':
            for it in d.get('items', []): ev.append((float(d['start']) + float(it.get('at', 0)), sfx_name(d.get('sfx', 'ding')) or 'ding', float(d.get('sfx_gain', 0.7))))
            continue
        if s: ev.append((float(d['start']) + float(d.get('sfx_at', 0)), s, float(d.get('sfx_gain', 1.0))))
    return ev


SAFE_TOP = 220 / 1920  # TikTok / Reels / Shorts top bar (safe zone from blotato/contentskills, MIT)


def mix_sfx(video, events, dst, gain=0.6, lufs=-14.0):
    """House mix: the voice is normalised to `lufs` (TikTok/Reels level, 0 = leave as is), effects sit under it,
    and a limiter keeps the true peak under -1 dBFS."""
    dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', video], capture_output=True, text=True).stdout.strip())
    track = np.zeros(int(SR * (dur + 1)), np.float64); rng = np.random.default_rng(5); cache = {}
    for t, kind, g in events:
        if kind not in cache: cache[kind] = synth(kind, rng)
        s = cache[kind]; i = int(t * SR)
        if 0 <= i < len(track): track[i:i + len(s)] += s[:len(track) - i] * g * gain
    track = np.clip(track, -1, 1)
    wav = tempfile.mktemp(suffix='.wav')
    with wave.open(wav, 'wb') as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes((track * 32767).astype(np.int16).tobytes())
    has_a = bool(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'a', '-show_entries', 'stream=index', '-of', 'csv=p=0', video],
                                capture_output=True, text=True).stdout.strip())
    if has_a:
        norm = ''
        if lufs:  # two-pass loudnorm: measure first, then level exactly
            r = subprocess.run(['ffmpeg', '-nostdin', '-hide_banner', '-i', video, '-vn', '-af', f'loudnorm=I={lufs}:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'],
                               capture_output=True, text=True).stderr
            try:
                m = json.loads(r[r.rindex('{'):r.rindex('}') + 1])
                if not np.isfinite(float(m['input_i'])):  # silent track (e.g. a render with no voice): mix the effects alone
                    raise StopIteration
                norm = (f"loudnorm=I={lufs}:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}"
                        f":measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true,aresample=48000,")
            except (ValueError, KeyError):
                norm = f'loudnorm=I={lufs}:TP=-1.5:LRA=11,aresample=48000,'
            except StopIteration:
                has_a = False
    if has_a:
        fc = ['-filter_complex', f'[0:a]{norm}anull[v];[v][1:a]amix=inputs=2:normalize=0:duration=first,'
              'alimiter=limit=0.89:level=0[a]', '-map', '0:v', '-map', '[a]']
    elif lufs:  # effects only: measure, apply the gain, then limit (loudnorm alone undershoots on short hits)
        r = subprocess.run(['ffmpeg', '-nostdin', '-hide_banner', '-i', wav, '-af', 'ebur128=peak=true', '-f', 'null', '-'],
                           capture_output=True, text=True).stderr
        mi = re.findall(r'I:\s+(-?[\d.]+) LUFS', r)
        g = min(lufs - float(mi[-1]), 30) if mi else 0
        fc = ['-filter_complex', f'[1:a]volume={g:.2f}dB,alimiter=limit=0.7:attack=1:release=60:level=0,aresample=48000[a]',
              '-map', '0:v', '-map', '[a]', '-shortest']
    else:
        fc = ['-map', '0:v', '-map', '1:a', '-shortest']
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', video, '-i', wav, *fc, '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', dst], check=True)
    os.remove(wav)


# ======================================================================
# words, jump cuts
# ======================================================================
def words_path(video): return os.path.splitext(video)[0] + '.words.json'


def cuts_path(video): return os.path.splitext(video)[0] + '.cuts.json'


def normalize_words(ws):
    """Glue split tokens back together ('2' + ',000' -> '2,000', '50' + '%' -> '50%')."""
    out = []
    for w in ws:
        t = w['w'].strip()
        if not t: continue
        if out and (re.match(r'^[,.]\d', t) or re.match(r'^[%.,!?;:]+$', t) or (t[0] in "'’" and len(t) <= 3)):
            out[-1] = {'w': out[-1]['w'] + t, 's': out[-1]['s'], 'e': w['e']}
        else: out.append({'w': t, 's': w['s'], 'e': w['e']})
    return out


def get_words(video):
    p = words_path(video)
    if not os.path.exists(p):
        env = dict(os.environ); env.setdefault('HF_HUB_DISABLE_XET', '1')
        subprocess.run([sys.executable, os.path.join(FXDIR, 'scripts', 'words.py'), video], check=True, env=env, stdout=subprocess.DEVNULL)
        json.dump(normalize_words(json.load(open(p))), open(p, 'w'), indent=0)
    return normalize_words(json.load(open(p)))


def jumpcut(video, pre=0.08, post=0.12, max_gap=0.3):
    words = get_words(video)
    if not words: sys.exit('No speech found, nothing to cut.')
    dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', video], capture_output=True, text=True).stdout)
    segs = []
    for w in words:
        a, b = max(0, w['s'] - pre), min(dur, w['e'] + post)
        if segs and a - segs[-1][1] < max_gap: segs[-1][1] = max(segs[-1][1], b)
        else: segs.append([a, b])
    out = os.path.splitext(video)[0] + '_cut.mp4'
    parts, labels = [], []
    for i, (a, b) in enumerate(segs):
        L = b - a; fo = max(0, L - 0.012)
        parts.append(f'[0:v]trim=start={a:.3f}:end={b:.3f},setpts=PTS-STARTPTS[v{i}]')
        parts.append(f'[0:a]atrim=start={a:.3f}:end={b:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.012,afade=t=out:st={fo:.3f}:d=0.012[a{i}]')
        labels.append(f'[v{i}][a{i}]')
    fc = ';'.join(parts) + ';' + ''.join(labels) + f'concat=n={len(segs)}:v=1:a=1[v][a]'
    fcf = tempfile.mktemp(suffix='.txt'); open(fcf, 'w').write(fc)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', video, '-filter_complex_script', fcf, '-map', '[v]', '-map', '[a]', '-c:v', 'libx264', '-crf', '17',
                    '-preset', 'medium', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out], check=True)
    os.remove(fcf)
    # remap word times onto the cut
    nw, off = [], 0.0
    for a, b in segs:
        for w in words:
            if w['s'] >= a - 1e-3 and w['e'] <= b + 1e-3: nw.append({'w': w['w'], 's': round(w['s'] - a + off, 2), 'e': round(w['e'] - a + off, 2)})
        off += b - a
    json.dump(nw, open(words_path(out), 'w'), indent=0)
    # where each cut lands on the new timeline, so `plan` can give every cut a transition (house rule: no bare jump cuts)
    cuts, t = [], 0.0
    for a, b in segs[:-1]: t += b - a; cuts.append(round(t, 2))
    json.dump(cuts, open(cuts_path(out), 'w'))
    print(f'Cut {dur - off:.1f}s of pauses ({dur:.1f}s -> {off:.1f}s): {out}')
    return out


# ======================================================================
# planning: turn a style recipe into an editable effects plan
# ======================================================================
STOP = set('''a an the and or but so to of in on at for with from by as is are was were be been am i you he she it we they me my your our
their this that these those there here what when where who how why do does did not no yes just very really like than then also too can
could would should will im its it's i'm you're dont don't ive i've get got one more about up out if all some any into over'''.split())
NUMWORDS = set('zero one two three four five six seven eight nine ten hundred thousand million billion first second third'.split())


def sentences(words):
    out, cur = [], []
    for w in words:
        if cur and (w['s'] - cur[-1]['e'] > 0.6): out.append(cur); cur = []
        cur.append(w)
        if re.search(r'[.!?]$', w['w']): out.append(cur); cur = []
    if cur: out.append(cur)
    return out


def emphasis(words, gap=3.0, start=0.6):
    scored = []
    for i, w in enumerate(words):
        t = clean_word(w['w'], False).lower()
        if not t or t in STOP: continue
        s = 1.0 + 0.15 * len(t)
        if re.search(r'\d', t) or t in NUMWORDS: s += 2.5
        if w['w'][:1].isupper() and i > 0 and not re.search(r'[.!?]$', words[i - 1]['w']): s += 1.2
        if re.search(r'[!?]$', w['w']): s += 0.8
        scored.append((s, i))
    picked = []
    for s, i in sorted(scored, reverse=True):
        t = words[i]['s']
        if t < start: continue
        if all(abs(t - words[j]['s']) >= gap for j in picked): picked.append(i)
    return sorted(picked)


def phrase(ws, n=8):
    s = ' '.join(x['w'] for x in ws).strip()
    toks = s.split()
    return ' '.join(toks[:n]) + ('…' if len(toks) > n else '')


FINISH_DEFAULTS = {'grain': 0.05, 'vignette': 0.3, 'leak': 0.25, 'dust': 0.3, 'flicker': 0.2, 'halftone': 0.3, 'scan': 0.2}


def finish_opts(f):
    """A recipe's `finish`: a dict ({'grain': 0.05}), a list of names (['grain', 'vignette']) or one name ('grain')."""
    if isinstance(f, dict): return f
    if isinstance(f, str): f = [f]
    if isinstance(f, (list, tuple)): return {str(k): FINISH_DEFAULTS.get(str(k), 0.3) for k in f}
    sys.exit(f"The style's 'finish' must be a dict like {{'grain': 0.05, 'vignette': 0.3}}, not {f!r}.")


def furnish_entry(spec, opts, end):
    """'living@1.5' or 'bedroom@2-9' -> an sk-furnish plan entry (virtual staging, added only on request)."""
    room, _, when = spec.partition('@'); t0, _, t1 = (when or '0.5').partition('-')
    if room not in furnish.ROOMS: sys.exit(f"Unknown room '{room}' for --furnish. Rooms: {', '.join(furnish.ROOMS)}")
    return {'fx': 'sk-furnish', 'start': float(t0), 'end': float(t1) if t1 else end, 'room': room, **opts}


def fx_(name, start, end, **kw):
    d = {'fx': name, 'start': round(max(0.0, float(start)), 2), 'end': round(float(end), 2)}
    d.update({k: v for k, v in kw.items() if v is not None}); return d


def build_plan(style, video, a):
    S = all_styles()
    if style not in S: sys.exit(f"Unknown style '{style}'. Try: {', '.join(S)}")
    R = S[style]
    words = get_words(video); wp = os.path.abspath(words_path(video))
    dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', video], capture_output=True, text=True).stdout)
    sents = sentences(words); emp = emphasis(words, gap=float(R.get('emphasis_gap', 3.0)))
    imgs = os.path.abspath(a.images) if a.images else None
    END = round(dur, 2)
    P = []; notes = set(); hide = []
    # 1. camera
    cam = R.get('camera')
    if cam == 'alternate':
        for i, s in enumerate(sents):
            if i % 2 == 1: P.append(fx_('sk-punch', s[0]['s'] - 0.05, s[-1]['e'] + 0.25, zoom=R.get('zoom', 1.15), mode='snap', sfx=R.get('punch_sfx')))
    elif cam == 'push':
        for i, s in enumerate(sents):
            P.append(fx_('sk-punch', s[0]['s'] - 0.1, (sents[i + 1][0]['s'] - 0.1) if i + 1 < len(sents) else END, zoom=R.get('zoom', 1.08), mode='smooth'))
    elif cam == 'card':  # fashion: every other sentence shrinks to a card over its own blurred copy
        for i, s in enumerate(sents):
            if i % 2 == 1: P.append(fx_('sk-card', s[0]['s'] - 0.12, s[-1]['e'] + 0.2, scale=R.get('card_scale', 0.8), sfx_at=-0.1, sfx_gain=0.6))
    elif cam == 'gentle':
        for i, s in enumerate(sents):
            if i % 2 == 1: P.append(fx_('sk-punch', s[0]['s'] - 0.05, s[-1]['e'] + 0.2, zoom=R.get('zoom', 1.07), mode='snap', sfx=R.get('punch_sfx')))
    # 2. grade
    if R.get('grade') or R.get('grade_custom'): P.append(fx_('sk-grade', 0, END, look=R.get('grade', 'clean'), params=R.get('grade_custom')))
    # 3. behind-the-head moments
    beh = R.get('behind'); used = set()
    if beh and emp:
        top = sorted(emp, key=lambda i: -len(words[i]['w']))[:max(1, int(R.get('behind_count', 2)))]
        for j, i in enumerate(sorted(top)):
            w = words[i]; txt = clean_word(w['w'], True); used.add(w['s'] - 0.05)
            if beh == 'kinetic': P.append(fx_('sk-kinetic', w['s'] - 0.03, w['s'] + float(R.get('kinetic_len', 1.6)), text=txt, color=R.get('kinetic_color', R.get('accent')),
                                              font=R.get('kinetic_font'), stroke=R.get('kinetic_stroke'), reveal=R.get('kinetic_reveal'), size=R.get('kinetic_size'),
                                              sfx=R.get('kinetic_sfx', 'thump')))
            elif beh == 'backdrop-serif': P.append(fx_('backdrop-word', w['s'] - 0.05, w['s'] + 2.0, text=txt, font='serif', color=R.get('accent')))
            elif beh == 'crayon': P.append(fx_('crayon-write', w['s'] - 0.05, w['s'] + 1.8, text=txt))
    # 4. moments on emphasis words
    mom = R.get('moments', [])
    for j, i in enumerate(emp):
        if not mom: break
        w = words[i]; kind = mom[j % len(mom)]; t0 = w['s'] - 0.05; side = 'right' if j % 2 == 0 else 'left'
        if any(abs(t0 - u) < 1.2 for u in used): continue
        used.add(t0)
        if kind == 'sticker':
            sk = R.get('stickers', ['star', 'sparkle', 'heart', 'smiley'])[j % len(R.get('stickers', ['star', 'sparkle', 'heart', 'smiley']))]
            P.append(fx_('sk-sticker', t0, t0 + 1.4, kind=sk, side=side, text=clean_word(w['w'], True) if sk in ('burst', 'label') else None))
        elif kind == 'photo':
            if not imgs: notes.add('No --images folder given, so photos use stills from your own video. Pass --images <folder> to use your own photos.')
            P.append(fx_('sk-photo', t0, min(END, t0 + 2.2), index=j, side=side, images=imgs, tape=R.get('tape'),
                         caption=clean_word(w['w'], False).lower() if R.get('photo_captions') else None))
        elif kind == 'cutaway':
            if imgs: P.append(fx_('sk-cutaway', t0, t0 + float(R.get('cutaway_len', 0.8)), index=j, mode=R.get('cutaway_mode', 'full'), images=imgs, grade=R.get('grade')))
            else:
                P.append(fx_('sk-flash', t0, t0 + 0.35, color='#ffb070', strength=0.55, sfx='whoosh'))
                P.append(fx_('sk-punch', t0, t0 + 0.9, zoom=1.25, mode='snap'))
                notes.add('No --images folder given, so cutaways became light-flash punch-ins. Pass --images <folder of b-roll photos or clips> for real cutaways.')
        elif kind == 'flash':
            P.append(fx_('sk-flash', t0, t0 + 0.3, color=R.get('flash_color')))
        elif kind == 'callout':
            P.append(fx_('sk-callout', t0, t0 + 2.0, text=clean_word(w['w'], False).lower() + '()', side=side, color=R.get('accent')))
        elif kind == 'doodle':
            sk = ['arrow', 'doodle-star', 'doodle-circle'][j % 3]
            P.append(fx_('sk-sticker', t0, t0 + 1.6, kind=sk, side=side, color=R.get('doodle_color', R.get('accent', '#d42a3c')), size=0.24))
        elif kind == 'burst':
            P.append(fx_('sk-burst', t0, t0 + 1.3, text=clean_word(w['w'], True), side=side, color=R.get('burst_color')))
        elif kind == 'stamp':
            P.append(fx_('sk-stamp', t0, t0 + 1.5, text=clean_word(w['w'], True), side=side, color=R.get('accent')))
        elif kind == 'quote':
            sn = next((x for x in sents if x[0]['s'] <= w['s'] <= x[-1]['e']), None)
            if sn and len(sn) >= 3:
                ws = sn
                if len(ws) > 14:
                    cut = [k for k, x in enumerate(sn[:13]) if x['w'].endswith(',') and k >= 3]
                    ws = sn[:cut[-1] + 1] if cut else sn[:11]
                q0, q1 = ws[0]['s'] - 0.1, ws[-1]['e'] + 0.5
                P.append(fx_('sk-quote', q0, q1, text=' '.join(x['w'] for x in ws).rstrip(',;:'), theme=R.get('quote_theme', 'glass')))
                hide.append([round(q0, 2), round(q1, 2)]); used.add(q0)
    # 4b. your saved graphics (recipe "graphics": [{graphic, on, max, vars, fills}])
    if R.get('graphics'): P.extend(plan_graphics(R, words, sents, emp, used, END, hide))
    # 5. transitions between sentences
    tr = R.get('transitions')
    if tr:
        beats = clauses(words) if R.get('transition_on') == 'clause' else sents  # 'clause': also at commas
        for i, s in enumerate(beats[1:], 1):
            t = s[0]['s']
            if tr == 'wipe': P.append(fx_('sk-wipe', t - 0.28, t + 0.22, kind=['stripes', 'blob', 'paper'][i % 3] if R.get('wipe_mix') else R.get('wipe', 'stripes'), colors=R.get('wipe_colors')))
            elif tr == 'flash': P.append(fx_('sk-flash', t - 0.04, t + 0.3, color=R.get('flash_color'), strength=0.7))
            elif tr == 'whip': P.append(fx_('sk-whip', t - 0.2, t + 0.2, direction=['v', 'h'][i % 2] if R.get('whip_mix') else R.get('whip', 'v'), sfx='whoosh'))
    # 5b. house rule: every jump cut gets a smooth transition, never a bare cut. The cuts come from `prep --jumpcut`
    # (<video>.cuts.json). Types rotate so no two cuts in a row look the same. Opt out with "smooth_cuts": false.
    if R.get('smooth_cuts', True) and os.path.exists(cuts_path(video)):
        have = [(e['start'] + e['end']) / 2 for e in P if e['fx'] in ('sk-whip', 'sk-wipe', 'sk-flash')]
        kinds = ['whip-v', 'flash', 'whip-h'] + (['wipe'] if tr == 'wipe' else [])
        n = 0
        for t in json.load(open(cuts_path(video))):
            if t < 0.3 or t > END - 0.3 or any(abs(t - h) < 0.35 for h in have): continue
            k = kinds[n % len(kinds)]; n += 1; have.append(t)
            if k.startswith('whip'): P.append(fx_('sk-whip', t - 0.16, t + 0.16, direction=k[-1], strength=0.7, sfx='whoosh'))
            elif k == 'flash': P.append(fx_('sk-flash', t - 0.04, t + 0.22, color=R.get('flash_color'), strength=0.45))
            else: P.append(fx_('sk-wipe', t - 0.24, t + 0.2, kind=R.get('wipe', 'stripes'), colors=R.get('wipe_colors')))
        if n: notes.add(f'{n} jump cuts smoothed with transitions (house rule)')
    # 6. notifications
    if R.get('notify'):
        apps = ['Messages', 'Notes', 'Reminders', 'Mail', 'Calendar']
        items = [{'at': round(s[0]['s'], 2), 'app': apps[i % len(apps)], 'title': ['You', 'Note to self', 'Reminder', 'Inbox', 'Today'][i % 5],
                  'body': phrase(s, 9)} for i, s in enumerate(sents)]
        t0 = items[0]['at'] if items else 0
        for it in items: it['at'] = round(it['at'] - t0, 2)
        P.append(fx_('sk-notify', t0, END, items=items, keep=2, theme=R.get('notify_theme', 'light')))
    # 7. hook + captions
    if R.get('hook') and sents:
        P.append(fx_('sk-hook', 0, min(3.2, END), text=a.hook or phrase(sents[0], 7).rstrip('.…'), style=R.get('hook_style', 'box'), sfx=None))
    if R.get('lower_third'):
        P.append(fx_('sk-lower-third', 0.4, min(END, 3.6), text=a.name or 'Your Name', sub=a.title or 'Creator'))
    if R.get('captions'):
        P.append(fx_('sk-captions', min(3.2, END) if R.get('hook') else 0, END, words=wp, style=R['captions'], pos=R.get('caption_pos', 'low'), color=R.get('caption_color'), cfg=R.get('caption_cfg'),
                     hide=hide or None))
    # 8. frame + finish
    if R.get('frame'):
        P.append(fx_('sk-frame', 0, END, kind=R['frame'], title=a.title, handle=a.handle, text=a.label or R.get('frame_text'), total=END if R['frame'] == 'progress' else None,
                     color=R.get('accent') if R['frame'] == 'progress' else None))
    if R.get('progress') and R.get('frame') != 'progress':
        P.append(fx_('sk-frame', 0, END, kind='progress', total=END, color=R.get('accent')))
    if R.get('finish'): P.append(fx_('sk-finish', 0, END, **finish_opts(R['finish'])))
    return {'style': style, 'video': os.path.abspath(video), 'words': wp, 'notes': sorted(notes), 'effects': P}


ORDER = ['sk-furnish', 'sk-punch', 'sk-card', 'lean-in', 'slow-push', 'locked-on', 'spotlight', 'sk-grade', 'sk-kinetic', 'backdrop-word', 'crayon-write', 'huge-strike', 'sk-cutaway']
TAIL = ['sk-wipe', 'sk-flash', 'sk-frame', 'sk-finish']


def order_plan(eff):
    def k(d):
        n = d['fx']
        if n == 'sk-graphic' and d.get('behind'): return (0, ORDER.index('sk-kinetic'), d['start'])
        if n == 'sk-graphic': return (1, -1, d['start'])  # before the captions, so a card claims their space first
        if n in ORDER: return (0, ORDER.index(n), d['start'])
        if n in TAIL: return (2, TAIL.index(n), d['start'])
        return (1, 0, d['start'])
    return sorted(eff, key=k)


def render(plan_path, src, dst, still=None, width=1080, sfx=True, sfx_gain=0.6, lufs=-14.0):
    plan = json.load(open(plan_path)); eff = plan.get('effects', plan) if isinstance(plan, dict) else plan
    eff = order_plan(eff)
    for d in eff:
        if d['fx'] == 'sk-graphic': render_graphic(d['graphic'], d.get('vars'))
        if d['fx'] == 'sk-furnish' and d.get('track', True) and not (d.get('track_file') and os.path.isfile(d['track_file'])):
            d['track_file'] = furnish.compute_track(src, float(d['start']), float(d['end']), float(d.get('horizon', 0.45)))
    ev = sfx_events(eff) if (sfx and not still) else []  # checked up front, so a bad sound name warns before the long render
    tmpd = tempfile.mkdtemp(); tp = os.path.join(tmpd, 'plan.json'); json.dump({'effects': eff}, open(tp, 'w'))
    out = dst if (still or not (sfx or lufs)) else os.path.join(tmpd, 'render.mp4')
    argv = ['fx.py', '--plan', tp, src, out, '--width', str(width)] + (['--still', still] if still else [])
    old = sys.argv; sys.argv = argv
    try: fx.main()
    finally: sys.argv = old
    if not still and (sfx or lufs):
        mix_sfx(out, ev, dst, sfx_gain, lufs)
        if ev: print(f'Added {len(ev)} sound effects.')
        if lufs: print(f'Voice levelled to {lufs:g} LUFS.')
    if not still: print('Finished:', dst)
    shutil.rmtree(tmpd, ignore_errors=True)


# ======================================================================
# measure a reference video (learned from jasonc00person/claude-copy-style, MIT)
# ======================================================================
def look_stats(video, start=0.0, seconds=60.0, fps=2.0):
    """Pace and picture statistics of up to `seconds` of a video."""
    dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', video], capture_output=True, text=True).stdout or 0)
    seconds = max(0.5, min(seconds, dur - start))
    r = subprocess.run(['ffmpeg', '-nostdin', '-hide_banner', '-ss', str(start), '-t', str(seconds), '-i', video, '-an', '-vf', "select='gt(scene,0.3)',showinfo",
                        '-f', 'null', '-'], capture_output=True, text=True)
    cuts = [float(x) for x in re.findall(r'pts_time:([\d.]+)', r.stderr)]
    raw = subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-ss', str(start), '-t', str(seconds), '-i', video, '-vf', f'fps={fps},scale=96:96:force_original_aspect_ratio=decrease',
                          '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    px = np.frombuffer(raw, np.uint8).reshape(-1, 3).astype(np.float32) / 255
    if not len(px): sys.exit(f'Could not read {video}')
    lum = px @ LUMA; mx, mn = px.max(1), px.min(1); sat = np.where(mx > 0.04, (mx - mn) / np.maximum(mx, 1e-6), 0)
    mid = (lum > 0.25) & (lum < 0.8)
    q = (px * 15.99).astype(int); key = q[:, 0] * 256 + q[:, 1] * 16 + q[:, 2]
    vals, counts = np.unique(key, return_counts=True); order = np.argsort(-counts)
    hexs = lambda k: '#%02X%02X%02X' % tuple(int((x + 0.5) * 16) for x in (k // 256, (k // 16) % 16, k % 16))
    pal = [(hexs(vals[i]), round(float(counts[i]) / len(key) * 100, 1)) for i in order[:8]]
    bold = [(hexs(vals[i]), round(float(counts[i]) / len(key) * 100, 2)) for i in order[:200]
            if (lambda c: max(c) > 0.35 and (max(c) - min(c)) / max(c) > 0.5)(((vals[i] // 256) / 15, ((vals[i] // 16) % 16) / 15, (vals[i] % 16) / 15))][:4]
    return {'seconds': round(seconds, 2), 'cuts_per_min': round(len(cuts) / seconds * 60, 1), 'avg_shot': round(seconds / (len(cuts) + 1), 2), 'cuts': [round(c, 2) for c in cuts],
            'luma_mean': round(float(lum.mean()), 3), 'black': round(float(np.percentile(lum, 2)), 3), 'white': round(float(np.percentile(lum, 98)), 3),
            'contrast': round(float(lum.std()), 3), 'saturation': round(float(sat.mean()), 3),
            'warmth': round(float((px[mid, 0] - px[mid, 2]).mean()) if mid.any() else 0.0, 3), 'palette': pal, 'bold': bold}


def match_recipe(ref, mine):
    """A starting recipe that moves `mine` toward the look and pace of `ref`."""
    g = dict(sat=round(float(np.clip(ref['saturation'] / max(mine['saturation'], 0.02), 0, 1.6)), 2),
             con=round(float(np.clip(ref['contrast'] / max(mine['contrast'], 0.02), 0.75, 1.45)), 2),
             warm=round(float(np.clip((ref['warmth'] - mine['warmth']) / 0.065, -1.2, 1.2)), 2),
             lift=round(float(np.clip(ref['black'] - mine['black'], 0, 0.12)), 3),
             crush=round(float(np.clip(mine['white'] - ref['white'], 0, 0.1)), 3),
             expo=round(float(np.clip(ref['luma_mean'] / max(mine['luma_mean'], 0.05) - 1, -0.4, 0.4)), 2), sh=[0, 0, 0], hi=[0, 0, 0])
    cpm = ref['cuts_per_min']
    pace = ({'camera': 'alternate', 'zoom': 1.15, 'punch_sfx': 'whoosh', 'jumpcut': True, 'emphasis_gap': 3.0} if cpm >= 20 else
            {'camera': 'gentle', 'zoom': 1.08, 'punch_sfx': 'whoosh', 'emphasis_gap': 4.0} if cpm >= 8 else
            {'camera': 'push', 'zoom': 1.06, 'emphasis_gap': 5.5})
    accent = ref['bold'][0][0] if ref['bold'] else None
    return {'grade_custom': g, **pace, **({'accent': accent, 'caption_color': accent} if accent else {})}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd')
    sub.add_parser('list')
    p = sub.add_parser('graphic', help='your graphics library: list | new <name> | test <name> [--vars JSON] [--over video --at s]')
    p.add_argument('action', choices=['list', 'new', 'test']); p.add_argument('name', nargs='?'); p.add_argument('--vars', default='{}')
    p.add_argument('--over'); p.add_argument('--at', type=float, default=1.0); p.add_argument('--out')
    p = sub.add_parser('measure', help='pace + picture numbers of a reference video; with --against, a starting recipe for your footage')
    p.add_argument('reference'); p.add_argument('--against'); p.add_argument('--from', dest='start', type=float, default=0.0)
    p.add_argument('--seconds', type=float, default=60.0); p.add_argument('--out')
    p = sub.add_parser('prep'); p.add_argument('video'); p.add_argument('--jumpcut', action='store_true')
    p.add_argument('--max-gap', type=float, default=0.3)
    p = sub.add_parser('plan'); p.add_argument('style'); p.add_argument('video'); p.add_argument('--images')
    p.add_argument('--title'); p.add_argument('--handle'); p.add_argument('--name'); p.add_argument('--hook'); p.add_argument('--label'); p.add_argument('--out')
    p.add_argument('--furnish', action='append', default=[], metavar='ROOM@START[-END]',
                   help='on request: furniture flies into the empty room (living, bedroom, dining, office) from START seconds')
    p.add_argument('--furnish-opts', default='{}', help='JSON options for --furnish: center, horizon, scale, items, add, rug, from...')
    p = sub.add_parser('furnish', help='virtual staging on any walkthrough: furniture flies into the empty room and lands on the floor')
    p.add_argument('video'); p.add_argument('out'); p.add_argument('--room', default='living'); p.add_argument('--at', type=float, default=0.5)
    p.add_argument('--until', type=float); p.add_argument('--opts', default='{}', help='JSON: center, horizon, scale, items, add, rug, from, gap, fly...')
    p.add_argument('--grid', action='store_true', help='only save a check picture (horizon, 1 m floor grid, footprints) of the first frame')
    p.add_argument('--still'); p.add_argument('--no-sfx', action='store_true')
    p = sub.add_parser('render'); p.add_argument('plan'); p.add_argument('video'); p.add_argument('out'); p.add_argument('--still')
    p.add_argument('--width', type=int, default=1080); p.add_argument('--no-sfx', action='store_true'); p.add_argument('--sfx-gain', type=float, default=0.6)
    p.add_argument('--lufs', type=float, default=-14, help='voice loudness target (TikTok/Reels: -14); 0 leaves the sound as it is')
    a = ap.parse_args()
    for k in ('video', 'plan'):  # a mistyped path otherwise surfaces as a confusing ffprobe/ValueError traceback
        v = getattr(a, k, None)
        if v and not os.path.isfile(v):
            near = [f for f in os.listdir(os.path.dirname(v) or '.') if os.path.splitext(f)[0] == os.path.splitext(os.path.basename(v))[0]]
            sys.exit(f"No such file: {v}" + (f" (did you mean {', '.join(near)}?)" if near else ''))
    if a.cmd == 'list':
        for k, v in all_styles().items(): print(f"{k:24s} {'(yours) ' if v.get('custom') else ''}{v['about']}")
    elif a.cmd == 'graphic':
        if a.action == 'list':
            for d in GRAPHICS_DIRS:
                if not os.path.isdir(d): continue
                for g in sorted(os.listdir(d)):
                    if g.startswith('_') or not os.path.isfile(os.path.join(d, g, 'index.html')): continue
                    i = graphic_info(os.path.join(d, g)); mine = d == GRAPHICS_DIRS[0]
                    print(f"{g:22s} {'(yours) ' if mine else ''}{i.get('kind', '')}, {i['duration']} s, on {i.get('on', 'emphasis')}: {i.get('description', '')}")
                    print(f"{'':22s} variables: {', '.join(v['id'] for v in i['variables'])}" + (f"   style: {i['style']}" if i.get('style') else ''))
        elif a.action == 'new':
            if not a.name: sys.exit('Name it: style.py graphic new <name>')
            dst = os.path.join(GRAPHICS_DIRS[0], a.name)
            if os.path.exists(dst): sys.exit(f'{dst} already exists: edit it.')
            shutil.copytree(os.path.join(os.path.dirname(HERE), 'graphics', '_starter'), dst)
            print(f'New graphic: {dst}/index.html (+ graphic.json). Rewrite it in the style, then: style.py graphic test {a.name} --over <video>')
        else:
            out = a.out or f'{a.name}_test.jpg'
            print('Sheet ->', graphic_sheet(a.name, json.loads(a.vars), out, a.over, a.at))
    elif a.cmd == 'measure':
        ref = look_stats(a.reference, a.start, a.seconds); res = {'reference': ref}
        print(f"Reference ({ref['seconds']} s): {ref['cuts_per_min']} cuts a minute, a shot every {ref['avg_shot']} s")
        print(f"  picture: brightness {ref['luma_mean']}, blacks {ref['black']}, whites {ref['white']}, contrast {ref['contrast']}, saturation {ref['saturation']}, warmth {ref['warmth']:+}")
        print('  main colours: ' + ', '.join(f'{h} {s}%' for h, s in ref['palette'][:6]))
        if ref['bold']: print('  small but bold (often the accent): ' + ', '.join(f'{h} {s}%' for h, s in ref['bold']))
        if a.against:
            mine = look_stats(a.against); res['yours'] = mine; res['recipe'] = match_recipe(ref, mine)
            print(f"Yours: brightness {mine['luma_mean']}, contrast {mine['contrast']}, saturation {mine['saturation']}, warmth {mine['warmth']:+}")
            print('Starting recipe (edit it, then save it as one of your styles):'); print(json.dumps(res['recipe'], indent=1))
        out = a.out or os.path.splitext(a.reference)[0] + '.measure.json'
        json.dump(res, open(out, 'w'), indent=1); print('->', out)
    elif a.cmd == 'prep':
        if a.jumpcut: jumpcut(a.video, max_gap=a.max_gap)
        else:
            ws = get_words(a.video); print(f'{len(ws)} words -> {words_path(a.video)}')
    elif a.cmd == 'plan':
        plan = build_plan(a.style, a.video, a)
        end = max([float(d['end']) for d in plan['effects']] or [0.0])
        for spec in a.furnish: plan['effects'].insert(0, furnish_entry(spec, json.loads(a.furnish_opts), end))
        out = a.out or os.path.splitext(a.video)[0] + f'_{a.style}.json'
        json.dump(plan, open(out, 'w'), indent=1)
        print(f'Plan with {len(plan["effects"])} layers -> {out}')
        for n in plan['notes']: print('NOTE:', n)
        if all_styles().get(a.style, {}).get('jumpcut') and '_cut' not in os.path.basename(a.video):
            print('TIP: this style is made for jump cuts. Run `prep <video> --jumpcut` first and plan the _cut.mp4.')
        for d in plan['effects']:
            extra = d.get('text') or d.get('kind') or d.get('look') or d.get('style') or ''
            print(f"  {d['start']:6.2f}-{d['end']:6.2f}  {d['fx']:16s} {extra}")
    elif a.cmd == 'furnish':
        dur = fx.probe(a.video)[2]
        d = {'fx': 'sk-furnish', 'start': a.at, 'end': a.until or dur, 'room': a.room, **json.loads(a.opts)}
        if a.grid:
            fr, fps, _, sw, sh = fx.probe(a.video); W = 1080 if sw <= sh else int(round(1080 * sw / sh / 2)) * 2; H = int(round(W * sh / sw / 2)) * 2
            frame = None
            for i, f in enumerate(fx.read_frames(a.video, W, H, fr)):
                if i >= int(round(a.at * fps)): frame = f; break
            out = os.path.splitext(a.out)[0] + '_grid.png'
            cv2.imwrite(out, cv2.cvtColor(furnish.grid_preview(frame, d), cv2.COLOR_RGB2BGR)); print('Check picture:', out); return
        tp_ = os.path.splitext(a.out)[0] + '_furnish.json'; json.dump({'effects': [d]}, open(tp_, 'w'), indent=1)
        render(tp_, a.video, os.path.splitext(a.out)[0] + '.png' if a.still else a.out, a.still, 1080, not a.no_sfx, 0.6, 0)
    elif a.cmd == 'render':
        render(a.plan, a.video, a.out, a.still, a.width, not a.no_sfx, a.sfx_gain, a.lufs)
    else:
        ap.print_help()


if __name__ == '__main__':
    main()
