#!/usr/bin/env python3
"""Summarise a DXF/DWG drawing before importing it into PhysCAD (whose import drops text).

Usage: dxf_info.py FILE.dxf|FILE.dwg [--json]
Prints units, bbox, layers with entity counts, every TEXT/MTEXT/ATTRIB (incl. inside blocks),
and every DIMENSION with its measured value and override text.
DWG is converted to DXF with the ODA File Converter into a temporary folder.
Needs ezdxf / build123d (pip).
"""
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
from collections import Counter

import ezdxf
from ezdxf import bbox

ODA = "/Applications/ODAFileConverter.app/Contents/MacOS/ODAFileConverter"
UNITS = {0: "unitless", 1: "in", 2: "ft", 4: "mm", 5: "cm", 6: "m"}


def load(path: pathlib.Path):
    if path.suffix.lower() != ".dwg":
        return ezdxf.readfile(path)
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="dxfinfo_"))
    (tmp / "in").mkdir()
    (tmp / "out").mkdir()
    shutil.copy(path, tmp / "in" / path.name)
    subprocess.run([ODA, str(tmp / "in"), str(tmp / "out"), "ACAD2018", "DXF", "0", "1", "*.dwg"],
                   check=True, capture_output=True)
    out = tmp / "out" / (path.stem + ".dxf")
    if not out.exists():
        sys.exit(f"ODA conversion failed for {path}")
    return ezdxf.readfile(out)


def texts_of(entities, where):
    found = []
    for e in entities:
        t = e.dxftype()
        if t == "TEXT":
            found.append({"where": where, "layer": e.dxf.layer, "text": e.dxf.text,
                          "at": [round(v, 2) for v in (e.dxf.insert.x, e.dxf.insert.y)]})
        elif t == "MTEXT":
            found.append({"where": where, "layer": e.dxf.layer, "text": e.plain_text(),
                          "at": [round(v, 2) for v in (e.dxf.insert.x, e.dxf.insert.y)]})
        elif t == "INSERT":
            for a in e.attribs:
                found.append({"where": f"{where}/{e.dxf.name}", "layer": a.dxf.layer,
                              "tag": a.dxf.tag, "text": a.dxf.text})
    return found


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        sys.exit(__doc__)
    path = pathlib.Path(args[0])
    doc = load(path)
    msp = doc.modelspace()
    ext = bbox.extents(msp, fast=True)
    info = {
        "file": str(path),
        "dxfversion": doc.dxfversion,
        "insunits": UNITS.get(doc.header.get("$INSUNITS", 0), doc.header.get("$INSUNITS")),
        "bbox": {"min": [round(v, 3) for v in (ext.extmin.x, ext.extmin.y)], "max": [round(v, 3) for v in (ext.extmax.x, ext.extmax.y)],
                 "size": [round(v, 3) for v in (ext.size.x, ext.size.y)]} if ext.has_data else None,
        "layers": dict(Counter(f"{e.dxf.layer}:{e.dxftype()}" for e in msp)),
        "texts": texts_of(msp, "model"),
        "dimensions": [],
    }
    used_blocks = {e.dxf.name for e in msp.query("INSERT")}
    for name in used_blocks:
        blk = doc.blocks.get(name)
        if blk is not None:
            info["texts"] += texts_of(blk, f"block:{name}")
    for d in msp.query("DIMENSION"):
        try:
            meas = d.get_measurement()
            meas = round(meas, 4) if isinstance(meas, (int, float)) else str(meas)
        except Exception:  # noqa: BLE001 - some dimension types do not support it
            meas = None
        info["dimensions"].append({"layer": d.dxf.layer, "type": d.dimtype, "measured": meas,
                                   "text": d.dxf.get("text", "<>"), "style": d.dxf.get("dimstyle", "")})
    if "--json" in sys.argv:
        print(json.dumps(info, ensure_ascii=False, indent=1))
        return
    print(f"{info['file']}  ({info['dxfversion']}, units {info['insunits']})")
    if info["bbox"]:
        print(f"bbox {info['bbox']['min']} .. {info['bbox']['max']}  size {info['bbox']['size']}")
    print("layers:", ", ".join(f"{k}={v}" for k, v in sorted(info["layers"].items())))
    print(f"\nTEXTS ({len(info['texts'])}):")
    for t in info["texts"]:
        tag = f" [{t['tag']}]" if "tag" in t else ""
        print(f"  {t['layer']}{tag}: {t['text']!r}")
    print(f"\nDIMENSIONS ({len(info['dimensions'])}):")
    for d in info["dimensions"]:
        txt = "" if d["text"] in ("", "<>") else f"  text={d['text']!r}"
        print(f"  {d['layer']} type{d['type']}: {d['measured']}{txt}")


if __name__ == "__main__":
    main()
