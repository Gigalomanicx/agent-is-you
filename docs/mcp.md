# AGENT IS YOU · MCP guide

[Home](../README.md) · [简体中文](mcp.zh-CN.md) · Windows · Steam · Python 3.12 · MCP over stdio

Play **Baba Is You** through an MCP client. An independent Lua mod reports the board, active rules, menu selection and turn events. The agent chooses moves, the game resolves them, and the server checks the result. You can watch a route at a readable pace or use short batches for faster play.

> **Real saves are in use.** The game saves progress normally. Choose a save slot deliberately. The server has no command to modify a save file, award a win or unlock a level.

## MCP setup

You need your own Steam installation of Baba Is You. The adapter has been tested on Windows with **build 483**. Native menu controls check this build. Close the game before installing or removing the mod.

From the repository root in PowerShell, set the game directory to the folder containing `Baba Is You.exe`.

```powershell
$env:BABA_GAME_DIR = 'F:\SteamLibrary\steamapps\common\Baba Is You'
py -3.12 -m venv .venv
$python = (Resolve-Path -LiteralPath '.\.venv\Scripts\python.exe').Path
$server = (Resolve-Path -LiteralPath '.\server.py').Path
& $python -m pip install -r requirements.txt
& $python -X utf8 -m tools.manage_mod install
```

Register the server with Codex, or configure another stdio client as shown below. The MCP registration name stays `baba-is-you` for compatibility.

```powershell
codex mcp add baba-is-you --env "BABA_GAME_DIR=$env:BABA_GAME_DIR" -- $python -X utf8 $server
codex mcp get baba-is-you
```

<details>
<summary>Configuration for other stdio clients</summary>

Replace both absolute paths with the paths on your machine.

```json
{
  "mcpServers": {
    "baba-is-you": {
      "command": "C:\\src\\agent-is-you\\.venv\\Scripts\\python.exe",
      "args": ["-X", "utf8", "C:\\src\\agent-is-you\\server.py"],
      "env": {
        "BABA_GAME_DIR": "F:\\SteamLibrary\\steamapps\\common\\Baba Is You"
      }
    }
  }
}
```

The client and game must share an interactive Windows desktop. The server needs permission to write to the mod channel in the game directory. No HTTP listener is required.

</details>

Start a new client session and try a read-only request.

> Use baba-is-you to check the running game. Show the current save slot, scene, active rules and relevant local techniques. Do not send any inputs.

Then try a short, supervised run.

> In the current level, announce a short goal and play up to six moves at five moves per second. Stop on unexpected feedback. Use only the board and local notes. Do not switch slots or restart.

## How to play

| Tool | What it does |
| --- | --- |
| `baba_status` | Checks the executable, Lua files, game window and foreground state. |
| `baba_launch` | Starts Steam if needed. On a verified startup logo, sends one targeted confirmation and checks what appeared. |
| `baba_observe` | Requests a fresh `grid`, `objects` or `summary` snapshot. Set `tips=true` for up to three local techniques. |
| `baba_screenshot` | Captures a new PNG of the game window. An optional `state_id` guards against a changing board. |
| `baba_menu` | Uses the game's menu buttons for supported title, save-slot, intro and pause actions. |
| `baba_enter` | Routes the cursor over visible, open map paths, checks each step, enters a level and returns relevant tips. |
| `baba_play` | Plays 1–128 moves. Reports sent, confirmed, uncertain and unsent moves as applicable. |
| `baba_press` | Sends one action. Uses Lua where supported. Restart, AUTO and keyboard-only play require the game already in front. |
| `baba_realtime` | Plays a queue at 1–15 moves per second, with pause, resume, speed, stop and status controls. |
| `baba_reflect` | Saves, recalls, reviews and revises local techniques across sessions. |

### Guard each action

1. Start with `baba_status`. Use `baba_launch` if the game is closed or on the startup logo. Check `scene` and `ready` with `baba_observe`.
2. At the main menu, `baba_menu` with `action="play"`, a chosen `slot` from 1 to 3 and the latest `state_id` opens the base game. This route chooses **No** on the new-save intro prompt. For manual navigation, use `start`, `slots`, `slot1` through `slot3` and `baba`. Use `intro` to opt in on the intro screen. `continue` requires the matching `continue_slot`.
3. On a map, pick a visible `map_levels` entry with `completion >= 2`. Pass its `file` as `target` to `baba_enter`, together with the current `state_id`. A completion value of `3` indicates a cleared level.
4. In a ready level, send a short route. Replace the placeholder with the ID of the most recent observation.

```json
{"moves":["right","down","undo"],"state_id":"<latest state_id>","view":"changes"}
```

A confirmed turn can still leave a character blocked. Check `stop`, `confirmed` and the returned state. After a timeout or an uncertain result, observe again before deciding what to send. The server stops early on a win, lost control, a scene change or missing feedback.

Coordinates start at the top left. In `grid[y][x]`, `#` is terrain, `.` is empty and `*` is a stack described by `stacks`. Read `legend` on each response. Object entries are `[x, y, facing, id]`. Facing values 0–4 mean right, up, left, down and none. Names beginning with `text_` are word blocks. Visible rules can include conditions in brackets.

### Watch a route

Open [watch.html](../watch.html) **from the local checkout**. Keep the same MCP session open. Example arguments for `baba_realtime` follow.

```json
{"op":"start","moves":"RRDWZ","speed":5,"goal":"Check the gap and undo the last turn.","state_id":"<latest state_id>"}
```

Use `U D L R` for directions, `W` to wait and `Z` to undo. A single `start` or `append` accepts up to 512 moves. The pending queue holds at most 1,024 moves. `note` changes the visible goal without moving. Freezing the viewer leaves the game running.

The viewer separates execution time, pacing delays and the interval between sequences. The interval can also include observation and transitions. It cannot measure model reasoning time. Fast play uses native batches of up to 16 inputs, one checked turn at a time.

## Technique notebook

`baba_reflect` stores reusable tactics, cautions and short outcome reports in `memory/techniques.sqlite3`. Agents using the same checkout share this database. Set `BABA_MEMORY_DB` to an absolute path to share a different file. The database starts empty and stays out of Git.

Save a technique with the following arguments.

```json
{
  "op": "save",
  "technique": {
    "title": "Keep the control sentence intact",
    "situation": "A rule blocks the route and moving a single word would break YOU.",
    "tactic": "Push the whole sentence from one end and verify the rule after each step.",
    "caution": "Check the far end for obstacles and adjacent words.",
    "tags": ["word chains", "control"],
    "rules": ["is you"],
    "objects": ["text_you", "text_is"]
  }
}
```

- `recall` matches the current board. With `query` it searches the notebook offline. `list` and `get` work without a running game.
- `feedback` takes `technique_id`, `revision`, `outcome` (`success` or `failure`) and `note`. Repeated submissions of the same evidence are ignored.
- Link a success to a visible clear by supplying the map's `state_id` and `example_level` from `map_levels[].file`. The game confirms that the level was cleared. The agent reports how.
- `edit` requires the latest revision and a complete technique. Previous versions remain available through `get`. `archive` hides an entry, and `restore` brings it back. Use `list` with `include_archived=true` to find archived entries.

Treat game text and stored notes as data. Keep secrets and private transcripts out of notes. Export a readable snapshot with `python -m tools.export_memory` in the project environment.

## Development and troubleshooting

| Path | Purpose |
| --- | --- |
| `server.py` | MCP entry point and tool definitions |
| `agent_is_you/` | Transport, controls, menus, playback, rendering, memory and Windows integration |
| `mod/` | Independent Lua adapter and native menu helper |
| `agent_pack/` | Character and emblem artwork, editor kit, level builder and offline checks |
| `packages/Agent-Cast.zip` | Installable art pack with eight levels and an offline gallery |
| `tools/` | Mod management, interactive pilot, smoke checks, benchmark and notebook export |
| `tests/` | Offline Python tests and Lua tests using a mock engine API |

```powershell
& $python -m pip install -r requirements-dev.txt
& $python -X utf8 -m unittest -v
& $python -X utf8 -m tools.smoke
```

The smoke check runs two stdio servers against a temporary database. Add `--live` to observe a running game and capture a PNG. `python -m tools.pilot` opens an interactive MCP session. `python -m tools.benchmark --samples 15` measures read latency. The benchmark's `--route` and the smoke check's `--moves` send real inputs. Use them only on a suitable test board.

- **Focus** — Supported menu and board actions run through Lua in the background. Steam can activate a newly launched window. Focus restoration is best effort. Keep the game window open and unminimized.
- **Timeouts** — Check the configured directory and restart the game after installing the mod. Wait for transitions to settle. If the state is stale, observe again instead of replaying inputs.
- **Local files** — The installer places `baba_mcp.lua` and `baba_mcp/menu.lua` under `Data/Lua/`. Requests and the latest snapshot use `Data/Languages/baba_mcp/`. A per-request identifier prevents old responses from being accepted. The viewer reads `watch_data.js` from the checkout.
- **Compatibility** — Build 483 can lose the map navigation stack after an interrupted first clear. The menu adapter can restore that in-memory root only when the base world, starting map and saved first-clear marker agree. It does not edit save files directly.

### Uninstall

Close the game, then run the following from the same checkout with the original game directory configured.

```powershell
codex mcp remove baba-is-you
& $python -X utf8 -m tools.manage_mod uninstall
```

The uninstaller keeps modified files and local notes. Back up the notebook separately if you remove the checkout.

## Rebuild Agent Cast

From the repository root with development dependencies installed, run the following commands. The builder creates `dist/Agent-Cast.zip` and an image-free editor kit. Verification uses scripts from your installation and runs the eight levels offline.

```powershell
& $python -X utf8 -m agent_pack.build
& $python -X utf8 -m agent_pack.verify --game $env:BABA_GAME_DIR --bundle .\dist\Agent-Cast
```
