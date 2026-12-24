"""Verify individual actions, execute guarded batches and plan cursor paths on a map."""

import time
from collections import deque

from . import bridge, window
from .realtime import KEYS
from .views import changes, render

SHORT = {value: key for key, value in KEYS.items()}


def stop_reason(before, after):
    if after["won"] or after["wins"] != before["wins"]:
        return "win"
    if any(before[k] != after[k] for k in ("scene", "world", "level", "starts")):
        return "scene_changed"
    if after["scene"] == "level" and after["no_player"] and not before["no_player"]:
        return "no_player"
    return None


def play(hwnd, moves, expected, view, refocus=False, *, fresh=None):
    started = time.perf_counter()
    receipt = fresh or bridge.consume_receipt(expected)
    initial = state = receipt or bridge.read_state()
    precheck = time.perf_counter() - started
    dispatch_time = verify_time = 0.0
    engine_frames = 0
    requests = int(receipt is None)
    sent, confirmed = [], []
    native = state.get("protocol") in (2, 3)

    def verify():
        nonlocal verify_time, requests
        t0 = time.perf_counter()
        requests += 1
        try:
            return bridge.read_state()
        finally:
            verify_time += time.perf_counter() - t0

    def report(reason, error=None):
        elapsed = 1000 * (time.perf_counter() - started)
        timing = dict(
            precheck_ms=round(1000 * precheck, 2),
            reused_receipt=bool(receipt),
            dispatch_ms=round(1000 * dispatch_time, 2),
            verify_ms=round(1000 * verify_time, 2),
            requests=requests,
            batch_frames=engine_frames,
            ms_per_confirmed=round(elapsed / len(confirmed), 2) if confirmed else None,
        )
        if view == "changes":
            state_view = (
                state if reason in ("state_changed", "engine_stale") else changes(initial, state)
            )
        else:
            state_view = render(state, view)
        result = dict(
            sent=sent,
            confirmed=confirmed,
            stop=reason,
            state=state_view,
            timing=timing,
            elapsed_ms=round(elapsed, 2),
            transport="lua" if native else "foreground",
            unsent=moves[len(sent) :],
        )
        if error:
            result.update(error=str(error), state_may_be_stale=True)
        return result

    if expected is not None and state["state_id"] != expected:
        return report("state_changed")
    if state["scene"] not in ("level", "map") or not state["ready"]:
        return report("not_ready")
    if state["auto"]:
        return report("auto_use_single_press")
    limit = state.get("route_limit", 0)
    if native and limit and state["scene"] == "level" and len(moves) > 1:
        while len(sent) < len(moves):
            before = state
            batch = moves[len(sent) : len(sent) + limit]
            op = "seq" + "".join(SHORT[move] for move in batch)
            requests += 1
            t0 = time.perf_counter()
            try:
                state = bridge.dispatch(op, before)
            except Exception as exc:
                dispatch_time += time.perf_counter() - t0
                # No receipt. An arbitrary prefix might already have run. Do not replay the batch.
                result = report("input_or_observation_failed", exc)
                result.update(uncertain=batch, unsent=moves[len(sent) + len(batch) :])
                return result
            dispatch_time += time.perf_counter() - t0
            if state.get("action_status") != "sent":
                return report("engine_" + str(state.get("action_status")))
            q = state.get("route_receipt", {})
            n, k = q.get("sent", -1), q.get("confirmed", -1)
            if not (0 <= k <= n <= len(batch)):
                result = report(
                    "invalid_receipt",
                    "The batch receipt is missing or inconsistent. Observe before continuing.",
                )
                result.update(uncertain=batch, unsent=moves[len(sent) + len(batch) :])
                return result
            sent.extend(batch[:n])
            confirmed.extend(batch[:k])
            engine_frames += q["frames"]
            if q["stop"] != "complete":
                return report(q["stop"])
            if k != len(batch):
                return report("unconfirmed")
            reason = stop_reason(before, state)
            if reason:
                return report(reason)
            undone = batch.count("undo")
            if (
                not state["ready"]
                or state["auto"]
                or state.get("slot") != before.get("slot")
                or state["undos"] - before["undos"] != undone
                or not k - undone <= state["turns"] - before["turns"] <= k
            ):
                return report("unexpected_input")
        return report("complete")
    for move in moves:
        if state["no_player"] and move != "undo" and state["scene"] != "map":
            return report("no_player")
        before = state
        try:
            if native:
                sent.append(move)
                requests += 1
                dispatch_start = time.perf_counter()
                try:
                    state = bridge.dispatch(move, before)
                finally:
                    dispatch_time += time.perf_counter() - dispatch_start
                if state.get("action_status") != "sent":
                    if not state.get("action_status", "").startswith("error"):
                        sent.pop()
                    return report("engine_" + str(state.get("action_status")))
            else:
                if not window.foreground(hwnd):
                    return report("focus_lost")
                window.tap(hwnd, move, hold=0.035)
                sent.append(move)
            deadline = time.monotonic() + 1.3
            counter = "undos" if move == "undo" else "turns"
            while True:
                if not native or state is before:
                    state = verify()
                reason = stop_reason(before, state)
                delta = state[counter] - before[counter]
                if reason or (delta and state["ready"]) or time.monotonic() >= deadline:
                    break
                if native:
                    state = verify()
        except Exception as exc:
            return report("input_or_observation_failed", exc)
        other = "turns" if counter == "undos" else "undos"
        if (
            state[other] != before[other]
            and not reason
            and not (native and move == "undo" and state["turns"] == before["turns"] + 1)
        ):
            return report("unexpected_input")
        if delta == 1:
            confirmed.append(move)
        if reason:
            return report(reason)
        if delta != 1 or not state["ready"]:
            return report("unconfirmed" if delta == 0 else "unexpected_turn_or_delay")
        if state["auto"]:
            return report("auto_use_single_press")
    return report("complete")


def map_route(state, target):
    """Find candidate paths, using only opened icons and path tiles in this snapshot."""
    cursor = state.get("objects", {}).get("cursor", [])
    if len(cursor) != 1:
        return None
    open_icons = [
        node
        for node in state.get("map_levels", [])
        if node.get("visible") and node["completion"] >= 2
    ]
    goals = {(v["x"], v["y"]) for v in open_icons if v["file"] == target}
    if len(goals) != 1:
        return None
    cells = {(v["x"], v["y"]) for v in open_icons} | set(map(tuple, state.get("map_paths", [])))
    origin = tuple(cursor[0][:2])
    frontier = deque([(origin, [])])
    seen = {origin}
    while frontier:
        position, route = frontier.popleft()
        if position in goals:
            return route
        x, y = position
        for key, dx, dy in (("up", 0, -1), ("right", 1, 0), ("down", 0, 1), ("left", -1, 0)):
            pos = x + dx, y + dy
            if pos in cells and pos not in seen:
                seen.add(pos)
                frontier.append((pos, route + [(key, pos)]))
    return None
