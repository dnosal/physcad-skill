# What PhysCAD can do (feature catalog, 0.9.35)

For "can PhysCAD do X?" questions and for picking a route. How to drive each through MCP is in modeling.md, sheet-metal.md, import.md, drawings-export.md, assembly-analysis-cam.md. Items marked *(docs)* come from physcad.io and are not yet tried here.

## Sketching

- Sketch on origin planes, construction planes, flat faces; on cylinders wrapped or projected; other curved faces (Labs, *docs*).
- 3D Spline tool in sketching *(docs; where it lives: check)*; linked 3D sketches import as one 3D sketch.
- Import SVG, DXF (text/binary), DWG into sketches; Clean Up Vectors (`sketch_cleanUp`) fixes gaps and duplicates.
- Offsets: typed offsets go outside; open paths auto-trim consumed ends. Sketch patterns: click picks the whole pattern, Ctrl/Cmd-click one copy.

## Solids, direct edits, surfaces

- Primitives: box, cylinder, sphere, cone, torus, pyramid, prism, polyhedron.
- Extrude, Revolve, Sweep, Loft, Coil, Rib, Shell (open/closed, in/out), Draft (two-sided, hinged; on imported parts too), Mirror, booleans, Split Body.
- Direct (work on imported STEP): Delete Face (defeature and heal), Move Face, Push/Pull.
- Holes: simple, counterbored, countersunk, tapped; **Add bolts** seats matching bolts in each counterbore *(docs)*. Threads cosmetic or modeled, with 3D-print fit allowance; Nubs.
- Patterns: linear, circular, path, **at points** (copies at every point of a path, per-point toggles, land face).
- Surfaces: extrude/revolve/sweep/loft of open curves, Patch, Combine (sew). Limits: a surface can't boolean a solid directly (use Split Body); sketch curves can't split or trim a face yet. Surfacing is weaker than SolidWorks/Onshape.
- Mesh to solid: `body_convertMesh` rebuilds STL/OBJ/3MF as planes, cylinders, cones, spheres, fillets.

## Built-in plugins

McMaster-Carr (catalog panel, the person picks), Gridfinity (bins, baseplates), Gears & Pulleys (spur, helical, spiral bevel, worm and wheel; pulleys with animated belts; keyways to DIN 6885: `model_gear`, `model_pulley`), Material Editor, Ask AI box (one request = one undo step).

## Import and export

- Open/import: `.physcad`, STEP (names, colours, materials), BREP, STL, OBJ, 3MF (Bambu, MakerWorld), glTF/GLB, `.blend`; Fusion `.f3d/.f3z` and FreeCAD `.FCStd` with their Labs.
- 3D export: STEP, STL, 3MF, OBJ, FBX, GLB, DAE; warns on unsound bodies. Send to Slicer (`file_sendToSlicer`: Bambu Studio, OrcaSlicer, Elegoo, QIDI; others get a 3MF).
- 2D: faces/sketches → DXF/SVG (`file_exportVector`); drawings → PDF, SVG, DXF (`drawing_export`, used in practice); flat patterns → DXF via a drawing.
- Not available: DWG export (convert DXF with ODA), configurations, weldment profiles/cut lists, interference report.

## Sheet metal, assemblies, drawings, analysis, CAM

- Sheet metal: one rule per part (thickness, bend radius, K-factor by material, corner relief gap/square/round/rip/auto miter, bend relief); contour flange, flange (fixed length or up to; Fold location), hem *(docs, interactive only — no MCP tool)*, unfold/refold, flat pattern. DIN 6935 bend allowance: not found in docs or tools — use K or the shop's table.
- Assemblies in the same document: components, linked files (`document_addToFile`, timeline sync), joints with limits, motion links (gear ratio, screw lead), Capture Position, rigid groups, belts.
- Drawings: ANSI/ISO views, sections, details, auto dimensions (basic/thorough), hole callouts, GD&T frames and datums, surface finish, weld symbols, balloons, parts list, title blocks.
- Analysis: structural and thermal FEA (preview mesh then automatic refinement, custom mesh size), section analysis, mass and centre of mass.
- CAM: see assembly-analysis-cam.md for the operation list.

## UI (when the user asks about the app itself)

- Command palette Ctrl/Cmd+K; radial menu W or right-drag. Views: F frame, Shift+F fit all, 1–6 ortho, 7/0 home, 5 persp/ortho, K lock to sketch.
- Key presets (Fusion 360, Onshape, SolidWorks, Blender, Creo, NX) and mouse styles (incl. SolidWorks, Onshape); 3Dconnexion SpaceMouse and OpenAxis devices.
- Undo: every MCP call, Ask AI request or plugin command is one undo step. Timeline: roll back the marker for upstream edits (going back is instant); lock finished features.
