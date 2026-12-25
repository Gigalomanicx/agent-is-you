"""Offline checks for the optional Agent Cast distribution. No game or saves needed."""

from __future__ import annotations

import json
import tempfile
import unittest
from configparser import ConfigParser
from contextlib import redirect_stdout
from io import BytesIO, StringIO
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

from PIL import Image

from agent_pack import build, levels, manage, roster, sprites
from agent_pack.kit import pack

try:
    from lupa.lua51 import LuaRuntime
except ImportError:
    LuaRuntime = None


class CastTests(unittest.TestCase):
    def test_all_banks_and_words(self):
        frames = list(sprites.files())
        self.assertEqual(len(frames), 1035)
        self.assertEqual(len(dict(frames)), 1035)
        self.assertEqual(len({im.tobytes() for _, im in frames}), 1035)
        for filename, im in frames:
            self.assertEqual((im.mode, im.size), ("RGBA", (24, 24)), filename)
            self.assertEqual(set(im.getchannel("A").get_flattened_data()), {0, 255}, filename)
        for noun in roster.NOUNS:
            self.assertEqual("".join(sprites.LINES[noun]), noun.upper())
        for frame in (1, 2, 3):
            for name, expected in (("blossom", (255, 255, 255)), ("burst", (251, 128, 59))):
                colours = {rgb[:3] for rgb in sprites.symbol(name, frame).get_flattened_data() if rgb[3]}
                self.assertEqual(colours, {expected})

    def test_paired_level_palettes(self):
        seen = set()
        self.assertEqual(len(levels.demos()), roster.LEVEL_COUNT)
        for stage in levels.demos():
            cfg = ConfigParser(interpolation=None)
            cfg.read_string(stage.metadata().decode("ascii"))
            self.assertLessEqual(len(cfg["general"]["name"]), 24)
            entries = stage.palette()
            self.assertEqual(len(entries), len({entry.key for entry in entries}))
            self.assertEqual(len(entries), len({entry.tile for entry in entries}))
            for i, entry in enumerate(entries, 1):
                if entry in levels.CUSTOM:
                    partner = int(cfg["currobjlist"][f"{i}pair"])
                    self.assertEqual(entries[partner - 1].name, entry.partner)
                    self.assertEqual(cfg["tiles"][entry.key + "_image"], entry.sprite)
                    self.assertEqual(cfg["tiles"][entry.key + "_name"], entry.name)
            seen.update(item.name for layer in stage.layers for item, _ in layer.values())
        self.assertTrue({entry.name for entry in levels.CUSTOM}.issubset(seen))

    @unittest.skipUnless(LuaRuntime, "Install requirements-dev.txt for Lua tests.")
    def test_editor_registration_on_load_and_reload(self):
        lua = LuaRuntime()
        script = next(build.game_files())[1]
        lua.execute("mod_hook_functions={always={}}")
        lua.execute(script)
        lua.execute("editor_objlist={}; editor_objlist_reference={}; editor_objlist_order={}")
        lua.execute("mod_hook_functions.always[1]()")
        lua.execute(script)
        g = lua.globals()
        self.assertEqual(len(g.editor_objlist_order), 60)
        for entry in levels.CUSTOM:
            obj = g.editor_objlist[entry.editor_id]
            self.assertEqual(obj.name, entry.name)
            self.assertEqual(obj.sprite, entry.sprite)
            self.assertEqual(obj.tiling, 2 if entry.animated else -1)
            self.assertEqual(g.editor_objlist_reference[entry.name], entry.editor_id)

    @unittest.skipUnless(LuaRuntime, "Install requirements-dev.txt for Lua tests.")
    def test_registration_conflict_keeps_other_entries(self):
        lua = LuaRuntime()
        lua.execute(
            """
          print=function() end
          editor_objlist={[6831]={name="other"}}
          editor_objlist_reference={other=6831}
          editor_objlist_order={"other"}
        """
        )
        lua.execute(next(build.game_files())[1])
        self.assertEqual(lua.eval("#editor_objlist_order"), 1)
        self.assertEqual(lua.eval("editor_objlist[6831].name"), "other")

    def test_neutral_kit(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            with ZipFile(build.build_kit(folder)) as kit:
                self.assertTrue(
                    all(Path(n).suffix not in (".png", ".gif", ".html") for n in kit.namelist())
                )
                kit.extractall(folder)
            kitdir = folder / "Tile-Pair-Kit"
            specfile = kitdir / "spec.example.json"
            spec = json.loads(specfile.read_text(encoding="utf-8"))
            (kitdir / "Sprites").mkdir()
            for prefix, name in pack.names(spec["objects"][0]):
                Image.new("RGBA", (24, 24), "white").save(kitdir / "Sprites" / (prefix + name))
            pack.build(specfile, folder / "example.zip")
            with ZipFile(folder / "example.zip") as archive:
                self.assertEqual(len(archive.namelist()), 7)
            with self.assertRaises(ValueError):
                pack.registration("../outside", 6801, spec["objects"])

    def test_round_trip_and_edit_protection(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(
            manage, "game_running", return_value=False
        ), redirect_stdout(StringIO()):
            root = Path(tmp)
            bundle, contents = build.stage(root)
            self.assertEqual(len(manage.payload(bundle)), 1060)
            self.assertIn("LICENSE", contents)
            self.assertNotIn("RELEASE.zh-CN.md", contents)
            game = root / "Example Game"
            (game / "Data").mkdir(parents=True)
            (game / "Baba Is You.exe").touch()
            stock = game / "Data/values.lua"
            stock.write_bytes(b"fixture")
            self.assertTrue(manage.apply("install", game, bundle))
            self.assertTrue(manage.apply("install", game, bundle))
            self.assertTrue(manage.apply("status", game, bundle))
            name = "Data/Worlds/levels/aiy_duo_05.ld"
            target = game / name
            target.write_bytes(b"local edit")
            for action in ("uninstall", "install"):
                with self.assertRaises(ValueError):
                    manage.apply(action, game, bundle)
                self.assertEqual(target.read_bytes(), b"local edit")
                self.assertTrue((game / manage.PLUGIN).exists())
            target.write_bytes(contents[name])
            self.assertTrue(manage.apply("uninstall", game, bundle))
            self.assertFalse(any((game / n).exists() for n in manage.allowed_files()))
            self.assertEqual(stock.read_bytes(), b"fixture")

    def test_packaged_previews_and_paths(self):
        data = dict(build.game_files())
        self.assertEqual(set(data), set(manage.allowed_files()))
        html = build.gallery_page(data)
        self.assertEqual(html.count(b'":"iVBORw0KGgo'), 1035)
        self.assertNotIn(b"__SPRITES__", html)
        for name, raw in data.items():
            if name.startswith("Data/Worlds/") and name.endswith(".png"):
                with Image.open(BytesIO(raw)) as image:
                    self.assertEqual(image.size, (216, 112))
