"""Interactive local client. Keep the same MCP stdio session for live playback."""

import asyncio
import base64
import json
import time

from mcp import ClientSession
from mcp.client.stdio import stdio_client

from agent_is_you import ROOT
from agent_is_you.realtime import KEYS
from tools import server_params

CHECKS = ROOT / ".checks"


async def main():
    params = server_params()
    CHECKS.mkdir(exist_ok=True)
    async with stdio_client(params) as (r, w), ClientSession(r, w) as client:
        await client.initialize()

        async def call(tool, **kwargs):
            res = await client.call_tool("baba_" + tool, kwargs)
            if res.isError:
                raise RuntimeError(res.content[0].text)
            if tool == "screenshot":
                snap = CHECKS / f"board-{kwargs['state_id']}-{time.time_ns()}.png"
                snap.write_bytes(base64.b64decode(res.content[0].data))
                return str(snap)
            return res.structuredContent

        async def observe():
            nonlocal s
            s = await call("observe", view="objects")
            (CHECKS / "board.json").write_text(json.dumps(s), encoding="utf-8")
            show = {
                k: s.get(k)
                for k in (
                    "state_id",
                    "title",
                    "scene",
                    "slot",
                    "level",
                    "level_label",
                    "turns",
                    "undos",
                    "undo_depth",
                    "ready",
                    "wins",
                    "won",
                    "rules",
                )
            }
            if s["scene"] == "map":
                show["map_levels"] = [
                    m for m in s.get("map_levels", []) if m.get("visible") and m["completion"] >= 2
                ]
            if s["scene"] in ("menu", "pause", "splash"):
                show.update(
                    {
                        k: s.get(k)
                        for k in ("menu", "selected", "continue_slot", "menu_settled", "items")
                    }
                )
            print(json.dumps(show, ensure_ascii=False), flush=True)

        s = {}
        print(
            "Baba MCP | obs, grid, shot, menu ACTION [SLOT], enter FILE, tips [QUERY], tip ID, list, "
            "live UDLR... [goal], speed 1-15, status, pause, resume, stop, quit"
        )
        await observe()
        while True:
            try:
                line = await asyncio.to_thread(input, "baba> ")
                cmd, _, rest = line.strip().partition(" ")
                if cmd == "quit":
                    await call("realtime", op="stop")
                    return
                if cmd in ("tips", "tip", "list"):
                    if cmd == "tip":
                        result = await call("reflect", op="get", technique_id=int(rest))
                        print(json.dumps(result, ensure_ascii=False, indent=2))
                    else:
                        result = await call(
                            "reflect",
                            op="list" if cmd == "list" else "recall",
                            query=rest,
                            limit=50 if cmd == "list" else 5,
                        )
                        for item in result["items"]:
                            print(
                                f"#{item['id']} v{item['revision']} {item['title']} [{item['status']}]"
                            )
                            if cmd == "tips":
                                print(item["tactic"], item["caution"], item.get("last_failure", ""))
                        if not result["items"]:
                            print("No matching techniques. Try tips KEYWORD or list.")
                    continue
                if cmd in ("obs", "shot", "grid", "wait"):
                    if cmd == "wait":
                        while (report := await call("realtime", op="status"))["phase"] in (
                            "playing",
                            "stopping",
                        ):
                            await asyncio.sleep(0.1)
                        print(
                            json.dumps(
                                {k: report[k] for k in ("stop", "confirmed", "timing", "error")},
                                ensure_ascii=False,
                            ),
                            flush=True,
                        )
                        if report["stop"] == "win":
                            deadline = time.monotonic() + 10
                            while time.monotonic() < deadline:
                                await asyncio.sleep(0.25)
                                result = await call("observe", view="summary")
                                if result.get("ready") and result["scene"] in ("level", "map"):
                                    break
                    await observe()
                    if cmd == "shot":
                        print(await call("screenshot", state_id=s["state_id"]))
                    if cmd == "grid":
                        grid = await call("observe")
                        print(grid.get("legend"), grid.get("stacks"))
                        print(*grid.get("grid", []), sep="\n")
                    continue
                if cmd == "press":
                    print(await call("press", action=rest))
                    await observe()
                    continue
                if cmd in ("enter", "menu"):
                    if cmd == "menu":
                        action, _, slot = rest.partition(" ")
                        result = await call(
                            "menu",
                            action=action,
                            slot=int(slot) if slot else None,
                            state_id=s["state_id"],
                        )
                    else:
                        result = await call(
                            "enter", target=rest, view="summary", state_id=s["state_id"]
                        )
                    print({k: v for k, v in result.items() if k != "state"})
                    for item in result["state"].get("tips", []):
                        print(f"#{item['id']} {item['title']} · {item['caution']}")
                    await observe()
                    continue
                if cmd == "play":
                    report = await call(
                        "play",
                        moves=[KEYS[k] for k in rest.lower() if k != " "],
                        view="changes",
                        state_id=s["state_id"],
                    )
                    print(
                        report["stop"],
                        len(report["confirmed"]),
                        report["elapsed_ms"],
                        report.get("error", ""),
                    )
                    await observe()
                    continue
                if cmd == "call":
                    spec = json.loads(rest)
                    print(await call(spec.pop("tool"), **spec))
                    continue
                args = {}
                if cmd in ("live", "append"):
                    moves, _, goal = rest.partition(" ")
                    args.update(moves=moves, goal=goal)
                    if cmd == "live":
                        args["state_id"] = s["state_id"]
                        cmd = "start"
                elif cmd == "speed":
                    args["speed"] = float(rest)
                elif cmd == "note":
                    args["goal"] = rest
                report = await call("realtime", op=cmd, **args)
                if cmd != "status":
                    report = {
                        k: v for k, v in report.items() if k not in ("events", "state", "last")
                    }
                print(json.dumps(report, ensure_ascii=False), flush=True)
            except EOFError:
                return
            except Exception as exc:
                print("ERROR", str(exc), flush=True)


if __name__ == "__main__":
    asyncio.run(main())
