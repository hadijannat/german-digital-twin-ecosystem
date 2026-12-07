"""Build viz/v3-icons.js: the pieces v3-live.js needs to bring the dome icons and city windows alive.

Everything is cut from the untouched plate (assets/poster/base-v3-plate.png); the plate file never changes.
  - patch : the dome with its icon (or the moving part of it) filled in by diffusion, alpha only where the icon was
  - sprite: the rigid part of an icon that only translates (car body, turbine casing)
  - arm   : the robot arm as four rigid parts of original pixels (upper arm, forearm, two fingers) that rotate
  - banks : small lit window panes per district, grouped into office banks that switch together
Coordinates are plate pixels (1376x768); v3-live.js maps them to the page.

Run: python3 scripts/build_v3_icons.py [--debug DIR]
"""
import argparse
import base64
import io
import json
from pathlib import Path

import numpy as np
import scipy.ndimage as nd
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
PLATE = ROOT / 'assets/poster/base-v3-plate.png'
OUT = ROOT / 'viz/v3-icons.js'

# Hand-traced on the plate from 10x crops.
CAR = {
    'box': (286, 302, 354, 364),
    'body': [(293, 326), (300, 320), (318, 318), (330, 322), (343, 331), (347, 338), (345, 345),
             (333, 350), (318, 351), (305, 343), (293, 338)],
    # wheel ellipses: cx, cy, rx, ry, tilt (deg)
    'wheels': [(298.8, 332.8, 3.9, 5.6, 12), (322.5, 344.0, 4.4, 5.6, 12), (329.6, 341.0, 3.2, 4.2, 12)],
}
ROBOT = {
    'box': (476, 268, 540, 316),
    'dome': (510, 297),  # glass centre, as DOME_P in v3-live.js
    # arm above the pedestal; the base disc and pedestal stay baked
    'arm': [(489, 281), (492, 276), (500, 275), (515, 280), (528, 282), (535, 293), (533, 300), (526, 301),
            (520, 293), (516, 291), (514, 304), (503, 304), (498, 292)],
    # rigid parts in draw order: bone (plate px) and how far from it the part reaches; a pixel goes to the
    # nearest bone. Pivots: shoulder (507.5, 302.5), elbow (496.5, 282.5), wrist (522.5, 285.5).
    'parts': {'armUpper': ((507.5, 302.5), (496.5, 282.5), 6.0), 'armFingA': ((520, 287), (525, 299), 3.5),
              'armFingB': ((522, 286), (528.5, 294.5), 3.5), 'armFore': ((494, 282), (524, 285), 5.5)},
}
TURBINE = {
    'box': (822, 272, 886, 326),
    'engine': [(830, 300), (832, 290), (837, 284), (848, 281), (866, 280), (876, 283), (880, 292), (877, 302),
               (867, 310), (852, 317), (841, 319), (833, 313)],
    'fan': (841.5, 301.5, 6.6, 10.2),  # intake face to replace with a dark disc (inside the lip)
}
CUBE = {  # the AAS glass cube at the hub: outer frame, measured on a 4x crop (v3-live.js CUBE_HEX)
    'box': (640, 372, 738, 486),
    'hex': [(688, 381), (727, 405), (727, 453), (688, 476), (649, 453), (649, 405)],
}
# Window facades, hand-traced as parallelograms: top-left, top-right, bottom-left corner (plate px).
FACADES = {
    'research': [
        ((202, 136), (220, 144), (202, 184)), ((226, 141), (248, 132), (226, 192)),
        ((252, 101), (270, 106), (252, 158)), ((274, 106), (296, 98), (274, 160)),
        ((313, 61), (338, 69), (313, 107)), ((340, 69), (364, 61), (340, 117)),
        ((403, 123), (420, 130), (403, 170)), ((422, 130), (439, 122), (422, 172)),
        ((433, 149), (457, 158), (433, 196)), ((459, 158), (481, 150), (459, 198)),
        # lower and front buildings (proposed by Antigravity, checked on an overlay of the plate)
        ((372, 102), (386, 107), (372, 152)), ((388, 107), (401, 102), (388, 152)),
        ((313, 108), (338, 117), (313, 152)), ((340, 117), (364, 109), (340, 146)),
        ((332, 152), (352, 160), (332, 186)), ((354, 160), (384, 148), (354, 188)),
        ((248, 188), (282, 202), (248, 212)), ((284, 202), (314, 190), (284, 214)),
        ((311, 204), (340, 216), (311, 228)), ((343, 216), (374, 204), (343, 229)),
        ((372, 192), (404, 204), (372, 214)), ((406, 204), (434, 192), (406, 215)),
    ],
    'adopters': [
        ((558, 142), (589, 154), (558, 178)), ((596, 154), (616, 147), (596, 176)),
        ((613, 107), (636, 115), (613, 146)), ((638, 115), (660, 107), (638, 155)),
        ((612, 168), (634, 175), (612, 191)), ((636, 175), (659, 168), (636, 192)),
        ((668, 99), (706, 88), (668, 134)), ((716, 112), (739, 120), (716, 150)), ((741, 120), (764, 112), (741, 150)),
        ((669, 198), (685, 202), (669, 210)), ((691, 200), (707, 196), (691, 211)),
        ((717, 179), (735, 185), (717, 192)), ((744, 183), (763, 176), (744, 196)),
        ((666, 139), (710, 139), (666, 151)), ((766, 150), (788, 158), (766, 184)),  # rotunda band, right factory
    ],
    'enablers': [
        ((905, 130), (924, 136), (905, 192)), ((927, 138), (953, 128), (927, 190)),
        ((965, 94), (984, 100), (965, 162)), ((987, 100), (1007, 94), (987, 168)),
        ((1026, 62), (1043, 64), (1022, 136)), ((1045, 64), (1059, 58), (1045, 140)),
        ((1078, 98), (1099, 104), (1078, 158)), ((1101, 100), (1115, 86), (1101, 160)),
        ((1130, 114), (1148, 120), (1130, 146)), ((1150, 120), (1165, 113), (1150, 148)),
        ((1125, 146), (1148, 154), (1125, 192)), ((1150, 152), (1170, 144), (1150, 194)),
        ((1071, 170), (1097, 180), (1071, 206)),
        ((1000, 154), (1040, 168), (1000, 190)), ((1042, 168), (1072, 156), (1042, 190)),  # glass atrium
        ((942, 180), (972, 192), (942, 206)), ((974, 192), (998, 182), (974, 207)),  # low server hall
        ((1100, 180), (1126, 168), (1100, 206)),
    ],
}
LAMP = {'research': (167, 243, 208), 'adopters': (254, 240, 138), 'enablers': (233, 213, 255)}
WARM = (255, 247, 237)  # a few warm-white offices in research and enablers
ICE = (224, 247, 255)
# Highway deck (radar sweep), as v3-live.js: the deck outline, the domes on it and the pipes across it.
DECK = [(197, 356), (389, 288), (991, 287), (1178, 356), (873, 448), (483, 448)]
DOMES = [(320, 334, 30), (510, 297, 30), (854, 297, 29), (1067, 338, 29)]
PIPE_PTS = [[(686, 320), (627, 323), (530, 359), (463, 386), (443, 391), (420, 387), (343, 361), (332, 356)],
            [(686, 320), (627, 323), (547, 350), (523, 330), (513, 325)],
            [(690, 322), (743, 328), (818, 355), (843, 332)],
            [(690, 322), (743, 328), (840, 363), (913, 390), (940, 395), (963, 390), (1040, 365), (1055, 360)]]
BEACONS = {'research': [(339, 51), (275, 83)], 'adopters': [(706, 87), (739, 95)],
           'enablers': [(1043, 51), (1100, 79), (986, 74)]}


def poly_mask(poly, box, grow=0):
    x0, y0, x1, y1 = box
    im = Image.new('L', (x1 - x0, y1 - y0), 0)
    ImageDraw.Draw(im).polygon([(x - x0, y - y0) for x, y in poly], fill=255)
    m = np.array(im) > 0
    return nd.binary_dilation(m, iterations=grow) if grow else m


def ellipse_mask(cx, cy, rx, ry, tilt, box):
    x0, y0, x1, y1 = box
    yy, xx = np.mgrid[y0:y1, x0:x1] + 0.5
    a = np.radians(tilt)
    dx, dy = xx - cx, yy - cy
    u = dx * np.cos(a) + dy * np.sin(a)
    v = -dx * np.sin(a) + dy * np.cos(a)
    return (u / rx) ** 2 + (v / ry) ** 2 <= 1


def inpaint(rgb, mask, iters=4000):
    """Fill mask by repeated 4-neighbour averaging (harmonic fill); pixels outside the mask stay fixed."""
    out = rgb.copy()
    out[mask] = rgb[~mask].mean(axis=0)
    for _ in range(iters):
        avg = (np.roll(out, 1, 0) + np.roll(out, -1, 0) + np.roll(out, 1, 1) + np.roll(out, -1, 1)) / 4
        out[mask] = avg[mask]
    return out


def feather(mask, grow=1, blur=0.8):
    m = nd.binary_dilation(mask, iterations=grow) if grow else mask
    return np.clip(nd.gaussian_filter(m.astype(float), blur) * 1.15, 0, 1)


def png_uri(rgb, alpha):
    a = np.dstack([np.clip(rgb, 0, 255), np.clip(alpha * 255, 0, 255)]).round().astype(np.uint8)
    buf = io.BytesIO()
    Image.fromarray(a, 'RGBA').save(buf, 'PNG', optimize=True)
    return 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode()


def piece(rgb, alpha, box, debug, name):
    if debug:
        a = np.dstack([np.clip(rgb, 0, 255), alpha * 255]).astype(np.uint8)
        Image.fromarray(a, 'RGBA').resize(((box[2] - box[0]) * 8, (box[3] - box[1]) * 8), Image.NEAREST) \
            .save(debug / f'{name}.png')
    return {'x': box[0], 'y': box[1], 'src': png_uri(rgb, alpha)}


def crop(plate, box):
    x0, y0, x1, y1 = box
    return plate[y0:y1, x0:x1].copy()


def seg_dist(p, q, box):
    """Distance of every pixel centre in box to the segment p-q."""
    yy, xx = np.mgrid[box[1]:box[3], box[0]:box[2]] + 0.5
    p, v = np.array(p, float), np.subtract(q, p)
    t = np.clip(((xx - p[0]) * v[0] + (yy - p[1]) * v[1]) / (v @ v), 0, 1)
    return np.hypot(xx - p[0] - t * v[0], yy - p[1] - t * v[1])


def arm_parts(src, bg, arm, b, debug):
    """The baked arm as rigid sprites of original pixels, drawn over the empty glass in v3-live.js.
    Alpha is where the arm differs from the glass, kept within reach of a bone; each pixel goes to its
    nearest bone (forearm favoured, so it owns the elbow cap). The forearm is drawn last, so the parts under
    its two joints also keep a copy of the opaque pixels it covers there: swinging opens no gap.
    Returns the parts, the close fill and its hole (the patch)."""
    yy, xx = np.mgrid[b[1]:b[3], b[0]:b[2]] + 0.5
    near = lambda p, r: np.hypot(xx - p[0], yy - p[1]) <= r
    d = np.abs(src - bg).max(axis=2)
    soft = np.clip((d - 6) / 30, 0, 1) * arm * near(ROBOT['dome'], 26.5)  # the glass rim is never arm
    names = list(ROBOT['parts'])
    dist = np.stack([seg_dist(p, q, b) - (1.0 if k == 'armFore' else 0)
                     for k, (p, q, _) in ROBOT['parts'].items()])
    reach = np.stack([dist[i] <= ROBOT['parts'][k][2] for i, k in enumerate(names)])
    lab = np.where(reach, dist, np.inf).argmin(axis=0)
    fore = names.index('armFore')
    under = {'armUpper': near((496.5, 282.5), 6), 'armFingA': near((522.5, 285.5), 4),
             'armFingB': near((522.5, 285.5), 4)}
    owns = []
    for i, k in enumerate(names):
        own = reach[i] & (lab == i) & (soft > 0.02)
        own = nd.binary_fill_holes(nd.binary_closing(own, iterations=1)) & reach[i]
        if k in under:  # the forearm's opaque pixels over this part's joint
            own |= reach[i] & (lab == fore) & under[k] & (soft > 0.9)
        owns.append(own)
    # Second pass: refill only under the arm (parts plus any arm signal no bone reaches), grown 3 px, so the empty
    # glass comes from the glass right beside the arm, not from the rim and the shadow wedge the rough fill reached.
    grown = [nd.binary_dilation(own) for own in owns]
    hole = nd.binary_dilation(np.logical_or.reduce(owns) | (soft > 0.02), iterations=3)
    assert not ((soft > 0.1) & ~hole).any(), 'arm pixels left baked'
    fill = inpaint(src, hole)
    # The arm's glow in that 3 px ring goes with the nearest part, as colour over the fill (c = fill + (src -
    # fill) / a), so it moves with the arm and the rest pose is still the plate.
    d = np.abs(src - fill).max(axis=2)
    ring = hole & ~np.logical_or.reduce(grown)
    a_ring = np.clip(d / 24, 0, 1) * ring
    near_part = dist.argmin(axis=0)
    out = {}
    for i, (k, g) in enumerate(zip(names, grown)):
        # Colour is the plate's own pixel, so a binary matte is exact at rest. Grown by 1 px, the soft rim of
        # its resampled edge lands on its neighbour or on near-glass pixels, never on a bright outline.
        # Kept at plate resolution: the canvas then resamples it the way the page resamples the plate, so the
        # rest pose matches (a 4x supersampled cut drifted further from the plate and gained no crispness).
        glow = a_ring * (near_part == i)
        alpha = np.maximum(g.astype(float), glow)
        safe = np.where(glow > 0, glow, 1)[..., None]
        rgb = np.where((glow > 0)[..., None], fill + (src - fill) / safe, src)
        ys, xs = np.nonzero(alpha)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        pb = tuple(int(v) for v in (b[0] + x0, b[1] + y0, b[0] + x1, b[1] + y1))
        out[k] = piece(rgb[y0:y1, x0:x1], alpha[y0:y1, x0:x1], pb, debug, k)
    return out, fill, hole


def build_icons(plate, debug):
    out = {}
    # Car: erase the whole car; the body (wheels filled in) translates; v3-live.js crossfades baked to drawn wheels.
    b = CAR['box']
    src = crop(plate, b)
    car = poly_mask(CAR['body'], b, grow=2)
    wheels = np.zeros_like(car)
    for w in CAR['wheels']:
        wheels |= ellipse_mask(*w, b)
    wheels = nd.binary_dilation(wheels, iterations=1)
    out['carPatch'] = piece(inpaint(src, car), feather(car, 2), b, debug, 'car_patch')
    out['carBody'] = piece(inpaint(src, wheels), feather(car, 1), b, debug, 'car_body')
    # The baked wheels, faded out as the drawn ones fade in. The matte is the fill's hole, so at rest it is exact.
    out['carWheels'] = piece(src, wheels.astype(float), b, debug, 'car_wheels')

    # Robot: erase the arm; v3-live.js puts the original arm back as four rigid parts and swings them.
    b = ROBOT['box']
    src = crop(plate, b)
    arm = poly_mask(ROBOT['arm'], b, grow=2)
    # A rough fill over the whole arm finds the parts; the patch is the second, closer fill (see arm_parts).
    # Its matte is hard: the fill equals the plate at the hole's edge, so there is no seam to feather.
    parts, fill, hole = arm_parts(src, inpaint(src, arm), arm, b, debug)
    out['robotPatch'] = piece(fill, hole.astype(float), b, debug, 'robot_patch')
    out.update(parts)

    # Turbine: erase the engine; the casing (fan face darkened) translates; v3-live.js crossfades baked to drawn fan.
    b = TURBINE['box']
    src = crop(plate, b)
    eng = poly_mask(TURBINE['engine'], b, grow=2)
    fx, fy, frx, fry = TURBINE['fan']
    fan = ellipse_mask(fx, fy, frx, fry, 0, b)
    casing = src.copy()
    dark = np.percentile(src[fan], 15, axis=0)
    yy, xx = np.mgrid[b[1]:b[3], b[0]:b[2]] + 0.5
    rr = np.sqrt(((xx - fx) / frx) ** 2 + ((yy - fy) / fry) ** 2)
    shade = (0.75 + 0.35 * rr)[..., None] * dark
    casing[fan] = shade[fan]
    out['turbinePatch'] = piece(inpaint(src, eng), feather(eng, 2), b, debug, 'turbine_patch')
    out['turbineCasing'] = piece(casing, feather(eng, 1), b, debug, 'turbine_casing')
    out['turbineFace'] = piece(src, fan.astype(float), b, debug, 'turbine_face')  # baked fan, faded out likewise

    # AAS cube: the glass cube floats a couple of px. Sprite = original pixels inside its outer frame (grown 4 px,
    # so the frame's glow comes along; 5 px for the sprite, see below); patch = the same region filled column by column from the pixels just
    # above and below it. Behind the cube everything runs vertically (thread beam, side rays), so a straight
    # vertical blend is right where a harmonic fill would pinch the beam. Both mattes are binary: exact at rest.
    b = CUBE['box']
    src = crop(plate, b)
    hole = poly_mask(CUBE['hex'], b, grow=4)
    fill = src.copy()
    for x in range(hole.shape[1]):
        ys = np.nonzero(hole[:, x])[0]
        if ys.size:
            y0, y1 = ys.min(), ys.max()
            assert y0 >= 3 and y1 + 4 <= hole.shape[0], 'cube box too tight for the column fill'
            top, bot = src[max(y0 - 3, 0):y0, x].mean(axis=0), src[y1 + 1:y1 + 4, x].mean(axis=0)
            f = ((np.arange(y0, y1 + 1) - y0 + 1) / (y1 - y0 + 2))[:, None]
            fill[y0:y1 + 1, x] = top * (1 - f) + bot * f
    out['cubePatch'] = piece(fill, hole.astype(float), b, debug, 'cube_patch')
    # One px wider than the patch: at rest the patch's resampled edge sits under opaque cube pixels, and the
    # cube's own soft edge falls on the plate, so the still frame is the plate.
    out['cube'] = piece(src, nd.binary_dilation(hole).astype(float), b, debug, 'cube')
    return out


TAKE_PART = {'research': 0.75, 'adopters': 1.0, 'enablers': 0.75}  # the gold city has the fewest facades


def build_lattice(plate, debug):
    """The highway deck's own wireframe (lines and nodes, not the glass between them, the pipes, the thread or the
    domes) as an alpha matte in one pale cyan. v3-live.js sweeps a band of light through it."""
    lum = plate.mean(axis=2)
    hp = lum - nd.gaussian_filter(lum, 3)
    m = Image.new('L', plate.shape[1::-1], 0)
    ImageDraw.Draw(m).polygon(DECK, fill=1)
    keep = np.asarray(m, bool) & (plate[..., 2] > plate[..., 0] + 40)
    yy, xx = np.mgrid[0:plate.shape[0], 0:plate.shape[1]] + 0.5
    for x, y, r in DOMES:
        keep &= np.hypot(xx - x, yy - y) > r + 2
    keep &= (xx < 652) | (xx > 724)  # the digital thread and the AAS cube
    for pts in PIPE_PTS:
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            v = np.array([bx - ax, by - ay], float)
            t = np.clip(((xx - ax) * v[0] + (yy - ay) * v[1]) / (v @ v), 0, 1)
            keep &= np.hypot(xx - ax - t * v[0], yy - ay - t * v[1]) > 9
    a = np.clip((hp - 6) / 20, 0, 1) * keep
    ys, xs = np.nonzero(a > 0.02)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    rgb = np.broadcast_to(np.array(ICE, float) * 0.55 + np.array([56, 189, 248]) * 0.45, (y1 - y0, x1 - x0, 3))
    if debug:
        Image.fromarray(np.clip(plate * 0.3 + a[..., None] * rgb[0, 0], 0, 255).astype(np.uint8)) \
            .crop((180, 270, 1200, 460)).save(debug / 'lattice.png')
    print(f'lattice: {(a > 0.02).sum()} px')
    return {'x': int(x0), 'y': int(y0), 'src': png_uri(rgb, a[y0:y1, x0:x1])}


def build_banks(plate, debug):
    """Office banks: on each facade (floors of ~9 px, bays of ~14 px) runs of 2-3 bays on one floor switch
    together; a run often hands on to the run above 0.18 s later. A bank's lamp sprite lights its window
    pixels plus a two-scale bloom onto the wall. Per bank: start s and hold (s), steady glow lo, height v
    in its district (0 top, 1 bottom) for the arrival wave."""
    lum = plate @ np.array([0.299, 0.587, 0.114])
    banks = []
    preview = np.zeros_like(plate)
    yy, xx = np.mgrid[0:plate.shape[0], 0:plate.shape[1]] + 0.5
    for di, (d, faces) in enumerate(FACADES.items()):
        # one generator per district, so a change in one district never reshuffles the next
        rng = np.random.default_rng(7 if di == 0 else [7, di])
        n_d = len(banks)
        for tl, tr, bl in faces:
            o, eu, ev = np.array(tl, float), np.subtract(tr, tl), np.subtract(bl, tl)
            inv = np.linalg.inv(np.array([eu, ev]).T)
            u, v = np.tensordot(inv, np.array([xx - o[0], yy - o[1]]), axes=1)  # 0..1 across the face
            face = (u >= 0) & (u < 1) & (v >= 0) & (v < 1)
            p30, p97 = np.percentile(lum[face], [30, 97])
            w = np.clip((lum - p30) / max(p97 - p30, 1), 0, 1) * face  # window pixels, not walls
            rows = max(1, round(np.linalg.norm(ev) / 9))
            cols = max(1, round(np.linalg.norm(eu) / 14))
            cuts = [0]
            while cuts[-1] < cols:
                cuts.append(min(cols, cuts[-1] + int(rng.integers(2, 4))))
            below = {}
            for r in reversed(range(rows)):  # bottom floor first, so a run can hand on upward
                for j, (c0, c1) in enumerate(zip(cuts, cuts[1:])):
                    if rng.random() > TAKE_PART[d]:  # the share of runs that take part
                        continue
                    run = face & (v * rows >= r) & (v * rows < r + 1) & (u * cols >= c0) & (u * cols < c1)
                    a = np.where(run, w, 0)
                    if a.max() < 0.2:
                        continue
                    if j in below and rng.random() < 0.5:
                        s, hold = below[j][0] + 0.18, below[j][1]
                    else:
                        s, hold = float(rng.uniform(0, 8)), float(rng.uniform(2.0, 3.5))
                    below[j] = (s, hold)
                    alpha = np.clip(np.maximum.reduce([a, nd.gaussian_filter(a, 1.4) * 0.6,
                                                       nd.gaussian_filter(a, 3.2) * 0.25]), 0, 1)
                    ys, xs = np.nonzero(alpha > 0.02)
                    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
                    k = rng.random()
                    col = np.array(LAMP[d], float)
                    if k < 0.12 and d != 'adopters':
                        col = np.array(WARM, float)
                    elif k > 0.88:  # a few hero offices burn almost white
                        col = (col + 255) / 2
                    rgb = np.broadcast_to(col, (y1 - y0, x1 - x0, 3))
                    banks.append({'d': d, 's': round(s % 8, 2), 'hold': round(hold, 2),
                                  'lo': 0.3 if rng.random() < 1 / 3 else 0, 'cy': (y0 + y1) / 2,
                                  'x': int(x0), 'y': int(y0), 'src': png_uri(rgb, alpha[y0:y1, x0:x1])})
                    preview[y0:y1, x0:x1] += rgb * alpha[y0:y1, x0:x1, None]
        mine = banks[n_d:]
        top, bot = min(b['cy'] for b in mine), max(b['cy'] for b in mine)
        for b in mine:
            b['v'] = round((b.pop('cy') - top) / (bot - top), 2)
        print(f'{d}: {len(faces)} facades, {len(mine)} banks')
    gain = (np.minimum(255, plate + preview) - plate) @ np.array([0.299, 0.587, 0.114])
    print(f'all banks lit: +{gain.sum() / 1000:.0f}k luminance after clipping, on {(gain > 8).sum()} px')
    if debug:
        lit = np.clip(plate + preview * 0.8, 0, 255).astype(np.uint8)
        Image.fromarray(lit).crop((180, 40, 1210, 230)).resize((2060, 380), Image.LANCZOS).save(debug / 'banks.png')
    return banks


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--debug', type=Path)
    args = ap.parse_args()
    if args.debug:
        args.debug.mkdir(parents=True, exist_ok=True)
    plate = np.array(Image.open(PLATE).convert('RGB'), float)
    data = {'icons': build_icons(plate, args.debug), 'banks': build_banks(plate, args.debug), 'beacons': BEACONS,
            'lattice': build_lattice(plate, args.debug)}
    OUT.write_text('// Generated by scripts/build_v3_icons.py from assets/poster/base-v3-plate.png. Do not edit.\n'
                   f'window.V3_ICONS = {json.dumps(data, separators=(",", ":"))};\n')
    print(f'wrote {OUT.relative_to(ROOT)} ({OUT.stat().st_size / 1024:.0f} KB)')


if __name__ == '__main__':
    main()
