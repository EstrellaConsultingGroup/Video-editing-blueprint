"""Run `blender -b [file.blend] --python script.py -- args` through the bpy module."""
import os, runpy, sys, traceback

import bpy

args = sys.argv[1:]
if '--version' in args or '-v' in args:
    print(f'Blender {bpy.app.version_string}  (bpy module)'); sys.exit(0)

scene, script, expr, exit_code, rest = None, None, None, 0, []
i = 0
while i < len(args):
    a = args[i]
    if a == '--':
        rest = args[i:]; break
    if a in ('-b', '--background', '-noaudio', '--factory-startup'): pass
    elif a == '--python-exit-code': exit_code = int(args[i + 1]); i += 1
    elif a in ('--python', '-P'): script = args[i + 1]; i += 1
    elif a == '--python-expr': expr = args[i + 1]; i += 1
    elif a in ('-t', '--threads'):
        bpy.context.preferences.system.use_auto_threads = True; i += 1  # bpy sizes its own thread pool
    elif a.endswith('.blend'): scene = a
    else: print(f'blender shim: ignoring unsupported option {a}', file=sys.stderr)
    i += 1

if scene: bpy.ops.wm.open_mainfile(filepath=os.path.abspath(scene))
sys.argv = ['blender'] + args  # scripts read their own options after "--"
try:
    if expr: exec(compile(expr, '<python-expr>', 'exec'), {'__name__': '__main__'})
    if script:
        sys.path.insert(0, os.path.dirname(os.path.abspath(script)))
        runpy.run_path(script, run_name='__main__')
except SystemExit as e:
    sys.exit(e.code)
except Exception:
    traceback.print_exc(); sys.exit(exit_code or 0)
