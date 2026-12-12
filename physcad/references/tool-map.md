# PhysCAD tool map

All tools are `mcp__physcad__<name>`. Load a bundle with one call:
`ToolSearch {"query": "select:mcp__physcad__a,mcp__physcad__b,..."}`. Add single tools to the same call when you know you will need them.

## Bundles (load per stage)

**core** (every session):
`document_get, document_new, document_save, edit_applyOps, sketch_get, model_extrude, inspect_body, view_fit, view_capture, edit_undo`

**modeling** (solids beyond extrude):
`model_hole, model_fillet, model_chamfer, model_shell, model_revolve, model_pattern, model_mirror, model_primitive, model_boolean, model_move, parameters_set, parameters_list, timeline_edit, timeline_delete`

**sheet**: `sheet_flatPattern, sheet_unfold` (features themselves go through `edit_applyOps`)

**import**: `file_import, document_open, document_addToFile, sketch_vectorReport, sketch_cleanUp, sketch_image, sketch_imageSetScale`

**drawing**: `drawing_create, drawing_update, drawing_export, drawing_list, drawing_svg, drawing_addDimension, drawing_addNote, drawing_addSectionView, drawing_addDetailView, drawing_setTolerance, drawing_titleBlock, drawing_exit`

**gdt** (add when asked): `drawing_addDatum, drawing_addFeatureControlFrame, drawing_addSurfaceFinish, drawing_addWeldSymbol, drawing_setBasic, drawing_addCenterline, drawing_addBalloon, drawing_partsList`

**export**: `file_export, file_exportVector, bom_export, parameters_export`

**assembly**: `component_create, component_fromBodies, component_activate, model_joint, joint_drive, body_ground, component_ground, assembly_rigidGroup, inspect_component, bom_get, part_set, material_list, material_set`

**analysis (FEA)**: `material_list, material_set, analysis_study_new, analysis_condition_add, analysis_studies, analysis_run, analysis_exit`

**cam**: `cam_enter, cam_machines, cam_machine_set, cam_setup_new, cam_setup_update, cam_tools_list, cam_op_fields, cam_op_list, cam_simulate_check, cam_post, cam_exit` plus the `cam_op_<kind>` you need (face, adaptive, pocket, contour, drill, bore, chamfer, slot, thread, parallel, waterline, scallop, finish, rough3d, deburr3d, vcarve...).

**inspect extra**: `inspect_measure, inspect_centerOfMass, inspect_edgePoints, model_featureFaces, sketch_regionAt`

**selection** (when the user says "this"/"the selected"): `selection_get, selection_set`

**render** (only when asked): `view_look, view_capture, render_start, render_status, render_save, render_loadEnvironment, render_exit`

**animation**: `anim_enter, anim_build, anim_key, anim_joint, anim_play, anim_export, anim_exit`

**plugins** (writing a .physcadplugin): `plugins_list, plugins_devLoad, plugins_reload, plugins_run`

**app** (read-only unless asked): `app_getPreferences` (Labs state, AI folders)

## Families (what exists, for orientation)

| Prefix | Count | Use |
|---|---|---|
| `sketch_*` | 70 | sketch entities, constraints, dims, trim/offset/patterns, image tracing, vector clean-up |
| `model_*` | 43 | features: extrude, revolve, loft, sweep, rib, shell, fillet, hole, thread, pattern, mirror, split, gear, pulley, coil, push/pull, joints |
| `drawing_*` | 45 | sheets, views, dimensions, GD&T, notes, title block, export |
| `cam_*` | 105 | CAM workspace, setups, tools, operations, simulation, post, vise, soft jaws |
| `tool_*` | 90 | **interactive** GUI tools — avoid; use model_/sketch_/applyOps |
| `view_*`, `anim_*`, `render_*`, `decal_*`, `shot_*`, `appearance_*` | ~80 | camera, animation, rendering — only when asked |
| `timeline_*` | 15 | edit/suppress/reorder/rollback/group features |
| `document_*`, `file_*` | 34 | open/save/import/export, linked parts, autosaves |
| `analysis_*` | 13 | FEA studies (structural, thermal) and section analyses |
| `component_*`, `body_*`, `joint_*`, `assembly_*`, `align_*` | ~30 | assembly structure and motion |
| `inspect_*`, `measure_*`, `bom_*`, `material*`, `parameters_*` | ~30 | properties, BOM, materials, parameters |
| `app_*` | 9 | preferences, version, updates — do not change settings unasked |

If a needed action is not in a bundle: dump the tool list once (`pc.py` against `tools/list`, saved to a JSON file) and grep it (names + descriptions) with Bash instead of keyword ToolSearch.
