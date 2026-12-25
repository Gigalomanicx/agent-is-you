"""Original low-resolution badges for the additional characters."""

from math import cos, pi, sin

from PIL import Image, ImageDraw

from .pixels import SIZE

EMPTY = (0, 0, 0, 0)
WHITE = "#fffdf7"


def zed(d, w):
    d.polygon(
        [
            (4, 3 + w),
            (21, 3),
            (21, 6),
            (9, 16),
            (20, 16 + w),
            (19, 20),
            (2, 20 - w),
            (2, 17),
            (14, 7),
            (3, 7),
        ],
        fill="#f8f8ff",
    )
    d.polygon([(14, 7), (19, 7), (9, 16), (4, 16)], fill="#c4cbff")
    d.rectangle((3, 17, 9 + w, 18), fill=WHITE)


def whale(d, w):
    blue = "#4d92ff"
    d.polygon(
        [
            (1, 14),
            (2, 11),
            (5, 9),
            (8, 8),
            (11, 9),
            (15, 12),
            (18, 12),
            (19, 10),
            (20, 12),
            (19, 16),
            (16, 19),
            (13, 20),
            (7, 20),
            (3, 18),
        ],
        fill=blue,
    )
    d.polygon(
        [
            (16, 13),
            (15, 9 + w),
            (14, 6 + w),
            (17, 6 + w),
            (19, 8 + w),
            (21, 6 - w),
            (22, 6 - w),
            (22, 9 - w),
            (20, 12),
            (17, 13),
        ],
        fill=blue,
    )
    d.point((15, 11), fill=blue)
    d.polygon([(2, 15), (6, 16), (11, 19), (14, 19), (12, 20), (7, 20), (3, 18)], fill="#b7e9ff")
    d.rectangle((5, 12, 6, 13), fill=WHITE)
    d.polygon([(8, 6), (5, 5 + w), (5, 3 + w), (7, 3 + w), (8, 5)], fill=blue)
    d.polygon([(9, 6), (10, 2 - w), (12, 2 - w), (12, 4 - w)], fill=blue)


def cube(d, w):
    d.polygon([(1, 6 + w), (11, 1), (22, 6 - w), (22, 17), (12, 22), (1, 17)], fill="#5284ff")
    d.polygon([(1, 6 + w), (11, 1), (22, 6 - w), (12 + w, 12)], fill="#82bbff")
    d.polygon([(5, 6 + w), (11, 3), (18, 6 - w), (12 + w, 9)], fill=EMPTY)
    d.polygon([(4, 10 + w), (10 + w, 13), (10 + w, 18), (4, 15)], fill=EMPTY)
    d.polygon([(14 + w, 13), (19, 10 - w), (19, 15), (14 + w, 18)], fill=EMPTY)


def triad(d, w):
    # Rotate one hand-plotted lobe through three positions.
    lobe = [
        (2, 9),
        (4, 5),
        (6, 3 + w),
        (14, 3 + min(w, 0)),
        (13, 4),
        (10, 6),
        (8, 9),
        (8, 12),
        (5, 11),
        (4, 9),
    ]
    for i, colour in enumerate(("#c4aaff", "#9263ff", "#ac89ff")):
        theta = 2 * pi * i / 3
        c, s = cos(theta), sin(theta)
        points = [
            (
                round(11.5 + c * (x - 11.5) - s * (y - 11.5)),
                round(11.5 + s * (x - 11.5) + c * (y - 11.5)),
            )
            for x, y in lobe
        ]
        d.polygon(points, fill=colour)
    if w > 0:
        d.point((14, 3), fill=EMPTY)


def luna(d, w):
    d.ellipse((1, 2, 20, 21), fill="#d1eaff")
    d.ellipse((7 + w, 0, 23, 16 - w), fill=EMPTY)
    if w > 0:
        d.point((20, 14), fill=EMPTY)
    if w < 0:
        d.point((18, 17), fill=EMPTY)
        d.point((8, 2), fill=EMPTY)
    d.polygon(
        [(16, 3 + w), (17, 7), (21 - w, 8), (17, 9), (16, 13 - w), (15, 9), (11 + w, 8), (15, 7)],
        fill="#7ebfff",
    )
    d.rectangle((15, 7, 16, 8), fill=WHITE)


def loop(d, w):
    d.ellipse((3 + w, 1, 20, 22), fill="#61e4f5")
    d.chord((3 + w, 1, 20, 22), start=-28, end=150, fill="#6397ff")
    d.chord((3 + w, 1, 20, 22), start=19, end=134, fill="#aa82ff")
    d.ellipse((8, 5 + w, 16, 17 + w), fill=EMPTY)
    d.polygon([(6, 6 + w), (9, 3 + w), (11, 3 + w), (8, 6 + w)], fill="#c6ffff")


def wave(d, w):
    points = [
        (1, 12 - w),
        (1, 15),
        (4, 15),
        (4, 7 + w),
        (7, 7 + w),
        (7, 18),
        (10, 18),
        (10, 3 - w),
        (13, 3 - w),
        (13, 20),
        (16, 20),
        (16, 8 + w),
        (19, 8 + w),
        (19, 15),
        (22, 15),
        (22, 10 - w),
    ]
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        d.rectangle((min(x1, x2) - 1, min(y1, y2) - 1, max(x1, x2), max(y1, y2)), fill="#ff6078")


def orbit(d, w):
    d.ellipse((2, 2 + w, 21, 21), fill="#f7f7ff")
    d.ellipse((5, 5 + w, 18, 18), fill=EMPTY)
    d.polygon([(0, 18), (18, 0), (22, 0), (0, 22)], fill=EMPTY)
    d.polygon([(2, 23), (23, 2), (23, 6), (6, 23)], fill=EMPTY)
    d.polygon([(2, 20 - w), (10, 10), (20 - w, 2), (21 - w, 3), (14, 13), (3, 21 - w)], fill=WHITE)


def gleam(d, w):
    outline = [
        (11, 1),
        (12, 1),
        (14, 6 + w),
        (17, 9),
        (22, 11),
        (22, 12),
        (17, 14),
        (14, 17),
        (12, 22),
        (11, 22),
        (9, 17),
        (6, 14 - w),
        (1, 12),
        (1, 11),
        (6, 9),
        (9, 6),
    ]
    d.polygon(outline, fill="#87aaff")
    d.polygon([(11, 1), (9, 9), (1, 11), (6, 9), (9, 6)], fill="#8be1ff")
    d.polygon([(11, 12), (22, 11), (22, 12), (17, 14), (14, 17), (12, 22)], fill="#d192ff")
    d.polygon(
        [(12, 6 + w), (13, 10), (17, 12), (13, 13), (11, 17 - w), (10, 13), (6, 11), (10, 10)],
        fill="#f5e1ff",
    )


def cross(d, w):
    d.polygon(
        [
            (2, 5 + w),
            (5, 2),
            (11, 8),
            (18, 2 - w),
            (21, 5),
            (15, 11),
            (21, 18 + w),
            (18, 21),
            (11, 15),
            (5, 21),
            (2, 18 - w),
            (8, 11),
        ],
        fill="#ff811f",
    )
    d.polygon([(2, 5 + w), (5, 2), (6, 3), (3, 6 + w)], fill="#ffba56")
    d.polygon([(16, 17), (18, 19), (21, 17 + w), (18, 21)], fill="#ee5621")


def paw(d, w):
    for x, y, colour in (
        (1, 8, "#6dde54"),
        (6, 2 - w, "#a4ee56"),
        (13, 2 + w, "#a4ee56"),
        (18, 8, "#6dde54"),
    ):
        d.ellipse((x, y, x + 4, y + 5), fill=colour)
    d.polygon(
        [
            (4, 17),
            (7, 13),
            (9, 10),
            (14, 10),
            (16, 13),
            (19, 17),
            (19, 20),
            (16, 21),
            (12, 19),
            (7, 21),
            (4, 20),
        ],
        fill="#ffd252",
    )
    d.polygon([(9, 13), (11, 11), (14, 11), (12, 13)], fill="#fff3ba")


def ember(d, w):
    # Stepped warm bands, a three-pixel valley and two square feet.
    for i, (left, right) in enumerate(((7, 16), (10, 13), (13, 10), (13, 10), (8, 15), (7, 16))):
        colour = ("#ffe46b", "#ffbf38", "#ff9825", "#ff7529", "#fa4b30", "#e83233")[i]
        start = 3 + i * 3
        d.rectangle((2 if i < 5 else 1, start, left + (w if i == 1 else 0), start + 2), fill=colour)
        d.rectangle(
            (right + (w if i == 1 else 0), start, 21 if i < 5 else 22, start + 2), fill=colour
        )
    d.rectangle((9, 12, 14, 13), fill="#ff7529")
    d.rectangle((10 + w, 15, 13 + w, 16), fill="#fa4b30")


def ribbon(d, w):
    left = [
        (12, 10),
        (9, 7 + w),
        (7, 6 + w),
        (4, 6 + w),
        (3, 8 + w),
        (2, 11),
        (2, 15),
        (4, 18 - w),
        (7, 18 - w),
        (10, 15),
        (12, 13),
    ]
    right = [(23 - x, 23 - y) for x, y in left]
    for points, col in ((left, "#69caff"), (right, "#5083ff")):
        d.line(points, fill=col, width=3, joint="curve")
    d.line([(8, 8 + w), (15, 15 - w)], fill="#77adff", width=3)


DRAW = {
    "zed": zed,
    "whale": whale,
    "cube": cube,
    "triad": triad,
    "luna": luna,
    "loop": loop,
    "wave": wave,
    "orbit": orbit,
    "gleam": gleam,
    "cross": cross,
    "paw": paw,
    "ember": ember,
    "ribbon": ribbon,
}


def emblem(name, frame):
    out = Image.new("RGBA", (SIZE, SIZE))
    DRAW[name](ImageDraw.Draw(out), (0, 1, -1)[frame - 1])
    return out
