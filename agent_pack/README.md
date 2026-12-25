![Agent Cast character and emblem index](../docs/agent-cast.png)

# Agent Cast

[简体中文](README.zh-CN.md) · [Download the ZIP](../packages/Agent-Cast.zip?raw=true) · [Credits and license](../NOTICE.md)

An unofficial local mod for Baba Is You on Windows, Steam build 483. It adds **15 characters, 15 emblems, and 30 movable nouns**. Characters and emblems can take separate properties such as YOU, PUSH and WIN. No MCP server or network connection is required.

Open **Agent-Cast.html** in the extracted ZIP for an interactive offline gallery.

## Use in the editor

Search the level editor for a name from the table, such as `GPT` or `BLOSSOM`. Adding an object also adds its word, and vice versa. Keep the mod installed for levels that use these objects.

## Object index

The pack contains 1,035 transparent 24×24 sprites. Each character faces four directions, with four gait positions and one sleeping pose per direction. Each pose, emblem and word cycles through three variations. Inactive words dim in the game. The emblems include pixel interpretations and related motifs such as a crescent or a paw print.

| Character | Appearance | Emblem | Motif |
| --- | --- | --- | --- |
| GPT | White dragon | BLOSSOM | White six-loop knot |
| CLAUDE | Marigold hairpin | BURST | Orange starburst |
| GLM | Fennec ears | ZED | Silver Z |
| DEEPSEEK | Blue locks and flukes | WHALE | Blue whale |
| ERNIE | Cobalt hair and a wheelchair | CUBE | Blue cube |
| QWEN | Tilted violet hat | TRIAD | Three petals |
| KIMI | Silver hair and crescent | LUNA | Moon and star |
| DOUBAO | High purple ponytail | LOOP | Blue-violet loop |
| MINIMAX | Reporter cap and microphone | WAVE | Pink waveform |
| GROK | Gold curls and bat bows | ORBIT | Slashed orbit |
| GEMINI | Lilac cat ears | GLEAM | Four-point star |
| MIMO | Orange rabbit ears | CROSS | Orange cross |
| LONGCAT | Green ears and yellow jacket | PAW | Lime paw print |
| MISTRAL | Red hat with a plume | EMBER | Stepped M |
| MUSE | Blue frames and curls | RIBBON | Infinity loop |

## Install and remove

If Agent Cast is already installed, open the level editor. It includes the original duo. Avoid installing both versions together.

1. Close the game. Extract the ZIP outside the game folder. Open the extracted Agent-Cast directory.
2. Merge its Data folder into the directory containing Baba Is You.exe. Check any existing files before replacing them. Keep the ZIP for verification and removal.
3. Restart the game. Only the 1,036 files inside Data belong in the game directory. The other files are local previews and tools.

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

No game executable, original Lua scripts, stock artwork, music or saves are bundled. Installation does not edit saves. Playing a level records normal progress. Gallery colours show the original sprite colours. Level palettes can affect how they look in the game.

## Credits and license

Many designs come from [ZipZipPipe (胖次狐)](https://space.bilibili.com/4168597). The sprites draw on [AI-chan Sheets by lmy414](https://github.com/lmy414/ai-chan-sheets). The project's own contributions are licensed under [CC BY-NC-SA 4.0](../LICENSE). See [credits and license scope](../NOTICE.md) for other creators, upstream permissions and third-party rights.
