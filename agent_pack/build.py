"""Build a self-contained mod package and previews. No game files are read."""

from __future__ import annotations

import argparse
import base64
import json
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from . import levels, manage, preview, sprites
from .kit.pack import registration
from .roster import CAST, HEROES, NOUNS

HERE = Path(__file__).resolve().parent
DIST = HERE.parent / "dist"
PACKAGE = "Agent-Cast"


def png(image):
    data = BytesIO()
    image.save(data, format="PNG", compress_level=9)
    return data.getvalue()


def game_files():
    objects = [{"name": name, "walking": name in HEROES} for name in NOUNS]
    yield manage.PLUGIN, registration("aiy", 6801, objects)
    for name, image in sprites.files():
        yield "Data/Sprites/" + name, png(image)
    for level in levels.demos():
        stem = "Data/Worlds/levels/" + level.filename
        yield stem + ".l", level.binary()
        yield stem + ".ld", level.metadata()
        yield stem + ".png", png(preview.thumbnail(level.number))


def stage(folder=DIST):
    output = folder / PACKAGE
    output.mkdir(parents=True, exist_ok=True)
    files = dict(game_files())
    if set(files) != set(manage.allowed_files()):
        raise ValueError("Build produced unexpected game files")
    hashes = {name: manage.digest(data) for name, data in files.items()}
    files["manifest.json"] = (json.dumps(hashes, sort_keys=True, indent=2) + "\n").encode()
    for name in ("manage.py", "roster.py"):
        files[name] = (HERE / name).read_bytes()
    for name in ("LICENSE", "NOTICE.md", "NOTICE.zh-CN.md"):
        files[name] = (HERE.parent / name).read_bytes()
    files["cover.png"] = (HERE.parent / "docs/agent-cast.png").read_bytes()
    for name in ("README.md", "README.zh-CN.md"):
        content = (HERE / name).read_text(encoding="utf-8")
        content = content.replace("../docs/agent-cast.png", "cover.png")
        content = content.replace("../NOTICE", "NOTICE").replace("../LICENSE", "LICENSE")
        content = content.replace(
            "[Download the ZIP](../packages/Agent-Cast.zip?raw=true)",
            "[Offline gallery](Agent-Cast.html) · [Animation](Agent-Cast.gif)",
        )
        content = content.replace(
            "[下载完整包](../packages/Agent-Cast.zip?raw=true)",
            "[离线图鉴](Agent-Cast.html) · [动图](Agent-Cast.gif)",
        )
        files[name] = content.encode("utf-8")
    for name, data in files.items():
        target = output / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    manage.payload(output)
    return output, files


def gallery_page(files):
    """Build a fully portable viewer from the exact sprites going to the game."""
    sprites_data = {
        Path(name).stem.replace("aiy_", "", 1): base64.b64encode(raw).decode("ascii")
        for name, raw in files.items()
        if name.startswith("Data/Sprites/")
    }
    pairs = []
    for row in CAST:
        numbers = [
            f"{level.number:02}"
            for level in levels.demos()
            if row[0] in {item.name for item in level.palette()}
        ]
        pairs.append([*row, " · ".join(numbers)])
    template = (HERE / "gallery.html").read_text(encoding="utf-8")
    return (
        template.replace("__PAIRS__", json.dumps(pairs))
        .replace("__SPRITES__", json.dumps(sprites_data, separators=(",", ":")))
        .encode("utf-8")
    )


def build(folder=DIST):
    output, files = stage(folder)
    files["Agent-Cast.html"] = gallery_page(files)
    (output / "Agent-Cast.html").write_bytes(files["Agent-Cast.html"])
    preview.export(output)
    archive = folder / (PACKAGE + ".zip")
    with ZipFile(archive, "w") as z:
        for name in sorted([*files, "Agent-Cast.png", "Agent-Cast.gif"]):
            info = ZipInfo(PACKAGE + "/" + name)
            info.external_attr = 0o100644 << 16
            z.writestr(
                info, (output / name).read_bytes(), compress_type=ZIP_DEFLATED, compresslevel=9
            )
    with ZipFile(archive) as z:
        if z.testzip() is not None:
            raise ValueError("Archive failed its integrity check")
    manage.payload(output)
    build_kit(folder)
    return archive


def build_kit(folder):
    """Keep the image-free tooling archive independent of the local art pack."""
    archive = folder / "Tile-Pair-Kit.zip"
    folder.mkdir(parents=True, exist_ok=True)
    with ZipFile(archive, "w") as z:
        for name in (
            "README.md",
            "README.zh-CN.md",
            "pack.py",
            "register.lua",
            "spec.example.json",
            "LICENSE",
        ):
            entry = ZipInfo("Tile-Pair-Kit/" + name)
            entry.external_attr = 0o100644 << 16
            source = HERE.parent / name if name == "LICENSE" else HERE / "kit" / name
            z.writestr(entry, source.read_bytes(), compress_type=ZIP_DEFLATED)
    return archive


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DIST)
    args = parser.parse_args()
    print(build(args.output))


if __name__ == "__main__":
    main()
