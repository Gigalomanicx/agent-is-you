"""Check a built or installed mod using local stock Lua scripts, without opening the game."""

from __future__ import annotations

import argparse
import struct
import zlib
from configparser import ConfigParser
from io import BytesIO
from pathlib import Path

from lupa.lua51 import LuaRuntime
from PIL import Image

from .levels import CUSTOM, demos
from .manage import PLUGIN
from .sprites import files

HERE = Path(__file__).resolve().parent
MODULES = """
    constants values Editor/editor_constants Editor/editor_objectlist
    Editor/editor_objectlist_func Editor/editor_undo metadata load changes
    modsupport colours tools syntax conditions convert dynamictiling effects
    letterunits features undo update blocks movement rules vision mapcursor clears
""".split()
ROUTES = (
    "r" * 11,
    "rrrrrrurrrruu",
    "dduurrrrrdd",
    "r" * 10,
    "r" * 12 + "u",
    "rrrdddd",
    "r" * 12,
    "uurrrr",
)
KEYS = {"r": "right", "u": "up", "l": "left", "d": "down"}
GOALS = (
    ("claude", "burst"),
    ("blossom", "claude"),
    ("gpt", "blossom"),
    ("grok", "orbit"),
    ("ernie", "triad"),
    ("doubao", "wave"),
    ("longcat", "ember"),
    ("muse", "gleam"),
)


def unpack_map(data):
    """Inspect the emitted binary independently of its authoring data."""
    stream = BytesIO(data)

    def number():
        return int.from_bytes(stream.read(4), "little")

    def decompress(size):
        raw = zlib.decompress(stream.read(number()))
        assert len(raw) == size
        return raw

    assert stream.read(14) == b"ACHTUNG!\x05\x01MAP "
    assert stream.read(number()) == b"\0\0"
    assert stream.read(4) == b"LAYR"
    length = number()
    assert length == len(data) - stream.tell()
    assert stream.read(2) == b"\x03\x00"
    cells = []
    dims = None
    for layer in range(3):
        width, height = number(), number()
        assert dims is None or dims == (width, height)
        dims = width, height
        size = width * height
        assert stream.read(33)[-1] == 2
        assert stream.read(4) == b"MAIN"
        plane = struct.unpack(f"<{size}H", decompress(size * 2))
        assert stream.read(9) == b"DATA\x01\0\0\0\0"
        directions = decompress(size)
        for i, tile in enumerate(plane):
            x, y = i % width, i // width
            if x in (0, width - 1) or y in (0, height - 1):
                assert tile == (0 if layer == 0 else 65535)
            elif tile != 65535:
                assert tile != 0 and directions[i] < 4
                cells.append((tile % 256, tile // 256, x, y, directions[i]))
    assert not stream.read()
    return dims, cells


def runtime(data, plugin):
    lua = LuaRuntime(unpack_returned_tuples=True, register_eval=False, register_builtins=False)
    lua.execute("os, io, package, require, loadfile, dofile, python = nil,nil,nil,nil,nil,nil,nil")
    for name in MODULES:
        # Some releases use a legacy encoding in Lua comments.
        source = (data / (name + ".lua")).read_bytes().removeprefix(b"\xef\xbb\xbf")
        lua.execute(source, name=name)
    original = lua.eval("#editor_objlist_order")
    lua.execute(plugin, name="agent_cast")
    lua.execute("formatobjlist()")
    lua.execute(plugin, name="agent_duo")
    assert lua.eval("#editor_objlist_order") == original + len(CUSTOM)
    lua.execute((HERE / "check_engine.lua").read_bytes(), name="check_engine")
    return lua


def run(game, bundle):
    if not __debug__:
        raise RuntimeError("Run this check with Python assertions enabled.")
    data = bundle / "Data"
    plugin = (bundle / PLUGIN).read_bytes()
    for name, expected in files():
        with Image.open(data / "Sprites" / name) as im:
            assert (
                im.size == (24, 24) and im.mode == "RGBA" and im.tobytes() == expected.tobytes()
            ), name

    for level, route, goal in zip(demos(), ROUTES, GOALS, strict=True):
        lua = runtime(game / "Data", plugin)
        engine = lua.globals()
        source = data / "Worlds/levels" / level.filename
        dims, cells = unpack_map(source.with_suffix(".l").read_bytes())
        cfg = ConfigParser(interpolation=None)
        cfg.read_string(source.with_suffix(".ld").read_text(encoding="ascii"))
        assert cfg["general"]["name"] == level.title
        with Image.open(source.with_suffix(".png")) as thumb:
            assert thumb.size == (216, 112)
            thumb.verify()
        engine.metadata = lua.table_from({k: dict(cfg[k]) for k in cfg.sections()}, recursive=True)
        engine.start_test(*dims)
        for entry in CUSTOM:
            if entry not in level.palette():
                continue
            sprite = engine.loaded_sprites[entry.key]
            assert (sprite[1], sprite[2]) == (entry.sprite, True)
            assert engine.objectpalette[entry.name] == entry.key
            assert engine.editor_objlist[entry.editor_id].sprite == entry.sprite
        for cell in cells:
            engine.place_test(*cell)
        assert not engine.tick_test(None)
        for turn, key in enumerate(route, 1):
            won = engine.tick_test(KEYS[key])
            assert won == (turn == len(route)), (level.title, turn, won)
        positions = {
            u.strings[engine.UNITNAME]: (u["values"][engine.XPOS], u["values"][engine.YPOS])
            for u in engine.units.values()
        }
        assert positions[goal[0]] == positions[goal[1]]
        engine.check_editor()
        print(f"{level.title} | editor OK | MF_win on turn {len(route)} | {goal[0]} + {goal[1]}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game", type=Path, required=True, help="Path to the installed game")
    parser.add_argument(
        "--bundle", type=Path, help="Extracted mod directory, defaults to installed mod"
    )
    args = parser.parse_args()
    run(args.game, args.bundle or args.game)


if __name__ == "__main__":
    main()
