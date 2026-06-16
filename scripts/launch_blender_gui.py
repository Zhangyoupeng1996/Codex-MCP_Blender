#!/usr/bin/env python3
"""Launch Blender as a detached GUI process and surface early startup failures."""

from __future__ import annotations

import os
import subprocess
import time
from pathlib import Path


def main() -> int:
    log_dir = Path(os.environ.get("BLENDER_MCP_LOG_DIR", r"D:\AIResearch\blender_outputs"))
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / "blender-mcp-launch.log"
    env = os.environ.copy()
    default_blender = Path(r"D:\Software\Blender Foundation\Blender 5.1\blender.exe")
    blender_bin = env.get("BLENDER_BIN") or (str(default_blender) if default_blender.exists() else "blender")
    startup_expr = (
        "import bpy; "
        "bpy.ops.preferences.addon_enable(module='blender_mcp_bridge'); "
        "import blender_mcp_bridge; "
        "blender_mcp_bridge._ensure_server_running()"
    )
    blender_cmd = [blender_bin, "--addons", "blender_mcp_bridge", "--python-expr", startup_expr]
    with log_path.open("wb") as log_file:
        proc = subprocess.Popen(
            blender_cmd,
            stdout=log_file,
            stderr=subprocess.STDOUT,
            start_new_session=True,
            env=env,
        )

    # Give Blender a moment to either detach successfully or fail fast.
    time.sleep(2.0)
    returncode = proc.poll()
    if returncode is None:
        print(f"started pid={proc.pid} log={log_path}")
        return 0

    output = log_path.read_text(errors="replace").strip()
    print(f"failed code={returncode} log={log_path}")
    if output:
        print(output)
    return returncode


if __name__ == "__main__":
    raise SystemExit(main())
