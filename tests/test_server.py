"""Offline protocol and control tests. No running game or desktop access needed."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import server
from agent_is_you import bridge
from tools import manage_mod as setup

NONCE = "a" * 32
HEADER = f"B1|{NONCE}|ingame|test|1level|%E6%B5%B7|4|3|0|0|1|0|0|0|0|0|0|0|0|0"
SAMPLE = (
    HEADER + "~B|0|0~U|box|1|1|3|7|||0~U|text_box|1|1|0|8|||0"
    "~R|box|is|push|on%20wall~END|" + NONCE
)


def wire(data):
    rows = [f"done={NONCE}-{len(data)}"]
    rows += [f"p{i+1}=X{data[i:i+900]}X" for i in range(0, len(data), 900)]
    return "\n".join(reversed(rows)) + "\np9901=XoldX"


class TestProtocol(unittest.TestCase):
    def test_chunking_and_stale(self):
        data = SAMPLE.replace("box", "box " * 800)
        raw = wire(data)
        self.assertEqual(bridge.unpack(raw, NONCE), data)
        self.assertIsNone(bridge.unpack(raw, "b" * 32))
        self.assertIsNone(bridge.unpack(raw.replace("p901=", ""), NONCE))
        self.assertIsNone(bridge.unpack(wire(data[:-2]), NONCE))
        with self.assertRaisesRegex(bridge.BridgeError, "bad field"):
            bridge.unpack(wire(f"ERR|{NONCE}|bad%20field"), NONCE)

    def test_grid_and_unicode(self):
        state = bridge.parse(SAMPLE)
        grid = server.render(state, "grid")
        self.assertEqual(grid["title"], "\u6d77")
        self.assertEqual(grid["grid"], ["#...", ".*..", "...."])
        self.assertEqual(grid["rules"], ["box is push [on wall]"])
        self.assertEqual(grid["stacks"], {"1,1": "bB"})
        self.assertEqual(state["objects"]["box"], [[1, 1, 3, 7]])
        self.assertEqual(
            state["state_id"], bridge.parse(SAMPLE.replace(NONCE, "b" * 32))["state_id"]
        )

    def test_map(self):
        data = SAMPLE.replace("~B", "~U|cursor|2|1|0|3|||0~U|level|2|1|0|2|2level|test|3~B")
        state = bridge.parse(data)
        self.assertEqual(state["scene"], "map")
        self.assertEqual(state["levels"], [[2, 1, "2level", "test", 3]])

    def test_mod_lifecycle(self):
        with TemporaryDirectory() as td:
            root = Path(td)
            exe = root / "game.exe"
            mod = root / "Data/Lua/baba_mcp.lua"
            channel = root / "Data/Languages/baba_mcp"
            exe.touch()
            channel.parent.mkdir(parents=True)
            (root / "Data/modsupport.lua").touch()
            with patch.multiple(setup, EXE=exe, MOD=mod, CHANNEL=channel):
                setup.install()
                setup.install()
                other = channel / "other"
                other.touch()
                (channel / "state.ini").touch()
                setup.uninstall()
                self.assertTrue(other.exists())
                self.assertFalse(mod.exists())
                self.assertFalse((channel / "state.ini").exists())
                mod.write_text("different")
                with self.assertRaises(SystemExit):
                    setup.install()
                with self.assertRaises(SystemExit):
                    setup.uninstall()
                self.assertEqual(mod.read_text(), "different")


class TestControl(unittest.TestCase):
    def execute(self, snapshots, expected=None):
        with (
            patch("agent_is_you.bridge.read_state", side_effect=snapshots),
            patch("agent_is_you.window.foreground", return_value=True),
            patch("agent_is_you.window.tap") as tap,
            patch("server.time.sleep"),
            patch("server.time.monotonic", side_effect=[0, 2, 3, 5]),
        ):
            result = server.play(123, ["left", "up"], expected, "summary")
            self.assertEqual(tap.call_count, len(result["sent"]))
            return result

    def test_early_stop(self):
        s = bridge.parse(SAMPLE)
        for changes, reason in [
            ({"won": True}, "win"),
            ({"starts": 2}, "scene_changed"),
            ({"no_player": True}, "no_player"),
            ({"scene": "menu"}, "scene_changed"),
            ({"auto": True}, "auto_use_single_press"),
        ]:
            r = self.execute([s, dict(s, turns=1, **changes)])
            self.assertEqual((r["stop"], r["sent"]), (reason, ["left"]))

    def test_no_blind_replay(self):
        s = bridge.parse(SAMPLE)
        self.assertFalse(self.execute([s], "stale")["sent"])
        self.assertFalse(self.execute([dict(s, scene="pause")])["sent"])
        self.assertEqual(self.execute([s, s])["stop"], "unconfirmed")
        r = self.execute([s, bridge.BridgeError("timeout")])
        self.assertEqual(r["sent"], ["left"])
        self.assertTrue(r["state_may_be_stale"])
        r = self.execute([s, dict(s, turns=1), dict(s, turns=2)])
        self.assertEqual(r["confirmed"], ["left", "up"])


if __name__ == "__main__":
    unittest.main()
