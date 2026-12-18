"""Tests for the before-and-after staging walkthrough (scripts/walkthrough.py).

  python -m pytest skills/video-styles/tests      or      python skills/video-styles/tests/test_walkthrough.py

They build the sample photo pair from the furniture kit, find the pieces, and render a small, short video.
"""
import json, os, subprocess, sys, tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'scripts'))
import sample_pair  # noqa: E402
import walkthrough as wt  # noqa: E402

SAMPLE_PIECES = os.path.join(HERE, '..', '..', '..', 'docs', 'walkthrough-sample', 'pieces.json')
_pair = {}


def pair():
    if not _pair:
        d = tempfile.mkdtemp(prefix='walkthrough-test-'); e, s = sample_pair.main(d)
        staged = wt.read_rgb(s); empty = wt.match_colour(wt.align(wt.read_rgb(e), staged), staged)
        _pair.update(dir=d, empty=empty, staged=staged)
    return _pair


def test_change_mask_finds_the_staging_only():
    p = pair(); m = wt.change_mask(p['empty'], p['staged'])
    H, W = m.shape
    assert 0.15 < m.mean() < 0.7                       # furniture, not the whole frame
    assert m[: int(0.12 * H), : int(0.12 * W)].mean() < 0.02   # the empty corner of the wall is unchanged


def test_auto_pieces():
    p = pair(); pieces = wt.find_pieces(p['empty'], p['staged'])
    assert 4 <= len(pieces) <= 12
    assert all(x['kind'] in wt.KINDS for x in pieces)
    assert any(x['kind'] in ('fly', 'drop') for x in pieces)
    cover = np.zeros_like(pieces[0]['mask'])
    for x in pieces:
        assert not (cover & x['mask']).any()            # pieces never overlap
        cover |= x['mask']


def test_pieces_file_keeps_order_and_kinds():
    p = pair(); boxes = json.load(open(SAMPLE_PIECES))
    pieces = wt.find_pieces(p['empty'], p['staged'], boxes=boxes)
    assert [x['kind'] for x in pieces] == [b['kind'] for b in boxes]
    rug, table = pieces[0], pieces[-1]
    assert table['mask'].sum() > 0 and not (rug['mask'] & table['mask']).any()   # the table sits on the rug, not in it


def test_render_small_video_ends_on_the_staged_room():
    p = pair(); out = os.path.join(p['dir'], 'small.mp4')
    pieces = wt.find_pieces(p['empty'], p['staged'], boxes=json.load(open(SAMPLE_PIECES)))
    wt.render(p['empty'], p['staged'], pieces, out, W=270, H=480, fps=12, pan=0.8, gap=0.3, fly=0.4, hold=1.5, sound=False)
    info = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=width,height:format=duration',
                           '-of', 'json', out], capture_output=True, text=True, check=True).stdout
    info = json.loads(info)
    assert (info['streams'][0]['width'], info['streams'][0]['height']) == (270, 480)
    assert 4.0 < float(info['format']['duration']) < 9.0
    # the last frame shows the whole staged photo in the middle band
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-sseof', '-0.1', '-i', out, '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                         capture_output=True, check=True).stdout
    last = np.frombuffer(raw, np.uint8).reshape(480, 270, 3).astype(np.float32)
    h = int(round(270 * p['staged'].shape[0] / p['staged'].shape[1])); y0 = (480 - h) // 2
    import cv2
    want = cv2.resize(p['staged'], (270, h), interpolation=cv2.INTER_AREA).astype(np.float32)
    assert np.abs(last[y0 + 4:y0 + h - 4, 4:-4] - want[4:-4, 4:-4]).mean() < 12


def test_still_sheet():
    p = pair(); out = os.path.join(p['dir'], 'check.png')
    pieces = wt.find_pieces(p['empty'], p['staged'])
    wt.render(p['empty'], p['staged'], pieces, out, W=270, H=480, still=[0.5, 3.0])
    assert os.path.getsize(out) > 1000


if __name__ == '__main__':
    for name, fn in list(globals().items()):
        if name.startswith('test_'): fn(); print('ok', name)
