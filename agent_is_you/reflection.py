"""Local, cross-session gameplay notes. No network, executable input, or game save access."""

import json
import os
import re
import sqlite3
import unicodedata
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from . import ROOT

DEFAULT_DB = ROOT / "memory" / "techniques.sqlite3"
DB = Path(os.environ.get("BABA_MEMORY_DB") or DEFAULT_DB).resolve()
Term = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=64)]
Operation = Literal["recall", "save", "feedback", "list", "get", "edit", "archive", "restore"]
Outcome = Literal["success", "failure"]


def normalize(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


class Technique(BaseModel):
    """A reusable public gameplay tip. Record observable facts, not a transcript or a key sequence."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    title: str = Field(min_length=1, max_length=100)
    situation: str = Field(min_length=1, max_length=500, description="When to consider this tactic")
    tactic: str = Field(
        min_length=1, max_length=800, description="Reusable method and what to check in the game"
    )
    caution: str = Field(
        default="", max_length=500, description="Limits, failure modes or safe recovery"
    )
    tags: list[Term] = Field(default_factory=list, max_length=16)
    rules: list[Term] = Field(
        default_factory=list,
        max_length=12,
        description="Relevant English rule phrases, e.g. is sink",
    )
    objects: list[Term] = Field(
        default_factory=list, max_length=12, description="Relevant object IDs, e.g. text_win"
    )

    @field_validator("rules", "objects", "tags")
    @classmethod
    def distinct(cls, terms):
        return list(dict.fromkeys(normalize(t) for t in terms))


@contextmanager
def connection(write=False, timeout=4):
    if write:
        DB.parent.mkdir(parents=True, exist_ok=True)
    elif not DB.exists():
        yield None
        return
    target = str(DB) if write else DB.as_uri() + "?mode=ro"
    with closing(sqlite3.connect(target, timeout=timeout, uri=not write)) as db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        with db:
            if write:
                db.execute("BEGIN IMMEDIATE")
                db.execute(
                    """CREATE TABLE IF NOT EXISTS techniques(
                  id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, data TEXT NOT NULL,
                  revision INTEGER NOT NULL, active INTEGER NOT NULL, updated TEXT NOT NULL)"""
                )
                db.execute(
                    """CREATE TABLE IF NOT EXISTS feedback(
                  id INTEGER PRIMARY KEY, technique INTEGER NOT NULL REFERENCES techniques(id),
                  revision INTEGER NOT NULL, result TEXT NOT NULL, note TEXT NOT NULL,
                  source TEXT NOT NULL, world TEXT NOT NULL, level TEXT NOT NULL, created TEXT NOT NULL,
                  UNIQUE(technique, revision, result, note, source, world, level))"""
                )
                db.execute(
                    """CREATE TABLE IF NOT EXISTS versions(
                  technique INTEGER NOT NULL REFERENCES techniques(id), revision INTEGER NOT NULL,
                  data TEXT NOT NULL, updated TEXT NOT NULL, PRIMARY KEY(technique, revision))"""
                )
            else:
                db.execute("BEGIN")
            yield db


def summarize(db, row, detailed=False, feedback=None):
    if feedback is None:
        feedback = db.execute(
            """SELECT result,source,note FROM feedback
            WHERE technique=? AND revision=? ORDER BY id DESC""",
            (row["id"], row["revision"]),
        ).fetchall()
    wins = sum(f["result"] == "success" for f in feedback)
    losses = len(feedback) - wins
    clears = sum(f["source"] == "map_clear" for f in feedback)
    status = (
        "mixed"
        if losses and wins
        else (
            "failed"
            if losses
            else "clear_linked" if clears else "reported_success" if wins else "untested"
        )
    )
    info = dict(
        id=row["id"],
        revision=row["revision"],
        active=bool(row["active"]),
        updated=row["updated"],
        **Technique.model_validate_json(row["data"]).model_dump(),
        status=status,
        successes=wins,
        failures=losses,
        map_confirmations=clears,
    )
    if losses:
        info["last_failure"] = next(f["note"] for f in feedback if f["result"] == "failure")
    if detailed:
        info["history"] = [
            dict(r)
            for r in db.execute(
                """SELECT revision,result,note,source,world,level,created
            FROM feedback WHERE technique=? ORDER BY id DESC LIMIT 30""",
                (row["id"],),
            )
        ]
    return info


def match(data, query, state, feedback=()):
    """Rank textual matches and current mechanics. Never select by a hard-coded level answer."""
    query = normalize(query)
    score, reasons = 0.0, []
    if query:
        contents = normalize(
            " ".join(
                [
                    data["title"],
                    data["situation"],
                    data["tactic"],
                    data["caution"],
                    *data["tags"],
                    *data["rules"],
                    *data["objects"],
                    *(f["note"] for f in feedback),
                ]
            )
        )
        words = list(dict.fromkeys(w for w in re.split(r"[\s,\uFF0C\u3002/]+", query) if w))
        # A shared verb does not make every other rule a match for "IS SINK".
        words = [w for w in words if w not in {"is", "and", "has", "a", "an", "the"}] or words
        hits = [w for w in words if w in contents]
        # Require each meaningful term, then rank exact phrase matches first.
        if not hits or len(hits) != len(words):
            return 0, []
        score = (
            4 * len(hits) / len(words)
            + 4 * (query in contents)
            + 2 * (query in normalize(data["title"]))
        )
        reasons += hits
    if state and state.get("scene") == "level":
        rules = [" " + normalize(r) + " " for r in state.get("rules", [])]
        objects = set(state.get("objects", {}))
        checks = len(data["rules"]) + len(data["objects"])
        rule_hits = [t for t in data["rules"] if any(" " + t + " " in r for r in rules)]
        found = rule_hits + [o for o in data["objects"] if o in objects]
        common = {"is you", "is win", "text_is", "text_you", "text_win", "baba", "flag"}
        # Prefer several independent matches to a general hint that matches almost every board.
        distinct = set(found) - common
        specific = set(data["rules"] + data["objects"]) - common
        if found:
            score += (
                4 * len(found) / max(checks, 1)
                + min(7, len(found)) * 0.4
                + min(3, len(distinct)) * 0.5
            )
            reasons += found
        if not query and (
            not found
            or len(found) * 2 < checks
            or (specific and not distinct)
            or (data["rules"] and not rule_hits)
        ):
            return 0, []
    return score, list(dict.fromkeys(reasons))


def recall(
    query="", state=None, limit=5, listing=False, offset=0, include_archived=False, timeout=4
):
    if not query.strip() and not listing and (not state or state.get("scene") != "level"):
        return []
    with connection(timeout=timeout) as db:
        if db is None:
            return []
        ranked = []
        # One consistent snapshot and two reads, regardless of the number of techniques.
        cases = {}
        for entry in db.execute(
            """SELECT f.technique, f.result, f.source, f.note FROM feedback f
                JOIN techniques t ON f.technique=t.id AND f.revision=t.revision
                WHERE t.active=1 OR ? ORDER BY f.id DESC""",
            (include_archived,),
        ):
            cases.setdefault(entry["technique"], []).append(entry)
        for row in db.execute(
            "SELECT * FROM techniques WHERE active=1 OR ? ORDER BY updated DESC,id DESC",
            (include_archived,),
        ):
            evidence = cases.get(row["id"], [])
            score, because = match(json.loads(row["data"]), query, state, evidence)
            if (not listing or query.strip()) and not score:
                continue
            item = summarize(db, row, feedback=evidence)
            if not listing:
                score += 0.15 * min(item["successes"], 3) - 0.2 * min(item["failures"], 3)
                item["matched"] = because
            ranked.append((score, item))
        ranked.sort(key=lambda pair: pair[0], reverse=True)
        return [item for _, item in ranked[offset : offset + limit]]


def _get(db, technique_id):
    row = db and db.execute("SELECT * FROM techniques WHERE id=?", (technique_id,)).fetchone()
    if not row:
        raise ValueError("Technique not found. Use list to see available IDs.")
    return row


def _example(state, example_level, outcome):
    if not state:
        return "agent", "", example_level
    if not example_level or outcome != "success" or state.get("scene") != "map":
        raise ValueError(
            "Linking a clear requires a live map, example_level and a success outcome."
        )
    if not any(
        v.get("file") == example_level and v.get("visible") and v.get("completion") == 3
        for v in state.get("map_levels", [])
    ):
        raise ValueError(
            "The current map has no clear marker for that level. No changes were saved."
        )
    return "map_clear", state["world"], example_level


def run(
    op,
    *,
    technique=None,
    technique_id=None,
    revision=None,
    query="",
    outcome=None,
    note="",
    example_level="",
    state=None,
    limit=5,
    offset=0,
    include_archived=False,
):
    if include_archived and op != "list":
        raise ValueError("Only list accepts include_archived.")
    if technique is not None and op not in ("save", "edit"):
        raise ValueError("Only save and edit accept a technique.")
    if op == "save" and (technique_id is not None or revision is not None):
        raise ValueError("Use edit to change an existing technique or feedback to add a case.")
    if op in ("recall", "list"):
        results = recall(
            query,
            state,
            limit + 1,
            listing=op == "list",
            offset=offset,
            include_archived=include_archived,
        )
        return dict(
            count=min(limit, len(results)),
            items=results[:limit],
            next_offset=offset + limit if len(results) > limit else None,
        )
    if op == "get":
        with connection() as db:
            row = _get(db, technique_id)
            latest = row["revision"]
            if revision is not None and revision != latest:
                version = None
                if latest > 1:
                    version = db.execute(
                        "SELECT * FROM versions WHERE technique=? AND revision=?",
                        (technique_id, revision),
                    ).fetchone()
                if not version:
                    raise ValueError("That revision does not exist.")
                row = dict(
                    row,
                    data=version["data"],
                    updated=version["updated"],
                    revision=revision,
                    active=0,
                )
            return dict(item=summarize(db, row, True), latest_revision=latest)
    if op not in ("save", "edit", "feedback", "archive", "restore"):
        raise ValueError("Unknown memory operation.")
    if op in ("save", "edit") and not technique:
        raise ValueError("Provide a technique with title, situation and tactic.")
    if op != "save" and not technique_id:
        raise ValueError("Provide a technique_id.")
    if outcome is not None and op not in ("save", "feedback"):
        raise ValueError("Only save and feedback accept an outcome.")
    note = note.strip()
    if op == "feedback" and (not outcome or not note):
        raise ValueError("Feedback requires an outcome and a short note.")
    if (note or example_level or state) and not outcome:
        raise ValueError("Specify an outcome when adding a case.")
    if outcome and not (note or example_level):
        raise ValueError("Provide a note or an example_level to support the outcome.")
    if outcome:
        source, world, level = _example(state, example_level, outcome)
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    created = added = False
    with connection(write=True) as db:
        if op in ("save", "edit"):
            name = normalize(technique.title)
            data = technique.model_dump_json()
            existing = db.execute("SELECT * FROM techniques WHERE name=?", (name,)).fetchone()
        if op == "save":
            if existing:
                if existing["data"] != data or not existing["active"]:
                    raise ValueError(
                        f"A technique with this title already exists (#{existing['id']}). Use get, then edit or restore its latest revision."
                    )
                technique_id = existing["id"]
            else:
                technique_id = db.execute(
                    """INSERT INTO techniques(name,data,revision,active,updated)
                    VALUES(?,?,1,1,?)""",
                    (name, data, now),
                ).lastrowid
                created = True
        item = _get(db, technique_id)
        if op in ("edit", "archive", "restore", "feedback") and item["revision"] != revision:
            raise ValueError(
                "Use the latest revision to avoid overwriting another agent's changes."
            )
        if op != "restore" and not item["active"]:
            raise ValueError("This technique has been archived.")
        if op == "edit":
            if existing and existing["id"] != technique_id:
                raise ValueError("A technique with this title already exists.")
            if item["data"] != data:
                db.execute(
                    "INSERT INTO versions(technique,revision,data,updated) VALUES(?,?,?,?)",
                    (technique_id, item["revision"], item["data"], item["updated"]),
                )
                db.execute(
                    "UPDATE techniques SET name=?,data=?,revision=revision+1,updated=? WHERE id=?",
                    (name, data, now, technique_id),
                )
        elif op in ("archive", "restore"):
            db.execute(
                "UPDATE techniques SET active=?,updated=? WHERE id=?",
                (int(op == "restore"), now, technique_id),
            )
        if outcome:
            result = db.execute(
                """INSERT OR IGNORE INTO feedback
                (technique, revision, result, note, source, world, level, created) VALUES(?,?,?,?,?,?,?,?)""",
                (technique_id, item["revision"], outcome, note, source, world, level, now),
            )
            added = result.rowcount > 0
            if added:
                db.execute("UPDATE techniques SET updated=? WHERE id=?", (now, technique_id))
        return dict(
            created=created, feedback_added=added, item=summarize(db, _get(db, technique_id), True)
        )
