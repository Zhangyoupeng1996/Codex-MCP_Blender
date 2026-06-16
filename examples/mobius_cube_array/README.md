# Mobius Cube Array Animation

This example was generated through the repaired Blender MCP bridge during a Codex session.

## Files

```text
create_mobius_gn_animation.py
mobius_cube_array_geometry_nodes_300f.blend
mobius_gn_viewport_current.png
```

## Animation Requirements Covered

- z=0 desktop surface
- original cube decomposed into a 5 x 5 x 5 array of small cubes
- diagonal layer scale wave: cubes enlarge layer-by-layer, then return to original size
- smooth transition into a Mobius ring
- cube instances move slowly along the Mobius curve
- each cube self-rotates with a fixed adjacent rotation offset
- 300-frame continuous animation
- no intentional pauses
- Mobius cubes are spaced apart and do not touch

## Run In Live Blender

Start Blender with the MCP bridge:

```powershell
python scripts\launch_blender_gui.py
```

Then execute the example script through the bridge from the repository root:

```powershell
$code = Get-Content -LiteralPath examples\mobius_cube_array\create_mobius_gn_animation.py -Raw
$params = @{ code = $code; timeout_seconds = 240 } | ConvertTo-Json -Compress
python scripts\blender_bridge_request.py python.execute --params "$params" --timeout 260
```

Slowly preview the generated 300 frames in the Blender viewport:

```powershell
python -c "import json,socket,uuid; req={'id':str(uuid.uuid4()),'command':'viewport.play_steps','params':{'frame_start':1,'frame_end':300,'step':1,'delay_seconds':0.045,'loop':False}}; s=socket.create_connection(('127.0.0.1',9876),timeout=10); s.sendall((json.dumps(req)+'\n').encode()); print(s.recv(65536).decode())"
```

Capture a quick OpenGL viewport still:

```powershell
python -c "import json,socket,uuid; req={'id':str(uuid.uuid4()),'command':'render.viewport','params':{'output_path':'D:\\AIResearch\\blender_outputs\\mobius_gn_viewport_current.png'}}; s=socket.create_connection(('127.0.0.1',9876),timeout=10); s.sendall((json.dumps(req)+'\n').encode()); print(s.recv(65536).decode())"
```

