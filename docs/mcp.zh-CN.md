# AGENT IS YOU · MCP 使用指南

[返回首页](../README.zh-CN.md) · [English](mcp.md) · Windows · Steam · Python 3.12 · MCP 标准输入输出

让 AI 在你安装的 **《Baba Is You》** 里解关。独立的 Lua 模组把棋盘、规则、菜单选择和回合事件交给 MCP，Agent 决定走法，游戏引擎执行，服务端核对反馈。你可以放慢动作逐步观看，也可以批量执行短路线。

> **会使用真实存档。** 游戏正常自动保存进度，请确认选中的存档槽。服务端没有直接改存档、标记胜利或解锁关卡的指令。

## 配置 MCP

需要自己安装 Steam 版《Baba Is You》。已在 Windows 和游戏 **483 版** 上验证，原生菜单控制会检查版本号。安装或卸载模组前请退出游戏。

在项目根目录打开 PowerShell，将游戏路径设置为包含 `Baba Is You.exe` 的文件夹。

```powershell
$env:BABA_GAME_DIR = 'F:\SteamLibrary\steamapps\common\Baba Is You'
py -3.12 -m venv .venv
$python = (Resolve-Path -LiteralPath '.\.venv\Scripts\python.exe').Path
$server = (Resolve-Path -LiteralPath '.\server.py').Path
& $python -m pip install -r requirements.txt
& $python -X utf8 -m tools.manage_mod install
```

使用 Codex 时执行以下命令。为兼容已有配置，MCP 的注册名仍是 `baba-is-you`。

```powershell
codex mcp add baba-is-you --env "BABA_GAME_DIR=$env:BABA_GAME_DIR" -- $python -X utf8 $server
codex mcp get baba-is-you
```

<details>
<summary>其他 stdio 客户端的配置示例</summary>

把 Python、服务端和游戏目录换成本机的绝对路径。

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

客户端与游戏需要在同一个 Windows 交互桌面中运行，服务端需要能写入游戏目录下的模组通信文件夹。无需启动 HTTP 服务。

</details>

在新会话中，先试一次只读请求。

> 用 baba-is-you 检查游戏是否在运行，告诉我当前存档槽、场景、有效规则和可参考的本地技巧。不要发送任何游戏输入。

确认状态后，可以做一段短演示。

> 在当前关卡里先说明本段目标，再以每秒 5 步的速度实时走最多 6 步。出现异常反馈就停下。只用棋盘和本地复盘，不搜索攻略，不换存档或重新开始。

## 工具一览

| 工具 | 功能 |
| --- | --- |
| `baba_status` | 检查游戏程序、Lua 文件、窗口和前台状态。 |
| `baba_launch` | 必要时通过 Steam 启动游戏。确认是开场标志页后，向游戏窗口发送一次确认并检查后续场景。 |
| `baba_observe` | 请求新的 `grid`、`objects` 或 `summary` 快照。传入 `tips=true` 最多附带 3 条相关技巧。 |
| `baba_screenshot` | 重新截取游戏窗口并返回 PNG。可用 `state_id` 检查截图前后棋盘是否改变。 |
| `baba_menu` | 后台操作已支持的主菜单、存档槽、开场询问和暂停菜单。 |
| `baba_enter` | 沿已开放的可见路径移动地图光标，逐步确认位置，进入关卡后返回相关技巧。 |
| `baba_play` | 每次执行 1–128 步，分别报告已发送、已确认、结果不明和未发送的动作。 |
| `baba_press` | 执行单个动作。支持的动作走 Lua，其余如重开、自动回合和无模组按键需要游戏已在前台。 |
| `baba_realtime` | 以每秒 1–15 步实时播放，支持追加、暂停、继续、调速、停止和状态查询。 |
| `baba_reflect` | 跨会话保存、检索、复盘和修订本地技巧。 |

### 从主菜单到关卡

1. 先调用 `baba_status`。游戏没启动或停在开场标志页时使用 `baba_launch`，再用 `baba_observe` 查看 `scene` 和 `ready`。
2. 在主菜单调用 `baba_menu`，传入 `action="play"`、选定的 `slot`（1–3）和最新的 `state_id`，即可进入对应存档的本篇。新存档询问是否观看开场动画时，这条路线默认选**否**。也可以用 `start`、`slots`、`slot1` 至 `slot3`、`baba` 分步操作，在询问页面用 `intro` 主动观看。`continue` 需要匹配 `continue_slot`。
3. 在地图的 `map_levels` 中选取可见且 `completion >= 2` 的节点，将其 `file` 作为 `target`，连同最新的 `state_id` 交给 `baba_enter`。`completion=3` 表示这一关已经通关。
4. 关卡就绪后，给 `baba_play` 一段短路线。把示例里的占位符换成观察到的棋盘编号。

```json
{"moves":["right","down","undo"],"state_id":"<latest state_id>","view":"changes"}
```

收到回合确认时，角色仍有可能被墙挡住。检查 `stop`、`confirmed` 和返回的棋盘。遇到超时或结果不明的输入，先重新观察再决定下一步。出现胜利、失去控制权、场景变化或缺少反馈时会提前停止。

坐标原点在左上角，向右为 x 正方向，向下为 y 正方向。`grid[y][x]` 中的 `#` 表示地形，`.` 表示空格，`*` 表示叠放，详见 `stacks`。字符含义以当次 `legend` 为准。对象记录为 `[x, y, 朝向, ID]`，方向 0–4 依次表示右、上、左、下和无方向。名称以 `text_` 开头的是文字块。规则方括号内显示附加条件。

### 实时观战

在本地项目目录打开 [watch.html](../watch.html)，并保持同一个 MCP 会话。下面是 `baba_realtime` 的调用参数示例。

```json
{"op":"start","moves":"RRDWZ","speed":5,"goal":"确认缺口能否通过，再撤销最后一个回合。","state_id":"<latest state_id>"}
```

`U D L R` 表示上下左右，`W` 等待，`Z` 撤销。每次 `start` 或 `append` 最多提交 512 步，待执行队列最多容纳 1,024 步。用 `note` 更新公开目标时不会移动角色。冻结观战页只暂停页面刷新，游戏仍在运行。

观战页分别显示执行耗时、限速等待和两段路线之间的间隔。间隔可能包括观察、转场和等待新指令，无法单独测出模型思考时间。快速模式会把动作分为最多 16 步一批，每个回合仍单独核对。

## 本地技巧库

`baba_reflect` 将可复用的做法、注意事项和简短的成败记录保存到 `memory/techniques.sqlite3`。使用同一项目目录的 Agent 共享这份记忆，也可以通过 `BABA_MEMORY_DB` 指定其他数据库的绝对路径。新安装的技巧库为空，数据库不会提交到 Git。

以下示例保存一条通用技巧。

```json
{
  "op": "save",
  "technique": {
    "title": "整句平移，保留控制权",
    "situation": "生效中的控制句挡住了通路，单独移走一个字会破坏 YOU。",
    "tactic": "从句子的一端整排推动，每次移动后核对控制规则是否保留。",
    "caution": "检查末端是否有空格，留意移动后会接上的其他文字。",
    "tags": ["推字", "控制权"],
    "rules": ["is you"],
    "objects": ["text_you", "text_is"]
  }
}
```

- `recall` 根据当前规则和对象匹配。指定 `query` 时可以离线搜索。`list` 和 `get` 也不需要运行游戏。
- `feedback` 需要 `technique_id`、`revision`、`outcome`（`success` 或 `failure`）和简短的 `note`。重复提交相同案例会自动去重。
- 关联成功案例时，传入当前地图的 `state_id`，将 `map_levels[].file` 填入 `example_level`。地图标记只能证明关卡已通关，具体操作方法由 Agent 记录。
- `edit` 需要最新版编号和完整技巧，旧版内容仍可通过 `get` 查看。`archive` 隐藏技巧，`restore` 恢复。用 `list` 配合 `include_archived=true` 可以找到已归档的条目。

将游戏文字和复盘笔记视为数据。请勿在技巧中写入密钥或私人对话。在项目环境运行 `python -m tools.export_memory` 可导出 Markdown 快照。

## 开发和排错

| 路径 | 内容 |
| --- | --- |
| `server.py` | MCP 入口及工具定义 |
| `agent_is_you/` | 通信、控制、菜单、实时播放、渲染、记忆和 Windows 窗口支持 |
| `mod/` | 独立 Lua 模组和菜单适配器 |
| `agent_pack/` | 角色和图标源码、编辑器工具、关卡生成和离线检查 |
| `packages/Agent-Cast.zip` | 含八个试玩关卡及离线图鉴的完整安装包 |
| `tools/` | 安装管理、交互客户端、握手检查、性能测量和技巧导出 |
| `tests/` | Python 离线测试及使用模拟引擎接口的 Lua 测试 |

```powershell
& $python -m pip install -r requirements-dev.txt
& $python -X utf8 -m unittest -v
& $python -X utf8 -m tools.smoke
```

握手检查会用临时数据库启动两个 stdio 服务进程。增加 `--live` 可读取正在运行的游戏并检查 PNG。使用 `python -m tools.pilot` 打开交互客户端，使用 `python -m tools.benchmark --samples 15` 测量读取延迟。性能测试的 `--route` 和握手检查的 `--moves` 会真实操作游戏，只应在适合测试的棋盘上运行。

- **窗口焦点**　已支持的菜单和棋盘动作通过 Lua 后台执行。Steam 冷启动可能激活新窗口，恢复原窗口取决于 Windows 是否允许。请保持游戏窗口打开且未最小化。
- **状态超时**　检查路径和写入权限，安装后重启游戏。等转场结束再观察，避免重复执行反馈不明的动作。
- **本地文件**　安装脚本把 `baba_mcp.lua` 和 `baba_mcp/menu.lua` 放入 `Data/Lua/`。请求和最新快照保存在 `Data/Languages/baba_mcp/`，每次请求使用独立编号，旧响应不会被当成新棋盘。观战页读取本地 `watch_data.js`。
- **兼容性**　483 版首次通关时若转场中断，可能丢失地图导航信息。菜单适配器仅在原版世界、首张地图和首关通关标记一致时恢复内存中的地图根节点，不直接写入存档。

### 卸载

退出游戏，确认游戏目录与安装时一致，然后在项目根目录执行以下命令。

```powershell
codex mcp remove baba-is-you
& $python -X utf8 -m tools.manage_mod uninstall
```

卸载脚本会保留已修改的文件和本地笔记。删除项目目录前，请单独备份技巧库。

## 重新构建 Agent Cast

安装开发依赖后，在仓库根目录运行以下命令。构建器会生成 `dist/Agent-Cast.zip` 和一个不带美术素材的编辑器工具包。验证命令会读取本机安装的游戏脚本，离线测试八个关卡。

```powershell
& $python -X utf8 -m agent_pack.build
& $python -X utf8 -m agent_pack.verify --game $env:BABA_GAME_DIR --bundle .\dist\Agent-Cast
```
