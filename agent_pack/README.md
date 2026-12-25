![Agent Cast character and emblem index](../docs/agent-cast.png)

# Agent Cast

[简体中文](README.zh-CN.md) · [Download the ZIP](../packages/Agent-Cast.zip?raw=true) · [Credits and license](../NOTICE.md)

An unofficial local mod for Baba Is You on Windows, Steam build 483. It adds **15 characters, 15 emblems, 30 movable nouns and 8 playable levels**. Characters and emblems can take separate properties such as YOU, PUSH and WIN. No MCP server or network connection is required.

Open **Agent-Cast.html** in the extracted ZIP for an interactive offline gallery.

## Play

Open **Custom Levels → Play custom levels** and search for **agent**. Pick any level. The expanded cast appears in 04 through 08. To reuse a pair in your own levels, search for its English name in the native editor. Adding either the object or the word adds its partner.

| Level | Characters |
| --- | --- |
| agent 01 - together | GPT · Claude |
| agent 02 - a little push | GPT · Claude |
| agent 03 - pass it on | GPT · Claude |
| agent 04 - night shift | GLM · Kimi · Grok |
| agent 05 - blue current | DeepSeek · Ernie · Qwen |
| agent 06 - on air | Doubao · MiniMax |
| agent 07 - lucky strike | MiMo · LongCat · Mistral |
| agent 08 - binary sky | Gemini · Muse |

Make a copy of a sample before changing it. Keep this mod installed for as long as you use levels that depend on it.

## Object index

The pack contains 1,035 transparent 24×24 sprites. Each character faces four directions, with four gait positions and one sleeping pose per direction. Each pose, emblem and word cycles through three variations. Inactive words dim in the game. The emblems include pixel interpretations and related motifs such as a crescent or a paw print.

| Character | Appearance | Emblem | Motif | Levels |
| --- | --- | --- | --- | --- |
| GPT | White dragon | BLOSSOM | White six-loop knot | 01 – 03 |
| CLAUDE | Marigold hairpin | BURST | Orange starburst | 01 – 03 |
| GLM | Fennec ears | ZED | Silver Z | 04 |
| DEEPSEEK | Blue locks and flukes | WHALE | Blue whale | 05 |
| ERNIE | Cobalt hair and a wheelchair | CUBE | Blue cube | 05 |
| QWEN | Tilted violet hat | TRIAD | Three petals | 05 |
| KIMI | Silver hair and crescent | LUNA | Moon and star | 04 |
| DOUBAO | High purple ponytail | LOOP | Blue-violet loop | 06 |
| MINIMAX | Reporter cap and microphone | WAVE | Pink waveform | 06 |
| GROK | Gold curls and bat bows | ORBIT | Slashed orbit | 04 |
| GEMINI | Lilac cat ears | GLEAM | Four-point star | 08 |
| MIMO | Orange rabbit ears | CROSS | Orange cross | 07 |
| LONGCAT | Green ears and yellow jacket | PAW | Lime paw print | 07 |
| MISTRAL | Red hat with a plume | EMBER | Stepped M | 07 |
| MUSE | Blue frames and curls | RIBBON | Infinity loop | 08 |

## Install and remove

If Agent Cast is already installed, go straight to the level browser. It includes the original duo. Avoid installing both versions together.

1. Close the game. Extract the ZIP outside the game folder. Open the extracted Agent-Cast directory.
2. Merge its Data folder into the directory containing Baba Is You.exe. Check any existing files before replacing them. Keep the ZIP for verification and removal.
3. Restart the game. Only the 1,060 files inside Data belong in the game directory. The other files are local previews and tools.

Alternatively, open PowerShell in the extracted folder and use Python 3.10+ with its standard library. Set the path and choose **one** of the three actions below.

```powershell
$env:BABA_GAME_DIR = 'F:\SteamLibrary\steamapps\common\Baba Is You'
py manage.py status
py manage.py install
py manage.py uninstall
```

The manager checks the file list before changing anything. It stops on a file with different content and reports its path. Save any personal edits to another location first. For manual removal, remove only the files listed in manifest.json and leave the directories intact.

- The editor registration script is `Data/Lua/agent_cast.lua`.
- Character, emblem and word sprites in `Data/Sprites/` have the prefix `aiy_` or `text_aiy_`.
- The local levels in `Data/Worlds/levels/` keep the filenames `aiy_duo_01` through `aiy_duo_08`. Each has a .l, .ld and .png file.

No game executable, original Lua scripts, stock artwork, music or saves are bundled. Installation does not edit saves. Playing a level records normal progress. Gallery colours show the original sprite colours. Level palettes can affect how they look in the game.

## Credits and license

Many designs come from [ZipZipPipe (胖次狐)](https://space.bilibili.com/4168597). The sprites draw on [AI-chan Sheets by lmy414](https://github.com/lmy414/ai-chan-sheets). The project's own contributions are licensed under [CC BY-NC-SA 4.0](../LICENSE). See [credits and license scope](../NOTICE.md) for other creators, upstream permissions and third-party rights.
