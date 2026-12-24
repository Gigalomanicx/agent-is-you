"""Verified native menu navigation. Never inject keyboard input or assume a click succeeded."""

from time import monotonic, perf_counter, sleep
from typing import Literal

from . import bridge

MenuAction = Literal[
    "up",
    "down",
    "left",
    "right",
    "confirm",
    "back",
    "start",
    "slots",
    "slot1",
    "slot2",
    "slot3",
    "baba",
    "continue",
    "play",
    "intro",
    "skip",
    "pause",
    "resume",
    "map",
    "main",
]
DIRECTIONS = {"up", "down", "left", "right"}
PAGES = {"main", "start_new", "slots_playlevels", "pause", "watchintro"}
OPEN_GAME = {"baba", "continue", "intro", "skip"}
DESTINATIONS = {
    "start": "start_new",
    "slots": "slots_playlevels",
    "main": "main",
    "pause": "pause",
    "slot1": "start_new",
    "slot2": "start_new",
    "slot3": "start_new",
}


def selected(state):
    return next(
        (
            entry
            for entry in state.get("items", [])
            if entry["enabled"]
            and entry["name"] == state.get("selected")
            and [entry["x"], entry["y"]] == state.get("menu_cursor")
        ),
        None,
    )


def ready(state):
    return (
        state.get("menu_active")
        and state.get("menu_settled")
        and state["scene"] in ("menu", "pause")
        and state["menu"] in PAGES
        and state.get("menu_page") == state["menu"]
        and not state.get("menu_error")
    )


def check(before, action, slot):
    if before.get("protocol") != 3:
        return None, "update_mod"
    if before["scene"] == "splash":
        return None, "splash"
    if action == "pause" and before["scene"] in ("level", "map"):
        return (
            (action, None)
            if before.get("ready") and not before.get("auto")
            else (None, "not_ready")
        )
    if action == "back" and before["menu"] == "pause":
        action = "resume"
    if not ready(before):
        return None, "menu_not_ready"
    if action in DIRECTIONS:
        return action, None
    if action == "confirm":
        item = selected(before)
        if not item or not item.get("action"):
            return None, "not_allowed"
        action = item["action"]
        if action == "continue":
            return None, "explicit_continue_required"
    if not any(entry["action"] == action and entry["enabled"] for entry in before["items"]):
        return None, "not_allowed"
    if action in OPEN_GAME:
        if slot not in (1, 2, 3):
            return None, "slot_required"
        if slot != before["continue_slot" if action == "continue" else "slot"]:
            return None, "slot_mismatch"
    if action in bridge.SLOT_CODES and slot is not None and action != f"slot{slot}":
        return None, "slot_mismatch"
    return action, None


def confirm(before, after, action, slot):
    """Match an actual destination, including the save index, after the engine's transition."""
    if action in DIRECTIONS:
        return (
            after["menu"] == before["menu"]
            and ready(after)
            and selected(after)
            and after["menu_cursor"] != before["menu_cursor"]
        )
    if action in ("baba", "continue") and after["menu"] == "watchintro":
        return (
            ready(after) and selected(after) and after["slot"] == slot and after["world"] == "baba"
        )
    if action in OPEN_GAME | {"resume", "map"}:
        valid = after["scene"] in ("level", "map") and after.get("objects")
        if action == "resume":
            return valid and after["level"] == before["level"] and after["slot"] == before["slot"]
        if action == "map":
            return valid and after["scene"] == "map" and after["slot"] == before["slot"]
        return valid and after["slot"] == slot and after["world"] == "baba"
    target = before.get("parent") if action == "back" else DESTINATIONS.get(action)
    return (
        target
        and after["menu"] == target
        and ready(after)
        and selected(after)
        and (action not in bridge.SLOT_CODES or action == f"slot{after['slot']}")
    )


def run(state, action, expected, slot=None):
    started = perf_counter()
    steps = []

    def report(stop, error=None):
        result = dict(
            stop=stop,
            state=state,
            transport="lua",
            steps=steps,
            elapsed_ms=round(1000 * (perf_counter() - started), 1),
        )
        if error:
            result.update(error=str(error), state_may_be_stale=True)
        return result

    if state["state_id"] != expected:
        return report("state_changed")
    if state.get("protocol") != 3:
        return report("update_mod")
    route = [action]
    if action == "play":
        if slot not in (1, 2, 3):
            return report("slot_required")
        if state["menu"] not in ("main", "start_new", "slots_playlevels", "watchintro"):
            return report("menu_not_ready")
        route = ["start"] if state["menu"] == "main" else []
        if state["menu"] == "watchintro":
            route = ["skip"]
        elif state["menu"] == "slots_playlevels":
            route += [f"slot{slot}"]
        elif state["slot"] != slot:
            route += ["slots", f"slot{slot}"]
        if state["menu"] != "watchintro":
            route += ["baba"]

    for requested in route:
        op, reason = check(state, requested, slot)
        if reason:
            return report(reason)
        before = state
        t0 = perf_counter()
        step = dict(action=op, page=state["menu"], confirmed=False)
        steps.append(step)
        code = bridge.SLOT_CODES.get(op, op)
        try:
            state = bridge.dispatch("menu" + code, before)
            receipt = state.get("action_status", "")
            if receipt != "sent":
                return report("engine_" + receipt)
            loading = op in OPEN_GAME | {"map", "main"}
            deadline = monotonic() + (10 if loading else 1.5)
            transitioned = False
            while True:
                if loading and not transitioned and state["scene"] == "transition":
                    # The native loader can temporarily stop responding and tear down the old menu.
                    transitioned = True
                    sleep(1.5)
                # Next frame proves a selection was retained, even for direction-only actions.
                state = bridge.read_state(timeout=5 if loading else 1.2)
                if confirm(before, state, op, slot):
                    break
                if op in DIRECTIONS and ready(state) and selected(state):
                    return report("no_change")
                if (
                    state.get("scene") in ("level", "map")
                    and state.get("objects")
                    or (ready(state) and state["menu"] != before["menu"] and selected(state))
                ):
                    return report("unexpected_destination")
                if monotonic() >= deadline:
                    return report("unconfirmed")
                if loading:
                    sleep(0.06)
        except (bridge.BridgeError, OSError) as exc:
            return report("input_or_observation_failed", exc)
        step.update(
            confirmed=True,
            destination=state["menu"],
            slot=state.get("slot"),
            elapsed_ms=round(1000 * (perf_counter() - t0), 1),
        )
        if action == "play" and op == "baba" and state["menu"] == "watchintro":
            # New-save prompts have an input debounce separate from the menu animation.
            sleep(0.25)
            try:
                checked = bridge.read_state()
            except (bridge.BridgeError, OSError) as exc:
                return report("input_or_observation_failed", exc)
            if checked["state_id"] != state["state_id"]:
                state = checked
                return report("state_changed")
            state = checked
            route.append("skip")
    return report("complete")
