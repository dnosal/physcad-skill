#!/usr/bin/env python3
"""Make a laser-ready DXF from a PhysCAD flat-pattern / face export.

Usage:
  laser_dxf.py IN.dxf OUT.dxf --thickness T [--bends keep|drop] [--marking keep|drop]
               [--tol 0.01] [--png OUT.png] [--cut-layers L1,L2] [--allow-open]

- Cut geometry = LINE/ARC/CIRCLE/LWPOLYLINE/POLYLINE/SPLINE/ELLIPSE on cut layers
  (default: every layer that is not a known non-cut layer: TANGENT, HIDDEN, CENTER, BEND*,
  DIM*, THREAD, SHEET, BORDER, TITLE, NOTES, CONSTRUCTION, HATCH, DEFPOINTS).
- Segments are joined into closed LWPOLYLINEs (arcs kept as bulges, splines flattened to tol).
  Largest contour -> CUT_OUTER, the rest -> CUT_INNER.
- Bend lines (BEND_CENTER if present, else BEND) -> layer BEND, or dropped.
- Bend notes / texts -> layer MARKING, or dropped (default drop).
- Part moved so its bbox min is (0,0). Written as R2000, $INSUNITS = mm.
Exit code 2 if an open contour remains (unless --allow-open). Run with the .venv python.
"""
import argparse
import math
import sys

import ezdxf
from ezdxf import bbox
from ezdxf.math import Vec2, bulge_to_arc

NONCUT = ("TANGENT", "HIDDEN", "CENTER", "BEND", "DIM", "THREAD", "SHEET", "BORDER", "TITLE",
          "NOTE", "CONSTRUCTION", "HATCH", "DEFPOINTS", "MARK")
CURVES = {"LINE", "ARC", "CIRCLE", "LWPOLYLINE", "POLYLINE", "SPLINE", "ELLIPSE"}


def is_cut_layer(layer, cut_layers):
    if cut_layers:
        return layer.upper() in cut_layers
    return not any(layer.upper().startswith(p) for p in NONCUT)


def segments(e, tol):
    """Return list of (start Vec2, end Vec2, bulge) pieces, or ('circle', c, r)."""
    t = e.dxftype()
    if t == "LINE":
        return [(Vec2(e.dxf.start), Vec2(e.dxf.end), 0.0)]
    if t == "ARC":
        sa, ea = math.radians(e.dxf.start_angle), math.radians(e.dxf.end_angle)
        sweep = (ea - sa) % (2 * math.pi) or 2 * math.pi
        c, r = Vec2(e.dxf.center), e.dxf.radius
        s = c + Vec2.from_angle(sa, r)
        en = c + Vec2.from_angle(ea, r)
        return [(s, en, math.tan(sweep / 4))]
    if t == "CIRCLE":
        return [("circle", Vec2(e.dxf.center), e.dxf.radius)]
    if t == "LWPOLYLINE":
        pts = list(e.get_points("xyb"))
        out = []
        n = len(pts) if e.closed else len(pts) - 1
        for i in range(n):
            a, b = pts[i], pts[(i + 1) % len(pts)]
            out.append((Vec2(a[0], a[1]), Vec2(b[0], b[1]), a[2]))
        return out
    # POLYLINE, SPLINE, ELLIPSE: flatten
    if t == "POLYLINE":
        pts = [Vec2(v.dxf.location) for v in e.vertices]
        if e.is_closed:
            pts.append(pts[0])
    else:
        pts = [Vec2(p) for p in e.flattening(tol)]
    return [(pts[i], pts[i + 1], 0.0) for i in range(len(pts) - 1)]


def chain(pieces, tol):
    """Greedy join of pieces into chains. Returns (closed_chains, open_chains)."""
    pieces = [p for p in pieces if not p[0].isclose(p[1], abs_tol=tol)]
    closed, opened = [], []
    while pieces:
        cur = [pieces.pop(0)]
        grown = True
        while grown and not cur[0][0].isclose(cur[-1][1], abs_tol=tol):
            grown = False
            end = cur[-1][1]
            for i, (a, b, bl) in enumerate(pieces):
                if a.isclose(end, abs_tol=tol):
                    cur.append(pieces.pop(i)); grown = True; break
                if b.isclose(end, abs_tol=tol):
                    pieces.pop(i); cur.append((b, a, -bl)); grown = True; break
        is_closed = len(cur) > 1 and cur[0][0].isclose(cur[-1][1], abs_tol=tol)
        (closed if is_closed else opened).append(cur)
    return closed, opened


def sample(ch, step=0.5):
    pts = []
    for a, b, bl in ch:
        if abs(bl) < 1e-12:
            n = max(1, int(a.distance(b) / step))
            pts += [a.lerp(b, i / n) for i in range(n)]
        else:
            c, sa, ea, r = bulge_to_arc(a, b, bl)
            sweep = (ea - sa) % (2 * math.pi)
            n = max(2, int(r * sweep / step))
            if bl > 0:
                pts += [c + Vec2.from_angle(sa + sweep * i / n, r) for i in range(n)]
            else:
                pts += [c + Vec2.from_angle(ea - sweep * i / n, r) for i in range(n)]
    return pts


def area(ch):
    p = sample(ch, 0.2)
    return abs(sum(p[i].x * p[i - 1].y - p[i - 1].x * p[i].y for i in range(len(p)))) / 2


def min_gap(p1, p2):
    import numpy as np
    a = np.array([[v.x, v.y] for v in p1]); b = np.array([[v.x, v.y] for v in p2])
    best = math.inf
    for i in range(0, len(a), 2000):
        d = np.sqrt(((a[i:i + 2000, None, :] - b[None, :, :]) ** 2).sum(-1)).min()
        best = min(best, d)
    return float(best)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src"); ap.add_argument("dst")
    ap.add_argument("--thickness", type=float, required=True)
    ap.add_argument("--bends", choices=["keep", "drop"], default="keep")
    ap.add_argument("--marking", choices=["keep", "drop"], default="drop")
    ap.add_argument("--tol", type=float, default=0.01)
    ap.add_argument("--png")
    ap.add_argument("--cut-layers", help="comma list; default: all non-construction layers")
    ap.add_argument("--allow-open", action="store_true")
    a = ap.parse_args()
    cut_layers = {s.strip().upper() for s in a.cut_layers.split(",")} if a.cut_layers else None

    src = ezdxf.readfile(a.src)
    ents = []
    for e in src.modelspace():
        if e.dxftype() == "INSERT":
            ents += list(e.virtual_entities())
        else:
            ents.append(e)

    pieces, circles, bends, marks = [], [], [], []
    layers_bend = {e.dxf.layer.upper() for e in ents if e.dxf.layer.upper().startswith("BEND")}
    layers_bend.discard("BEND_NOTES")
    bend_src = {"BEND_CENTER"} if "BEND_CENTER" in layers_bend else layers_bend
    dropped = {}
    for e in ents:
        t, lay = e.dxftype(), e.dxf.layer.upper()
        if t in ("TEXT", "MTEXT"):
            marks.append(e); continue
        if t in CURVES and lay in bend_src:
            bends.append(e); continue
        if t in CURVES and is_cut_layer(lay, cut_layers):
            for s in segments(e, a.tol):
                (circles if isinstance(s[0], str) else pieces).append(s)
            continue
        dropped[f"{lay}:{t}"] = dropped.get(f"{lay}:{t}", 0) + 1

    closed, opened = chain(pieces, a.tol)
    contours = [("chain", ch) for ch in closed] + [("circle", c) for c in circles]

    def c_area(k):
        return math.pi * k[1][2] ** 2 if k[0] == "circle" else area(k[1])
    contours.sort(key=c_area, reverse=True)

    allpts = []
    for k, v in contours:
        allpts += sample(v) if k == "chain" else [v[1] + Vec2(v[2], 0), v[1] - Vec2(v[2], 0),
                                                  v[1] + Vec2(0, v[2]), v[1] - Vec2(0, v[2])]
    for ch in opened:
        allpts += sample(ch)
    if not allpts:
        sys.exit("no cut geometry found; check --cut-layers")
    off = Vec2(min(p.x for p in allpts), min(p.y for p in allpts))
    size = (max(p.x for p in allpts) - off.x, max(p.y for p in allpts) - off.y)

    out = ezdxf.new("R2000", units=4)
    out.header["$MEASUREMENT"] = 1
    for name, col in (("CUT_OUTER", 7), ("CUT_INNER", 4), ("BEND", 1), ("MARKING", 3), ("OPEN_ERROR", 6)):
        out.layers.add(name, color=col)
    msp = out.modelspace()
    report = {"outer": 0, "inner": 0, "open": len(opened), "small_holes": [], "narrow_webs": []}
    samples = []
    for i, (k, v) in enumerate(contours):
        layer = "CUT_OUTER" if i == 0 else "CUT_INNER"
        report["outer" if i == 0 else "inner"] += 1
        if k == "circle":
            c, r = v[1] - off, v[2]
            msp.add_circle(c, r, dxfattribs={"layer": layer})
            if i and 2 * r < a.thickness:
                report["small_holes"].append(f"circle d{2 * r:.2f} at ({c.x:.1f},{c.y:.1f})")
            samples.append([c + Vec2.from_angle(j * math.pi / 36, r) for j in range(72)])
        else:
            pts = [(p[0].x - off.x, p[0].y - off.y, p[2]) for p in v]
            msp.add_lwpolyline(pts, format="xyb", close=True, dxfattribs={"layer": layer})
            sp = [p - off for p in sample(v)]
            samples.append(sp)
            if i:
                w = min(max(q.x for q in sp) - min(q.x for q in sp), max(q.y for q in sp) - min(q.y for q in sp))
                if w < a.thickness:
                    report["small_holes"].append(f"cutout {w:.2f} wide near ({sp[0].x:.1f},{sp[0].y:.1f})")
    for ch in opened:
        pts = [(p[0].x - off.x, p[0].y - off.y, p[2]) for p in ch] + [(ch[-1][1].x - off.x, ch[-1][1].y - off.y, 0)]
        msp.add_lwpolyline(pts, format="xyb", dxfattribs={"layer": "OPEN_ERROR"})
    # webs: gaps between contours (and contour to outer) narrower than t
    for i in range(len(samples)):
        for j in range(i + 1, len(samples)):
            g = min_gap(samples[i], samples[j])
            if 0 < g < a.thickness:
                report["narrow_webs"].append(f"contours {i}/{j}: {g:.2f} mm")
    if a.bends == "keep":
        for e in bends:
            c = e.copy(); c.translate(-off.x, -off.y, 0); c.dxf.layer = "BEND"; msp.add_entity(c)
    if a.marking == "keep":
        for e in marks:
            c = e.copy(); c.translate(-off.x, -off.y, 0); c.dxf.layer = "MARKING"; msp.add_entity(c)
    out.saveas(a.dst)

    print(f"written {a.dst}  flat size {size[0]:.3f} x {size[1]:.3f} mm  (t={a.thickness})")
    print(f"contours: outer {report['outer']}, inner {report['inner']}, OPEN {report['open']}")
    print(f"bends: {len(bends) if a.bends == 'keep' else 0} kept from {','.join(sorted(bend_src)) or '-'}; marking: "
          f"{len(marks) if a.marking == 'keep' else 0} kept, {len(marks) if a.marking == 'drop' else 0} dropped")
    if dropped:
        print("dropped:", ", ".join(f"{k}={v}" for k, v in sorted(dropped.items())))
    for w in report["small_holes"]:
        print("WARN hole/cutout smaller than t:", w)
    for w in report["narrow_webs"]:
        print("WARN web narrower than t:", w)
    if a.png:
        import matplotlib
        matplotlib.use("Agg")
        from ezdxf.addons.drawing import matplotlib as mpl_draw
        mpl_draw.qsave(msp, a.png, bg="#FFFFFF", dpi=150)
        print("preview", a.png)
    if report["open"] and not a.allow_open:
        print("FAIL: open contours on layer OPEN_ERROR")
        sys.exit(2)


if __name__ == "__main__":
    main()
