"""Hand-pixelled 24x24 actors and movable words. No game images are inputs.

Each pose is assembled on the integer grid. The four gait positions are
independent of the three hand-drawn variations used by the game's idle loop.
"""

from __future__ import annotations

from PIL import Image, ImageColor

from .pixels import SIZE, Pixels
from .roster import COLOURS as NOUN_COLOURS
from .roster import HEROES, SYMBOLS

DIRECTIONS = ("right", "up", "left", "down")


def pose_number(direction: int, step: int) -> int:
    """Build 483 encodes sleep one bank before the idle frame."""
    if direction not in range(4) or step not in (-1, 0, 1, 2, 3):
        raise ValueError("Unknown pose")
    return (8 * direction + step) % 32


def boots(p, hero, side, step, bob, twitch):
    colour, shade = ("w", "l") if hero == "gpt" else ("c", "o")
    if step in (0, 2):
        a, b = ((9, 14) if side else (8, 13)) if step == 0 else ((8, 13) if side else (7, 14))
        p.box(a, 19, 3, 3, colour)
        p.box(b, 19, 3, 3, colour)
        p.box(a, 22, 3, 1, shade)
        p.box(b, 22, 3, 1, shade)
    elif side:
        # Two different lead feet, visible both in silhouette and in shade.
        near = step == 1
        p.stamp(5, 19 + bob, ".." + shade * 3, shade * 5, (shade if near else colour) * 3)
        p.stamp(
            13, 19 + bob, colour * 3, colour * 4, (colour if near else shade) * 5, "." + shade * 4
        )
    else:
        lifted = 8 if step == 1 else 13
        other = 21 - lifted
        p.box(lifted, 19 + bob, 3, 3, shade)
        p.box(other, 19 + bob, 3, 4, colour)
        p.box(other, 22 + bob, 3, 1, shade)
    if twitch == 1:
        p.stamp(12, 19 + bob, shade)


def dragon_tail(p, y, wave, back=False):
    if back:
        p.stamp(
            10, y, "....iiv", "...iilv...l", "..iillv..ll", "..illlv..il", "...vllliil", "....vvllv"
        )
        p.stamp(19, y - 1 + wave, ".l", "il")
    else:
        p.stamp(1, y, ".li", "ili", "il....iii", "ll...iiil", ".lliiillv", "..vlllv")
        if wave == 1:
            p.stamp(3, y - 1, "i", "l")
        if wave == -1:
            p.stamp(0, y + 1, "l")


def dragon_horns(p, x, y, wave):
    p.stamp(x, y, "i", "il", "ill", ".llv", ".lvv", "..v")
    p.stamp(x + 11, y, "...i", "..li", ".lli", "vll", "vvl", ".v")
    if wave < 0:
        p.stamp(x + 1, y, "i")
    if wave > 0:
        p.stamp(x + 13, y, "i")


def dragon_head(p, side, back, y, wave, asleep=False):
    x = 6 if side else 4
    # Short split fringe, two ridged horns and a single wayward forelock.
    dragon_horns(p, x + 1, y - 2, wave)
    p.stamp(x + 7 + wave, y - 2, ".ww", "ww", "w")
    p.stamp(
        x,
        y,
        ".....wwwwww",
        "...wwwwwwwwww",
        "..wwwwwwwwwwwi",
        ".wwwwwwwwwwwwwi",
        ".wwwwwwwwwwwwwi",
        "wwwwwwwwwwwwwwwi",
        "wwwwwwwwwwwwwwwi",
        "wwwwwwwwwwwwwwwi",
        "iwwwwwwwwwwwwwwi",
        "iwwwwwwwwwwwwwii",
        "iiwwwwwwwwwwwiil",
        "liiwwwwwwwwiillv",
        ".llliiiiiillllv",
    )
    if back:
        p.stamp(
            x + 1,
            y + 6,
            "..i....i..i",
            ".ii...ii..ii",
            "ii..iii...iii",
            "i..iii...i.il",
            "..iil...iii..l",
            ".ill...iiill.i",
            "ilv..iilll.vli",
            "lv.iill..l..lv",
        )
        p.stamp(x + 6, y + 10, "v..v", "lvvl", ".vv")
    elif side:
        p.stamp(
            x + 3,
            y + 3,
            "....i.....i",
            "...iii....ii",
            "..ii.iil..ill",
            ".ii...il.w...",
            ".i...........",
            "li...........",
            "l............",
            "il..........i",
        )
        p.stamp(x, y + 5, ".wwi", "wwwi", "wwii", "wiil", "iil", "il", "iil", ".ill")
    else:
        p.stamp(
            x + 1,
            y + 3,
            "..i....i...i",
            "..i...ii...ii",
            ".ii..iii...ili",
            "ii..il.ii...il",
            "i..il...i....i",
            "l............l",
            "l............l",
            "ii..........ii",
        )
        p.stamp(x + 1, y + 8, "w", "wi", "wi", "ii", "il")
        p.stamp(x + 13, y + 8, ".w", "iw", "iw", "ii", "li")
    if not back:
        eyes(p, x + (7 if side else 4), y + 7, side, asleep)
    p.stamp(x - 1, y + 11 + max(0, wave), "ii", "ill", ".lv")
    if not side:
        p.stamp(x + 15, y + 11 + max(0, -wave), "ii", "lli", "vl")


def eyes(p, x, y, side, asleep):
    distance = 5 if side else 6
    if asleep:
        p.stamp(x - 1, y + 1, "kkk")
        p.stamp(x + distance, y + 1, "kkk")
    else:
        p.box(x, y, 2, 3, "k")
        p.box(x + distance, y, 2, 3, "k")
    p.stamp(x - 1, y + 3, "bb")
    p.stamp(x + distance + 1, y + 3, "b" if side else "bb")


def dragon(p, side, back, step, wave):
    asleep = step == -1
    bob = -1 if step in (1, 3) else 0
    if asleep:
        p.stamp(5, 18, "..illllllll", "iiwwwwwwwwii", "lwwiiiiiiwwil", "lvvllllllvvl")
        dragon_tail(p, 16, wave, back)
        dragon_head(p, side, back, 8 + max(0, wave), wave, True)
        return
    if not back:
        dragon_tail(p, 15 + int(step == 2) + min(0, wave), wave)
    boots(p, "gpt", side, step, bob, wave)
    p.stamp(
        6,
        13 + bob,
        "..vvllvvll",
        ".wiilllliiw",
        "wwwviiivwwww",
        "wiivwwwviiiw",
        "ilvwwwwwivli",
        ".vwwwwwwwiv",
        ".illlilllli",
        "..vvllllvv",
    )
    if back:
        p.stamp(5, 14 + bob, "wiii......iiiw", "willl....llliw", "lvilvv..vvlivl", "v.v..v..v..v.v")
        dragon_tail(p, 16 + bob, wave, True)
    else:
        p.stamp(11 + int(side), 15 + bob, "ll", "vv", "ii")
        p.stamp(5 if not side else 7, 16 + bob + int(step == 1), "ww", "wi", "l")
        p.stamp(17, 16 + bob + int(step == 3), "ww", "iw", ".l")
    dragon_head(p, side, back, 3 + bob, wave)


def flower(p, x, y, wave):
    # A cream sunburst with a gold centre, readable even at 1x.
    p.stamp(x, y, "..cc", "wcwwcw", ".wyyw", ".wyyw", "wcwwcw", "..cc")
    if wave > 0:
        p.stamp(x + 5, y + 2, "c")
    elif wave < 0:
        p.stamp(x, y + 3, "c")


def amber_head(p, side, back, y, wave, asleep=False):
    x = 6 if side else 4
    p.stamp(
        x,
        y,
        ".....aaaaaa",
        "...aaaaaaaaao",
        "..aaooooooooao",
        ".aaoooooooooooo",
        ".aooooooooooooo",
        "aoooooooooooooor",
        "aoooooooooooooor",
        "ooooooooooooooor",
        "ooooooooooooooor",
        "oooooooooooooorr",
        "rooooooooooooorr",
        "rooooooooooooorr",
        "rrooooooooooorrr",
        ".rrooooooooorrr",
    )
    if back:
        p.stamp(
            x + 1,
            y + 4,
            "..aa........a",
            ".aa........aa",
            ".a.........a",
            ".............",
            "....r.......r",
            "....r.......r",
            "...rr...r...r",
            "...r....r..rr",
            "...r....r..r",
            "..r....rr..r",
        )
        p.stamp(x + 3, y + 10, "nnn....nnn", ".nnnyynnn", ".nnnyynnn", "..n.rr.n")
        flower(p, x + 10, y + 2, wave)
        return
    if side:
        p.stamp(
            x + 5,
            y + 4,
            "....a...o",
            "...aas..oo",
            "..aasss..o",
            ".aassssssss",
            ".asssssssss",
            ".ssssssssss",
            "ossssssssss",
            "oossssssss",
            "roossssss",
            ".rroooorr",
        )
    else:
        p.stamp(
            x + 2,
            y + 4,
            "....a..a",
            "...aas.aa",
            "..aasss.aa",
            ".aassssssaa",
            ".assssssssas",
            ".ssssssssss.",
            ".ssssssssss.",
            ".ssssssssss.",
            "..ssssssss..",
            "..rrossorr..",
        )
    eyes(p, x + (7 if side else 4), y + 8, side, asleep)
    p.stamp(x - 1, y + 6, ".nd", "nnd", "nd", "n", "d")
    flower(p, x - 1, y + 2, wave)


def amber(p, side, back, step, wave):
    asleep = step == -1
    bob = -1 if step in (1, 3) else 0
    if asleep:
        p.stamp(
            3,
            17,
            ".raaaaoooooor",
            "aoooossssssoor",
            "oooraaaaaaoooor",
            "rrronnnnnnooooorr",
            ".rrrrryyyrrrrrrr",
        )
        amber_head(p, side, back, 8 + max(0, wave), wave, True)
        return
    sway = (0, -1, 0, 1)[step]
    p.stamp(
        4,
        10 + bob,
        ".oooooooooooooo",
        "ooooooooooooooor",
        "ooooooooooooooor",
        "aoooooooooooooor",
        "aoorooooooorooor",
        "aorrrroooorrroor",
        "oorrrrroorrrroor",
        "orrrrdrrddrrdrro",
        "rrrd..dddd..drrr",
    )
    p.stamp(
        2 + sway, 13 + bob + max(0, wave), "..aoo", "..aor", ".aoor", ".oor", "oor", "orr", ".rrr"
    )
    p.stamp(
        17 + sway, 13 + bob + max(0, -wave), "oor", "aor", "aoor", ".oor", ".roor", "..ror", ".rrr"
    )
    boots(p, "claude", side, step, bob, wave)
    p.stamp(
        6,
        14 + bob,
        "..cccccccc",
        ".ccnnccnncc",
        ".ccnnyynncc",
        "cccnnannnccc",
        "s.nnnnnnnn.s",
        ".noonnnnoon",
        ".cyyyyyyyyc",
    )
    if side:
        p.stamp(8 + sway, 16 + bob, "cc", "ccs", ".ss")
        p.stamp(16 - sway, 16 + bob, "cc", ".cs", ".ss")
    if back:
        p.stamp(7, 15 + bob, "oooorrrooo", "ooorrrrooo", "oorrrrroor", "rrr...rrrr")
    amber_head(p, side, back, 2 + bob, wave)


def actor(hero: str, direction: int, step: int = 0, frame: int = 1):
    pose_number(direction, step)
    if hero not in HEROES or frame not in (1, 2, 3):
        raise ValueError("Invalid actor or variation")
    if hero not in ("gpt", "claude"):
        from .actors import cast_actor

        return cast_actor(hero, direction, step, frame)
    p = Pixels(direction == 2)
    draw = dragon if hero == "gpt" else amber
    draw(p, direction in (0, 2), direction == 1, step, (0, 1, -1)[frame - 1])
    return p.image()


# The top half of the knot is plotted by hand. Half-turn symmetry keeps
# the gaps open when the engine cycles between the three variations.
KNOT = (
    "........................",
    "........wwwwww..........",
    "......wwww..wwww........",
    ".....www.....wwwwwww....",
    ".....ww.....www...www...",
    "....www...www......ww...",
    "..wwwww.wwww........ww..",
    "..ww.ww.ww...wwww...ww..",
    ".ww..ww.ww.wwwwwww..ww..",
    ".ww..ww.wwww..ww.wwwww..",
    ".ww..ww.ww....ww...www..",
    ".ww..ww.ww....wwww..www.",
)

# Keep the rays deliberately uneven. At 24 pixels, rotating the tips risks
# closing the one-pixel paths between two adjacent rays.
BURST = (
    "........................",
    "......oo...oo...........",
    ".....ooo...oo....oo.....",
    "......oo...oo...ooo.....",
    "..o...ooo..oo..ooo......",
    ".ooo...oo..oo..oo.......",
    "..ooo..oo..oo.ooo...oo..",
    "...ooo..oo.oo.oo..oooo..",
    "....oooooooooooooooo....",
    "......oooooooooooo......",
    ".o.....ooooooooo....ooo.",
    ".oooooooooooooooooooooo.",
    ".oooooooooooooooo.......",
    ".......ooooooooooooo....",
    "......oooooooooo.ooooo..",
    "....oooo.ooooooo....oo..",
    "..ooooo..oooo.ooo.......",
    "..ooo...oo.oo..ooo......",
    "..oo...oo..oo...ooo.....",
    "......ooo..oo....ooo....",
    "......oo...oo.....oo....",
    ".....ooo...ooo..........",
    "...........oo...........",
    "........................",
)


def symbol(noun, frame=1):
    if noun not in SYMBOLS or frame not in (1, 2, 3):
        raise ValueError("Invalid symbol")
    if noun not in ("blossom", "burst"):
        from .emblems import emblem

        return emblem(noun, frame)
    p = Pixels()
    if noun == "blossom":
        for y, line in enumerate(KNOT):
            assert len(line) == SIZE
            p.stamp(0, y, line)
            p.stamp(0, 23 - y, line[::-1])
        if frame == 2:
            for x, y in [(7, 1), (4, 4), (20, 7), (18, 4), (20, 13), (15, 22), (4, 18)]:
                p.grid[y][x] = "w"
            for x, y in [(13, 1), (19, 3), (2, 6), (22, 15), (10, 22)]:
                p.grid[y][x] = "."
        if frame == 3:
            for x, y in [(14, 1), (20, 3), (22, 8), (2, 10), (3, 5), (9, 22), (19, 18)]:
                p.grid[y][x] = "w"
            for x, y in [(6, 2), (19, 3), (21, 6), (2, 17), (16, 21)]:
                p.grid[y][x] = "."
    else:
        p.stamp(0, 0, *BURST)
        if frame == 2:
            for x, y in [
                (5, 1),
                (13, 1),
                (16, 2),
                (21, 5),
                (22, 12),
                (21, 16),
                (18, 19),
                (13, 22),
                (7, 20),
                (1, 17),
                (1, 9),
                (3, 4),
            ]:
                p.grid[y][x] = "o"
            for x, y in [
                (7, 1),
                (11, 1),
                (18, 3),
                (21, 7),
                (22, 10),
                (20, 15),
                (19, 20),
                (11, 22),
                (5, 21),
                (2, 16),
                (1, 12),
                (1, 5),
            ]:
                p.grid[y][x] = "."
        if frame == 3:
            for x, y in [
                (6, 2),
                (10, 1),
                (18, 1),
                (21, 5),
                (22, 9),
                (19, 15),
                (19, 18),
                (10, 22),
                (5, 20),
                (3, 16),
                (1, 13),
                (1, 4),
            ]:
                p.grid[y][x] = "o"
            for x, y in [
                (5, 2),
                (12, 1),
                (16, 3),
                (20, 6),
                (22, 11),
                (21, 15),
                (18, 20),
                (12, 22),
                (7, 21),
                (2, 18),
                (1, 10),
                (2, 6),
            ]:
                p.grid[y][x] = "."
    return p.image()


# Compact block alphabet. Alternating stem widths are deliberate.
TYPE = {
    "A": (".###.", "#####", "##.##", "##.##", "#####", "#####", "##.##", "##.##"),
    "B": ("####.", "#####", "##.##", "####.", "##.##", "##.##", "#####", "####."),
    "C": (".####", "#####", "##...", "##...", "##...", "##...", "#####", ".####"),
    "D": ("####.", "#####", "##.##", "##.##", "##.##", "##.##", "#####", "####."),
    "E": ("#####", "#####", "##...", "####.", "####.", "##...", "#####", "#####"),
    "G": (".#####", "######", "##....", "##....", "##.###", "##..##", "######", ".#####"),
    "H": ("##.##", "##.##", "##.##", "#####", "#####", "##.##", "##.##", "##.##"),
    "I": ("###", "###", ".#.", ".#.", ".#.", ".#.", "###", "###"),
    "K": ("##.##", "##.##", "####.", "###..", "####.", "##.##", "##.##", "##.##"),
    "L": ("##...", "##...", "##...", "##...", "##...", "##...", "#####", "#####"),
    "M": ("##...##", "###.###", "#######", "##.#.##", "##...##", "##...##", "##...##", "##...##"),
    "N": ("##..#", "###.#", "#####", "#####", "#.###", "#.###", "#..##", "#..##"),
    "O": (".###.", "#####", "##.##", "##.##", "##.##", "##.##", "#####", ".###."),
    "P": ("####.", "#####", "##.##", "##.##", "#####", "####.", "##...", "##..."),
    "Q": (".###.", "#####", "##.##", "##.##", "##.##", "#####", ".###.", "...##"),
    "R": ("####.", "#####", "##.##", "##.##", "####.", "####.", "##.##", "##.##"),
    "S": (".####", "#####", "##...", "####.", ".####", "...##", "#####", "####."),
    "T": ("#####", "#####", ".##..", ".##..", ".##..", ".##..", ".##..", ".##.."),
    "U": ("##.##", "##.##", "##.##", "##.##", "##.##", "##.##", "#####", ".###."),
    "V": ("##.##", "##.##", "##.##", "##.##", "##.##", "#####", ".###.", "..#.."),
    "W": ("##...##", "##...##", "##...##", "##.#.##", "#######", "#######", "###.###", "##...##"),
    "X": ("##.##", "##.##", ".###.", "..#..", ".###.", "##.##", "##.##", "##.##"),
    "Z": ("#####", "#####", "...##", "..##.", ".##..", "##...", "#####", "#####"),
}

LINES = {
    "gpt": ("GPT",),
    "blossom": ("BLOS", "SOM"),
    "claude": ("CLA", "UDE"),
    "burst": ("BUR", "ST"),
    "glm": ("GLM",),
    "zed": ("ZED",),
    "deepseek": ("DEEP", "SEEK"),
    "whale": ("WH", "ALE"),
    "ernie": ("ER", "NIE"),
    "cube": ("CU", "BE"),
    "qwen": ("QW", "EN"),
    "triad": ("TRI", "AD"),
    "kimi": ("KI", "MI"),
    "luna": ("LU", "NA"),
    "doubao": ("DOU", "BAO"),
    "loop": ("LO", "OP"),
    "minimax": ("MINI", "MAX"),
    "wave": ("WA", "VE"),
    "grok": ("GR", "OK"),
    "orbit": ("OR", "BIT"),
    "gemini": ("GEM", "INI"),
    "gleam": ("GLE", "AM"),
    "mimo": ("MI", "MO"),
    "cross": ("CRO", "SS"),
    "longcat": ("LONG", "CAT"),
    "paw": ("PAW",),
    "mistral": ("MIST", "RAL"),
    "ember": ("EM", "BER"),
    "muse": ("MU", "SE"),
    "ribbon": ("RIB", "BON"),
}


def word(noun, frame=1):
    if noun not in LINES or frame not in (1, 2, 3):
        raise ValueError("Invalid text tile")
    colour = ImageColor.getrgb(NOUN_COLOURS[noun]) + (255,)
    out = Image.new("RGBA", (SIZE, SIZE))
    lines = LINES[noun]
    for row, letters in enumerate(lines):
        w = 5 if len(letters) == 4 else 6 if len(letters) == 3 else 8
        gap = 1 if len(letters) == 4 else 2
        widths = [
            (3 if w == 5 else 4 if w == 6 else 6) if ch == "I" else max(w, len(TYPE[ch][0]))
            for ch in letters
        ]
        left = (SIZE - sum(widths) - gap * (len(letters) - 1)) // 2
        if left < 0:
            raise ValueError(f"Text row too wide: {letters}")
        h = 11 if len(lines) == 1 else 9
        top = (SIZE - h) // 2 if len(lines) == 1 else 2 + row * 11
        for index, ch in enumerate(letters):
            key = (index + row + (0 if frame == 2 else 1)) % 3
            up = 0 if frame == 1 else (-1, 0, 1)[key]
            if len(lines) > 1:
                up = min(0, up) if row == 0 else max(0, up)
            for j in range(h):
                source = TYPE[ch][j * 8 // h]
                for i in range(widths[index]):
                    if source[(2 * i + 1) * len(source) // (2 * widths[index])] == "#":
                        out.putpixel((left + i, top + j + up), colour)
            left += widths[index] + gap
    return out


def files():
    """Yield all game sprite files without touching the Steam folder."""
    for hero in HEROES:
        for direction in range(4):
            for step in (-1, 0, 1, 2, 3):
                bank = pose_number(direction, step)
                for frame in range(1, 4):
                    yield f"aiy_{hero}_{bank}_{frame}.png", actor(hero, direction, step, frame)
    for frame in range(1, 4):
        for noun in SYMBOLS:
            yield f"aiy_{noun}_0_{frame}.png", symbol(noun, frame)
        for noun in HEROES + SYMBOLS:
            yield f"text_aiy_{noun}_0_{frame}.png", word(noun, frame)
