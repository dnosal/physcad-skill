# Rendering, screenshots and animation

Only when the user asks for a picture or a video. Tools: `render_*` (8), `anim_*` (10), `view_*`, `shot_*`, `appearance_*`, `decal_*`.

## Viewport and screenshots

- Live viewport: material/studio views with soft shadows, reflections, ambient occlusion; glass and clear plastics (refraction, frosted glass). `view_look {look:"studio"}`.
- Screenshot: `view_capture {width, height}` (any visual style; background transparent/white/black). Before it: `component_activate {id:"root"}` (an active component draws the others ghosted), `view_fit`.

## Ray-traced render

- `render_start {samples (default 64), bounces (5), size:"view"|"1080p"|"1440p"|"4k"|"square", background:"app"|"environment"|"transparent"|"white"|"black", floor, light, exposure, environment:"studio"|"sunset"|"sunrise"|"quarry"|"custom", envRotation, envTilt, envBlur, denoise (Open Image Denoise, needs WebGPU), edges, edgeColor, edgeWidth, hiddenEdges}` — enters render mode.
- Custom HDR/EXR: `render_loadEnvironment` then `environment:"custom"`.
- `render_status` (progress), `render_save {path}`, `render_exit`.

## Animation and video

- Keyframes: several animations per `.physcad` file; keys for camera, visual style, exploded views, joint motion, belts. `anim_enter`, `anim_key`, `anim_joint`, `anim_set`, `anim_seek`, `anim_play`, `anim_get`, `anim_exit`.
- **Build animation**: `anim_build {perFeature (0.8 s), perEntity (0.12 s), sketchMax, patternMax, hold, camera:"sketches"|"keep", captions (step names, default true), ghost}` — the timeline stepped through, sketches drawn line by line. Name the features first: the captions show their names.
- Export: `anim_export` — MP4, animated WebP or GIF; presets 720p, 1080p, 4K, square, portrait.
- Long exports: over pc.py use a Bash timeout of ~600 s.
