"""Render full board snapshots, compact differences and local technique suggestions."""

from collections import Counter
from sqlite3 import Error as SQLiteError
from string import ascii_lowercase, ascii_uppercase, digits
from typing import Any, Literal

from . import reflection

View = Literal["grid", "objects", "summary"]
PlayView = Literal["grid", "objects", "summary", "changes"]


def changes(before, after):
    """Exact object lists for changed types, including additions and removals."""
    if any(before.get(key) != after.get(key) for key in ("world", "level", "starts", "scene")):
        return render(after, "objects")
    result = render(after, "summary")
    old, new = before.get("objects", {}), after.get("objects", {})
    result["base_state_id"] = before["state_id"]
    result["changed_objects"] = {
        k: new.get(k, []) for k in sorted(old.keys() | new.keys()) if old.get(k) != new.get(k)
    }
    for k in ("blocked", "levels"):
        if before.get(k) != after.get(k):
            result[k] = after.get(k, [])
    old_rules, new_rules = Counter(before.get("rules", [])), Counter(after.get("rules", []))
    result["added_rules"] = list((new_rules - old_rules).elements())
    result["removed_rules"] = list((old_rules - new_rules).elements())
    return result


def render(state: dict, view: View) -> dict[str, Any]:
    if view == "objects" or "objects" not in state:
        return state
    result = {
        k: v for k, v in state.items() if k not in ("objects", "coordinates", "levels", "blocked")
    }
    if view == "summary":
        return result
    names = sorted(state["objects"])
    alphabet = ascii_lowercase + ascii_uppercase + digits
    width, height = state["width"], state["height"]
    if len(names) > len(alphabet) or not (0 < width * height <= 10000):
        return state
    legend = {".": "empty", "#": "terrain", "*": "stack"}
    board = [["."] * width for _ in range(height)]
    for x, y in state["blocked"]:
        board[y][x] = "#"
    stacks = {}
    occupied = {}
    for name in names:
        word = name.startswith("text_")
        pool = ascii_uppercase if word else ascii_lowercase
        preferred = name.removeprefix("text_")
        preferred = preferred.upper() if word else preferred.lower()
        glyph = next(
            ch for ch in preferred + pool + alphabet if ch in alphabet and ch not in legend
        )
        legend[glyph] = name
        for x, y, _, _ in state["objects"][name]:
            if not (0 <= x < width and 0 <= y < height):
                return state
            cell = occupied.setdefault((x, y), [])
            if board[y][x] == "#":
                cell.append("#")
            cell.append(glyph)
            board[y][x] = glyph if len(cell) == 1 else "*"
            if len(cell) > 1:
                stacks[f"{x},{y}"] = "".join(cell)
    result.update(
        grid=["".join(row) for row in board],
        legend=legend,
        stacks=stacks,
        coordinates="grid[y][x], origin 0,0 top left. text_* are words. "
        "stacks maps x,y to all glyphs. Use objects for directions and IDs.",
    )
    if state["levels"]:
        result["levels"] = state["levels"]
        result["coordinates"] += " levels=[x,y,file,title,completion]."
    return result


def with_tips(state, view):
    report = render(state, view).copy()
    try:
        report["tips"] = reflection.recall(state=state, limit=3, timeout=0.05)
    except (OSError, ValueError, KeyError, TypeError, SQLiteError) as exc:
        report.update(tips=[], memory_warning=str(exc))
    return report
