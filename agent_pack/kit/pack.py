"""Build a local editor extension using sprites supplied by its author."""

from __future__ import annotations

import argparse
import json
import re
import struct
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parent


def identifier(name):
    if not isinstance(name, str) or not re.fullmatch("[a-z][a-z0-9]{1,15}", name):
        raise ValueError("Use 2 to 16 lowercase letters or digits, starting with a letter.")
    return name


def registration(namespace, first_id, objects):
    identifier(namespace)
    if type(first_id) is not int or first_id < 1 or first_id + 2 * len(objects) - 1 > 32767:
        raise ValueError("Choose an editor ID range within 1 through 32767.")
    if not objects or len(objects) > 60:
        raise ValueError("Specify 1 through 60 pairs.")
    lines, seen = [], set()
    for i, obj in enumerate(objects):
        name = identifier(obj["name"])
        walking = obj["walking"]
        if name in seen or type(walking) is not bool:
            raise ValueError(f"Duplicate name or invalid walking field: {name}")
        seen.add(name)
        style = '2, 18, "animal"' if walking else '-1, 16, "item"'
        lines.append(f'  {{{first_id+2*i}, "{name}", {style}}},')
    template = (ROOT / "register.lua").read_text(encoding="utf-8")
    return (
        template.replace("__NAMESPACE__", namespace)
        .replace("  -- @entries", "\n".join(lines))
        .encode()
    )


def names(obj):
    banks = (
        [(d * 8 + s) % 32 for d in range(4) for s in (-1, 0, 1, 2, 3)] if obj["walking"] else [0]
    )
    for f in range(1, 4):
        for bank in banks:
            yield "", f"{obj['name']}_{bank}_{f}.png"
        yield "text_", f"{obj['name']}_0_{f}.png"


def build(spec_path, output):
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    namespace = spec["namespace"]
    script = registration(namespace, spec["first_id"], spec["objects"])
    files = {f"Data/Lua/{namespace}.lua": script}
    png = b"\x89PNG\r\n\x1a\n" + struct.pack(">I4sII", 13, b"IHDR", 24, 24)
    for obj in spec["objects"]:
        for prefix, name in names(obj):
            data = (spec_path.parent / "Sprites" / (prefix + name)).read_bytes()
            if not data.startswith(png):
                raise ValueError(f"Expected a 24 by 24 PNG: {prefix}{name}")
            files[f"Data/Sprites/{prefix}{namespace}_{name}"] = data
    with ZipFile(output, "x", compression=ZIP_DEFLATED) as archive:
        for name, data in files.items():
            archive.writestr(name, data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("spec", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    build(args.spec, args.output)
