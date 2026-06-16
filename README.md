# Codex MCP Blender

Blender MCP server and add-on package adapted for Codex on a Windows research workstation.

This repository is based on `blender-mcp-server` and adds the fixes needed during the Codex-controlled Blender workflow:

- reliable reconnect behavior between the MCP stdio server and the Blender TCP bridge
- `BLENDER_MCP_PORT` support for bridge port overrides
- live viewport OpenGL capture through `render.viewport`
- slow frame-by-frame viewport preview through `viewport.play_steps`
- Windows Blender 5.1 GUI launcher that enables the MCP add-on and starts the bridge
- a complete 300-frame geometry-nodes-style Mobius cube-array animation example

The upstream README is preserved at [docs/UPSTREAM_README.md](docs/UPSTREAM_README.md).

## Repository Layout

```text
addon/                         Blender MCP Bridge add-on
src/blender_mcp_server/         MCP stdio server
scripts/                        launch and bridge helper scripts
tests/                          upstream tests
docs/                           architecture and upstream docs
examples/mobius_cube_array/     Codex-generated animation example
```

## Windows Quick Start

Create or activate a Python environment, then install this package:

```powershell
cd D:\AIResearch\Codex-MCP_Blender
python -m pip install -e .
```

Install `addon/` as the Blender add-on package named `blender_mcp_bridge`, or copy it into the Blender user add-ons folder.

On this workstation the helper launcher targets Blender 5.1 by default:

```powershell
python scripts\launch_blender_gui.py
```

The launcher:

- opens Blender GUI
- enables `blender_mcp_bridge`
- starts the bridge on `127.0.0.1:9876`
- writes startup logs to `D:\AIResearch\blender_outputs\blender-mcp-launch.log`

Override paths or port when needed:

```powershell
$env:BLENDER_BIN = "D:\Software\Blender Foundation\Blender 5.1\blender.exe"
$env:BLENDER_MCP_PORT = "9876"
python scripts\launch_blender_gui.py
```

## Bridge Smoke Test

After Blender starts, test the TCP bridge directly:

```powershell
python scripts\blender_bridge_request.py scene.get_info
```

Expected result: JSON with scene name, frame range, render engine, resolution, and object count.

## New Live Viewport Commands

The Blender add-on now accepts these TCP bridge commands:

```text
render.viewport
viewport.play_steps
```

The MCP stdio server exposes them as:

```text
blender_render_viewport
blender_viewport_play_steps
```

Example direct bridge request:

```powershell
python -c "import json,socket,uuid; req={'id':str(uuid.uuid4()),'command':'viewport.play_steps','params':{'frame_start':1,'frame_end':300,'step':1,'delay_seconds':0.045,'loop':False}}; s=socket.create_connection(('127.0.0.1',9876),timeout=10); s.sendall((json.dumps(req)+'\n').encode()); print(s.recv(65536).decode())"
```

## Mobius Cube Array Example

See [examples/mobius_cube_array/README.md](examples/mobius_cube_array/README.md).

Generated assets included:

- `create_mobius_gn_animation.py`
- `mobius_cube_array_geometry_nodes_300f.blend`
- `mobius_gn_viewport_current.png`

The animation has 125 cube instances, 300 frames, a diagonal scale wave, smooth transition into a Mobius ring, slow curve travel, and fixed adjacent self-rotation offset.

