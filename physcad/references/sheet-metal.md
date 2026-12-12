# Sheet metal in PhysCAD

Required inputs (never assume): thickness t, inner bend radius R, K-factor (or the shop's bend table), material, which dimensions are outer/inner. If the drawing does not state them, run `scripts/dxf_info.py` on it and ask the user for what is missing.

Hand check before building: BA = π·θ/180·(R + K·t); flat length = Σ straight segments (inner/neutral as per method) + Σ BA. For our L bracket (60/40 outer, t2, R2, K0.44): flat 96.524 × 50.

## Routes

1. **Contour flange** (bent profile: L, U, Z, hat) — preferred.
   Sketch an open chain of lines (sharp corners become bends of radius R; tangent arcs become bends of their own radius), then add the feature. Two calls, because the feature needs the entity ids the first call returns:
   ```json
   {"ops":[
    {"op":"addFeature","feature":{"id":"skL","type":"sketch","name":"Profil","plane":{"type":"origin","plane":"XZ"},"entities":[]}},
    {"op":"addSketchEntities","sketch":"skL","entities":[{"kind":"line","a":[60,0],"b":[0,0]},{"kind":"line","a":[0,0],"b":[0,40]}]}]}
   ```
   → result `{"ids":["e89","e90"]}`, then:
   ```json
   {"ops":[{"op":"addFeature","feature":{"id":"cf1","type":"contourFlange","name":"Wspornik",
      "path":{"type":"sketch","sketch":"skL","entities":["e89","e90"]},
      "thickness":2,"radius":2,"k":0.44,"gap":0,"side":"flip","length":50,"direction":"mid"}}]}
   ```
   - `side`: side | flip | mid — which side of the line the material goes. **Depends on line direction**; when the drawing gives outer dimensions, the material must go inside the outline. Check: bbox equals the outer dims, and the inner bend cylinder has radius R (outer R+t). In our trials `side:"side"` was wrong (volume 10071 vs 9671 before holes), `flip` right.
   - `length` + `direction` (side|flip|mid): extrusion width; `mid` = symmetric about the sketch plane.
   - `k` defaults are not your data: always pass `k`.
   - `thickness`, `radius`, `k`, `length` take parameter names/expressions (`"t"`, `"R_g"`, `"K"`, `"B"`) — verified in trial 4: changing them rebuilds the flange and the flat size.
2. **Convert solid to sheet** (`sheetConvert` feature, Labs "Convert to sheet metal" must be on — the user turns it on): `{body, remove:[{body,face}], bends:[{body,edge}], side:"inside"|"outside", thickness, radius, k, gap, corner?, relief?}`. Good for boxes/enclosures modeled as solids.
3. **Base flange from a closed profile + Flange on edges**: only interactive (`tool_sheet`, `tool_flange`). If the user wants this, they click; you supply values. Otherwise model the shape with a contour flange or convert. Hem, Fold location and the part's sheet rule (corner relief gap/square/round/rip/auto miter, bend relief width/depth/shape) are also UI-only: no MCP tool in 0.9.34.
4. DIN 6935 bend allowance: not in the tools nor confirmed in the docs. Work with K (or the shop's bend table) and say so.

Cut features (holes, slots) on the folded part: sketch on an origin plane and cut `extent:"all", symmetric:true, targets:[body]` (see modeling.md). They unfold correctly.

## Flat pattern

- **Data**: `sheet_flatPattern {body}` → `size`, `bends` (angle, radius, allowance, up/down) and `dxf` (4–5 kB text). Use it to **check** the flat size against your hand calc. Over pc.py, drop the `dxf` key in a pipe (`json.loads`, print `size`, `bends`); never copy the DXF text into a file — use the drawing route.
- **Show it**: `sheet_unfold {body, face}` (face = the one that stays, e.g. `cf1:f0`); call again to refold. Refold before further modeling.
- **File (DXF/PDF)**: drawing route —
  1. `drawing_create {body, template:"single", front:"+z" (look at the flat face), dimensions:"basic"|"none", style:"white", name:"Flat pattern"}`
  2. `drawing_update {id, flat:true, quality:"exact"}`
  3. `drawing_export {id, format:"dxf", content:"lines", scale:"true", path}` → 1:1 mm, `$INSUNITS`=4, layers VISIBLE, TANGENT, BEND, BEND_NOTES, CENTER…
  4. PDF for the shop: same drawing with dimensions, `format:"pdf"`.
- The flat DXF from the drawing route is **not laser-ready** as is (TANGENT lines inside the part, outline in segments, bend note text). For a cutting file run `scripts/laser_dxf.py` (drawings-export.md, "Laser DXF").

## Checks before reporting

- Folded: `inspect_body summary` volume/area/bbox; bend cylinders radius R and R+t.
- Flat: `sheet_flatPattern` size vs hand calc (tolerance ~0.01 mm); bend table angle/radius/direction as drawn.
- Holes near bends: distance hole edge → bend ≥ ~2t + R (warn the user otherwise); hole Ø ≥ t.

## Whole job from a drawing, in ~8 turns (trials 4–5 recipe)

Native tools (P5, 12 turns): same steps, each step's calls sent **in parallel in one message**; draw all three sketches in the first `edit_applyOps` and constrain them all in the next message together with the contourFlange. Work in a new tab (`document_new {name, scratch:true}`) when the user has another document open. `sheet_flatPattern` can be skipped when `laser_dxf.py` runs anyway (it reports the flat size).

1. `dxf_info.py` on the drawing (t, R, K, material from OPIS texts) + one ezdxf dump of circle centres / dimension def-points if hole positions are unclear.
2. One call chain: all `parameters_set` + `edit_applyOps` (profile sketch with entities).
3. One chain: `sketch_addConstraints` on the profile (dof 0) + `edit_applyOps` (contourFlange with parameter expressions + cut sketches with entities) + `inspect_body summary` (expect the pre-cut volume).
4. One chain: `sketch_dimensionExpression` per profile dim + constraints for cut sketches.
5. `model_extrude` — **one** cut with all profiles, also from different sketches (`profiles:[{sketch:skH,region:e11},{sketch:skH,region:e12},{sketch:skS,region:"e13+e14+e15+e16"}]`, `extent:"all", symmetric:true`) + `inspect_body summary`.
6. One chain: renames + parameter test (set 2 params, `inspect_body`, `document_get` states, restore) + `sheet_flatPattern` (size only).
7. One chain: `document_save`, `file_export step`, `drawing_create` → `drawing_update {flat:true, quality:"exact"}` → `drawing_export dxf` → `drawing_exit`, save again; then `check_step`/`step_props.py` and `laser_dxf.py` if asked.
