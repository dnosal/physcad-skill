---
name: physcad
description: Operate PhysCAD (3D CAD, physcad.io, v0.9.35) through its MCP server `physcad` or headless — modeling parts, sheet metal, sketches, splines, importing DXF/DWG/STEP/Fusion/FreeCAD files, assemblies and joints, drawings (PDF/DXF/DWG), exports (STEP/STL/3MF, slicer), BOM, materials, FEA, CAM (incl. 4th axis), rendering, animation, Labs features and writing .physcadplugin plugins. Use whenever the user asks to design, model, change, inspect, draw, export, render, simulate or machine anything in PhysCAD or in "the CAD", asks what PhysCAD can do, builds a part from a 2D drawing, wants a flat pattern or laser DXF, or mentions mcp__physcad__ tools. Load before the first physcad tool call.
---

# PhysCAD

Speak in engineering terms (SolidWorks/Onshape vocabulary) and answer in the user's language.

The MCP server `physcad` (HTTP, 127.0.0.1:47173/mcp) exposes ~615 tools, all deferred. Load only what the task needs, in **one** ToolSearch call per stage, using the bundles in [references/tool-map.md](references/tool-map.md). Never search by keyword ("physcad", "flat pattern"): it returns 20 random tools and costs a turn.

## Before the first call

1. If the server does not answer: PhysCAD must be running with Preferences → AI → MCP server on (or `PhysCAD --headless`); the MCP server needs a licensed machine. Ask the user; do not change settings yourself.
   - **No `mcp__physcad__*` tools in this session** (ToolSearch "No matching deferred tools") but the server answers (`curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:47173/mcp` → 405): the server was registered after the session started. Call the same tools over HTTP with `scripts/pc.py` (same names and arguments; `@file.json` for long args). Don't stop the task for this.
   - **Headless** (background work, batch exports, a second instance beside the user's window): `/Applications/PhysCAD.app/Contents/MacOS/PhysCAD --headless --mcp-port 47174 --allow-folder "<dir>" [--allow-folder …] &` (run in background). Same 615 tools + `app_quit`; renders `view_capture` too. **Without `--allow-folder` every file access is refused** (no one to approve). Flags and headless traps: [cli-labs.md](references/cli-labs.md). Talk to it with `PC_URL=http://127.0.0.1:47174/mcp scripts/pc.py …` (native MCP tools only reach the registered port). Stop with `app_quit` — it does not save. Use it for what-if parameter runs on a copy of the user's file without touching their window, and for whole builds the user doesn't need to watch (benchmark trial 4: 16 turns vs ~31 native).
   - **Chain calls in one Bash turn** (pc.py or headless): `pc.py A '{…}' B '{…}' C '{…}'` runs them in order — put every call whose arguments you already know (all `parameters_set`, constraints after you have the entity ids, cut + `inspect_body`, rename + save + export) into one invocation. This, not tool loading, is what cuts turns. pc.py does not stop on an error: read every `## … ERROR` line.
   - Every tool answers "Unknown tool … window may still be loading" (tools/list is empty): PhysCAD has no window open. `open -a PhysCAD`, wait ~5 s, retry.
2. First PhysCAD write to a new folder triggers an approval dialog **in PhysCAD's window** (folders the AI may use: Preferences → AI). Tell the user to approve it; do not retry in a loop or probe other paths.
3. Pick the reference file for the task and read it before acting:

| Task | Read |
|---|---|
| Any modeling (parts, sketches, holes, patterns, parameters, edits) | [modeling.md](references/modeling.md) |
| Sheet metal (contour flange, flange, convert, unfold, flat pattern) | [sheet-metal.md](references/sheet-metal.md) — a sheet part from a drawing needs only this file (its last section is the whole recipe) |
| Building from a 2D drawing (DXF/DWG/PDF/image) or opening STEP/f3d/FCStd | [import.md](references/import.md) |
| Drawings, PDF/DXF/DWG, STEP/STL export, laser DXF | [drawings-export.md](references/drawings-export.md) |
| Assemblies, joints, BOM, materials, FEA, CAM (operations, 4th axis, post) | [assembly-analysis-cam.md](references/assembly-analysis-cam.md) |
| Rendering, screenshots, animation, build animation, video | [render-animate.md](references/render-animate.md) |
| Writing a `.physcadplugin` (manifest, `physcad.*` API, dev loop over MCP) | [plugin-dev.md](references/plugin-dev.md) |
| Headless/CLI flags, licence and folders, **Labs** (what needs which toggle) | [cli-labs.md](references/cli-labs.md) |
| "Can PhysCAD do X?", features, formats, UI shortcuts | [features.md](references/features.md) |

## Working loop

1. **Plan in numbers first**: parameters, expected volume / bbox after each stage, which plane each sketch sits on and its axes (XY: x→X, y→Y; XZ: x→X, y→Z, normal −Y; YZ: x→Y, y→Z, normal +X).
2. `document_get` to see what exists (components, timeline, bodies). Work in the document the user has open unless asked for a new one (`document_new {name}`). A new document already holds an empty "Component 1" (c0) and `component_create` nests the new component under the **active** one: for assemblies pass `parent:"root"` to every `component_create`, then delete c0 (`component_delete {id:"c0", contents:"keep"}`).
3. Build in few calls: `edit_applyOps` (many sketches + features, one undo step, `$0`/`$1` refer to earlier results) and `model_extrude` / `model_hole` with region signatures. With native tools, send independent calls (several `parameters_set`, several `feature_rename`) in parallel in one message.
4. **Verify after every stage** with `inspect_body {body, summary:true}` (volume, area, bbox) against your numbers. `ok`/`state:"ok"` alone proves nothing: a cut with unchanged volume missed; a join that adds a body didn't touch. For hole positions and radii use `inspect_body {faces:{surface:"cylinder"}, edges:false}`.
5. Show the user: `view_fit` + `view_capture` when the shape matters.
6. Save: `document_save {path}` (`.physcad`), then exports.

## Parametric by default

Every model the user will iterate must be driven by named parameters — see modeling.md "Parametric sketches". Sizes go into `parameters_set` (with `category` and `note`), sketches are fully constrained (status `dof: 0`), dimensions follow parameters via `sketch_dimensionExpression`, feature fields via expressions. Imported/fitted geometry gets `fix` constraints. Prove it: change 2–3 parameters, check every feature stays `ok` and the numbers move as computed, then restore.

## Hard rules

- **Never invent missing data** (thickness, K-factor, material, tolerances, hole standard). Read it from the drawing (scripts/dxf_info.py), the user's words or the model; if absent, ask. A guessed K gave a wrong flat pattern in our benchmark.
- **All geometry comes from PhysCAD.** Never write STEP/DXF/physcad content by hand. Post-processing of a PhysCAD-exported file by a script in `scripts/` is fine (it is deterministic and logged).
- `tool_*` tools are **interactive** (they wait for the person's clicks). Use the matching `model_*`, `sketch_*` tool or an `edit_applyOps` feature instead; a `tool_*` description often names the agent route ("Agents: add a contourFlange feature ...").
- `analysis_condition_add` and some picks start a click-in-the-view step: tell the user what to click, then continue.
- Fix, don't rebuild: change features with `edit_applyOps updateFeature {id, patch}` or `timeline_edit`; parameters with `parameters_set`. Use `edit_undo` for a bad step.
- Name every feature and sketch (`name` in addFeature) in the user's language; the user reads the timeline. Tools like `model_revolve`/`model_extrude`/`file_import` give default names ("Revolve 1", "Sketch 3", "Body 2"): rename at the end with `feature_rename {id, name}` and `body_update {body, props:{name}}`.
- Gaps of PhysCAD (hand off to another CAD via STEP, or tell the user): no native DWG export (use ODA, see drawings-export), no configurations, no weldment profiles/cut lists, no interference report, weaker surfacing. Don't promise cloud collaboration or generative design (not documented).
- Units in every MCP, CLI and plugin argument: **mm and degrees**, whatever the document's display units (inches × 25.4). Each MCP call is one undo step.
- **Labs** features (Fusion/FreeCAD open, STEP hole recognition, 4th axis, convert to sheet metal, third-party plugins…) are off until the user turns them on in Preferences → Labs; the list changes almost every release. Check (`app_getPreferences`) or ask before relying on one; never toggle it yourself. Table: cli-labs.md.

## Python helpers

Use a Python with `ezdxf` (and `build123d` for step_props.py), e.g. a venv: `pip install ezdxf build123d`. `pc.py` needs only plain python3. Scripts in this skill's `scripts/`:

- `dxf_info.py FILE.dxf|.dwg` — layers, texts/MTEXT, dimension values, bbox. Run **before** importing any drawing (PhysCAD's import drops text).
- `step_props.py FILE.step [--expect volume=… area=… bbox=a,b,c] [--mesh 0.005]` — independent check of an exported STEP (OCC). Volume from a fine triangulation, also prints the adaptive integration: on revolved splines the integration was off by up to 0.34% and build123d's default `.volume` by 1.9%. The judge can be wrong too: explain every mismatch. Takes ~20 s on a spline body.
- `laser_dxf.py IN.dxf OUT.dxf [options]` — laser-ready DXF from a PhysCAD flat pattern (rare; see drawings-export.md).
- `pc.py TOOL 'JSON' …` — HTTP fallback client (plain python3), see "Before the first call". Large results (sketch_get of an imported profile, document_get) → pipe into a small python snippet that extracts what you need (region signature, ids) and writes the next call's args to a JSON file; don't print them.

## Reporting

End with: what was built (features), key numbers checked (volume, bbox, hole positions), files written with full paths, and any assumption or value the user still has to confirm.
