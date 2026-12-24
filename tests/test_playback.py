"""Check asynchronous playback, cancellation, publication and batch receipts."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from unittest.mock import patch

from agent_is_you import bridge
from agent_is_you.controls import play
from agent_is_you.realtime import Playback


def board(**changes):
    return dict(
        dict(
            scene="level",
            protocol=3,
            state_id="fresh",
            world="test",
            level="a",
            slot=2,
            ready=True,
            auto=False,
            no_player=False,
            won=False,
            starts=1,
            turns=0,
            wins=0,
            undos=0,
            route_limit=16,
            objects={},
            rules=[],
        ),
        **changes
    )


class TestBatch(unittest.TestCase):
    def test_split_and_stop(self):
        def dispatch(op, state):
            size = len(op) - 3
            end = state["turns"] > 0
            n = 1 if end else size
            return dict(
                state,
                turns=state["turns"] + n,
                action_status="sent",
                won=end,
                route_receipt=dict(
                    sent=n, confirmed=n, stop="win" if end else "complete", frames=n
                ),
            )

        moves = ["right"] * 40
        with patch.object(bridge, "dispatch", side_effect=dispatch) as send:
            result = play(1, moves, "fresh", "summary", fresh=board())
        self.assertEqual(result["stop"], "win")
        self.assertEqual(len(result["confirmed"]), 17)
        self.assertEqual(len(result["unsent"]), 23)
        self.assertEqual(send.call_count, 2)
        self.assertEqual(send.call_args_list[0].args[0], "seq" + "r" * 16)

    def test_lost_reply_is_never_replayed(self):
        with patch.object(bridge, "dispatch", side_effect=bridge.BridgeError("lost reply")) as send:
            result = play(1, ["up"] * 25, "fresh", "summary", fresh=board())
        self.assertEqual(result["uncertain"], ["up"] * 16)
        self.assertEqual(result["unsent"], ["up"] * 9)
        self.assertTrue(result["state_may_be_stale"])
        self.assertEqual(send.call_count, 1)

    def test_changed_state_rejects_actions(self):
        with patch.object(bridge, "dispatch") as send:
            result = play(1, ["left", "right"], "old", "changes", fresh=board())
            self.assertEqual(result["stop"], "state_changed")
            send.assert_not_called()


class TestPlayback(unittest.TestCase):
    def test_win_stops_queue_and_shows_public_notes(self):
        with TemporaryDirectory() as folder:
            data = Path(folder) / "watch_data.js"
            actions = []

            def execute(key, expected):
                actions.append((key, expected))
                return dict(
                    state=board(state_id="next", turns=1, won=True, wins=1),
                    stop="win",
                    confirmed=[key],
                    timing=dict(requests=1),
                )

            p = Playback(execute, data)
            tip = dict(id=1, title="Example", tactic="Try a push", history=["private data"])
            p.control("start", "RR", speed=10, goal="Find the gap", initial=board(tips=[tip]))
            p.worker.join(2)
            status = p.control("status")
            self.assertEqual(actions, [("right", "fresh")])
            self.assertEqual(
                (status["phase"], status["stop"], status["queued"]), ("finished", "win", 0)
            )
            payload = data.read_text(encoding="ascii")
            result = json.loads(payload.removeprefix("window.onBabaUpdate(").removesuffix(");"))
            self.assertEqual(result["goal"], "Find the gap")
            self.assertEqual(result["tips"][0]["title"], "Example")
            self.assertNotIn("history", result["tips"][0])
            self.assertEqual(result["timing"]["requests"], 1)

    def test_pause_append_and_stop_before_second_input(self):
        started, release = Event(), Event()
        actions = []

        def execute(key, expected):
            actions.append(key)
            started.set()
            if not release.wait(2):
                raise RuntimeError("test timeout")
            return dict(state=board(state_id="next", turns=1), stop="complete", confirmed=[key])

        p = Playback(execute, None)
        try:
            p.control("start", "UD", initial=board())
            self.assertTrue(started.wait(2))
            self.assertEqual(p.control("pause")["phase"], "paused")
            self.assertEqual(p.control("append", "LL")["queued"], 3)
            self.assertEqual(p.control("stop")["queued"], 0)
        finally:
            release.set()
            p.worker.join(2)
        self.assertEqual(p.control("status")["stop"], "stopped")
        self.assertEqual(actions, ["up"])

    def test_bad_input_does_not_start_a_thread(self):
        playback = Playback(None, None)
        for plan in ["x", "r" * 513, " "]:
            with self.assertRaises(ValueError):
                playback.control("start", plan, initial=board())
        for mode in [board(auto=True), board(ready=False), board(scene="map")]:
            with self.assertRaises(RuntimeError):
                playback.control("start", "r", initial=mode)
        self.assertIsNone(playback.worker)
