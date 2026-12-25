---
name: blender-3d-studio
description: Free 3D modeling, procedural geometry, PBR materials, studio lighting, rendering, turntable animation, and 3D asset export using Blender Python (bpy) in headless mode, plus setting up and connecting ahujasid/blender-mcp from GitHub for live desktop Blender control. Use when the user asks to create 3D models, 3D logos, YouTube 3D intros/thumbnails, product renders, architectural/scene mockups, convert 3D formats (GLB/GLTF/OBJ/FBX/STL), or connect Blender MCP.
---
# Blender 3D Studio

Use this skill to create, render, animate, and export 3D assets for free using Blender (`bpy`) and GitHub's `ahujasid/blender-mcp`.

## 1. Environment Check & Auto-Bootstrap

Before running Blender scripts, verify Blender is installed:

```bash
which blender && blender --version | head -n 2
```

If missing in a fresh VM, install Blender AND `python3-numpy` (required by Ubuntu's system Python for GLB/glTF export):

```bash
sudo apt-get update -qq && sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq blender python3-numpy
```

For geometry post-processing or mesh inspection in Python, ensure `trimesh`, `numpy`, and `pillow` are available (`pip install -q trimesh numpy pillow`).

## 2. Headless 3D Modeling & Rendering Workflow

Always build reproducible Python (`bpy`) scripts and run them headless:

```bash
blender --background --python build_scene.py
```

### Standard Scene Best Practices

1. **Reset default scene cleanly**:
   ```python
   import bpy, math
   bpy.ops.wm.read_factory_settings(use_empty=True)
   ```
2. **Use Principled BSDF materials** with realistic roughness, metallic, emission, and clearcoat values.
3. **Set up 3-point studio lighting** (Key area light, soft Fill area light, Rim/Backlight for edge separation) plus a subtle World background (`Color` + `Strength`).
4. **Configure camera with `TRACK_TO` constraint** pointed at an Empty target at the model center so framing is never off-screen.
5. **Render engine in headless Linux containers**:
   - Prefer `CYCLES` on CPU (`scene.render.engine = 'CYCLES'`, `scene.cycles.device = 'CPU'`, `scene.cycles.use_denoising = False` — IMPORTANT: Ubuntu apt Blender builds are compiled without OpenImageDenoiser, so leaving denoising enabled raises `RuntimeError: Build without OpenImageDenoiser`!). Use `samples = 48-64` for fast previews or `128-256` for final renders.
   - Always set explicit output path, resolution (e.g., `1920x1080` for YouTube, `1080x1920` for Shorts/Reels, `1280x720` for YouTube thumbnails), and PNG/JPEG format.
6. **Export reusable 3D formats** alongside renders whenever helpful:
   - Web / Three.js / AR: `bpy.ops.export_scene.gltf(filepath="out.glb", export_format='GLB')`
   - 3D printing: `bpy.ops.wm.stl_export(filepath="out.stl")` (or `bpy.ops.export_mesh.stl` on Blender 4.0)
   - Universal interchange: `bpy.ops.wm.obj_export(filepath="out.obj")`
   - Always save the editable source `.blend` file: `bpy.ops.wm.save_as_mainfile(filepath="scene.blend")`.

## 3. Turntable & YouTube Animation Pipeline

To render a 360-degree turntable or motion-graphics clip:
1. Parent the camera (or hero object) to an Empty at origin and keyframe `rotation_euler.z` from `0` to `2 * math.pi` with linear interpolation (`keyframe.interpolation = 'LINEAR'`).
2. Render frames as PNG sequence (`frame_####.png`) and assemble to MP4 with `ffmpeg`:
   ```bash
   ffmpeg -y -framerate 30 -i frame_%04d.png -c:v libx264 -pix_fmt yuv420p -crf 18 turntable.mp4
   ```

## 4. Connecting `ahujasid/blender-mcp` (Live Desktop Blender Control)

When the user wants live bidirectional AI control of Blender on their local machine:
1. Reference repo: `https://github.com/ahujasid/blender-mcp` (cloned locally at `~/tools/blender-mcp` if present).
2. In Blender Desktop: `Edit > Preferences > Add-ons > Install...` -> select `addon.py` from `blender-mcp`, enable **Interface: Blender MCP**, open the 3D View sidebar (`N` key) -> **BlenderMCP** tab -> click **Connect to Claude / MCP**.
3. Add the MCP server to local Antigravity `~/.gemini/config/mcp_config.json`:
   ```json
   {
     "mcpServers": {
       "blender": {
         "command": "uvx",
         "args": ["blender-mcp"]
       }
     }
   }
   ```

## 5. Verification

After every headless render:
- Confirm the output `.png`/`.glb`/`.blend` file exists and is non-empty (`ls -lh`).
- Inspect rendered images using `view_file` to verify lighting, framing, clipping, and visual polish before delivering to the user.