"""Motion on the original 1920 × 1080 poster. All coordinates use its SVG viewBox."""

from bisect import bisect_right
from functools import lru_cache
from itertools import accumulate, pairwise
from math import cos, dist, hypot, pi

from PIL import ImageColor, ImageDraw


# Standards blue, core blue, dataspace turquoise, and OT amber from the poster.
LAYER_COLORS = {1: "#60A5FA", 2: "#38BDF8", 3: "#14E0D4", 4: "#F59E0B"}

# Bounds of the named glyphs in the original SVG, measured in Chrome with
# SVGTextContentElement.getExtentOfChar(). In particular, the Tractus-X name
# occupies only the final part of the much longer protocol-backbone text.
_GLYPHS = {
    "eclass": (1331, 850, 1393.28, 863.5),
    "idta": (974, 705, 1019.84, 728.5),
    "eclipse-tractus-x": (1306.80, 575.5, 1353.61, 586),
    "catena-x": (580, 491.5, 619.40, 504),
    "bmw-group": (1001.75, 290.1, 1046.05, 300.6),
}
ANCHORS = {name: (round((left + right) / 2), round((top + bottom) / 2))
           for name, (left, top, right, bottom) in _GLYPHS.items()}
_LEVEL = {"eclass": 1, "idta": 2, "eclipse-tractus-x": 3,
          "catena-x": 3, "bmw-group": 4}
SCENE_PAIRS = {
    1: ("eclass", "idta"),
    2: ("eclipse-tractus-x", "idta"),
    3: ("eclipse-tractus-x", "catena-x"),
    4: ("bmw-group", "catena-x"),
}


def _rim(cx, y_top, y_mid, y_front, w_back, w_mid, w_front):
    # Same top-deck vertices as chamfer_slab() in render_poster.py.
    return ((cx - w_back / 2, y_top), (cx + w_back / 2, y_top),
            (cx + w_mid / 2, y_mid), (cx + w_front / 2, y_front),
            (cx - w_front / 2, y_front), (cx - w_mid / 2, y_mid),
            (cx - w_back / 2, y_top))


_RIMS = {
    1: [_rim(1026, 796, 868, 942, 890, 1012, 868)],
    2: [_rim(992, 626, 686, 744, 796, 912, 788)],
    3: [_rim(1026, 404, 490, 566, 892, 1016, 886)],
    4: [_rim(cx, 224, 252, 328, 256, 324, 304) for cx in (682, 1026, 1370)],
}


def _mix(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


class _Track:
    """A rounded polyline with a length scale for constant-speed motion."""

    def __init__(self, waypoints):
        points = [waypoints[0]]
        for a, b, c in zip(waypoints, waypoints[1:], waypoints[2:]):
            radius = min(14, dist(a, b) / 2, dist(b, c) / 2)
            start = _mix(b, a, radius / dist(a, b))
            end = _mix(b, c, radius / dist(b, c))
            for i in range(9):
                t = i / 8
                points.append(_mix(_mix(start, b, t), _mix(b, end, t), t))
        points.append(waypoints[-1])
        self.points = points
        self.lengths = list(accumulate((dist(a, b) for a, b in pairwise(points)), initial=0))
        self.total = self.lengths[-1]

    def at(self, fraction):
        length = min(1, max(0, fraction)) * self.total
        i = min(len(self.points) - 2, bisect_right(self.lengths, length) - 1)
        return _mix(self.points[i], self.points[i + 1],
                    (length - self.lengths[i]) / (self.lengths[i + 1] - self.lengths[i]))

    def segment(self, start, end):
        lo = bisect_right(self.lengths, max(0, start) * self.total)
        hi = bisect_right(self.lengths, min(1, end) * self.total)
        return [self.at(start), *self.points[lo:hi], self.at(end)]


# The track ends meet the open sides of the focus brackets. Most of the long
# runs occupy the negative space between decks or follow their existing rims.
_WAYPOINTS = {
    1: [(1321, 857), (1305, 857), (1305, 812), (1275, 781),
        (926, 781), (912, 767), (912, 729), (924, 717), (964, 717)],
    2: [(1330, 594), (1316, 609), (1145, 609), (1118, 635),
        (1118, 680), (1096, 699), (1045, 699), (1030, 716)],
    3: [(1330, 594), (1315, 609), (596, 609), (502, 515),
        (502, 498), (570, 498)],
    4: [(1024, 309), (1024, 376), (1007, 393), (581, 393),
        (514, 462), (514, 485), (527, 498), (570, 498)],
}
_BADGE_HEIGHTS = (860, 676, 478, 212)
_MATTE = (3, 10, 19)
_IVORY = (244, 253, 255)


def _ink(color, opacity):
    return (*color, round(max(0, min(1, opacity)) * 255))


def _line(draw, points, color, width, opacity=1):
    draw.line(points, fill=_ink(color, opacity), width=width, joint="curve")


def _circle(draw, center, radius, color, opacity=1, outline_width=0):
    x, y = center
    bounds = (x - radius, y - radius, x + radius, y + radius)
    if outline_width:
        draw.ellipse(bounds, outline=_ink(color, opacity), width=outline_width)
    else:
        draw.ellipse(bounds, fill=_ink(color, opacity))


def _reveal(t):
    t = max(0, min(1, t))
    return t * t * (3 - 2 * t)


def _rise(progress, start, peak, release, rest):
    return (_reveal((progress - start) / (peak - start)) *
            (1 - _reveal((progress - release) / (rest - release))))


def layer_lifts(scene, progress):
    """Return each deck's upward displacement in original poster pixels."""
    lifts = dict.fromkeys(range(1, 5), 0)
    if scene == 0:
        for level in lifts:
            start = (level - 1) * .18
            lifts[level] = 32 * _rise(progress, start, start + .15,
                                       start + .23, start + .46)
    elif scene == 5:
        lift = 18 * _rise(progress, 0, .34, .66, 1)
        lifts = dict.fromkeys(lifts, lift)
    else:
        source, target = (_LEVEL[entity] for entity in SCENE_PAIRS[scene])
        # The source holds while the path draws. The arrival raises the target
        # as the first packet reaches it, leaving time for a second traversal.
        first = _rise(progress, .0, .25, .66, 1)
        second = _rise(progress, .39, .625, .82, 1)
        if source == target:
            lifts[source] = 26 * first + 8 * second
        else:
            lifts[source] = 35 * first
            lifts[target] = 34 * second

    # Compress the gap a little, then push the adjoining deck upward as well.
    # This keeps the edges distinct around the OPC dock and integrator ribbon.
    for level, clearance in ((1, 20), (2, 19), (3, 12)):
        lifts[level + 1] = max(lifts[level + 1], lifts[level] - clearance)
    return {level: round(lift) for level, lift in lifts.items()}


@lru_cache(maxsize=128)
def _posed_track(scene, source_lift, target_lift):
    waypoints = _WAYPOINTS[scene]
    lengths = list(accumulate((dist(a, b) for a, b in pairwise(waypoints)), initial=0))
    points = []
    for length, (x, y) in zip(lengths, waypoints):
        # The first/last runs keep the angle at which each glyph is approached.
        weight = _reveal((length / lengths[-1] - .10) / .80)
        lift = source_lift + (target_lift - source_lift) * weight
        points.append((x, y - lift))
    return _Track(points)


def _draw_deck(draw, level, strength, lift):
    if strength <= 0:
        return
    color = ImageColor.getrgb(LAYER_COLORS[level])
    for index, rim in enumerate(_RIMS[level]):
        rim = [(x, y - lift) for x, y in rim]
        # The original top-level districts have individual material colors.
        if level == 4:
            color = ImageColor.getrgb(("#2DD4A0", LAYER_COLORS[4], "#A78BFA")[index])
        illumination = min(1, lift / 34)
        draw.polygon(rim, fill=_ink(color, strength * .11 * illumination))
        _line(draw, rim, color, 12, strength * (.10 + .15 * illumination))
        _line(draw, rim, color, 5, strength * .86)
        _line(draw, rim[2:6], color, 2, strength * .92)
        # The luminous lower lip exposes the depth of the lifted slab.
        thickness = {1: 36, 2: 20, 3: 28, 4: 13}[level]
        lip = [(x, y + thickness) for x, y in rim[2:6]]
        _line(draw, lip, color, 8, strength * illumination * .24)
        _line(draw, lip, color, 3, strength * illumination * .84)


def _focus(draw, name, color, energy, lift):
    left, top, right, bottom = _GLYPHS[name]
    left, right = left - 9, right + 9
    top, bottom = top - 7 - lift, bottom + 7 - lift
    for x, sx in ((left, 1), (right, -1)):
        for y, sy in ((top, 1), (bottom, -1)):
            corner = [(x, y + 6 * sy), (x, y), (x + 12 * sx, y)]
            _line(draw, corner, _MATTE, 8, energy * .88)
            _line(draw, corner, color, 4, energy)


def _arrow(draw, end, previous, color, opacity):
    dx, dy = end[0] - previous[0], end[1] - previous[1]
    length = hypot(dx, dy)
    ux, uy = dx / length, dy / length
    for radius, thickness, ink in [(19, 10, _MATTE), (16, 6, color)]:
        base = (end[0] - radius * ux, end[1] - radius * uy)
        wing = (radius * .56 * -uy, radius * .56 * ux)
        _line(draw, [(base[0] + wing[0], base[1] + wing[1]), end,
                     (base[0] - wing[0], base[1] - wing[1])], ink, thickness, opacity)


def _trace(draw, scene, progress, lifts):
    source, target = SCENE_PAIRS[scene]
    source_level, target_level = _LEVEL[source], _LEVEL[target]
    source_ink = ImageColor.getrgb(LAYER_COLORS[source_level])
    target_ink = ImageColor.getrgb(LAYER_COLORS[target_level])
    source_lift, target_lift = lifts[source_level], lifts[target_level]
    track = _posed_track(scene, source_lift, target_lift)
    # The first transmission draws the path. A second follows it for viewers
    # who turned their attention from the accompanying caption to the diagram.
    sweep = _reveal((progress - .035) / .59)
    repeat = _reveal((progress - .655) / .32)
    head = repeat if progress > .655 else sweep
    arriving = _reveal((sweep - .62) / .38)
    _draw_deck(draw, source_level, .58 + .40 * min(1, source_lift / 34), source_lift)
    if source_level != target_level:
        _draw_deck(draw, target_level, .18 + .80 * arriving, target_lift)
    _line(draw, track.points, _MATTE, 11, .66)
    _line(draw, track.points, source_ink, 3, .52)
    if sweep > 0:
        active = track.segment(0, sweep)
        _line(draw, active, source_ink, 15, .16)
        _line(draw, active, source_ink, 7, .95)
    if head > 0:
        tail = track.segment(head - 54 / track.total, head)
        _line(draw, tail, _IVORY, 5, .90)
    pulse = track.at(head)
    _circle(draw, pulse, 12, source_ink, .33)
    _circle(draw, pulse, 7.5, source_ink)
    _circle(draw, pulse, 3.5, _IVORY)
    launch = track.points[0]
    _circle(draw, launch, 7, _MATTE)
    _circle(draw, launch, 6, source_ink, outline_width=3)
    _focus(draw, source, source_ink, 1, source_lift)
    _focus(draw, target, target_ink, .51 + .49 * arriving, target_lift)
    _arrow(draw, track.points[-1], track.at(.965), target_ink, .52 + .48 * arriving)


def _overview(draw, scene, progress, lifts):
    for level in range(1, 5):
        strength = .14 + .65 * _reveal((progress * 4.75 - level + 1) / .85)
        if scene == 5:
            strength = .70 + .18 * cos(2 * pi * progress - (level - 1) * .65)
        _draw_deck(draw, level, strength, lifts[level])
    # Follow the historic red thread already printed down the poster's margin.
    # Preserve the four printed number badges and the vertical thread label.
    # Follow the badges, then take the moving upper collector into the city.
    step = min(3, progress / .18)
    index = min(int(step), 2)
    y = _BADGE_HEIGHTS[index]
    current_y = y + (_BADGE_HEIGHTS[index + 1] - y) * _reveal(step - index)
    collector_y = 145 - min(15, round(lifts[4] * .5))
    current_y += (collector_y - _BADGE_HEIGHTS[-1]) * _reveal((progress - .54) / .10)
    current_x = 368 + (1370 - 368) * _reveal((progress - .64) / .34)
    red = (255, 112, 126)
    for start, end in [(848, 809), (741, 689), (662, 492), (464, 225)]:
        _line(draw, [(368, start), (368, end)], red, 4, .65)
    _line(draw, [(368, 198), (368, collector_y), (1370, collector_y)], red, 3, .57)
    point = (current_x, current_y)
    _circle(draw, point, 12, red, .8, outline_width=3)
    if all(abs(current_y - y) > 18 for y in _BADGE_HEIGHTS):
        _circle(draw, point, 5, _IVORY, .9)
    for level, y in enumerate(_BADGE_HEIGHTS, start=1):
        strength = .45 + .53 * _reveal(progress * 4.75 - level + 1)
        _circle(draw, (368, y), 15, red, strength, outline_width=3)


def draw_overlay(image, scene, progress, lifts=None):
    """Draw in-place over RGB artwork, using its sprite displacements if supplied."""
    if image.mode != "RGB" or image.size != (1920, 1080):
        raise ValueError("The overlay expects an RGB poster image at 1920 × 1080.")
    draw = ImageDraw.Draw(image, "RGBA")
    progress = max(0.0, min(1.0, progress))
    if lifts is None:
        lifts = dict.fromkeys(range(1, 5), 0)
    if scene in (0, 5):
        _overview(draw, scene, progress, lifts)
    else:
        _trace(draw, scene, progress, lifts)
