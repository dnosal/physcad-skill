# Importing into PhysCAD

## From a 2D drawing (DXF / DWG)

PhysCAD's `file_import` brings curves into a sketch but **drops TEXT, MTEXT and dimension text** — thickness, material, K-factor, notes, tolerances are lost. So:

1. **Read the drawing first** with the helper (handles DWG via ODA):
   ```bash
   python ~/.claude/skills/physcad/scripts/dxf_info.py /path/drawing.dwg
   ```
   It prints layers, all texts (incl. MTEXT and block attributes), every dimension's measured value and override text, and the bbox. Build the parameter list from it; list what is missing and ask.
2. Decide whether you need the imported geometry at all. For simple prismatic or sheet parts it is cheaper and cleaner to **sketch from the numbers** in `edit_applyOps` (the import of a 3-view drawing on one plane gives a tangle of views and dims that must be deleted anyway — in our trials the import was deleted every time).
3. If you do import (complex outline, a flat pattern, a gasket, a plate contour):
   - Split a multi-layer drawing first (one ezdxf pass: one DXF per layer/part into the project's `zrodla/` folder), so each import is one clean sketch and nothing has to be deleted.
   - `file_import {path, plane:"XY"}` (or `sketch:"<id>"`, or a face) → sketch id + entity ids. The sketch **stays open** (`sketchStillOpen`): call `sketch_finish` before modeling.
   - `sketch_vectorReport {sketch}` → how many closed/open shapes; `sketch_cleanUp {sketch}` joins gaps, removes duplicates.
   - Delete what is not part of the profile (`sketch_deleteEntities`, or `deleteSketchEntities` op); then `sketch_get compact` for regions.
   - Check scale: a known dimension must measure true (drawings with `$INSUNITS`≠mm or a scaled view).
4. DWG import works directly, but conversion to DXF with ODA gives you a file the helper and ezdxf can read too.

### Axisymmetric parts from a half-section (diffusers, nozzles, turned parts)

Proven on an HVAC diffuser (body: 221-segment polyline, cover: 52): result within 0.02% / exact of the reference STEP.
1. Half-section DXF in r/z (x = radius, y = height) → `file_import {path, plane:"XZ"}` (sketch x→X, y→Z), `sketch_finish`.
2. `sketch_vectorReport` → expect `closed: 1, open: 0`. `sketch_get compact` → one profile; take its `region` (a long `e…+e…` signature: extract it in a script) and `area`, `centroid`.
3. **Pappus check before revolving**: V = 2π · centroid_r · area. Compare with the reference volume; a difference = missing features (e.g. a bore not in the profile).
4. `model_revolve {profiles:[{sketch, region}], axis:{type:"origin", axis:"Z"}, angle:360, operation:"new"|"join"|"cut", targets?}`.
5. Add-ons (spigots, bores, grooves) the same way: a closed polyline half-profile in `edit_applyOps` on XZ, revolve with `join`/`cut` and `targets:[body]`. Each step: ΔV = 2π · r̄ · A.

## From a PDF / picture

`sketch_image {sketch, path}` places it on the sketch plane, `sketch_imageSetScale` with two points and a known distance; trace with entities. Ask for the key dimensions instead of measuring pixels when tolerance matters.

## 3D files

- `document_open {path}`: .physcad, STEP, BREP, meshes, `.blend`; `.f3d/.f3z` (Fusion, Labs "Open Fusion files") and `.FCStd` (FreeCAD, Labs) — the result lists what did not come across. The user turns Labs on; ask.
- `file_importStep {path, holes:true}` turns STEP holes into Hole features when Labs "Recognize holes in STEP files" is on.
- `file_import {path}` STEP as a new document; `document_addToFile {path, how:"linked"|"cloned"}` brings parts into the current document — use for assemblies.
- `f3d_inspect` reads a Fusion file without opening it.
- Imported STEP solids are dumb: edit with `model_pushPull`, `model_moveFaces`, `model_deleteFace`, holes and fillets still work.
- Meshes (STL/OBJ/3MF): `body_convertMesh` to get a real solid before modeling.
- After import: `inspect_body summary` (validity, volume) and tell the user about anything the result says was skipped.

## SolidWorks / Onshape round trip

Exchange with Onshape / SolidWorks is STEP both ways; parameters and history do not transfer. Keep PhysCAD as the source of truth once a part moves here, and say so.
