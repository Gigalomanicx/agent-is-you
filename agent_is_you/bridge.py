"""Read a per-request snapshot from the game's global mod."""

import hashlib
import msvcrt
import os
import re
import threading
import time
import uuid
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import unquote

from . import ROOT

_local_lock = threading.Lock()
_receipt = None

GAME = Path(
    os.environ.get("BABA_GAME_DIR", r"F:\SteamLibrary\steamapps\common\Baba Is You")
).resolve()
EXE = GAME / "Baba Is You.exe"
MOD = GAME / "Data/Lua/baba_mcp.lua"
CHANNEL = GAME / "Data/Languages/baba_mcp"
SOURCE = ROOT / "mod" / "baba_mcp.lua"
SLOT_CODES = {"slot1": "slotone", "slot2": "slottwo", "slot3": "slotthree"}
MENU_ACTIONS = (
    "up",
    "down",
    "left",
    "right",
    "confirm",
    "back",
    "start",
    "continue",
    "slots",
    "slotone",
    "slottwo",
    "slotthree",
    "baba",
    "intro",
    "skip",
    "resume",
    "map",
    "main",
    "ensuremap",
    "pause",
)
REQUEST_PATTERN = (
    r"[a-f0-9]{32}(?:_(?:up|down|left|right|idle|undo|enter|seq[udlrwz]{1,16}|menu(?:"
    + "|".join(MENU_ACTIONS)
    + r"))_[a-f0-9]{32})?"
)


class BridgeError(RuntimeError):
    pass


@contextmanager
def exclusive():
    # Multiple stdio clients must not interleave inputs or exchange snapshots.
    name = ROOT / ".controller.lock"
    with _local_lock, name.open("a+b") as handle:
        deadline = time.monotonic() + 0.3
        while True:
            try:
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                break
            except OSError as exc:
                if time.monotonic() >= deadline:
                    raise BridgeError(
                        "Another MCP request is controlling the game. Try again shortly."
                    ) from exc
                time.sleep(0.01)
        try:
            yield
        finally:
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)


def unpack(raw: str, nonce: str) -> str | None:
    # MF_store can write individual keys in any order and retain old tail chunks.
    keys = dict(line.split("=", 1) for line in raw.splitlines() if "=" in line)
    token, _, size = keys.get("done", "").partition("-")
    if token != nonce or not size.isdigit() or not 0 < int(size) <= 2_000_000:
        return None
    parts = []
    for i in range(1, int(size) + 1, 900):
        part = keys.get(f"p{i}", "")
        if not part.startswith("X") or not part.endswith("X"):
            return None
        parts.append(part[1:-1])
    data = "".join(parts)
    if len(data) != int(size):
        return None
    if data.startswith("ERR|" + nonce + "|"):
        raise BridgeError(unquote(data.split("|", 2)[2]))
    if data.startswith("B1|" + nonce + "|") and data.endswith("~END|" + nonce):
        return data
    return None


def parse(data: str) -> dict:
    rows = data.split("~")
    h = [unquote(x) for x in rows[0].split("|")]
    (
        width,
        height,
        turns,
        undos,
        starts,
        wins,
        won,
        no_player,
        pause,
        ignore,
        updating,
        delay,
        transition,
        auto,
    ) = map(int, h[6:])
    objects, rules, levels, blocked, paths = {}, [], [], [], []
    meta, icons = {}, {}
    board_rows = []
    for record in rows[1:-1]:
        kind, *r = map(unquote, record.split("|"))
        if kind == "V":
            version, receipt, depth, label = r
            meta.update(
                protocol=int(version),
                action_status=receipt,
                undo_depth=int(depth),
                level_label=label,
                request_id=h[1],
            )
            continue
        if kind == "C":
            meta["route_limit"] = min(16, max(0, int(r[0])))
            continue
        if kind == "Q":
            sent, confirmed, stop, frames = r
            meta["route_receipt"] = dict(
                sent=int(sent), confirmed=int(confirmed), stop=stop, frames=int(frames)
            )
            continue
        if kind == "E":
            meta["menu_error"] = r[0]
            continue
        board_rows.append(record)
        if kind == "S":
            meta["slot"] = int(r[0])
        elif kind == "M":
            x, y, selection, parent, active, *extra = r
            meta.update(
                menu_cursor=[int(x), int(y)],
                selected=selection,
                parent=parent,
                menu_active=active == "1",
                menu_settled=not extra or extra[0] == "1",
                items=[],
            )
        elif kind == "I":
            name, x, y, enabled, action = r
            action = next((key for key, code in SLOT_CODES.items() if code == action), action)
            meta["items"].append(
                dict(name=name, x=int(x), y=int(y), enabled=enabled == "1", action=action or None)
            )
        elif kind == "P":
            build, page, last = r
            meta.update(game_build=build, menu_page=page, continue_slot=int(last) if last else None)
        elif kind == "U":
            name, x, y, direction, uid, target, title, completed = r
            objects.setdefault(name, []).append([int(x), int(y), int(direction), int(uid)])
            if target:
                levels.append([int(x), int(y), target, title, int(completed)])
            elif name == "line" and int(completed) >= 2:
                paths.append([int(x), int(y)])
        elif kind == "L":
            target, number, style, visible = r
            icons[target] = dict(number=int(number), style=int(style), visible=visible == "1")
        elif kind == "R":
            subject, verb, effect, cond = r
            rules.append(f"{subject} {verb} {effect}" + (f" [{cond}]" if cond else ""))
        elif kind == "B":
            blocked.append(list(map(int, r)))
        else:
            raise ValueError("unexpected row")
    scene = "splash" if not h[2] and meta.get("menu_page") == "intro" else "menu"
    if h[2] == "ingame":
        scene = "map" if "cursor" in objects or levels else "level"
    if pause:
        scene = "pause"
    if transition:
        scene = "transition"
    # Exclude nonce, delay and transient UI counters from the state identity.
    content = "|".join(h[2:13]) + "~" + "~".join(board_rows)
    state = dict(
        state_id=hashlib.sha256(content.encode()).hexdigest()[:16],
        scene=scene,
        menu=h[2],
        world=h[3],
        level=h[4],
        title=h[5],
        turns=turns,
        undos=undos,
        starts=starts,
        wins=wins,
        won=bool(won),
        no_player=bool(no_player),
        auto=bool(auto),
        ready=not (ignore or updating or delay or transition or pause or won)
        and scene in ("level", "map")
        and bool(objects),
    )
    state.update(meta)
    if levels:
        state["map_paths"] = paths
        cursor = objects.get("cursor", [])
        state["map_levels"] = [
            dict(
                x=x,
                y=y,
                file=f,
                name=name,
                completion=status,
                selected=any(pos[:2] == [x, y] for pos in cursor),
                **icons.get(f, {}),
            )
            for x, y, f, name, status in levels
        ]
    if objects or rules:
        state.update(
            width=width,
            height=height,
            rules=rules,
            objects=objects,
            blocked=blocked,
            levels=levels,
            coordinates="0-based x right, y down. objects[name]=[[x,y,dir,id],...]; "
            "dir 0 right 1 up 2 left 3 down 4 none; text_* are words. "
            "blocked=terrain [x,y]. levels=[x,y,file,title,completion].",
        )
    return state


def dispatch(action: str, before: dict) -> dict:
    """Single-use request bound to the previous live snapshot, with no input replay."""
    if before.get("protocol") not in (2, 3):
        raise BridgeError("Update the Lua mod and restart the game.")
    if action.startswith("menu") and before["protocol"] != 3:
        raise BridgeError("Background menu control requires version 3 of the Lua mod.")
    name = "idle" if action == "wait" else action
    suffix = "_" + name + "_" + before["request_id"]
    return read_state(
        timeout=9 if action.startswith(("menu", "seq")) or action == "enter" else 5, suffix=suffix
    )


def consume_receipt(expected):
    """Only seed a guarded action. Observation and screenshots always read the live game."""
    global _receipt
    last, _receipt = _receipt, None
    if last and expected:
        at, state = last
        if (
            state.get("protocol") == 3
            and state.get("request_id")
            and state["state_id"] == expected
            and state["scene"] == "level"
            and state["ready"]
            and not state["auto"]
            and time.perf_counter() - at < 0.85
        ):
            return state
    return None


def read_state(timeout: float = 5, suffix: str = "") -> dict:
    global _receipt
    _receipt = None
    if not MOD.is_file() or not CHANNEL.is_dir():
        raise BridgeError(
            "Lua mod missing. Run python -m tools.manage_mod install and restart the game."
        )
    nonce = uuid.uuid4().hex
    active = CHANNEL / "active"
    if not re.fullmatch(REQUEST_PATTERN, nonce + suffix):
        raise BridgeError("Invalid game request.")
    req = CHANNEL / (nonce + suffix + ".req")
    try:
        # Only clean abandoned, empty request markers of this protocol.
        for old in CHANNEL.glob("*.req"):
            if re.fullmatch(REQUEST_PATTERN, old.stem) and old.stat().st_size == 0:
                old.unlink(missing_ok=True)
        req.touch(exist_ok=False)
        active.touch()
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            try:
                raw = (CHANNEL / "state.ini").read_text(encoding="ascii")
                data = unpack(raw, nonce) if nonce in raw else None
                if data:
                    state = parse(data)
                    _receipt = time.perf_counter(), state
                    return state
            except (FileNotFoundError, PermissionError, ValueError):
                pass  # file is being replaced or only partially written
            time.sleep(0.0015)
    except OSError as exc:
        raise BridgeError(
            f"Cannot access the mod channel {CHANNEL}. Check write permissions. {exc}"
        ) from exc
    finally:
        for path in (active, req):
            try:
                path.unlink(missing_ok=True)
            except OSError:
                pass
    raise BridgeError(
        "Live state timed out. Check that the mod is loaded and the game window is not minimized."
    )
