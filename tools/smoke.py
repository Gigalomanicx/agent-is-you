"""Verify the stdio transport. Inputs require an explicit flag and the known test board."""

import argparse
import asyncio
import base64
from pathlib import Path
from tempfile import TemporaryDirectory

from mcp import ClientSession
from mcp.client.stdio import stdio_client

from tools import server_params


async def check(live, moves):
    with TemporaryDirectory() as folder:
        params = server_params(BABA_MEMORY_DB=str(Path(folder) / "test.sqlite3"))
        await check_tools(params, live, moves)
        async with stdio_client(params) as (reader, writer), ClientSession(
            reader, writer
        ) as client:
            await client.initialize()
            result = await client.call_tool("baba_reflect", {"op": "recall", "query": "spare"})
            assert (
                not result.isError
                and result.structuredContent["items"][0]["title"] == "Spare object"
            )
            print("Memory survived a server restart in an isolated directory.")


async def check_tools(params, live, moves):
    async with stdio_client(params) as (reader, writer), ClientSession(reader, writer) as session:
        await session.initialize()
        tools = {t.name for t in (await session.list_tools()).tools}
        print(sorted(tools))
        assert {
            "baba_status",
            "baba_launch",
            "baba_observe",
            "baba_play",
            "baba_press",
            "baba_realtime",
            "baba_screenshot",
            "baba_menu",
            "baba_enter",
            "baba_reflect",
        } <= tools

        async def call(name, **kwargs):
            response = await session.call_tool("baba_" + name, kwargs)
            if response.isError:
                raise RuntimeError(response.content[0].text)
            return response.structuredContent or response.content

        note = await call(
            "reflect",
            op="save",
            technique={
                "title": "Spare object",
                "situation": "A gap needs a bridge",
                "tactic": "Keep a spare.",
            },
        )
        assert note["created"] and note["item"]["revision"] == 1
        invalid = await session.call_tool("baba_play", {"moves": ["invalid"]})
        assert invalid.isError
        for action in ("remove", "quit", "slot_rename", "erase", "yes"):
            invalid = await session.call_tool("baba_menu", {"state_id": "x", "action": action})
            assert invalid.isError
        if not live:
            return
        print(await call("status"))
        image = (await call("screenshot"))[0]
        assert image.mimeType == "image/png" and base64.b64decode(image.data).startswith(b"\x89PNG")
        board = await call("observe")
        print(board.get("title"), board["scene"], board.get("rules"), board.get("legend"))
        print(*board.get("grid", []), sep="\n")
        initial = await call("observe", view="objects")
        assert initial["state_id"] == board["state_id"]
        if not moves:
            return
        if initial["level"] != "64level" or initial["objects"].get("baba", [[]])[0][:2] != [11, 5]:
            raise RuntimeError("Expected the initial Maritime Adventures board")
        stale = await call("play", moves=["right"], state_id="obsolete")
        assert stale["stop"] == "state_changed" and not stale["sent"]
        sequence = ["right", "down", "undo", "undo"]
        result = await call("play", moves=sequence, state_id=board["state_id"], view="objects")
        print(result["stop"], result["sent"], result["confirmed"])
        assert result["confirmed"] == sequence and result["stop"] == "complete"
        after = result["state"]
        assert after["objects"] == initial["objects"] and after["rules"] == initial["rules"]
        print("Board restored. Turns:", after["turns"], "undos:", after["undos"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true", help="Read live state and check PNG capture")
    parser.add_argument(
        "--moves", action="store_true", help="Run reversible inputs in the test level"
    )
    options = parser.parse_args()
    asyncio.run(check(options.live or options.moves, options.moves))
