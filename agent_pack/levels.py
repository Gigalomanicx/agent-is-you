"""Original, editable local levels for the native Windows game."""

from __future__ import annotations

import struct
import zlib
from dataclasses import dataclass
from io import StringIO

from .roster import HEROES, NOUNS


@dataclass(frozen=True)
class Entry:
    name: str
    editor_id: int
    slot: int
    tile: tuple[int, int]

    @property
    def key(self):
        return f"object{self.slot:03}"

    @property
    def word(self):
        return self.name.startswith("text_")

    @property
    def partner(self):
        return self.name[5:] if self.word else "text_" + self.name

    @property
    def sprite(self):
        return "text_aiy_" + self.name[5:] if self.word else "aiy_" + self.name

    @property
    def animated(self):
        return self.name in HEROES


# The engine uses per-level slots. An object and its word are distinct slots.
# The slot-to-tile mapping is for the stock Windows 483 database.
SLOTS = (
    ((0, 1, 0), (20, 9, 1)),  # gpt
    ((93, 10, 7), (94, 11, 7)),  # claude
    ((2, 3, 0), (32, 9, 2)),  # blossom
    ((41, 6, 3), (53, 6, 4)),  # burst
    ((1, 2, 0), (21, 10, 1)),  # glm
    ((10, 11, 0), (33, 10, 2)),  # zed
    ((11, 0, 1), (44, 9, 3)),  # deepseek
    ((17, 6, 1), (29, 6, 2)),  # whale
    ((18, 7, 1), (30, 7, 2)),  # ernie
    ((23, 0, 2), (22, 11, 1)),  # cube
    ((24, 1, 2), (35, 0, 3)),  # qwen
    ((26, 3, 2), (37, 7, 3)),  # triad
    ((31, 8, 2), (19, 8, 1)),  # kimi
    ((51, 4, 4), (63, 4, 5)),  # luna
    ((55, 8, 4), (43, 8, 3)),  # doubao
    ((61, 2, 5), (73, 2, 6)),  # loop
    ((62, 3, 5), (74, 3, 6)),  # minimax
    ((65, 6, 5), (77, 6, 6)),  # wave
    ((68, 10, 10), (99, 11, 10)),  # grok
    ((70, 11, 5), (72, 1, 6)),  # orbit
    ((71, 0, 6), (3, 4, 0)),  # gemini
    ((79, 8, 6), (67, 8, 5)),  # gleam
    ((80, 9, 6), (81, 10, 6)),  # mimo
    ((85, 2, 7), (86, 3, 7)),  # cross
    ((87, 4, 7), (92, 9, 7)),  # longcat
    ((90, 7, 7), (66, 7, 5)),  # paw
    ((98, 6, 8), (107, 6, 9)),  # mistral
    ((100, 8, 8), (91, 8, 7)),  # ember
    ((101, 0, 9), (102, 1, 9)),  # muse
    ((105, 4, 9), (104, 3, 9)),  # ribbon
)
CUSTOM = tuple(
    Entry(prefix + name, 6801 + 2 * i + j, slot, (x, y))
    for i, (name, slots) in enumerate(zip(NOUNS, SLOTS, strict=True))
    for j, (prefix, (slot, x, y)) in enumerate(zip(("", "text_"), slots, strict=True))
)
BUILTIN = (
    Entry("text_is", 165, 36, (1, 3)),
    Entry("text_you", 209, 58, (11, 4)),
    Entry("text_win", 205, 45, (10, 3)),
    Entry("text_push", 183, 46, (11, 3)),
    Entry("text_sleep", 189, 76, (5, 6)),
    Entry("wall", 200, 12, (1, 1)),
    Entry("text_wall", 201, 34, (11, 2)),
    Entry("text_stop", 190, 47, (0, 4)),
    Entry("tile", 194, 4, (5, 0)),
    Entry("text_tile", 195, 14, (3, 1)),
    Entry("text_and", 131, 5, (6, 0)),
    Entry("text_sink", 188, 60, (1, 5)),
    Entry("text_swap", 191, 95, (2, 8)),
    Entry("text_tele", 192, 50, (3, 4)),
    Entry("text_pull", 182, 96, (3, 8)),
)
BY_NAME = {item.name: item for item in CUSTOM + BUILTIN}
WIDTH, HEIGHT = 22, 14
EMPTY = 0xFFFF


class Level:
    def __init__(self, number, name, subtitle):
        self.number = number
        self.filename = f"aiy_duo_{number:02}"
        self.title = f"agent {number:02} - {name}"
        self.subtitle = subtitle
        self.layers = [{}, {}, {}]

    def put(self, name, x, y, facing=3, layer=1):
        if not (0 < x < WIDTH - 1 and 0 < y < HEIGHT - 1 and 0 <= facing <= 3):
            raise ValueError((name, x, y, facing))
        if (x, y) in self.layers[layer]:
            raise ValueError(f"Overlapping placements at {x}, {y} in layer {layer}")
        self.layers[layer][x, y] = (BY_NAME[name], facing)

    def rule(self, x, y, phrase):
        for offset, word in enumerate(phrase.split()):
            self.put("text_" + word, x + offset, y)

    def path(self, x1, x2, y):
        for x in range(x1, x2 + 1):
            self.put("tile", x, y, layer=0)

    def palette(self):
        used = {item.name for layer in self.layers for item, _ in layer.values()}
        return [item for item in CUSTOM + BUILTIN if item.name in used or item.partner in used]

    def metadata(self):
        """Emit the game's INI keys, including the editor's paired palette."""
        entries = self.palette()
        ini = StringIO()

        def section(name, items):
            ini.write(f"[{name}]\n")
            for key, value in items.items():
                ini.write(f"{key}={value}\n")

        section(
            "general",
            {
                "name": self.title,
                "author": "agent is you",
                "subtitle": self.subtitle,
                "levelid": 6800 + self.number,
                "levelcode": "",
                "leveltype": 0,
                "levels": 0,
                "paths": 0,
                "specials": 0,
                "unlockcount": 0,
                "selectorX": -1,
                "selectorY": -1,
                "palette": "default.png",
                "paletteroot": 1,
                "customparent": "",
                "music": "",
                "localmusic": 0,
                "particles": "",
                "rhythm": 10,
                "currobjlist_total": len(entries),
            },
        )
        section("images", {"total": 0})
        section("specials", {})
        section("paths", {})

        current = {}
        positions = {item.name: i for i, item in enumerate(entries, 1)}
        overlap = {}
        for i, item in enumerate(entries, 1):
            # In the compact palette the object and its word occupy one cell.
            noun = item.name.removeprefix("text_")
            pos = overlap.setdefault(noun, len(overlap))
            x, y = item.tile
            props = {
                "id": item.editor_id,
                "name": item.name,
                "object": item.key,
                "gox": pos % 8,
                "goy": pos // 8,
                "gfx": (i - 1) % 8,
                "gfy": (i - 1) // 8,
                "pair": positions.get(item.partner, -1),
                "tile": f"{x},{y}",
            }
            current.update({f"{i}{key}": val for key, val in props.items()})
        section("currobjlist", current)

        local_items = [item for item in CUSTOM if item in entries]
        tiles = {
            "changed_count": 1,
            "changed": "".join(item.key + "," for item in local_items),
            "changed_short": "".join(f"{item.slot:03}," for item in local_items),
        }
        for item in local_items:
            fields = {
                "name": item.name,
                "image": item.sprite,
                "root": 1,
                "colour": "0,1" if item.word else "0,3",
                "tiling": 2 if item.animated else -1,
                "type": 0,
                "unittype": "text" if item.word else "object",
                "layer": 20 if item.word else 18 if item.animated else 16,
            }
            if item.word:
                fields["activecolour"] = "0,3"
            tiles.update({item.key + "_" + key: val for key, val in fields.items()})
        section("tiles", tiles)
        return ini.getvalue().replace("\n", "\r\n").encode("ascii")

    def binary(self):
        """Encode the tile and direction planes of an ACHTUNG v5.1 map."""
        payload = bytearray(struct.pack("<H", len(self.layers)))
        for depth, layer in enumerate(self.layers):
            codes, directions = [], bytearray()
            for y in range(HEIGHT):
                for x in range(WIDTH):
                    border = x in (0, WIDTH - 1) or y in (0, HEIGHT - 1)
                    tile = 0 if border and depth == 0 else EMPTY
                    direction = 3
                    if (x, y) in layer:
                        entry, direction = layer[x, y]
                        tx, ty = entry.tile
                        tile = tx | (ty << 8)
                    codes.append(tile)
                    directions.append(direction)
            # Layer grid, offset, scroll factors, visibility, opacity, tint and two arrays.
            payload.extend(
                struct.pack(
                    "<IIHHBBiiffHBfBBBB",
                    WIDTH,
                    HEIGHT,
                    12,
                    12,
                    0,
                    255,
                    0,
                    0,
                    1.0,
                    1.0,
                    0,
                    1,
                    1.0,
                    255,
                    255,
                    255,
                    2,
                )
            )
            plane = struct.pack(f"<{len(codes)}H", *codes)
            payload.extend(b"MAIN" + sized(zlib.compress(plane, 1)))
            payload.extend(b"DATA" + struct.pack("<IB", 1, 0) + sized(zlib.compress(directions, 1)))
        return b"ACHTUNG!\x05\x01MAP " + sized(b"\0\0") + b"LAYR" + sized(payload)


def sized(data):
    return struct.pack("<I", len(data)) + data


def demos():
    first = Level(1, "together", "two paths one step")
    first.rule(2, 2, "gpt is you")
    first.rule(2, 11, "claude is you")
    first.rule(17, 2, "blossom is push")
    first.rule(17, 11, "burst is win")
    first.path(4, 17, 5)
    first.path(4, 17, 8)
    first.put("gpt", 5, 5, 0)
    first.put("claude", 5, 8, 0)
    first.put("blossom", 10, 5)
    first.put("burst", 16, 8)

    second = Level(2, "a little push", "a word out of place")
    second.rule(2, 2, "blossom is you")
    second.rule(17, 2, "burst is push")
    second.rule(17, 11, "gpt is sleep")
    second.rule(9, 6, "claude is")
    second.rule(11, 7, "win")
    second.put("blossom", 5, 9)
    second.put("burst", 11, 8)
    second.put("claude", 15, 6, 2)
    second.put("gpt", 15, 8)
    second.path(5, 11, 9)
    second.path(11, 11, 8)
    second.path(11, 11, 7)
    second.path(11, 15, 6)

    third = Level(3, "pass it on", "who moves next")
    third.rule(13, 2, "wall is stop")
    third.rule(17, 2, "claude is sleep")
    third.rule(17, 11, "blossom is win")
    third.rule(5, 6, "burst is you")
    third.rule(5, 5, "gpt")
    third.put("burst", 5, 3)
    third.put("gpt", 13, 6, 0)
    third.put("blossom", 18, 6)
    third.put("claude", 18, 8)
    for y in range(1, HEIGHT - 1):
        third.put("wall", 11, y)
    for y in range(5, 10):
        third.put("wall", 16, y)
    for y in range(3, 8):
        third.path(5, 5, y)
    third.path(13, 18, 4)
    for y in (5, 6):
        third.path(13, 13, y)
        third.path(18, 18, y)
    night = Level(4, "night shift", "a moon in tow")
    night.rule(2, 2, "glm and kimi and grok is you")
    night.rule(2, 11, "zed is push")
    night.rule(17, 11, "luna is pull")
    night.rule(17, 2, "orbit")
    night.rule(17, 3, "is")
    night.rule(12, 4, "win")
    for name, y in (("glm", 4), ("kimi", 7), ("grok", 9)):
        night.put(name, 5, y, 0)
        night.path(4, 17, y)
    night.put("zed", 10, 4)
    night.put("luna", 4, 7)
    night.put("orbit", 15, 9)

    current = Level(5, "blue current", "through the gate")
    current.rule(2, 2, "deepseek and ernie and qwen is you")
    current.rule(17, 2, "whale is push")
    current.rule(2, 11, "cube is swap")
    current.rule(13, 11, "wall is stop")
    current.rule(17, 11, "triad is win")
    for name, y in (("deepseek", 5), ("ernie", 7), ("qwen", 9)):
        current.put(name, 5, y, 0)
        current.path(4, 10, y)
        if y != 7:
            current.put("whale", 8, y)
    current.put("cube", 11, 7)
    current.put("triad", 17, 6)
    current.path(12, 17, 7)
    current.path(17, 17, 6)
    for y in range(1, HEIGHT - 1):
        if y != 7:
            current.put("wall", 11, y)

    signal = Level(6, "on air", "find the signal")
    signal.rule(2, 2, "doubao is you")
    signal.rule(2, 11, "minimax is you")
    signal.rule(17, 2, "loop is tele")
    signal.rule(17, 11, "wave is win")
    signal.rule(13, 11, "wall is stop")
    signal.put("doubao", 4, 5, 0)
    signal.put("minimax", 4, 8, 0)
    signal.put("loop", 7, 5)
    signal.put("loop", 16, 5)
    signal.put("wave", 16, 9)
    signal.path(4, 6, 5)
    for y in range(6, 10):
        signal.path(16, 16, y)
    for y in range(1, HEIGHT - 1):
        signal.put("wall", 10, y)

    spark = Level(7, "lucky strike", "little footprints")
    spark.rule(2, 2, "mimo and longcat and mistral is you")
    spark.rule(17, 2, "cross is push")
    spark.rule(2, 11, "paw is sink")
    spark.rule(13, 11, "wall is stop")
    spark.rule(17, 11, "ember is win")
    for name, y in (("mimo", 5), ("longcat", 7), ("mistral", 9)):
        spark.put(name, 5, y, 0)
        spark.put("cross", 8, y)
        spark.put("paw", 11, y)
        spark.path(5, 10, y)
        spark.path(12, 17, y)
    for y in range(1, HEIGHT - 1):
        if y not in (5, 7, 9):
            spark.put("wall", 11, y)
    spark.put("ember", 17, 7)

    sky = Level(8, "binary sky", "two rising stars")
    sky.rule(2, 2, "gemini is you")
    sky.rule(17, 2, "muse is you")
    sky.rule(2, 11, "ribbon is push")
    sky.rule(10, 6, "gleam")
    sky.rule(11, 5, "is")
    sky.rule(12, 6, "win")
    for x, name in ((10, "gemini"), (12, "muse")):
        sky.put(name, x, 9, 1)
        sky.put("ribbon", x, 7)
        for y in (5, 6, 8, 9):
            sky.path(x, x, y)
    sky.path(10, 16, 7)
    sky.put("gleam", 16, 7)
    return first, second, third, night, current, signal, spark, sky
