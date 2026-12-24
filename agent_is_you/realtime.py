"""Per-stdio-session playback. The game, not this queue, decides each turn."""

import json
import os
import threading
import time
from collections import deque

from . import ROOT

KEYS = {"u": "up", "d": "down", "l": "left", "r": "right", "w": "wait", "z": "undo"}
WATCH = ROOT / "watch_data.js"


def compact(state):
    return {
        k: state.get(k)
        for k in (
            "state_id",
            "scene",
            "world",
            "level",
            "title",
            "turns",
            "undos",
            "wins",
            "won",
            "rules",
            "undo_depth",
            "ready",
            "slot",
            "level_label",
        )
    }


def public_step(before, after, action):
    old = {v[3]: (name, v[:2]) for name, units in before.get("objects", {}).items() for v in units}
    changed = []
    for name, units in after.get("objects", {}).items():
        for x, y, _, uid in units:
            was = old.pop(uid, None)
            if was != (name, [x, y]):
                changed.append([name, [x, y]])
    changed.extend([name, None] for name, _ in old.values())
    return dict(
        action=action,
        moved=changed[:12],
        added=[r for r in after.get("rules", []) if r not in before.get("rules", [])],
        lost=[r for r in before.get("rules", []) if r not in after.get("rules", [])],
    )


class Playback:
    def __init__(self, execute, path=WATCH):
        self.execute = execute
        self.path = path
        self.lock = threading.Condition()
        self.pending = deque()
        self.log = deque(maxlen=80)
        self.rate = 5
        self.phase = "idle"
        self.worker = None
        self.active_step = False
        self.count = 0
        self.state = {}
        self.goal = ""
        self.reason = ""
        self.error = ""
        self.last = {}
        self.seq = 0
        self.finished_at = None
        self.timing = {}
        self.tips = []

    def _event(self, message):
        self.log.append({"time": time.strftime("%H:%M:%S"), "message": message})

    def _status(self):
        return dict(
            phase=self.phase,
            stop=self.reason,
            goal=self.goal,
            steps_per_second=self.rate,
            confirmed=self.count,
            queued=len(self.pending),
            executing=self.active_step,
            next="".join(k for k, _ in list(self.pending)[:24]),
            state=compact(self.state),
            last=self.last,
            error=self.error,
            events=list(self.log)[-10:],
            timing=self.timing.copy(),
        )

    def _publish(self):
        self.seq += 1
        if not self.path:
            return
        data = dict(
            self._status(),
            events=list(self.log),
            timestamp=time.time(),
            seq=self.seq,
            tips=self.tips,
        )
        temp = self.path.with_suffix(f".{os.getpid()}.tmp")
        try:
            temp.write_text(
                "window.onBabaUpdate(" + json.dumps(data, ensure_ascii=True) + ");",
                encoding="ascii",
            )
            temp.replace(self.path)
        except OSError:
            # A viewer must never block or change an action.
            pass

    def control(self, op, moves="", speed=None, goal="", initial=None):
        with self.lock:
            if op == "status":
                return self._status()
            plan = "".join(moves.lower().split())
            if any(k not in KEYS for k in plan) or len(plan) > 512:
                raise ValueError("Use U D L R W Z only, up to 512 moves per call.")
            if op in ("start", "append") and not plan:
                raise ValueError("A move sequence is required.")
            if op not in ("start", "append") and plan:
                raise ValueError("Only start and append accept moves.")
            if speed is not None and not 1 <= speed <= 15:
                raise ValueError("Playback speed must be between 1 and 15 steps per second.")
            active = bool(self.worker and self.worker.is_alive())
            if op == "start":
                if active:
                    raise RuntimeError(
                        "Playback is active. Append moves or stop the current queue first."
                    )
                if (
                    not initial
                    or initial.get("scene") != "level"
                    or not initial.get("ready")
                    or initial.get("auto")
                ):
                    raise RuntimeError("Wait for a ready, non-AUTO level.")
                if initial.get("protocol") not in (2, 3):
                    raise RuntimeError("Playback requires version 2 or later of the Lua mod.")
                if any(self.state.get(k) != initial.get(k) for k in ("level", "slot", "world")):
                    self.log.clear()
                self.state = initial
                self.pending.clear()
                self.last = {}
                self.count = 0
                self.timing = dict(
                    execute_ms=0,
                    pace_ms=0,
                    pause_ms=0,
                    mean_step_ms=None,
                    last_step_ms=None,
                    requests=0,
                    reused=0,
                    gap_ms=(
                        round((time.perf_counter() - self.finished_at) * 1000)
                        if self.finished_at
                        else None
                    ),
                )
                self.goal = goal
                self.error = self.reason = ""
                self.phase = "playing"
                self._event(goal or "Playback started")
            elif op == "note":
                if initial and not active:
                    if any(self.state.get(k) != initial.get(k) for k in ("level", "slot", "world")):
                        self.log.clear()
                        self.last, self.count, self.reason, self.phase = {}, 0, "", "idle"
                        self.timing = {}
                    self.state = initial
                self.goal = goal
                self._event(goal)
            elif op == "speed":
                if speed is None:
                    raise ValueError("Specify a playback speed.")
            elif op == "stop":
                self.pending.clear()
                if active:
                    self.phase = "stopping"
                    self._event("Cancelling queued moves")
            elif not active or self.phase == "stopping":
                raise RuntimeError("There is no active queue.")
            elif op == "append":
                if len(self.pending) + len(plan) > 1024:
                    raise ValueError("The queue can hold up to 1024 moves.")
            elif op in ("pause", "resume"):
                self.phase = "paused" if op == "pause" else "playing"
                self._event("Paused" if op == "pause" else "Resumed")
            else:
                raise ValueError("Unknown playback operation.")
            if initial and op in ("start", "note") and not active:
                self.tips = [
                    {
                        k: tip.get(k)
                        for k in (
                            "id",
                            "title",
                            "matched",
                            "status",
                            "tactic",
                            "caution",
                            "last_failure",
                        )
                    }
                    for tip in initial.get("tips", [])[:3]
                ]
            if speed is not None:
                self.rate = speed
            if plan:
                self.pending.extend((k, goal if i == 0 else "") for i, k in enumerate(plan))
            self._publish()
            if op == "start":
                self.worker = threading.Thread(target=self._run, daemon=True, name="baba-realtime")
                self.worker.start()
            self.lock.notify_all()
            return self._status()

    def _run(self):
        previous = 0
        try:
            while True:
                with self.lock:
                    if self.phase == "stopping" or not self.pending:
                        self.reason = "stopped" if self.phase == "stopping" else "complete"
                        break
                    if self.phase == "paused":
                        start_wait = time.perf_counter()
                        self.lock.wait()
                        self.timing["pause_ms"] += round(
                            1000 * (time.perf_counter() - start_wait), 2
                        )
                        continue
                    delay = previous + 1 / self.rate - time.perf_counter()
                    if delay > 0:
                        start_wait = time.perf_counter()
                        self.lock.wait(delay)
                        self.timing["pace_ms"] = round(
                            self.timing["pace_ms"] + 1000 * (time.perf_counter() - start_wait), 2
                        )
                        continue
                    k, note = self.pending.popleft()
                    if note and note != self.goal:
                        self.goal = note
                        self._event(note)
                    previous = time.perf_counter()
                    self.active_step = True
                    before = self.state
                result = self.execute(KEYS[k], before["state_id"])
                step_ms = (time.perf_counter() - previous) * 1000
                with self.lock:
                    self.active_step = False
                    self.state = result["state"]
                    self.last = public_step(before, self.state, KEYS[k])
                    self.count += len(result["confirmed"])
                    timing = self.timing
                    timing["last_step_ms"] = round(step_ms, 2)
                    timing["execute_ms"] = round(timing["execute_ms"] + step_ms, 2)
                    timing["requests"] += result.get("timing", {}).get("requests", 0)
                    timing["reused"] += int(result.get("timing", {}).get("reused_receipt", False))
                    if self.count:
                        timing["mean_step_ms"] = round(timing["execute_ms"] / self.count, 2)
                    for rule in self.last["added"]:
                        self._event("+ " + rule)
                    for rule in self.last["lost"]:
                        self._event("− " + rule)
                    if result["stop"] != "complete":
                        self.reason = result["stop"]
                        self.error = result.get("error", "")
                        break
                    self._publish()
        except Exception as exc:
            with self.lock:
                self.error = str(exc)
                self.reason = "error"
        finally:
            with self.lock:
                self.active_step = False
                self.finished_at = time.perf_counter()
                self.phase = "finished"
                self.pending.clear()
                self._event(
                    {
                        "win": "Win confirmed by the game",
                        "complete": "Sequence complete",
                        "stopped": "Stopped",
                    }.get(self.reason, "Stopped for review · " + self.reason)
                )
                self._publish()
                self.lock.notify_all()
