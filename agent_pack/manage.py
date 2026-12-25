"""Install, check or remove Agent Cast. This file also runs inside the extracted ZIP."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
from pathlib import Path

if __package__:
    from .roster import HEROES, LEVEL_COUNT, NOUNS, SYMBOLS
else:
    from roster import HEROES, LEVEL_COUNT, NOUNS, SYMBOLS

PLUGIN = "Data/Lua/agent_cast.lua"
DEFAULT_GAME = r"F:\SteamLibrary\steamapps\common\Baba Is You"


def allowed_files():
    """Keep destinations independent of the contents of the manifest."""
    for hero in HEROES:
        for direction in range(4):
            for step in (-1, 0, 1, 2, 3):
                pose = (8 * direction + step) % 32
                for frame in range(1, 4):
                    yield f"Data/Sprites/aiy_{hero}_{pose}_{frame}.png"
    for frame in range(1, 4):
        for icon in SYMBOLS:
            yield f"Data/Sprites/aiy_{icon}_0_{frame}.png"
        for noun in NOUNS:
            yield f"Data/Sprites/text_aiy_{noun}_0_{frame}.png"
    for i in range(1, LEVEL_COUNT + 1):
        for ext in ("png", "ld", "l"):
            yield f"Data/Worlds/levels/aiy_duo_{i:02}.{ext}"
    yield PLUGIN


def digest(data):
    return hashlib.sha256(data).hexdigest()


def checked_path(root, name):
    path = root / name
    if path.is_symlink() or path.resolve() != path:
        raise ValueError(f"Refusing a redirected path: {path}")
    return path


def payload(bundle):
    bundle = bundle.resolve()
    hashes = json.loads((bundle / "manifest.json").read_text(encoding="utf-8"))
    if set(hashes) != set(allowed_files()):
        raise ValueError("Unexpected package manifest. Rebuild or extract a clean archive.")
    contents = {}
    for name in allowed_files():
        data = checked_path(bundle, name).read_bytes()
        if digest(data) != hashes[name]:
            raise ValueError(f"Package content has changed: {name}")
        contents[name] = data
    return contents


def game_running():
    if os.name != "nt":
        return False
    listing = subprocess.check_output(
        ["tasklist.exe", "/FI", "IMAGENAME eq Baba Is You.exe", "/FO", "CSV", "/NH"],
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    return b'"baba is you.exe"' in listing.lower()


def create_file(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as handle:
        try:
            handle.write(data)
            handle.flush()
        except BaseException:
            handle.close()
            path.unlink()
            raise


def apply(action, game, bundle):
    game = game.resolve()
    if not (game / "Baba Is You.exe").is_file() or not (game / "Data/values.lua").is_file():
        raise ValueError(f"Expected a game installation at {game}")
    if action not in ("install", "status", "uninstall"):
        raise ValueError(action)
    if action != "status" and game_running():
        raise RuntimeError("Close Baba Is You before changing its files.")
    files = payload(bundle)
    matching, missing, changed = [], [], []
    for name, data in files.items():
        path = checked_path(game, name)
        if not path.exists():
            missing.append(name)
        elif path.is_file() and path.read_bytes() == data:
            matching.append(name)
        else:
            changed.append(name)
    print(f"Agent Cast | {len(matching)} match | {len(missing)} missing | {len(changed)} changed")
    if changed:
        raise ValueError(
            "Keeping all files intact. Review these local edits first:\n" + "\n".join(changed)
        )
    if action == "status":
        return not missing
    done = []
    try:
        if action == "install":
            for name in missing:
                create_file(checked_path(game, name), files[name])
                done.append(name)
        else:
            for name in reversed(matching):
                target = checked_path(game, name)
                if target.read_bytes() != files[name]:
                    raise ValueError(f"File changed during removal: {name}")
                target.unlink()
                done.append(name)
    except BaseException:
        for name in reversed(done):
            target = checked_path(game, name)
            if action == "install":
                if target.is_file() and target.read_bytes() == files[name]:
                    target.unlink()
            elif not target.exists():
                create_file(target, files[name])
        raise
    print(f"{action} complete | {len(done)} files | {game}")
    return True


def main():
    here = Path(__file__).resolve().parent
    bundle = here if (here / "manifest.json").exists() else here.parent / "dist/Agent-Cast"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["status", "install", "uninstall"])
    parser.add_argument(
        "--game", type=Path, default=Path(os.environ.get("BABA_GAME_DIR", DEFAULT_GAME))
    )
    args = parser.parse_args()
    try:
        ok = apply(args.action, args.game, bundle)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        parser.exit(1, str(exc) + "\n")
    if not ok:
        parser.exit(1)


if __name__ == "__main__":
    main()
