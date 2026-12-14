"""Gerber tracks by net (atopile writes TO.N attributes), and a measure of
how much a net runs beside others on its layer or over/under others on the
layer 0.1 mm away (JLC04161H-3313: top/inner 1, inner 2/bottom)."""
import collections, io, math, re, zipfile

LAYERS = ["front", "inner_1", "inner_2", "back"]
TIGHT = {"front": "inner_1", "inner_1": "front", "inner_2": "back", "back": "inner_2"}


def parse(text):
    dec = int(re.search(r'%FSLAX\d(\d)Y', text).group(1))
    net = None; ap = {}; cur = None; x = y = None; segs = []; inreg = False
    for blk in re.split(r'\*', text):
        blk = re.sub(r'^[%\s]+', '', blk)
        if not blk:
            continue
        if blk.startswith('TO.N,'):
            net = blk[5:]; continue
        if blk.startswith('TD'):
            net = None; continue
        m = re.match(r'ADD(\d+)C,([\d.]+)', blk)
        if m:
            ap[m.group(1)] = float(m.group(2)); continue
        m = re.match(r'D(\d+)$', blk)
        if m and int(m.group(1)) >= 10:
            cur = m.group(1); continue
        if blk == 'G36':
            inreg = True; continue
        if blk == 'G37':
            inreg = False; continue
        m = re.match(r'(?:G0?1)?X(-?\d+)Y(-?\d+)D0([123])', blk)
        if m:
            nx, ny, d = int(m.group(1)) / 10 ** dec, int(m.group(2)) / 10 ** dec, m.group(3)
            if not inreg and d == '1' and x is not None and net and cur in ap:
                segs.append((net, x, y, nx, ny, ap[cur]))
            x, y = nx, ny
    return segs


def load(zpath):
    z = zipfile.ZipFile(zpath)
    out = {}
    for l in LAYERS:
        name = next(n for n in z.namelist() if n.endswith(f"{l}_conductor.gbr"))
        out[l] = parse(z.read(name).decode())
    return out


def _grid(segs):
    g = collections.defaultdict(list)
    for s in segs:
        _, x0, y0, x1, y1, _ = s
        for gx in range(int(math.floor(min(x0, x1))) - 1, int(math.floor(max(x0, x1))) + 2):
            for gy in range(int(math.floor(min(y0, y1))) - 1, int(math.floor(max(y0, y1))) + 2):
                g[(gx, gy)].append(s)
    return g


def _dist(px, py, s):
    _, x0, y0, x1, y1, _ = s
    dx, dy = x1 - x0, y1 - y0
    t = 0 if dx == dy == 0 else max(0, min(1, ((px - x0) * dx + (py - y0) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - (x0 + t * dx), py - (y0 + t * dy))


def _parallel(a, b):
    ax, ay, bx, by = a[3] - a[1], a[4] - a[2], b[3] - b[1], b[4] - b[2]
    la, lb = math.hypot(ax, ay), math.hypot(bx, by)
    return la and lb and abs(ax * bx + ay * by) / (la * lb) > 0.95


_grids = {}


def coupling(layers, victim, quiet, gap=0.25):
    if id(layers) not in _grids:
        _grids[id(layers)] = {l: _grid(layers[l]) for l in LAYERS}
    G = _grids[id(layers)]
    same, broad, total = collections.Counter(), collections.Counter(), 0.0
    for l in LAYERS:
        for s in layers[l]:
            if s[0] != victim:
                continue
            _, x0, y0, x1, y1, w = s
            ln = math.dist((x0, y0), (x1, y1)); total += ln
            k = max(1, int(ln / 0.1))
            for i in range(k):
                px, py = x0 + (x1 - x0) * (i + .5) / k, y0 + (y1 - y0) * (i + .5) / k
                cell = (int(math.floor(px)), int(math.floor(py)))
                for a in G[l].get(cell, []):
                    if a[0] != victim and a[0] not in quiet and _parallel(s, a) and _dist(px, py, a) <= w / 2 + a[5] / 2 + gap:
                        same[a[0]] += ln / k; break
                for a in G[TIGHT[l]].get(cell, []):
                    if a[0] != victim and a[0] not in quiet and _parallel(s, a) and _dist(px, py, a) <= gap:
                        broad[a[0]] += ln / k; break
    return total, same, broad
