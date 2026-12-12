# Modeling in PhysCAD

Units: mm and degrees (document units via `document_setUnits`; JSON numbers stay mm). Z is up. Sketch planes: XY (normal +Z), XZ (sketch x→X, y→Z, normal −Y), YZ (sketch x→Y, y→Z, normal +X).

## edit_applyOps: the workhorse

One call = one undo step. Pass `ops` as a JSON **array** (not a string). Give your own ids to sketches/features so later ops can reference them; `"$0"`, `"$1"` = id returned by op 0, 1 of the same call.

```json
{"ops": [
 {"op":"addFeature","feature":{"id":"skBase","type":"sketch","name":"Podstawa","plane":{"type":"origin","plane":"XY"},"entities":[]}},
 {"op":"addSketchEntities","sketch":"skBase","entities":[
   {"kind":"line","a":[0,0],"b":[80,0]}, {"kind":"line","a":[80,0],"b":[80,50]},
   {"kind":"line","a":[80,50],"b":[0,50]}, {"kind":"line","a":[0,50],"b":[0,0]},
   {"kind":"circle","c":[20,25],"r":3.3}]},
 {"op":"addFeature","feature":{"id":"skSlot","type":"sketch","name":"Fasolka","plane":{"type":"origin","plane":"YZ"},"entities":[]}},
 {"op":"addSketchEntities","sketch":"skSlot","entities":[
   {"kind":"line","a":[-6.7,21.7],"b":[6.7,21.7]}, {"kind":"arc","a":[6.7,21.7],"m":[10,25],"b":[6.7,28.3]},
   {"kind":"line","a":[6.7,28.3],"b":[-6.7,28.3]}, {"kind":"arc","a":[-6.7,28.3],"m":[-10,25],"b":[-6.7,21.7]}]}
]}
```

- Sketch plane options: `{"type":"origin","plane":"XY","offset":10}`, `{"type":"plane","plane":"<plane feature id>"}`, `{"type":"face","face":{"body":"b1","face":"b1:f3"}}`.
- Entity kinds: `line {a,b}`, `arc {a,m,b}` (m = any point on the arc), `circle {c,r}`, `spline {a,b,via}`, `conic`, `ellipse`, `point {p}`; `construction:true` for construction. Line ends that coincide join into a profile.
- Other ops: `updateFeature {id,patch}`, `deleteFeature {id}`, `moveFeature`, `setRollback`, `updateSketchEntity`, `deleteSketchEntities`, `addComponent`, `setActiveComponent`, `setBodyProps`.
- Feature types via addFeature: sketch, extrude, pushpull, revolve, loft, sweep, coil, shell, mirror, split, fillet, chamfer, deleteFace, moveFace, draft, thread, plane, boolean, box, cylinder, move, remove, import, **contourFlange**, **sheetConvert** (see sheet-metal.md).
- Prefer entities in applyOps over `sketch_addSlot`/`sketch_add*` one by one: fewer calls, and `sketch_add*` may leave a sketch open for editing (then `sketch_finish`).

## Extrude / cut

`sketch_get {sketch, compact:true}` gives the profiles (region signatures). A lone circle's region is its entity id (`"e93"`); a closed chain you drew in one `addSketchEntities` is the ids joined with `+` in drawing order (`"e95+e96+e97+e98"`) — **predict it and skip `sketch_get`** (even compact it returns all entities and constraints, ~3k tokens per sketch; trial 4). If the cut fails, then read `profiles` only, through a pipe.

```json
{"profiles":[{"sketch":"skH","region":"e93"},{"sketch":"skH","region":"e94"}],
 "extent":"all","symmetric":true,"operation":"cut","targets":["cf1"]}
```
- `operation`: new | join | cut | intersect. `distance` may be an expression of parameters (`"plate_t"`), then it follows them.
- `symmetric:true` = mid-plane (distance = total). `direction:"two"` + `distance2` = two sides.
- Through-all cuts from a sketch on an origin plane: `extent:"all", symmetric:true` cuts both ways — reliable for holes in bent parts.

## Holes, fillets, patterns

- `model_hole`: real hole features (callouts on drawings). On a face without a sketch: `spots:[{face:{body,face}, at:[x,y,z], from:{edges:[e1,e2], d:[d1,d2]}}]` — `from` makes the position follow the edges. Bolt holes: `size:"M6"`, `head:"socket"|"countersunk"`, `counterbore`, `threaded:true` (tapped), else clearance; plain hole: `diameter`.
- `model_fillet` / `model_chamfer`: edges `{body, edge}` with edge keys from `inspect_body` (use `faces:{box:…}` filter to keep the answer small). Fillet outside edges before `model_shell`.
- `model_pattern`: of bodies or of `features` (repeat holes/cuts). kinds rect | circular | path | points.
- `model_mirror`: across "XY"/"XZ"/"YZ", a plane id or a flat face.
- `model_primitive`: quick box/cylinder/cone/... on a plane or face, with `operation`.

## Parameters and edits

- `parameters_set {name, value}` (value may be an expression); use names in feature fields (`"distance":"t"`).
- Change a feature: `edit_applyOps [{op:"updateFeature", id, patch}]` or `timeline_edit {id, patch}`. Check `document_get` for features with state ≠ ok after an edit.
- `timeline_suppress`, `timeline_rollback`, `timeline_delete` (its result lists `broken` features).
- Direct edits on imported/dumb solids: `model_pushPull`, `model_moveFaces`, `model_deleteFace`.

## Verification recipes

- Mass props: `inspect_body {body, summary:true}` → volume, area, bbox, validity. Compare with a hand calc before saying "done".
- Cylinders (holes, bends): `inspect_body {body, edges:false, faces:{surface:"cylinder"}}` → each face's axis, radius, centroid.
- Which face is at a point: `inspect_body {body, faceAt:{point:[x,y,z]}}`.
- Distance between items: `inspect_measure {a, b}`.
- Picture for the user / for yourself: `component_activate {id:"root"}` first (other components are drawn ghosted while one is active), `view_look {look:"studio"}`, `view_camera {position, target, animate:false}` (or `view_iso`), `view_fit`, `view_capture {width:1400, height:1000}`. Cutaway: `analysis_create {plane:"XZ", name}` then capture; hide it with `analysis_update {id, visible:false}`.

## Traps seen in practice

- A tool not yet loaded → "No such tool available". Load the bundle first; the call is not wrong.
- Body id = the id of the feature that created it (e.g. contour flange `cf1` → body `cf1`); face names are `<body>:f<n>`.
- `file_exportVector` of a single face of an unfolded sheet gives that face only (56×50 instead of 96.5×50). For flat patterns use sheet-metal.md routes.
- Feature `state` "ok" is not proof; always check numbers.
- A cut into a body that was already combined (an island joined to a roof) can be refused every time ("The cut came out wrong…") whatever the sizes. Cut each body before the Combine, or pattern the cut bodies and combine last.
- `timeline_rollback {index:-1}` puts the marker at 0 (whole model rolled back). To go to the end pass an index larger than the timeline length.
- A feature added later goes to the end of the timeline: `timeline_move` it to where it belongs.
- Surfaces don't boolean solids: split the solid with the surface (`model_split`). Sketch curves can't trim a face yet.

## Parametric sketches (proven on the diffuser spigot)

1. Parameters: `parameters_set {name, value:"124" | "H_body + flange_t + collar_L", unit:"mm", category, note, compact:true}` (one call per parameter; batch them in one round). Derived values as expressions, not numbers. **Unitless values (K-factor, counts, ratios): pass `unit:""`** — omitted, the unit defaults to mm.
2. Sketch geometry in `edit_applyOps` (lines sharing ends get `coincident` automatically; `sketch_get` → `status.dof`, typically 2 per point).
3. `sketch_addConstraints {sketch, constraints:[…]}`: `horizontal`/`vertical` per line, `collinear` where two lines must stay aligned, then driving dims from the origin: `{type:"distance", a:{e:"origin",p:"c"}, b:{e:<line>,p:"a"}, dir:"horizontal"|"vertical"}` — one x and one y per free point. The reply gives the new constraint ids in order and `dof`; aim for 0.
4. `sketch_dimensionExpression {sketch, id:<k…>, expr:"kr_D/2 - kr_s"}` per dimension (an expression as `value` in addConstraints is not the route).
   Ready-made dof-0 sets (trial 4, each one call):
   - Open L profile (lines e1 [L,0]→[0,0], e2 [0,0]→[0,H]): `horizontal e1`, `vertical e2`, `coincident [{e:e2,p:a},{e:origin,p:c}]`, `length e1`, `length e2`.
   - Two holes symmetric about X: `diameter e1`, `equal e1 e2`, horizontal `distance` origin→each centre, vertical `distance` e2.c→e1.c (pitch), vertical `distance` origin→e1.c (half pitch). `symmetric` needs an axis **line id** in the sketch; `"X"` is refused.
   - Slot drawn as line/arc/line/arc: `horizontal` on **both** lines, `tangent` ×4, `radius` on one arc, horizontal `distance` between arc centres, horizontal + vertical `distance` origin→one centre.
5. Modify existing entities instead of deleting them: the region signature (and the revolve/extrude using it) survives, so downstream features keep working.
6. Moving a shared boundary (e.g. shortening a body): add a parametric cut feature and `timeline_move` it (sketch, then the feature) to just after the body's feature — features added later go to the end of the timeline.
7. Test: change parameters, `document_get` → every `state:"ok"`, `inspect_body` numbers vs hand calc, then restore and save.

## Smooth profiles: splines instead of polylines

Imported DXF polylines give one face per segment (241 faces, 0.7 MB STEP, hatched-looking drawings). Fit splines instead:
- Pick fit points **by curvature**, not evenly: Douglas–Peucker on the dense source curve (tolerance 0.02 mm → ~60–70 points gave max deviation 0.012 mm; evenly spaced 40 points gave 0.17 mm at the tight bends).
- `{kind:"spline", a, b, via:[…]}` in `addSketchEntities`; straight runs stay lines. A spline is fully free (2 DOF per fit point): add `{type:"fix", entity}` for imported/fitted entities to reach dof 0.
- Result on that diffuser body: 8 faces, STEP 62 kB, volume within 0.0015% of the polyline body.
- Check deviation by `file_exportVector {sketches, format:"dxf"}` → compare in Python to the source points. **The exported DXF is shifted so its bbox min is (0,0)**; re-offset before comparing.
- Replacing a profile (another variant) with `updateSketchEntity` keeps the region signature and the revolve after it. First remove the `fix` constraints from the entities you replace (else the spline ends stay at the old points), then `fix` again (dof 0).
- `updateSketchEntity {kind:"spline"}` on a line does **not** change its kind (it stays a line with via points glued on): delete the line and add a spline.
- `tangent` takes the line's direction: a spline tangent to a line drawn upwards may leave with a hook. Fix it with `updateSketchEntity {tb:[0,-1]}` (or `ta`) on the spline end, then check the curve.
- A spline through CFD points: G1 to the neighbouring lines (`tangent`), horizontal tangent on the axis via a construction line; deviation from every source point ≤ 0.005 mm was reached with DP 0.005 mm.
