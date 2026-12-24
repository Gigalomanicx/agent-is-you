"""Measure from the MCP client. Read-only by default. Do not include model or shell latency."""

import argparse
import asyncio
import json
import math
import statistics
from pathlib import Path
from time import perf_counter

from mcp import ClientSession
from mcp.client.stdio import stdio_client

from agent_is_you import ROOT
from agent_is_you.realtime import KEYS
from tools import server_params


def stats(values):
    values = sorted(values)
    return dict(
        n=len(values),
        median_ms=round(statistics.median(values), 2),
        p95_ms=round(values[math.ceil(0.95 * len(values)) - 1], 2),
        mean_ms=round(statistics.mean(values), 2),
    )


async def measure(server, samples, route=None):
    proc = server_params(server)
    start = perf_counter()
    async with stdio_client(proc) as (r, w), ClientSession(r, w) as session:
        await session.initialize()
        report = {"server_start_ms": round(1000 * (perf_counter() - start), 1)}

        async def timed(tool, **args):
            t0 = perf_counter()
            response = await session.call_tool("baba_" + tool, args)
            elapsed = (perf_counter() - t0) * 1000
            if response.isError:
                raise RuntimeError(response.content[0].text)
            return response.structuredContent, elapsed

        state, report["first_observe_ms"] = await timed("observe", view="objects")
        report.update(
            scene=state["scene"],
            level=state["level"],
            title=state["title"],
            object_count=sum(map(len, state.get("objects", {}).values())),
        )
        report["first_observe_ms"] = round(report["first_observe_ms"], 1)
        for name, tool, params in [
            ("status", "status", {}),
            ("summary", "observe", {"view": "summary"}),
            ("objects", "observe", {"view": "objects"}),
            ("grid", "observe", {"view": "grid"}),
        ]:
            times = []
            sizes = []
            for _ in range(samples):
                result, latency = await timed(tool, **params)
                if tool == "observe" and result["state_id"] != state["state_id"]:
                    raise RuntimeError("The board changed. Discarding this sample set.")
                times.append(latency)
                sizes.append(
                    len(json.dumps(result, ensure_ascii=False, separators=(",", ":")).encode())
                )
            report[name] = dict(**stats(times), data_bytes=int(statistics.mean(sizes)))
        if route:
            if not state.get("ready") or state.get("auto") or state["scene"] != "level":
                raise RuntimeError("Movement benchmarks require a ready, non-AUTO level.")
            actions = [KEYS[k] for k in route if k in "udlr"]
            if not actions or len(actions) > 32 or len(actions) != len(route):
                raise ValueError("Provide 1 to 32 direction letters using u, d, l, r.")
            actions += ["undo"] * len(actions)
            times, server_times, overhead, detail = [], [], [], []
            for _ in range(samples):
                result, latency = await timed(
                    "play", moves=actions, state_id=state["state_id"], view="objects"
                )
                nxt = result["state"]
                if (
                    result["stop"] != "complete"
                    or result["confirmed"] != actions
                    or any(
                        nxt.get(k) != state.get(k)
                        for k in ("objects", "rules", "blocked", "level", "undo_depth")
                    )
                ):
                    raise RuntimeError(
                        f"Benchmark stopped. Unexpected feedback or board mismatch. {result['stop']} {nxt['state_id']}"
                    )
                times.append(latency)
                server_times.append(result["elapsed_ms"])
                overhead.append(latency - result["elapsed_ms"])
                detail.append(result.get("timing", {}))
                state = nxt
            report.update(
                route=route,
                moves_per_call=len(actions),
                verified_restore=True,
                play_client=stats(times),
                play_server=stats(server_times),
                play_overhead=stats(overhead),
                play_ms_per_turn=stats([t / len(actions) for t in times]),
                last_timing=detail[-1],
            )
        return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server", type=Path, default=ROOT / "server.py")
    parser.add_argument("--samples", type=int, default=20)
    parser.add_argument(
        "--route", help="Optional. Actually play lowercase UDLR moves and undo. Use a clear path."
    )
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if not 1 <= args.samples <= 100:
        parser.error("Use 1-100 samples")
    result = asyncio.run(measure(args.server.resolve(), args.samples, args.route))
    text = json.dumps(result, indent=2, ensure_ascii=False)
    if args.out:
        args.out.write_text(text, encoding="utf-8")
    print(text)
