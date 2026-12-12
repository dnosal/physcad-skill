# PhysCAD skill for Claude Code

A [Claude Code](https://claude.com/claude-code) skill that teaches an AI agent to drive [PhysCAD](https://physcad.io) (v0.9.35) through its MCP server or a headless instance: parts, sheet metal, drawings and exports, assemblies, FEA, CAM, rendering and plugins.

## Install

```bash
git clone https://github.com/dnosal/physcad-skill.git
cp -R physcad-skill/physcad ~/.claude/skills/
```

Requirements: PhysCAD with Preferences → AI → MCP server on (licensed machine), and the server registered in Claude Code:

```bash
claude mcp add --transport http physcad http://127.0.0.1:47173/mcp
```

The helper scripts need Python with `ezdxf` (and `build123d` for `step_props.py`): `pip install ezdxf build123d`. `pc.py` runs on plain python3.

## Summary

We built and tested a **Claude Code skill (`physcad`)** that teaches an AI agent how to drive PhysCAD (v0.9.35) through its MCP server or a headless instance. On a benchmark sheet-metal part built from a 2D drawing, the skill cut the agent's **weighted token cost by ~38%** and the **number of model turns by ~48%** compared with the same agent using PhysCAD's MCP tools without guidance. The results stayed exact, and the model came out **fully parametric**, which it did not without the skill.



## The problem it solves

PhysCAD's MCP server exposes **615 tools** (~498k characters of JSON schema, ≈124k tokens). An agent without guidance:

- spends turns **searching for tools** by keyword and loading the wrong ones;
- makes **one call per turn**, and each turn re-reads the whole growing context;
- **imports the DXF/DWG** to sketch from it, which drops TEXT/MTEXT, so values written in the drawing notes (thickness, bend radius, K-factor) become invisible. In one trial the agent assumed K = 0.5 instead of 0.44 and produced a wrong flat pattern;
- builds **unconstrained, non-parametric** sketches.

## What the skill adds

| Area | What it gives the agent |
|---|---|
| **Tool bundles** (`references/tool-map.md`) | Ready `ToolSearch select:` lists per stage (sketch, sheet metal, drawing, export…), so the agent loads only what it needs in one call, with no keyword searches |
| **Working loop** | Plan in numbers first (parameters, expected volume and bbox), build in few calls (`edit_applyOps`, multi-region `model_extrude`), send independent calls in parallel, verify each stage with `inspect_body` instead of trusting `state: "ok"` |
| **Parametric by default** | Named parameters, sketches constrained to dof 0, a parameter-change check before export |
| **Drawing import done right** | `dxf_info.py` reads the notes and dimension texts (ezdxf) before modeling, so K-factor and thickness come from the drawing, not from a guess |
| **Sheet-metal recipe** | Contour flange → holes and slot → flat pattern via the drawing module → DXF at 1:1 |
| **Headless + chained calls** | How to run `PhysCAD --headless --mcp-port … --allow-folder …`, and `pc.py`, which chains many MCP calls in one shell turn over HTTP |
| **Verification scripts** | `step_props.py` (volume, area, bbox of an exported STEP), `laser_dxf.py` (closed outer and inner contours, laser-ready DXF) |
| **Reference notes** | Modeling, sheet metal, import, drawings and export, assemblies and FEA and CAM, rendering and animation, plugin development, CLI and Labs, a feature overview |
| **Known traps** | Folder approval dialog, empty `tools/list` with no window open, DXF text loss, missing DWG export (use DXF and convert), units always in mm |

Size: `SKILL.md` (70 lines) + 10 reference files (~585 lines) + 4 Python scripts. The agent loads only `SKILL.md` and the one reference file the task needs.

## Experiment (simplified)

**Task:** from a 2D drawing (DWG/DXF, 3 views with dimensions) build a sheet-metal L-bracket: t = 2 mm, inner R = 2, K = 0.44, 60 × 50 × 40, two Ø6.6 holes and one 20 × 6.6 slot. Export a STEP file and a flat-pattern DXF, and report the flat size.

**Procedure:**

1. A fresh Claude Code session; only the PhysCAD MCP server enabled; an empty document.
2. The same prompt every time. The reference part (build123d) is hidden from the agent.
3. Automated check: STEP volume and area against the reference (V = 9 289.09 mm³), and the flat pattern against 96.524 × 50 mm (±0.1) with 2 holes, the slot and the bend line.
4. Tokens summed from the session transcript (`.jsonl`).

**Metric:** weighted cost in "input-token units" = cache write × 1.25 + cache read × 0.1 + output × 5 (API price ratios).

## Results: token use

| Run | Setup | Model turns | Cache write | Cache read | Output | **Weighted cost** | STEP | Flat pattern | Parametric |
|---|---|---|---|---|---|---|---|---|---|
| P2 | PhysCAD MCP, no skill | 30 | 101 649 | 3 886 627 | 9 002 | ~561k | PASS | PASS (96.524 × 50)¹ | no |
| P3 | PhysCAD MCP, no skill | 32 | 99 223 | 4 017 345 | 10 188 | ~577k | PASS | **FAIL** (96.712 × 50, K guessed as 0.5) | no |
| **P6** | **PhysCAD MCP + `physcad` skill, clean session** | **16** | 94 905 | 1 772 887 | 10 889 | **~350k** | PASS | PASS (96.524 × 50) | **yes** (dof 0) |

¹ Correct only because the agent happened to assume the typical K = 0.44; the value was not read from the drawing.

| | Without skill (P2–P3 average) | With skill (P6) | Change |
|---|---|---|---|
| Model turns | 31 | 16 | **−48%** |
| Cache read (context re-read) | ~3.95M | ~1.77M | **−55%** |
| Weighted cost | ~569k | ~350k | **−38%** |
| Correct flat pattern | 1 of 2 (by luck) | 1 of 1 (K from the drawing) | |
| Parametric model | no | yes | |

For scale: a much smaller CAD MCP server (8 tools, compact output) averaged ~362k on the same task over 3 runs. **With the skill, PhysCAD's 615-tool server costs the same as that server (0.97×)**, where without it the cost was 1.57×.

Most of the saving comes from **fewer turns**, not smaller tool schemas: the agent stops searching, batches independent calls, and verifies in the same turn it builds.

### Caveats

- One part type (a simple sheet-metal bracket); assemblies, drawings with GD&T and complex fillets were not benchmarked.
- One clean run with the skill (P6). Two earlier runs with the skill confirm the range: P4 (headless and `pc.py`) ~379k with 16 turns; P5 (native MCP, warm start) ~403k with 12 turns.
- P1 (no skill) is excluded: a folder-approval pause and a manual re-do made it not comparable (~653k with it).

## License

MIT, see [LICENSE](LICENSE).
