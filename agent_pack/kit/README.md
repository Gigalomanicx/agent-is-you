# Tile Pair Kit

[简体中文](README.zh-CN.md)

Build an editor object and its matching noun for an installed copy of Baba Is You. This unofficial tool targets the Windows editor in Steam build 483. It contains no sprites, game scripts or levels. Bring your own artwork and make sure you have the right to share it.

1. Choose unused names, a namespace and consecutive editor IDs in spec.example.json. Each object uses two IDs. Keep them stable after saving a level.
2. Create a Sprites folder beside the JSON file. For the example, add six transparent 24×24 PNGs. Name them sprig_0_1.png through sprig_0_3.png and text_sprig_0_1.png through text_sprig_0_3.png.
3. Run `python pack.py spec.example.json garden.zip` with Python 3.10+. The tool checks the file names and PNG dimensions. Choose a new output filename for each run.
4. Close the game and inspect the ZIP. Merge its Data directory into the game folder only if there are no file conflicts. Start the editor and search for sprig. Selecting the object adds its noun, and vice versa. To remove, close the game and delete only the files listed in your archive.

For a walking object, set walking to true. Provide three object images for each pose bank using the pattern `name_bank_frame.png`. Keep the same three text images.

| Direction | Sleep | Gait |
| --- | --- | --- |
| Right | 31 | 0–3 |
| Up | 7 | 8–11 |
| Left | 15 | 16–19 |
| Down | 23 | 24–27 |

The game multiplies the PNG colours by the palette. Objects and active nouns use white, and inactive nouns use grey. Keep a copy of the ZIP for anyone who needs to edit a level using these objects. The script skips registration on an ID or object name conflict.


Tile Pair Kit is part of [AGENT IS YOU by Gigalomanicx](https://github.com/Gigalomanicx/agent-is-you), licensed under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Artwork supplied to the tool retains its own terms.
