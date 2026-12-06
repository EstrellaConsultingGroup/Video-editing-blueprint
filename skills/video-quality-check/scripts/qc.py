#!/usr/bin/env python3
"""Quality check for a finished short-form video (9:16 talking head).

  python qc.py final.mp4 [--words words.json] [--sheet sheet.jpg] [--json report.json] [--lufs -14]

Checks: format, audio (loudness, true peak, range, dead air), picture (black / frozen frames),
face position (under the app's top bar, face tracking) and, with --words, whether the captions
match what is heard (re-transcribes the finished audio). Writes a contact sheet with the app safe
zone and face boxes drawn on, so you can look for captions or graphics on the face.
Exit code 1 when any check FAILs.
Safe zone (TikTok / Reels / Shorts UI on 1080x1920), adapted from blotato/contentskills (MIT).
"""
import argparse, json, os, re, subprocess, sys

SAFE = dict(left=35, top=220, right=1045, rightLow=945, split=1160, bottom=1470, captionBottom=1660)
HERE = os.path.dirname(os.path.abspath(__file__))
FX_MODELS = os.path.expanduser('~/.claude/skills/effects/models')
results = []


def add(check, level, msg, fix='', at=None):
    results.append(dict(check=check, level=level, msg=msg, fix=fix, at=at))


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, stdin=subprocess.DEVNULL)


def probe(path):
    p = run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type,width,height,r_frame_rate:format=duration',
             '-of', 'json', path])
    j = json.loads(p.stdout or '{}')
    v = next((s for s in j.get('streams', []) if s['codec_type'] == 'video'), None)
    a = next((s for s in j.get('streams', []) if s['codec_type'] == 'audio'), None)
    return v, a, float(j.get('format', {}).get('duration', 0))


def check_format(v, dur):
    if not v:
        add('format', 'FAIL', 'no video stream'); return
    w, h = int(v['width']), int(v['height'])
    n, d = (int(x) for x in v['r_frame_rate'].split('/'))
    fps = n / d if d else 0
    if h <= w: add('format', 'FAIL', f'not portrait ({w}x{h})', 'render 9:16')
    elif abs(w / h - 9 / 16) > 0.01: add('format', 'WARN', f'not 9:16 ({w}x{h}); apps will crop or pad')
    if w < 1080: add('format', 'WARN', f'draft size ({w} wide)', 'final render at 1080x1920')
    if fps and not any(abs(fps - f) < 0.05 for f in (23.976, 24, 25, 29.97, 30, 50, 59.94, 60)):
        add('format', 'WARN', f'odd frame rate {fps:.2f}')
    if dur < 3: add('format', 'FAIL', f'under 3 s ({dur:.1f} s)')
    elif dur > 180: add('format', 'WARN', f'over 3 min ({dur:.0f} s); Shorts/Reels limits')


def check_audio(path, a, dur, target, first_word):
    if not a:
        add('audio', 'FAIL', 'no audio track'); return
    p = run(['ffmpeg', '-nostdin', '-hide_banner', '-i', path, '-vn', '-af', 'ebur128=peak=true', '-f', 'null', '-'])
    tail = p.stderr[p.stderr.rfind('Summary:'):]
    g = lambda k: (lambda m: float(m.group(1)) if m else None)(re.search(k + r':\s+(-?[\d.]+|-inf)', tail))
    I, LRA, TP = g('I'), g('LRA'), g('Peak')
    if I is None or I < -60:
        add('audio', 'FAIL', 'silent or unreadable audio'); return
    if I < target - 7: add('audio', 'FAIL', f'too quiet: {I:.1f} LUFS (house level {target})', 'normalise: ffmpeg -af loudnorm=I=-14:TP=-1:LRA=9')
    elif I > target + 4: add('audio', 'FAIL', f'too loud: {I:.1f} LUFS (house level {target})', 'normalise: ffmpeg -af loudnorm=I=-14:TP=-1:LRA=9')
    elif abs(I - target) > 2: add('audio', 'WARN', f'loudness {I:.1f} LUFS, house level {target}')
    if TP is not None and TP > -0.5: add('audio', 'WARN', f'true peak {TP:.1f} dBFS (over -0.5): may distort after upload', 'loudnorm with TP=-1, or lower --sfx-gain')
    if LRA is not None and LRA > 10: add('audio', 'WARN', f'loudness range {LRA:.1f} LU (over 10): some parts much quieter', 'compress / loudnorm')
    p = run(['ffmpeg', '-nostdin', '-hide_banner', '-i', path, '-vn', '-af', 'silencedetect=noise=-40dB:d=0.4', '-f', 'null', '-'])
    starts = [float(x) for x in re.findall(r'silence_start: (-?[\d.]+)', p.stderr)]
    ends = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', p.stderr)]
    for s, e in zip(starts, ends + [dur] * (len(starts) - len(ends))):
        s = max(s, 0)
        if s < 0.05 and e > 0.6:
            add('audio', 'WARN', f'{e:.1f} s of silence before the first word', 'trim the start (prep --jumpcut)', at=0)
        elif e - s > 1.5 and e < dur - 0.1:
            add('audio', 'WARN', f'dead air {s:.1f}-{e:.1f} s ({e - s:.1f} s)', 'cut the pause (prep --jumpcut)', at=round(s, 2))
    if first_word is not None and first_word > 0.6:
        add('audio', 'WARN', f'first word at {first_word:.1f} s', 'start on the first word: the hook must land in the first second')


def check_picture(path, dur):
    p = run(['ffmpeg', '-nostdin', '-hide_banner', '-i', path, '-an', '-vf',
             'blackdetect=d=0.1:pic_th=0.97,freezedetect=n=0.003:d=2', '-f', 'null', '-'])
    for m in re.finditer(r'black_start:([\d.]+) black_end:([\d.]+)', p.stderr):
        s, e = float(m.group(1)), float(m.group(2))
        if s > 0.05 and e < dur - 0.3:  # fades in/out are fine
            add('picture', 'WARN', f'black frames {s:.2f}-{e:.2f} s', 'a layer failed to draw, or a gap between cuts', at=round(s, 2))
    for m in re.finditer(r'freeze_start: ([\d.]+)', p.stderr):
        s = float(m.group(1))
        add('picture', 'WARN', f'nothing moves for 2 s+ from {s:.1f} s', 'add a zoom, a graphic or a cut', at=round(s, 2))


def sample_faces(path, dur, fps=2.0):
    """Returns [(t, frame_bgr, (x, y, w, h) or None)] scaled to 1080 wide."""
    try:
        import cv2, numpy as np
    except ImportError:
        add('face-tracking', 'WARN', 'OpenCV not available: face checks skipped (use the effects .venv python)'); return []
    model = os.path.join(FX_MODELS, 'yunet.onnx')
    cap = cv2.VideoCapture(path)
    W = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)); H = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    s = 1080 / W if W else 1; w2, h2 = 1080, int(round(H * s))
    fd = cv2.FaceDetectorYN.create(model, '', (w2, h2), 0.6, 0.3, 20) if os.path.exists(model) else None
    out, t = [], 0.25
    while t < dur:
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000); ok, fr = cap.read()
        if not ok: break
        fr = cv2.resize(fr, (w2, h2)); box = None
        if fd is not None:
            _, faces = fd.detect(fr)
            if faces is not None and len(faces):
                f = max(faces, key=lambda f: f[2] * f[3]); box = tuple(float(v) for v in f[:4])
        out.append((t, fr, box)); t += 1 / fps
    return out


def check_faces(samples):
    if not samples: return
    H = samples[0][1].shape[0]; top = SAFE['top'] * H / 1920
    found = [x for x in samples if x[2]]
    if len(found) < 0.7 * len(samples):
        add('face-tracking', 'WARN', f'face found in {len(found)}/{len(samples)} sampled frames',
            'normal for cutaways / b-roll; otherwise the face may be covered or out of frame')
    high = [t for t, _, b in found if b[1] - 0.25 * b[3] < top]  # forehead ~25% above the detected box
    if len(high) >= 2:
        add('face-top-bar', 'FAIL', f'face under the app top bar (above y {SAFE["top"]}) at {", ".join(f"{t:.1f}" for t in high[:6])} s',
            'lower the punch-in zoom, or zoom toward a point lower on the face', at=high[0])


def sheet(samples, out, n=12):
    if not samples: return
    import cv2, numpy as np
    pick = [samples[round(i * (len(samples) - 1) / max(n - 1, 1))] for i in range(min(n, len(samples)))]
    tiles = []
    for t, fr, box in pick:
        im = fr.copy(); H, W = im.shape[:2]; k = H / 1920
        y = lambda v: int(v * k)
        cv2.rectangle(im, (SAFE['left'], y(SAFE['top'])), (SAFE['right'], y(SAFE['bottom'])), (0, 255, 0), 3)
        cv2.line(im, (0, y(SAFE['captionBottom'])), (W, y(SAFE['captionBottom'])), (0, 200, 255), 3)
        cv2.rectangle(im, (SAFE['rightLow'], y(SAFE['split'])), (W, H), (0, 0, 255), 3)
        if box:
            x0, y0, bw, bh = (int(v) for v in box)
            cv2.rectangle(im, (x0, y0 - int(0.25 * bh)), (x0 + bw, y0 + bh), (255, 0, 255), 4)
        cv2.putText(im, f'{t:.1f}s', (40, H - 40), cv2.FONT_HERSHEY_SIMPLEX, 3, (255, 255, 255), 8)
        tiles.append(cv2.resize(im, (270, int(270 * H / W))))
    cols = 6; rows = [tiles[i:i + cols] for i in range(0, len(tiles), cols)]
    blank = np.zeros_like(tiles[0])
    grid = np.vstack([np.hstack(r + [blank] * (cols - len(r))) for r in rows])
    cv2.imwrite(out, grid, [cv2.IMWRITE_JPEG_QUALITY, 85])


def load_words(p):
    w = json.load(open(p)); w = w.get('words', w) if isinstance(w, dict) else w
    return [dict(text=x.get('w', x.get('word', x.get('text', ''))), start=float(x.get('s', x.get('start', 0)))) for x in w]


def norm(w):
    return re.sub(r"[^a-z0-9']", '', w.lower())


def merge_numbers(ws):
    out = []
    for w in ws:
        if not w: continue
        if out and w.isdigit() and len(w) == 3 and out[-1].isdigit(): out[-1] += w  # "2" ",000" -> "2000"
        else: out.append(w)
    return out


def check_heard(path, words_path):
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        add('captions-heard', 'WARN', 'faster-whisper not installed: skipped'); return
    cap = merge_numbers(norm(w['text']) for w in load_words(words_path))
    m = WhisperModel('base', device='cpu', compute_type='int8')
    segs, _ = m.transcribe(path, word_timestamps=True)
    heard = merge_numbers(norm(w.word) for s in segs for w in (s.words or []))
    import difflib
    sm = difflib.SequenceMatcher(a=cap, b=heard, autojunk=False)
    diff = [(cap[i1:i2], heard[j1:j2]) for op, i1, i2, j1, j2 in sm.get_opcodes() if op != 'equal']
    bad = sum(max(len(a), len(b)) for a, b in diff); rate = bad / max(len(cap), 1)
    eg = '; '.join(f'"{" ".join(a)}" vs heard "{" ".join(b)}"' for a, b in diff[:4])
    if rate > 0.08 and bad >= 3: add('captions-heard', 'FAIL', f'captions differ from the audio on {rate:.0%} of words: {eg}', 'fix the words JSON (names, numbers) and re-render')
    elif diff: add('captions-heard', 'WARN', f'{len(diff)} small differences: {eg}', 'check these words')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('video'); ap.add_argument('--words', help='the words JSON the captions were made from')
    ap.add_argument('--sheet', help='contact sheet path (default <video>_qc.jpg)')
    ap.add_argument('--json', help='also write the report as JSON'); ap.add_argument('--lufs', type=float, default=-14)
    ap.add_argument('--no-faces', action='store_true')
    a = ap.parse_args()
    v, au, dur = probe(a.video)
    check_format(v, dur)
    first = None
    if a.words and os.path.exists(a.words):
        w = load_words(a.words); first = w[0]['start'] if w else None
    check_audio(a.video, au, dur, a.lufs, first)
    check_picture(a.video, dur)
    if not a.no_faces and v:
        samples = sample_faces(a.video, dur)
        check_faces(samples)
        sp = a.sheet or os.path.splitext(a.video)[0] + '_qc.jpg'
        sheet(samples, sp)
        if samples: print(f'sheet: {sp}  (green = graphics safe zone, orange line = lowest caption line, red = app buttons, magenta = face)')
    if a.words and os.path.exists(a.words): check_heard(a.video, a.words)
    order = {'FAIL': 0, 'WARN': 1}
    results.sort(key=lambda r: order[r['level']])
    for r in results:
        print(f"{r['level']:4}  {r['check']:15} {r['msg']}" + (f"\n      fix: {r['fix']}" if r['fix'] else ''))
    fails = sum(r['level'] == 'FAIL' for r in results)
    print(f"\n{'PASS' if not fails else 'FAIL'}: {fails} fail, {len(results) - fails} warn ({dur:.1f} s)")
    if a.json: json.dump(dict(video=a.video, duration=dur, results=results), open(a.json, 'w'), indent=1)
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
