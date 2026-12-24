"""Persistence, multi-agent writes and guarded game-link checks, all in temporary DBs."""

import sqlite3
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from pydantic import ValidationError

import server
from agent_is_you import reflection as memory
from tools import export_memory


def tip(title="Keep a spare rock", **fields):
    values = dict(
        title=title,
        situation="Water blocks the route",
        tactic="Use one rock to open a gap",
        caution="Keep a target for the return trip",
        tags=["water", " pushing ", "pushing"],
        rules=[" IS  Sink ", "is sink"],
        objects=["water", "rock"],
    )
    return memory.Technique(**dict(values, **fields))


def clear(**fields):
    node = dict(dict(file="a", visible=True, completion=3), **fields)
    return dict(state_id="map2", scene="map", world="baba", map_levels=[node])


class TestMemory(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db = Path(folder.name) / "notebook-\u00e9" / "game.db"
        self.enterContext(patch.object(memory, "DB", self.db))

    def test_empty_offline_no_game_or_files(self):
        with patch(
            "agent_is_you.window.require",
            side_effect=AssertionError("offline operation requested game"),
        ):
            self.assertEqual(server.baba_reflect("list")["count"], 0)
            self.assertEqual(server.baba_reflect("recall", query="water")["items"], [])
            self.assertFalse(self.db.parent.exists())
            saved = server.baba_reflect("save", technique=tip())["item"]
            self.assertEqual(saved["status"], "untested")
            self.assertEqual(saved["rules"], ["is sink"])
            self.assertEqual(saved["tags"], ["water", "pushing"])
            self.assertTrue(self.db.exists())
            self.assertEqual(server.baba_reflect("get", technique_id=1)["item"], saved)

    def test_search_and_failures(self):
        memory.run("save", technique=tip())
        memory.run("save", technique=tip("Lava", rules=["is hot"], objects=["lava"]))
        for query in [
            "is sink",
            "IS SINK",
            "\uff29\uff33\u3000\uff33\uff29\uff2e\uff2b",
            "Keep a spare rock",
        ]:
            self.assertEqual([t["id"] for t in memory.recall(query)], [1])
        memory.run(
            "feedback", technique_id=1, revision=1, outcome="failure", note="no_player, undo"
        )
        r = memory.recall("no_player")
        self.assertEqual(len(r), 1)
        self.assertEqual(r[0]["status"], "failed")
        self.assertEqual(r[0]["last_failure"], "no_player, undo")
        self.assertEqual(memory.recall("unrelated term"), [])

    def test_current_level_match_uses_real_objects_and_rules(self):
        memory.run("save", technique=tip())
        s = dict(
            scene="level", rules=["water is sink [on wall]"], objects={"water": [[1, 1, 0, 10]]}
        )
        self.assertEqual(memory.recall(state=s)[0]["matched"], ["is sink", "water"])
        self.assertEqual(memory.recall(state=dict(s, scene="map")), [])
        self.assertEqual(
            memory.recall(
                state=dict(s, rules=["water is not sink"], objects={"water": [], "rock": []})
            ),
            [],
        )
        self.assertEqual(memory.recall(state=dict(s, objects={})), [])
        self.assertEqual(memory.recall(state=dict(s, rules=["water is sinkable"])), [])
        with patch("agent_is_you.window.require"), patch(
            "agent_is_you.bridge.read_state", return_value=s
        ) as observe, patch("agent_is_you.bridge.dispatch") as move:
            r = server.baba_observe("summary", tips=True)
            self.assertNotIn("objects", r)
            self.assertEqual(r["tips"][0]["id"], 1)
            self.assertNotIn("tips", s)
            observe.assert_called_once()
            move.assert_not_called()

    def test_example_evidence_guards_and_retry(self):
        kw = dict(technique=tip(), outcome="success", example_level="a", note="Water disappeared")
        for state in [
            clear(visible=False),
            clear(completion=2),
            clear(file="b"),
            dict(clear(), scene="level"),
        ]:
            with self.assertRaises(ValueError):
                memory.run("save", **kw, state=state)
        self.assertFalse(self.db.exists())
        with patch("agent_is_you.window.require"), patch(
            "agent_is_you.bridge.read_state", return_value=clear()
        ):
            with self.assertRaisesRegex(RuntimeError, "scene changed"):
                server.baba_reflect("save", **kw, state_id="old")
            self.assertFalse(self.db.exists())
            r = server.baba_reflect("save", **kw, state_id="map2")
            self.assertTrue(r["created"] and r["feedback_added"])
            r = server.baba_reflect("save", **kw, state_id="map2")
            self.assertFalse(r["created"] or r["feedback_added"])
            self.assertEqual(r["item"]["status"], "clear_linked")
            self.assertEqual(r["item"]["map_confirmations"], 1)
            self.assertEqual(r["item"]["history"][0]["source"], "map_clear")
        a = memory.run("feedback", technique_id=1, revision=1, outcome="failure", note="dead end")[
            "item"
        ]
        self.assertEqual((a["status"], a["successes"], a["failures"]), ("mixed", 1, 1))
        with self.assertRaises(ValueError):
            memory.run(
                "feedback",
                technique_id=1,
                revision=1,
                state=clear(),
                outcome="failure",
                example_level="a",
                note="map conflict",
            )

    def test_multiple_agents_duplicate_and_conflict(self):
        def save(_):
            return memory.run("save", technique=tip(), note="One rock sufficed", outcome="success")

        with ThreadPoolExecutor(max_workers=6) as executor:
            attempts = list(executor.map(save, range(12)))
        self.assertEqual(sum(r["created"] for r in attempts), 1)
        self.assertEqual(sum(r["feedback_added"] for r in attempts), 1)
        self.assertEqual(memory.run("list")["count"], 1)
        self.assertEqual(attempts[-1]["item"]["status"], "reported_success")
        with self.assertRaisesRegex(ValueError, "title already exists"):
            memory.run("save", technique=tip(tactic="Another method"))
        memory.run("save", technique=tip("ABC"))
        with self.assertRaisesRegex(ValueError, "title already exists"):
            memory.run("save", technique=tip("\uff41\uff42\uff43"))

    def test_edit_history_and_revision(self):
        memory.run("save", technique=tip(), note="old rules", outcome="success")
        for rev in (None, 2):
            with self.assertRaisesRegex(ValueError, "revision"):
                memory.run("edit", technique=tip("New title"), technique_id=1, revision=rev)
        for changed in [1, 2]:
            result = memory.run(
                "edit", technique=tip("New title"), technique_id=1, revision=changed
            )
            self.assertEqual(result["item"]["revision"], 2)
        self.assertEqual(result["item"]["status"], "untested")
        self.assertEqual(result["item"]["history"][0]["revision"], 1)
        old = memory.run("get", technique_id=1, revision=1)
        self.assertEqual(old["item"]["title"], "Keep a spare rock")
        self.assertEqual(old["item"]["successes"], 1)
        self.assertEqual(old["latest_revision"], 2)
        with self.assertRaises(ValueError):
            memory.run("get", technique_id=1, revision=4)
        with self.assertRaisesRegex(ValueError, "revision"):
            memory.run("feedback", technique_id=1, revision=1, note="outdated", outcome="success")
        self.assertEqual(memory.run("recall", query="old rules")["count"], 0)

    def test_archive_and_pagination(self):
        for i in range(5):
            memory.run("save", technique=tip(str(i)))
        memory.run("archive", technique_id=3, revision=1)
        self.assertEqual({it["id"] for it in memory.recall("pushing")}, {1, 2, 4, 5})
        listing = memory.run("list", include_archived=True)
        self.assertEqual(listing["count"], 5)
        self.assertIsNone(listing["next_offset"])
        self.assertFalse(next(t for t in listing["items"] if t["id"] == 3)["active"])
        with self.assertRaises(ValueError):
            memory.run("feedback", technique_id=3, revision=1, note="a", outcome="failure")
        memory.run("restore", technique_id=3, revision=1)
        first = memory.run("list", limit=3)
        last = memory.run("list", limit=3, offset=first["next_offset"])
        self.assertEqual(len({t["id"] for t in first["items"] + last["items"]}), 5)
        self.assertIsNone(last["next_offset"])

    def test_corrupt_memory_isolated_from_game(self):
        self.db.parent.mkdir()
        self.db.write_bytes(b"This is not a database.")
        s = dict(scene="level", title="OK")
        r = server.with_tips(s, "grid")
        self.assertEqual(r["tips"], [])
        self.assertIn("memory_warning", r)
        self.assertEqual(r["title"], "OK")
        with self.assertRaises(sqlite3.DatabaseError):
            memory.run("save", technique=tip())
        self.assertEqual(self.db.read_bytes(), b"This is not a database.")

    def test_export_escapes_text_and_preserves_unrelated_files(self):
        memory.run("save", technique=tip(title="Sample <script> [link](url)"))
        output = export_memory.export()
        saved = output.read_text(encoding="utf-8")
        self.assertNotIn("<script>", saved)
        self.assertNotIn("[link](url)", saved)
        self.assertIn("Sample", saved)
        output.write_text("hand-written notes", encoding="utf-8")
        with self.assertRaises(ValueError):
            export_memory.export()
        self.assertEqual(output.read_text(encoding="utf-8"), "hand-written notes")

    def test_invalid_inputs(self):
        for fields in [
            dict(title=" "),
            dict(tags=[""]),
            dict(objects=["a"] * 13),
            dict(script="x"),
        ]:
            with self.assertRaises(ValidationError):
                tip(**fields)
        for op, kw in [
            ("unknown", {}),
            ("save", {}),
            ("save", dict(technique=tip(), technique_id=1)),
            ("feedback", dict(technique_id=1, outcome="failure")),
            ("edit", dict(technique_id=1, technique=tip(), outcome="success")),
            ("recall", dict(include_archived=True)),
            ("list", dict(technique=tip())),
        ]:
            with self.assertRaises(ValueError):
                memory.run(op, **kw)
        self.assertFalse(self.db.exists())


if __name__ == "__main__":
    unittest.main()
