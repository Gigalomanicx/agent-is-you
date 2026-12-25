![Agent Cast 角色和图标对照](../docs/agent-cast.png)

# Agent Cast

[English](README.md) · [下载完整包](../packages/Agent-Cast.zip?raw=true) · [作者与授权](../NOTICE.zh-CN.md)

适用于 Windows Steam 版《Baba Is You》483 版的非官方本地模组。含 **15 位角色、15 枚主题图标、30 个名词、8 个试玩关卡**。角色和图标可以分别获得 YOU、PUSH 和 WIN 等属性。安装后可以直接玩，不需要 MCP 服务或网络。

打开解压出的 **Agent-Cast.html**，可以在离线图鉴里切换动作和朝向。

## 直接试玩

进入 **自定义关卡 → 游玩自定义关卡**，搜索 **agent**。关卡互相独立，可以直接选 04 至 08 试玩新角色。编辑器中搜索下表的英文物件名，选择物件或对应文字即可同时添加一对。

| 关卡 | 出场角色 |
| --- | --- |
| agent 01 - together | GPT · Claude |
| agent 02 - a little push | GPT · Claude |
| agent 03 - pass it on | GPT · Claude |
| agent 04 - night shift | GLM · Kimi · Grok |
| agent 05 - blue current | DeepSeek · Ernie · Qwen |
| agent 06 - on air | Doubao · MiniMax |
| agent 07 - lucky strike | MiMo · LongCat · Mistral |
| agent 08 - binary sky | Gemini · Muse |

在关卡编辑器中请复制示例后再修改，避免以后卸载时丢失自己的作品。依赖这些物件的关卡需要保留本模组。

## 查找物件和文字

包内有 1,035 张 24×24 透明像素图。每位角色有四个朝向，每个朝向包含四帧步态和一个睡姿，每个姿势有三帧变化。每个图标和名词也各有三帧。规则未生效时，文字会变暗。图标是像素化设计或角色主题符号，部分采用月牙、爪印等意象。

| 角色名 | 造型 | 图标名 | 图标样式 | 关卡 |
| --- | --- | --- | --- | --- |
| GPT | 白紫小龙 | BLOSSOM | 白色六环结 | 01 – 03 |
| CLAUDE | 橘发花饰 | BURST | 橙色放射星 | 01 – 03 |
| GLM | 阔耳狐 | ZED | 银色 Z | 04 |
| DEEPSEEK | 蓝发鲸尾 | WHALE | 蓝鲸 | 05 |
| ERNIE | 蓝发轮椅 | CUBE | 蓝色立方体 | 05 |
| QWEN | 斜戴礼帽 | TRIAD | 紫色三瓣花 | 05 |
| KIMI | 银发月饰 | LUNA | 星月 | 04 |
| DOUBAO | 紫色高马尾 | LOOP | 蓝紫光环 | 06 |
| MINIMAX | 记者帽与麦克风 | WAVE | 粉色声波 | 06 |
| GROK | 金发蝙蝠结 | ORBIT | 斜穿轨道 | 04 |
| GEMINI | 紫色猫耳 | GLEAM | 四角星 | 08 |
| MIMO | 橙色兔耳 | CROSS | 橙色交叉 | 07 |
| LONGCAT | 绿耳黄外套 | PAW | 青绿爪印 | 07 |
| MISTRAL | 红色羽毛帽 | EMBER | 暖色阶梯 M | 07 |
| MUSE | 蓝框眼镜与卷发 | RIBBON | 蓝色无穷环 | 08 |

## 安装和卸载

本机已经安装全员版时，直接在游戏中选关。完整包已包含双人版内容。请勿将两版叠加安装。

1. 退出游戏，在游戏目录以外解压 ZIP，进入 Agent-Cast 文件夹。
2. 将其中的 Data 文件夹合并到包含 Baba Is You.exe 的目录。已有同名文件时先核对内容。请保留压缩包，以便日后检查或卸载。
3. 重新打开游戏。只需把 Data 文件夹里的 1,060 个文件放入游戏目录，其余文件均为本地预览和工具。

也可以在解压出的文件夹打开 PowerShell，用 Python 3.10 或更新版本执行以下命令。按需修改游戏目录，三条命令分别用于检查、安装、卸载，每次只选需要的那一条。

```powershell
$env:BABA_GAME_DIR = 'F:\SteamLibrary\steamapps\common\Baba Is You'
py manage.py status
py manage.py install
py manage.py uninstall
```

管理工具会先核对清单。如果遇到内容不同的同名文件，它会停止操作并列出差异。请在游戏目录之外先保存自己的修改。手动卸载时只移除 manifest.json 列出的文件，保留游戏目录及其他内容。

- 编辑器注册脚本位于 `Data/Lua/agent_cast.lua`。
- 角色、图标和名词位于 `Data/Sprites/`，文件名前缀为 `aiy_` 或 `text_aiy_`。
- 示例在 `Data/Worlds/levels/` 中，文件名保留 `aiy_duo_01` 至 `aiy_duo_08`，每关含 .l、.ld 和 .png 三个文件。

本包不含游戏程序、原版 Lua、原版贴图、音乐或存档。安装工具不会修改存档，实际游玩时游戏照常记录进度。这里的交互图鉴和动图是素材预览，游戏里的颜色会受关卡调色板影响。

## 署名与许可

多位角色的设定来自 [ZipZipPipe（胖次狐）](https://space.bilibili.com/4168597)，像素造型参考了 [lmy414 的 AI-chan Sheets](https://github.com/lmy414/ai-chan-sheets)。本项目有权授权的部分采用 [CC BY-NC-SA 4.0](../LICENSE)，其他作者、原作及商标权利详见[作者名单与授权范围](../NOTICE.zh-CN.md)。
