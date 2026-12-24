"""Command-line tools for development, installation and local play."""

import os
import sys
from pathlib import Path

from mcp import StdioServerParameters

from agent_is_you import ROOT


def server_params(entry: Path = ROOT / "server.py", **overrides) -> StdioServerParameters:
    """Pass project settings to child servers without forwarding unrelated environment variables."""
    env = {key: os.environ[key] for key in ("BABA_GAME_DIR", "BABA_MEMORY_DB") if key in os.environ}
    env.update(overrides)
    return StdioServerParameters(command=sys.executable, args=["-X", "utf8", str(entry)], env=env)
