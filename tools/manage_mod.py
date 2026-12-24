"""Manage the independent Baba MCP mod. Run with the game closed."""

import argparse
import hashlib
import os
import re
import tempfile

from agent_is_you.bridge import CHANNEL, EXE, MOD, REQUEST_PATTERN, SOURCE, exclusive

LEGACY = {
    "6ced96c793e7a4209057d888ad2518b3d0c2b0f45950c47ece764d25e3f1ab6d": "v1",
    "3b4cb2f7c678a2b6aeb53ea35806a74b2635f4d0891f0f75745cb2b0ffe3415e": "v2",
}


def files():
    return [(MOD.parent / "baba_mcp/menu.lua", SOURCE.with_name("menu.lua")), (MOD, SOURCE)]


def replace(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as temp:
        temp.write(data)
    try:
        os.replace(temp.name, path)
    finally:
        if os.path.isfile(temp.name):
            os.unlink(temp.name)


def install():
    if not EXE.is_file() or not (EXE.parent / "Data/modsupport.lua").is_file():
        raise SystemExit(f"Invalid game path. Check BABA_GAME_DIR. Expected {EXE}")
    MOD.parent.mkdir(exist_ok=True)
    CHANNEL.mkdir(exist_ok=True)
    pending = []
    for target, source in files():
        data = source.read_bytes()
        if target.exists():
            current = target.read_bytes()
            if current == data:
                continue
            legacy = LEGACY.get(hashlib.sha256(current).hexdigest())
            if target != MOD or not legacy:
                raise SystemExit(
                    f"Existing file differs. Back it up and move it before installing. Kept {target}"
                )
            backup = CHANNEL / f"baba_mcp.{legacy}.bak"
            if not backup.exists():
                with backup.open("xb") as output:
                    output.write(current)
            elif backup.read_bytes() != current:
                raise SystemExit(f"Backup conflict. Kept the existing file at {backup}")
        pending.append((target, data))
    for target, data in pending:
        target.parent.mkdir(exist_ok=True)
        replace(target, data)
    print(f"Installed {MOD}. Restart the game to load it.")


def uninstall():
    for target, source in files():
        if target.exists() and target.read_bytes() != source.read_bytes():
            raise SystemExit(f"The file has been modified. Kept {target}")
    for target, _ in reversed(files()):
        target.unlink(missing_ok=True)
    folder = MOD.parent / "baba_mcp"
    if folder.is_dir() and not any(folder.iterdir()):
        folder.rmdir()
    if CHANNEL.is_dir():
        for entry in CHANNEL.iterdir():
            if entry.is_file() and (
                entry.name in {"state.ini", "state.ini.tmp", "active"}
                or (entry.suffix == ".req" and re.fullmatch(REQUEST_PATTERN, entry.stem))
            ):
                entry.unlink()
        if not any(CHANNEL.iterdir()):
            CHANNEL.rmdir()
    print("Removed the Lua mod. To unregister the server, run codex mcp remove baba-is-you.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["install", "uninstall"])
    with exclusive():
        (install if parser.parse_args().action == "install" else uninstall)()
