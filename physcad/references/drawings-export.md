# Drawings and export

## 3D export

- STEP: `file_export {format:"step", bodies:[…], path}` (or `file_exportStep`). If the result lists `gaps`, PhysCAD asks the person before writing; tell the user.
- STL/3MF for printing: `file_export {format:"3mf"|"stl", quality:"fine", modelThreads?:true, threadAllowance?}`.
- GLB/FBX/OBJ/DAE for rendering/Blender: same tool.
- `file_saveAsPhysCad {bodies|component, path}` saves a part out of an assembly as its own file.
- Independent check of a STEP (another kernel): `scripts/step_props.py FILE.step --expect volume=… bbox=…`. It checks the **mesh** volume: OCC's adaptive integration was unstable on revolved splines (−0.34% at eps 1e-6). When it prints "integration and mesh volumes differ", trust the mesh and say so. A judge can be wrong too: explain a mismatch, don't accept it.
- Printing: `file_sendToSlicer` (Bambu Studio, OrcaSlicer, Elegoo, QIDI; `threadAllowance` for modeled threads).

## Drawings (2D)

1. `drawing_create {body|component|file:true, template, size, orientation, style:"traditional", dimensions:"thorough"|"basic"|"none", units, name}`. Templates: three-view, three-iso, front-iso, single, six-view, blank. Use ISO-style for this user (A4/A3, mm, first-angle is the European default — confirm the projection if it matters for the shop).
   Defaults to fix for this user: `projection` is **third** angle and `quality` **draft** — set `projection:"first", quality:"exact"` in the first `drawing_update`. Scale `"auto"` is often too small: pick an ISO scale (1:2, 1:5) and a sheet that fits.
2. `drawing_update {id, title:{title, partNumber, material, drawnBy, date, revision, company, notes}, scale, front, threads:"simplified", views:[…], flat?}`.
3. Add what the auto-dims miss: `drawing_addDimension`, `drawing_addSectionView`, `drawing_addDetailView`, `drawing_addNote`, `drawing_setTolerance`; GD&T: `drawing_addDatum`, `drawing_addFeatureControlFrame`, `drawing_setBasic`, `drawing_addSurfaceFinish`, `drawing_addWeldSymbol`; assemblies: `drawing_addBalloon`, `drawing_partsList`.
   Layout: `drawing_update {views:[{id:"v-front", at:[x,y]}, {id:"v-iso", at:[x,y], scale:0.25}]}` (sheet mm). Section/detail views are **not** in `views`: to move one, `drawing_removeView` and add it again with `at`.
4. Look before export: `drawing_svg {id}` lists dimension keys and layout; render/inspect it if placement matters.
5. `drawing_export {id, format:"pdf", path}` for people (preview it: `qlmanage -t -s 2000 -o <dir> file.pdf` → PNG, then Read; views overlap easily); `format:"dxf"` (default `content:"lines"`, `scale:"true"` = 1:1 model lines) or `content:"everything"` (whole sheet with dims and title block).
6. `drawing_exit` when done.

- After the model changes, a drawing in `quality:"draft"` can keep showing the old geometry (seen: an old section with a removed M5 hole). Set `quality:"exact"` again (or `drawing_enter`) and check the PDF preview.
- Headless right after `document_open`: views are empty until the drawing is entered — `drawing_enter {id}`, wait, check `drawing_svg` has view paths, then export.
- `drawing_export` DXF/SVG: `content:"everything"` (views, dims, notes, GD&T, centre lines, border, title block) or `"lines"` (model lines with bend and centre lines); `scale:"drawing"` (as on the sheet) or `"true"` (1:1). `id` omitted = whole booklet, one file per sheet.

## DWG

PhysCAD writes no DWG. Export DXF, then convert with ODA (keep the DXF too):
```bash
mkdir -p /tmp_dir_in /tmp_dir_out   # use the session scratchpad
cp part.dxf IN/ && /Applications/ODAFileConverter.app/Contents/MacOS/ODAFileConverter IN OUT ACAD2018 DWG 0 1 "*.dxf"
```
Then check: re-read the DWG with `scripts/dxf_info.py` (bbox and entity counts match the DXF).

## Vector export of faces/sketches

`file_exportVector {faces:[{body,face}] | sketches:[ids], format:"dxf"|"svg", path}` — true-size LINE/ARC/CIRCLE, good for a gasket, a plate face, a sketch outline. Not for a whole flat pattern (only the picked face).

## Laser DXF (rare)

Only when the user asks for a cutting file. Source: the flat-pattern drawing DXF (sheet-metal.md) or a `file_exportVector` of a plate face. Then:

```bash
python ~/.claude/skills/physcad/scripts/laser_dxf.py IN.dxf OUT.dxf \
   --thickness 2 [--bends keep|drop] [--marking keep|drop] [--png OUT.png]
```

The script keeps only cut geometry (drops TANGENT, hidden, center, dims, text, title block; bend lines to layer BEND or dropped; bend notes to MARKING or dropped), joins segments into closed polylines on CUT_OUTER / CUT_INNER, moves the part to (0,0), writes R2000 in mm, and reports: open contours (fail), holes smaller than t, webs narrower than t, flat size. Show the PNG to the user and name the file `<part>_<material>_<t>mm_<qty>szt.dxf` if they gave those. Ask the shop's convention (bend lines kept or not, marking layer) if unknown.
