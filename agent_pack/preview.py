"""Pixel previews rendered directly from the mod's authored poses."""

from __future__ import annotations

from PIL import Image, ImageDraw

from .roster import CAST
from .sprites import actor, symbol, word

BG = "#151420"
PANEL = "#1d1b2c"
WHITE = "#fffaf0"
LILAC = "#c3adff"
ORANGE = "#ff9a56"
MUTED = "#47405f"
FRAMES = 60
GLYPHS = {
    "A": ("01110", "11011", "11011", "11111", "11011", "11011", "11011"),
    "G": ("01111", "11000", "11000", "11011", "11001", "11011", "01111"),
    "E": ("11111", "11000", "11000", "11110", "11000", "11000", "11111"),
    "N": ("11001", "11001", "11101", "11111", "10111", "10011", "10011"),
    "T": ("11111", "11111", "00110", "00110", "00110", "00110", "00110"),
    "I": ("111", "111", "010", "010", "010", "111", "111"),
    "S": ("01111", "11000", "11000", "01110", "00011", "00011", "11110"),
    "Y": ("11011", "11011", "11011", "01110", "00100", "00100", "00100"),
    "O": ("01110", "11011", "11011", "11011", "11011", "11011", "01110"),
    "U": ("11011", "11011", "11011", "11011", "11011", "11011", "01110"),
    "Z": ("1111", "0011", "0110", "1100", "1111"),
}


def glyph(draw, letter, x, y, colour, scale=1):
    rows = GLYPHS[letter]
    for j, row in enumerate(rows):
        for i, pixel in enumerate(row):
            if pixel == "1":
                left, top = x + i * scale, y + j * scale
                draw.rectangle((left, top, left + scale - 1, top + scale - 1), fill=colour)
    return (len(rows[0]) + 1) * scale


def sparkle(draw, x, y, colour, radius):
    draw.line((x - radius, y, x + radius, y), fill=colour)
    draw.line((x, y - radius, x, y + radius), fill=colour)
    if radius == 3:
        draw.rectangle((x - 1, y - 1, x + 1, y + 1), fill=colour)


def zoom(sprite, factor):
    return sprite.resize((sprite.width * factor, sprite.height * factor), Image.Resampling.NEAREST)


def put(canvas, sprite, cx, top, scale):
    sprite = zoom(sprite, scale)
    canvas.paste(sprite, (cx - sprite.width // 2, top), sprite)


def thumbnail(number):
    """Two large silhouettes remain legible in a small level browser button."""
    out = Image.new("RGB", (216, 112), BG)
    draw = ImageDraw.Draw(out)
    draw.rectangle((0, 86, 215, 111), fill=PANEL)
    for x, y, r, c in [
        (22, 25, 2, LILAC),
        (98, 16, 3, MUTED),
        (192, 32, 3, ORANGE),
        (10, 63, 1, MUTED),
        (205, 76, 1, MUTED),
        (119, 83, 2, WHITE),
    ]:
        sparkle(draw, x, y, c, r)
    duo = {
        1: (actor("gpt", 0), actor("claude", 2)),
        2: (symbol("blossom"), symbol("burst")),
        3: (symbol("burst"), actor("gpt", 3)),
        4: (actor("glm", 0), actor("grok", 2)),
        5: (actor("deepseek", 0), actor("ernie", 2)),
        6: (actor("doubao", 0), actor("minimax", 2)),
        7: (actor("mimo", 0), actor("mistral", 2)),
        8: (actor("gemini", 0), actor("muse", 2)),
    }[number]
    for i, sprite in enumerate(duo):
        x = 60 + 96 * i
        draw.ellipse((x - 29, 85, x + 29, 91), fill="#100f19")
        put(out, sprite, x, 19, 3)
    for i in range(8):
        x = 66 + i * 11
        draw.rectangle((x, 99, x + 6, 102), fill=WHITE if number == i + 1 else MUTED)
    return out


def pose(tick):
    """A complete loop with a short pause at each turn."""
    tick %= FRAMES
    if 6 <= tick < 16:
        return 0, (tick - 6) % 4
    if 16 <= tick < 21:
        return 1, 0
    if 21 <= tick < 31:
        return 2, (tick - 21) % 4
    if 36 <= tick < 46:
        return 3, -1
    return 3, 0


def gallery(tick=0, scale=3):
    out = Image.new("RGB", (360, 244), BG)
    draw = ImageDraw.Draw(out)
    draw.line((20, 18, 103, 18), fill=MUTED)
    draw.line((256, 18, 339, 18), fill=MUTED)
    for x, colour in ((12, LILAC), (347, ORANGE)):
        sparkle(draw, x, 18, colour, 3)
    x = 116
    for label, colour in (("AGENT", WHITE), ("IS", LILAC), ("YOU", ORANGE)):
        for ch in label:
            x += glyph(draw, ch, x, 12, colour, 2)
        x += 7

    for row in range(3):
        top = 35 + 68 * row
        draw.rectangle((7, top + 30, 352, top + 60), fill=PANEL)
        draw.line((7, top + 30, 352, top + 30), fill="#39344f")
        for col in range(5):
            i = row * 5 + col
            hero, badge, colour, _ = CAST[i]
            centre = 40 + 70 * col
            if col:
                draw.line((centre - 35, top + 37, centre - 35, top + 53), fill="#38334d")
                sparkle(
                    draw, centre - 35, top + 13, colour if (tick // 6 + i) % 5 == 0 else MUTED, 1
                )
            for cx in (centre - 14, centre + 14):
                draw.ellipse((cx - 9, top + 28, cx + 9, top + 31), fill="#100e19")
            phase = (tick - 2 * col - row * 3) % FRAMES
            direction, step = pose(phase)
            f = 1 + (phase // 2) % 3 if tick else 1
            put(out, actor(hero, direction, step, f), centre - 14, top + 5, 1)
            if step == -1:
                glyph(draw, "Z", centre - 7, top + 5 - phase % 3, colour)
            lift = (0, -1, -1, 0, 1, 1)[phase // 2 % 6]
            put(out, symbol(badge, f), centre + 14, top + 3 + lift, 1)
            put(out, word(hero, f), centre - 14, top + 34, 1)
            put(out, word(badge, f), centre + 14, top + 34, 1)
    return zoom(out, scale)


def export(folder):
    still = gallery()
    still.save(folder / "Agent-Cast.png")
    frames = [gallery(t) for t in range(FRAMES)]
    frames[0].save(
        folder / "Agent-Cast.gif",
        save_all=True,
        append_images=frames[1:],
        duration=140,
        loop=0,
        disposal=1,
        optimize=True,
    )
