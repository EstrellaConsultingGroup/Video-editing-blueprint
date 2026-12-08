"""Render the furniture kit for the `sk-furnish` effect: realistic cut-outs (transparent PNGs) of staged furniture,
each from a few angles, made on the CPU with Blender (Cycles) and openhouse-3d's procedural furniture builders (MIT).

Run it with openhouse-3d's Blender (bash ~/.claude/skills/openhouse-3d/setup.sh first):
  ~/.claude/skills/openhouse-3d/bin/blender -b --python furniture_kit.py -- [--out DIR] [--items sofa,plant] [--samples 48]

Writes DIR/<item>_<yaw>.webp (cropped to the piece, with transparency) and DIR/kit.json: for every sprite the floor point under the piece's
centre (anchor, in sprite pixels), pixels per metre there, and the piece's real size, so the effect can stand it on a
floor at the right size. Front of every piece = towards the camera at yaw 0; yaw > 0 turns the piece to face the
viewer's right. Everything is generated from code: no photos, no third-party models.
"""
import argparse, json, math, os, sys

import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

OH = os.environ.get('OPENHOUSE_DIR', os.path.expanduser('~/.claude/skills/openhouse-3d/repo'))
sys.path.insert(0, OH)
from archviz import mesh as _mesh, materials as M, stagekit as sk, furnish as fu, plants as pl  # noqa: E402
from archviz.mesh import MB  # noqa: E402

YAWS = (0, 30, -30, 60, -60)
EL = 22.0  # camera elevation in degrees (an eye-level phone a few metres away)


# ------------------------------------------------------------------ materials (a warm, light luxury palette)
_mc = {}
def mat(key):
    if key in _mc: return _mc[key]
    f = {
        'cream':     lambda: M.fabric('KitCream', (0.40, 0.33, 0.25, 1), sheen=0.5),
        'boucle':    lambda: M.fabric('KitBoucle', (0.70, 0.67, 0.60, 1), weave=140.0, bump=0.5),
        'caramel':   lambda: M.leather('KitCaramel', (0.42, 0.22, 0.10, 1), rough=0.5),
        'terracotta': lambda: M.fabric('KitTerracotta', (0.36, 0.11, 0.045, 1)),
        'sage':      lambda: M.fabric('KitSage', (0.17, 0.22, 0.13, 1)),
        'linen':     lambda: M.linen('KitLinen', (0.80, 0.78, 0.74, 1)),
        'oatmeal':   lambda: M.fabric('KitOatmeal', (0.45, 0.38, 0.29, 1)),
        'walnut':    lambda: M.wood('KitWalnut', light=(0.30, 0.17, 0.09, 1), dark=(0.17, 0.09, 0.05, 1), grain_axis='X', rough=0.45),
        'oak':       lambda: M.wood('KitOak', light=(0.66, 0.50, 0.33, 1), dark=(0.52, 0.37, 0.22, 1), grain_axis='X', rough=0.5),
        'marble':    lambda: M.marble('KitMarble'),
        'travertine': lambda: M.travertine('KitTravertine'),
        'brass':     lambda: M.new_mat('KitBrass', (0.80, 0.62, 0.34, 1), rough=0.28, metal=1.0),
        'black':     lambda: M.new_mat('KitBlack', (0.02, 0.02, 0.022, 1), rough=0.35, coat=0.2),
        'glass':     lambda: M.new_mat('KitSmoke', (0.05, 0.05, 0.05, 1), rough=0.05, transmission=0.6),
        'shade':     lambda: M.new_mat('KitShade', (0.95, 0.92, 0.85, 1), rough=0.9, subsurface=0.2, emit=(1.0, 0.86, 0.62, 1), emit_str=1.5),
    }[key]
    _mc[key] = f(); return _mc[key]


# ------------------------------------------------------------------ pieces: each draws at the origin, front = -Y
def sofa():
    so, pil = MB(), MB()
    sk.track_sofa(so, pil, 0, 0, 0.0, w=2.2, d=0.92, mi=0, mi_leg=1, mi_button=0, seat_h=0.45, back_h=0.84, arm_h=0.60)
    so.build('sofa', [mat('cream'), mat('walnut')], smooth=True)
    L = sk.F(pil, 0, 0, 0.0)
    for i, (lx, k) in enumerate(((-0.72, 0), (-0.38, 1), (0.40, 1), (0.74, 0))):
        L.pillow(lx, 0.16, 0.70, 0.46, 0.46, 0.15, k, pitch=1.25, lrot=0.1 * (1 if lx < 0 else -1), seed=7 + i)
    pil.build('sofa_pillows', [mat('terracotta'), mat('sage')], smooth=True)
    return 2.2, 0.92


def armchair():
    so, pil = MB(), MB()
    sk.track_sofa(so, pil, 0, 0, 0.0, w=0.95, d=0.88, mi=0, mi_leg=1, seats=1, tufts=False, seat_h=0.44, back_h=0.80, arm_h=0.58)
    so.build('armchair', [mat('boucle'), mat('oak')], smooth=True)
    return 0.95, 0.88


def coffee_table():
    t = MB()
    t.cylinder(0, 0, 0.36, 0.42, 0.52, seg=64, mi=0)
    t.cylinder(0, 0, 0.0, 0.36, 0.26, 0.22, seg=48, mi=1)
    t.build('coffee_table', [mat('marble'), mat('travertine')], smooth=True, bevel=0.008)
    b = MB(); b.box(-0.12, 0.10, -0.06, 0.12, 0.42, 0.47, 0); b.box(-0.10, 0.08, -0.05, 0.11, 0.47, 0.50, 1)  # two books
    b.build('books', [mat('sage'), mat('linen')])
    v = MB(); v.lathe(0.24, 0.10, 0.42, [(0.0, 0.0), (0.06, 0.0), (0.075, 0.06), (0.05, 0.16), (0.03, 0.2), (0.0, 0.2)], seg=32, mi=0)
    v.build('vase', [mat('black')], smooth=True)
    return 1.04, 1.04


def side_table():
    t = MB(); t.lathe(0, 0, 0, [(0.0, 0.0), (0.20, 0.0), (0.20, 0.04), (0.11, 0.16), (0.09, 0.30), (0.11, 0.44), (0.24, 0.50),
                               (0.24, 0.55), (0.0, 0.55)], seg=48, mi=0)
    t.build('side_table', [mat('travertine')], smooth=True, bevel=0.006)
    return 0.48, 0.48


def floor_lamp():
    l = MB()
    l.cylinder(0, 0, 0.0, 0.025, 0.17, seg=40, mi=0)
    l.cylinder(0, 0, 0.025, 1.38, 0.012, seg=12, mi=0)
    l.build('lamp_metal', [mat('brass')], smooth=True)
    s = MB(); s.cylinder(0, 0, 1.30, 1.62, 0.21, 0.19, seg=48, mi=0)
    s.build('lamp_shade', [mat('shade')], smooth=True)
    return 0.42, 0.42


def plant():
    pl.potted('plant', (0, 0, 0), kind='fiddle', height=1.75, pot='ceramic', seed=5, spread=1.35)
    return 0.6, 0.6


def dining_set():
    top, wood, ch, seat = MB(), MB(), MB(), MB()
    fu.parquet_table(top, wood, 0, 0, 0.0, w=1.8, d=0.95, h=0.76, mi_top=0, mi_wood=0, mi_top2=0)
    top.build('table_top', [mat('oak')]); wood.build('table_base', [mat('oak')])
    for x, y, r in ((-0.45, -0.72, 0.0), (0.45, -0.72, 0.0), (-0.45, 0.72, math.pi), (0.45, 0.72, math.pi)):
        fu.panel_back_chair(ch, seat, x, y, r, mi=0, mi_seat=0)
    ch.build('chairs', [mat('walnut')], smooth=True); seat.build('seats', [mat('oatmeal')], smooth=True)
    return 1.8, 2.0


def bed():
    b, m, p = MB(), MB(), MB()
    sk.platform_bed(b, 0, 0, 0.0, 1.62, 2.10, mi=0, head_h=1.15)
    b.build('bed_frame', [mat('oak')], smooth=False, bevel=0.006)
    sk.mattress(m, 0, -0.02, 0.0, 1.52, 2.03, 0.30, 0.56, mi=0)
    L = sk.F(m, 0, 0, 0.0)
    L.rbox(-0.80, 0.80, -1.06, 0.45, 0.50, 0.60, 0.05, 1, puff=0.3)            # duvet
    L.rbox(-0.82, 0.82, -1.08, -0.45, 0.58, 0.63, 0.03, 2, puff=0.2)          # folded throw at the foot
    m.build('bed_linen', [mat('linen'), mat('linen'), mat('oatmeal')], smooth=True)
    L = sk.F(p, 0, 0, 0.0)
    for i, lx in enumerate((-0.38, 0.38)):
        L.pillow(lx, 0.78, 0.72, 0.66, 0.44, 0.18, 0, pitch=1.2, seed=20 + i)
    L.pillow(0, 0.60, 0.70, 0.50, 0.34, 0.14, 1, pitch=1.1, seed=23)
    p.build('bed_pillows', [mat('linen'), mat('terracotta')], smooth=True)
    return 1.69, 2.17


def nightstand():
    n = MB(); sk.chest(n, 0, 0, 0.0, 0.50, 0.40, 0.56, mi=0, mi_pull=1, drawers=2, feet='square', pulls='knob')
    n.build('nightstand', [mat('oak'), mat('brass')], bevel=0.004)
    return 0.5, 0.4


def console():
    c, g = MB(), MB(); fu.media_console(c, g, 0, 0, 0.0, w=1.6, d=0.45, h=0.58, mi=0, mi_glass=0, mi_dark=1)
    c.build('console', [mat('walnut'), mat('black')], bevel=0.004); g.build('console_glass', [mat('glass')])
    return 1.6, 0.45


ITEMS = {'sofa': sofa, 'armchair': armchair, 'coffee_table': coffee_table, 'side_table': side_table, 'floor_lamp': floor_lamp,
         'plant': plant, 'dining_set': dining_set, 'bed': bed, 'nightstand': nightstand, 'console': console}


# ------------------------------------------------------------------ scene
def clear():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    for m in list(bpy.data.meshes): bpy.data.meshes.remove(m)


def setup(samples, res):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    try: sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception: pass
    sc.cycles.max_bounces = 6
    sc.render.film_transparent = True
    sc.render.resolution_x = sc.render.resolution_y = res; sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = -0.45
    try: sc.view_settings.look = 'AgX - Medium High Contrast'
    except Exception: pass
    w = sc.world or bpy.data.worlds.new('World'); sc.world = w; w.use_nodes = True if not w.use_nodes else True
    bg = w.node_tree.nodes.get('Background'); bg.inputs[0].default_value = (0.92, 0.93, 0.95, 1); bg.inputs[1].default_value = 0.55


def lights_and_camera(sc):
    for name, loc, power, size in (('Key', (-2.6, -3.2, 3.6), 900, 3.0), ('Fill', (3.2, -2.4, 2.2), 260, 4.0), ('Top', (0, 0.8, 3.8), 300, 3.0)):
        d = bpy.data.lights.new(name, 'AREA'); d.energy = power; d.size = size; d.color = (1.0, 0.97, 0.92)
        o = bpy.data.objects.new(name, d); sc.collection.objects.link(o); o.location = loc
        o.rotation_euler = (Vector((0, 0, 0.5)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    cd = bpy.data.cameras.new('Cam'); cd.lens = 50; cam = bpy.data.objects.new('Cam', cd); sc.collection.objects.link(cam); sc.camera = cam
    return cam


def bounds():
    lo, hi = Vector((1e9, 1e9, 1e9)), Vector((-1e9, -1e9, -1e9))
    for o in bpy.data.objects:
        if o.type != 'MESH': continue
        for c in o.bound_box:
            p = o.matrix_world @ Vector(c); lo = Vector(map(min, lo, p)); hi = Vector(map(max, hi, p))
    return lo, hi


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    ap = argparse.ArgumentParser(); ap.add_argument('--out', default=os.path.expanduser('~/.claude/brand/furniture'))
    ap.add_argument('--items', default=','.join(ITEMS)); ap.add_argument('--yaws', default=','.join(map(str, YAWS)))
    ap.add_argument('--samples', type=int, default=48); ap.add_argument('--res', type=int, default=900)
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    kp = os.path.join(a.out, 'kit.json'); kit = json.load(open(kp)) if os.path.isfile(kp) else {}
    from PIL import Image
    for name in a.items.split(','):
        for yaw in map(int, a.yaws.split(',')):
            clear(); _mesh.COLL.clear(); _mc.clear()
            sc = bpy.context.scene; setup(a.samples, a.res); cam = lights_and_camera(sc)
            w, d = ITEMS[name]()
            for o in bpy.data.objects:                     # turn the piece (not the camera, so the light stays put)
                if o.type == 'MESH' and o.parent is None: o.rotation_euler.z += math.radians(yaw)
            bpy.context.view_layer.update()
            lo, hi = bounds(); ctr = (lo + hi) / 2; rad = (hi - lo).length / 2
            dist = rad / math.tan(math.radians(39.6 / 2)) * 1.1
            el = math.radians(EL); tgt = Vector((0, 0, ctr.z * 0.9))
            cam.location = tgt + Vector((0, -math.cos(el) * dist, math.sin(el) * dist))
            cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
            bpy.context.view_layer.update()
            fn = f'{name}_{yaw:+d}.png'.replace('+0', '0'); path = os.path.join(a.out, fn)
            sc.render.filepath = path; bpy.ops.render.render(write_still=True)
            R = a.res
            def px(p): v = world_to_camera_view(sc, cam, Vector(p)); return v.x * R, (1 - v.y) * R
            ax, ay = px((0, 0, 0)); lx, _ = px((-0.5, 0, 0)); rx, _ = px((0.5, 0, 0))
            im = Image.open(path); bb = im.getchannel('A').point(lambda v: 255 if v > 6 else 0).getbbox()
            pad = 4; x0, y0, x1, y1 = max(0, bb[0] - pad), max(0, bb[1] - pad), min(R, bb[2] + pad), min(R, bb[3] + pad)
            wp = path[:-4] + '.webp'; im.crop((x0, y0, x1, y1)).save(wp, quality=92, alpha_quality=100, method=6); os.remove(path)
            kit[fn[:-4]] = {'item': name, 'yaw': yaw, 'file': fn[:-4] + '.webp', 'anchor': [round(ax - x0, 1), round(ay - y0, 1)],
                            'ppm': round(abs(rx - lx), 2), 'size_m': [w, d], 'elevation': EL}
            json.dump(kit, open(kp, 'w'), indent=1)
            print(f'  {fn}: {x1 - x0}x{y1 - y0}px', flush=True)
    print('Furniture kit:', a.out)


main()
