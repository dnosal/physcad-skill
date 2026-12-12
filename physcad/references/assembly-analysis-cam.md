# Assemblies, BOM, materials, FEA, CAM

## Assembly structure

- One document can hold the whole assembly: components (`component_create {name, parent?}` makes it active; new features go into the active one), `component_fromBodies`, `body_moveToComponent`.
- External parts: `document_addToFile {path, how:"linked"|"cloned"}` (stays synced with its file: `document_checkLinks`, `document_syncLinked`).
- Purchased hardware: `file_mcmaster` opens McMaster-Carr in a panel (the person picks). For standard bolts prefer modeled/cosmetic threads with `model_thread` / `model_hole`.

## Joints (Fusion-style)

- `model_joint {kind, a:{body, face?, edge?, at}, b:{…}, offset?, turn?, flip?, limits?}`; kinds rigid, revolute, slider, cylindrical, screw, pinSlot, planar, ball. `at`: "face" | "center" (circular edge) | "mid" | "start" | "end" | "origin". Face names/edge keys from `inspect_body`.
- Component 1 (on `a`) moves to `b`. Ground the base first: `component_ground` / `body_ground`.
- `model_constrain` for mate-like constraints (face to face with gap/angle); `assembly_rigidGroup` to weld parts together for motion.
- `joint_drive {id, motion:{r|t|…}}` to pose; `model_motionLink` couples joints at a fixed ratio (gear ratio, a ball screw's lead).
- Capture Position records moved components on the timeline before joints or later features. Belts on pulleys animate.
- Components in one document: `component_create {name, parent:"root"}` for each part (see SKILL.md about c0). Parts modeled in place (absolute coordinates) need no joints; ground the base.
- No interference report: `inspect_measure {a:{body}, b:{body}}` → `distance` (0 = touching or overlapping; >0 = clear). To tell touching from overlapping: `model_boolean {operation:"intersect", target, tools, keepTools:true}` — on no overlap it answers state "warning" and **removes the target body**, so always `edit_undo` right after and check the body is back.
- Materials: the library has generic metals/plastics (no galvanized steel, no specific PETG grades); don't assign one the user hasn't chosen.

## Materials, part data, BOM

- `material_list` → ids with density, E, ν, yield; `material_set {bodies|component, material}`; custom: `material_add`.
- `part_set` for part number, description, kind (made | purchased | phantom | excluded).
- `bom_get {mode:"structured"|"flat"}`; `bom_export {path, format:"csv"|"xlsx", mode}`; `inspect_component` for mass/COG of a subassembly.

## FEA (structural, thermal)

Workflow (the user is an engineer: report units, mesh assumptions and limits):
1. Materials on every body (`material_set`) — FEA needs E, ν; never assume steel grade, ask.
2. `analysis_study_new {kind:"fea"|"thermal", bodies}`.
3. `analysis_condition_add {kind}` — kinds fixed, hold, force, pressure, gravity, bolt (structural); temp, heat, conv, rad (thermal). It **starts a face pick in the view**: tell the user exactly which faces to click and the value to type, wait for them; gravity needs no pick.
4. `analysis_run` → result in the view; `analysis_studies` for the stored conditions/results; `view_capture` for the plot.
5. Sanity-check against a hand calc (beam formula, σ = F/A, δ = FL³/3EI) before quoting numbers; state safety factor vs yield.
6. `analysis_exit`.

Meshing runs in the background: a fast preview mesh first, then automatic refinement, or a custom mesh size (mm). Judge the preview, then refine for the numbers you quote (converge: two mesh sizes, result changes < ~5%). Heavy models: suppress cosmetic features (logos, small fillets, modeled threads) or `model_deleteFace` on a copy before meshing.
Unknown yet: export of numeric results; if the user needs a report, capture images and write the numbers from the result.

## CAM

PhysCAD has a full CAM workspace (105 tools). Only on request.
1. `cam_enter`; machine: `cam_machines`, `cam_machine_set`.
2. Setup: `cam_setup_new` (stock, WCS, vise `cam_vise_add`), `cam_setup_update`.
3. Tools: `cam_tools_list`, `cam_toolLibrary`, `cam_tools_add`.
4. Operations: `cam_op_fields {kind}` shows the fields; then `cam_op_face|adaptive|pocket|contour|drill|bore|chamfer|slot|thread|parallel|waterline|scallop|…`.
5. `cam_simulate_check` (collisions, gouges), then `cam_post` (post processor from `cam_userPosts`/settings) to a path.
Never send code to a machine; the user runs it. State feeds/speeds assumptions.

Operations in the user guide: **2D** Face (Extension grows the faced area), Contour (tabs), Pocket, Adaptive Clearing (Adaptive Flow, the default adaptive strategy), Chamfer, Path, V-Carve, 3D Deburr · **Holes** Drill (peck, chip-break), Bore (also round a boss), Thread (tap R/L, rigid/floating, or thread mill), ream · **3D** 3D Adaptive (Adaptive Flow 3D: a level for every flat floor), Parallel, Scallop, Waterline, Steep & Shallow, Pencil, 3D Radial (0.9.35) · **Probe Stock** (also angle probing, 0.9.34). Rest machining from earlier setups. Plasma/laser toolpaths with cut charts; a sheet part can be machined as its flat pattern. Fusion 360 tool libraries: *Import tool library*. Toolpaths copy/paste between documents (`cam_op_paste`).

- **4th axis (Labs):** `cam_setup_rotary` — A about X (or B about Y), bar in a 3-jaw chuck, X0 at the free end; `patch.rotary.mode` one | auto (each toolpath turns to its own angle); simultaneous rotary moves post with inverse-time feed `G93`.
- **Simulation gate before posting:** gouges, rapids into material (moves clear all setup bodies and the stock), flute length, vise/fixture/chuck collisions — one pass after all related operations, re-simulate only edited toolpaths.
- **Post:** built-in posts are editable (incl. MAX Computer KOSY); custom posts and machines. `cam_post {path}` writes only to a folder the AI may use and answers with path, line count, warnings; `text:true` returns code up to 4000 lines (pages with `offset`/`limit`).
