# Lua adapter

Install from the repository root with `python -m tools.manage_mod install` while the game is closed.
Start the game again to load the adapter. Use `python -m tools.manage_mod uninstall` to remove it.

| Source | Destination under the game directory |
| --- | --- |
| `baba_mcp.lua` | `Data/Lua/baba_mcp.lua` |
| `menu.lua` | `Data/Lua/baba_mcp/menu.lua` |

The first file installs turn, undo, level and frame hooks. The second resolves supported menu actions against the visible buttons in build 483. Keep the helper in the subdirectory so the global mod loader does not load it as a second entry point.

The adapter exchanges request markers and a snapshot through `Data/Languages/baba_mcp/`. A move references the previous observation and is rejected after an intervening state change. A short route checks each turn inside the game. File polling pauses during transitions.

Run `python -m unittest tests.test_lua` after installing the development dependencies to exercise the adapter with a mock engine.
