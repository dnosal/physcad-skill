# CLI, headless and Labs (PhysCAD 0.9.35)

## Command line

macOS binary: `/Applications/PhysCAD.app/Contents/MacOS/PhysCAD`.

| Flag | Purpose |
|---|---|
| `--headless` | No window; starts the MCP server at once and prints its URL. Same tools as the app + `app_quit`; `view_capture` works. |
| `--mcp-port N` | MCP port (default 47173; moves up if taken). Use 47174+ beside the user's window. |
| `--allow-folder DIR` (repeatable) | Folders the headless instance may read/write. **Without it every file access is refused** (no one to approve). Verified 2026-12-09. |
| `--open FILE.physcad` | Open a document at launch (GUI and headless). From the docs; we open with `document_open` instead. |
| `update`, `--version`, `--help` | Update within the 1-year update window (the installed version stays perpetual), version, flags. From the docs. |

- Stop with `app_quit` (does not save) or SIGINT/SIGTERM.
- Measured: open, change a parameter, export STEP of 4 bodies, capture = 14 s.
- Linux: glibc 2.31+, headless needs no display (Xvfb also works). Windows 10+ 64-bit, macOS 13+.
- Headless trap: `drawing_export` right after `document_open` gives a PDF with empty views (title block only). Do `drawing_enter {id}`, wait a few seconds, check that `drawing_svg` has view paths, then export.

Use headless for: what-if parameter runs on a copy, variant families, batch exports (STEP/3MF/STL/DXF/PDF/SVG), whole builds the user doesn't need to watch.

## Licence, folders, preferences

- The MCP server (Preferences → AI) needs a licensed machine.
- File access goes only to the folders the AI may use (Preferences → AI). The first write to a new folder opens an approval dialog **in PhysCAD's window**; ask the user to approve it, don't probe other paths.
- `app_getPreferences` reads preferences. `app_setPreference` cannot change the MCP server, its port, AI folders, slicer, plugins, Labs or bindings — only the person can, in Preferences. Don't change any setting unasked.

## Labs (Preferences → Labs, off by default)

The list changes nearly every release: check `app_getPreferences` or ask the user before relying on one. The tool descriptions of 0.9.34 name these:

| Labs item | Tools that need it |
|---|---|
| Open Fusion files (`.f3d`, `.f3z`) | `document_open`, `document_addToFile`, `f3d_inspect` |
| FreeCAD files (`.FCStd`) | `document_open`, `file_import` |
| Recognize holes in STEP files | `file_importStep {holes:true}` |
| 4th axis machining | `cam_setup_rotary`, `cam_setup_nextSide` |
| Convert to sheet metal | `tool_sheetConvert` / `sheetConvert` feature |
| Third-party plugins | `.physcadplugin`, `plugins_*` (see plugin-dev.md) |
| Draw speed test for big assemblies | `view_drawSpeedTest` |
| Fast cut preview, Sketch on curved faces | from release notes / user guide |

Graduated (always on): Adaptive Flow (0.9.28); Move Face, Structural/Thermal Analysis, SDF stock display (0.9.32). Since 0.9.32 the native modeling kernel is the default (WebAssembly fallback).

Not documented anywhere we found: cloud collaboration, generative design. Don't promise them.
