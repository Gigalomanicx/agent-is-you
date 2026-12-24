"""Check menu destinations, slot guards and visible map paths without desktop input."""

import unittest
from unittest.mock import patch

import server
from agent_is_you import bridge, menus, window
from agent_is_you.controls import map_route


def page(name, actions, *, slot=2, **extra):
    items = [
        dict(name=action, enabled=True, action=action, x=0, y=i) for i, action in enumerate(actions)
    ]
    return dict(
        dict(
            protocol=3,
            menu=name,
            menu_page=name,
            menu_active=True,
            menu_settled=True,
            menu_cursor=[0, 0],
            items=items,
            selected=actions[0],
            world="baba",
            slot=slot,
            continue_slot=1,
            state_id=name + str(slot),
            scene="pause" if name == "pause" else "menu",
        ),
        **extra
    )


def in_game(scene="level", slot=2):
    return dict(
        protocol=3,
        scene=scene,
        slot=slot,
        objects={"baba": [[1, 2, 0, 5]]},
        ready=True,
        menu="ingame",
        world="baba",
        state_id="game",
        level="start",
    )


class TestMenu(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(menus, "sleep"))
        self.input = self.enterContext(
            patch.object(
                bridge,
                "dispatch",
                side_effect=lambda op, before: dict(before, action_status="sent"),
            )
        )
        self.observe = self.enterContext(patch.object(bridge, "read_state"))
        self.main = page("main", ["continue", "start"], slot=1)
        self.start = page("start_new", ["baba", "slots", "back"])
        self.prompt = page("watchintro", ["intro", "skip", "back"])

    def test_slot_and_intro_routing(self):
        self.observe.side_effect = [
            page("start_new", ["baba", "slots"], slot=1),
            page("slots_playlevels", ["slot1", "slot2", "slot3"], slot=1),
            self.start,
            self.prompt,
            self.prompt,
            in_game(),
        ]
        result = menus.run(self.main, "play", self.main["state_id"], 2)
        self.assertEqual(result["stop"], "complete")
        self.assertEqual(
            [c.args[0] for c in self.input.call_args_list],
            ["menustart", "menuslots", "menuslottwo", "menubaba", "menuskip"],
        )
        self.assertTrue(all(step["confirmed"] for step in result["steps"]))

    def test_existing_intro_prompt_chooses_no(self):
        self.observe.return_value = in_game()
        result = menus.run(self.prompt, "play", self.prompt["state_id"], 2)
        self.assertEqual(result["stop"], "complete")
        self.input.assert_called_once_with("menuskip", self.prompt)

    def test_intro_check_fails_safely(self):
        for obs, stop in [
            (bridge.BridgeError("timeout"), "input_or_observation_failed"),
            (dict(self.prompt, state_id="changed"), "state_changed"),
        ]:
            self.input.reset_mock()
            self.observe.side_effect = [self.prompt, obs]
            result = menus.run(self.start, "play", self.start["state_id"], 2)
            self.assertEqual(result["stop"], stop)
            self.input.assert_called_once_with("menubaba", self.start)

    def test_guards_reject_without_input(self):
        unsafe = page("main", ["remove"])
        unsafe["items"][0]["action"] = None
        for state, action, slot, expected in [
            (self.main, "play", None, "slot_required"),
            (self.main, "continue", 2, "slot_mismatch"),
            (self.main, "confirm", 1, "explicit_continue_required"),
            (self.start, "baba", 1, "slot_mismatch"),
            (self.prompt, "play", 3, "slot_mismatch"),
            (dict(self.start, menu_settled=False), "play", 2, "menu_not_ready"),
            (dict(self.main, protocol=2), "play", 2, "update_mod"),
            (unsafe, "confirm", None, "not_allowed"),
        ]:
            self.assertEqual(menus.run(state, action, state["state_id"], slot)["stop"], expected)
        self.assertEqual(menus.run(self.main, "start", "stale")["stop"], "state_changed")
        self.input.assert_not_called()

    def test_unexpected_slot_is_not_a_success(self):
        self.observe.return_value = in_game(slot=1)
        result = menus.run(self.start, "baba", self.start["state_id"], 2)
        self.assertEqual(result["stop"], "unexpected_destination")
        self.assertFalse(result["steps"][0]["confirmed"])
        self.assertEqual(self.input.call_count, 1)

    def test_no_keyboard_fallback_during_mod_timeout(self):
        self.observe.side_effect = bridge.BridgeError("timeout")
        with patch.object(window, "require", return_value=42), patch.object(
            window, "tap"
        ) as tap, patch.object(bridge, "MOD", bridge.SOURCE):
            result = server.baba_press("right")
            self.assertEqual(result["stop"], "no_live_state")
            tap.assert_not_called()


class TestMap(unittest.TestCase):
    def setUp(self):
        self.board = dict(
            in_game("map"),
            objects={"cursor": [[1, 2, 0, 9]]},
            map_paths=[[1, 1], [2, 1], [3, 1]],
            map_levels=[
                dict(x=1, y=2, file="start", visible=True, completion=3),
                dict(x=2, y=2, file="shortcut", visible=False, completion=2),
                dict(x=3, y=2, file="target", visible=True, completion=2),
            ],
        )

    def test_visible_unlocked_only(self):
        self.assertEqual(
            map_route(self.board, "target"),
            [("up", (1, 1)), ("right", (2, 1)), ("right", (3, 1)), ("down", (3, 2))],
        )
        self.assertEqual(map_route(self.board, "start"), [])
        self.assertIsNone(map_route(self.board, "shortcut"))
        self.assertIsNone(map_route(self.board, "missing"))
        self.board["map_levels"][1].update(visible=True, completion=1)
        self.assertIsNone(map_route(self.board, "shortcut"))
        self.board["map_levels"][1].update(completion=2)
        self.assertEqual(len(map_route(self.board, "target")), 2)

    def test_route_ambiguity(self):
        self.assertIsNone(map_route(dict(self.board, objects={}), "target"))
        self.assertIsNone(map_route(dict(self.board, map_paths=[]), "target"))
        self.board["map_levels"].append(dict(x=4, y=2, file="target", visible=True, completion=2))
        self.assertIsNone(map_route(self.board, "target"))


if __name__ == "__main__":
    unittest.main()
