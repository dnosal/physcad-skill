#!/usr/bin/env python3
"""Independent check of a STEP exported from PhysCAD (OpenCascade via build123d/OCP).

Usage: step_props.py FILE.step [--expect volume=9289.09 area=10053.94 bbox=40,50,60]
                     [--rtol 0.001] [--mesh 0.005]
Prints solids/faces count, validity, volume (adaptive integration, eps 1e-6, AND from a fine
triangulation), area, bbox size. Exit 1 on mismatch. Needs ezdxf / build123d (pip).

Two traps seen on a diffuser (spline profiles revolved):
- build123d's default .volume/.area use a coarse tolerance: off by % (440679 vs true 432655 mm3).
- Even the adaptive integration is unstable there: eps 1e-3/1e-5/1e-6/1e-7 gave
  399564 / 415552 / 413927 / 415335 mm3 for one file. The mesh volume (divergence over a
  triangulation with deflection --mesh, default 0.005 mm) converged to PhysCAD's value.
So the volume check uses the mesh volume; when the two disagree by more than rtol the script
says so. Area from the adaptive integration was exact in every case.
"""
import sys
from build123d import import_step
from OCP.BRep import BRep_Tool
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepGProp import BRepGProp
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.GProp import GProp_GProps
from OCP.TopAbs import TopAbs_REVERSED
from OCP.TopLoc import TopLoc_Location


def mesh_volume(shape, deflection):
    BRepMesh_IncrementalMesh(shape.wrapped, deflection, False, 0.1, True)
    vol = 0.0
    for f in shape.faces():
        face = f.wrapped
        loc = TopLoc_Location()
        tri = BRep_Tool.Triangulation_s(face, loc)
        if tri is not None:
            trsf = loc.Transformation()
            rev = face.Orientation() == TopAbs_REVERSED
            pts = [tri.Node(i).Transformed(trsf) for i in range(1, tri.NbNodes() + 1)]
            for i in range(1, tri.NbTriangles() + 1):
                a, b, c = tri.Triangle(i).Get()
                p, q, r = pts[a - 1], pts[b - 1], pts[c - 1]
                if rev:
                    q, r = r, q
                vol += (p.X() * (q.Y() * r.Z() - q.Z() * r.Y())
                        - p.Y() * (q.X() * r.Z() - q.Z() * r.X())
                        + p.Z() * (q.X() * r.Y() - q.Y() * r.X())) / 6.0
    return vol


args = sys.argv[1:]
if not args:
    sys.exit(__doc__)
rtol = float(args[args.index("--rtol") + 1]) if "--rtol" in args else 0.001
defl = float(args[args.index("--mesh") + 1]) if "--mesh" in args else 0.005
shape = import_step(args[0])
w = shape.wrapped
g = GProp_GProps(); BRepGProp.VolumeProperties_s(w, g, 1e-6, True); vol_int = g.Mass()
g = GProp_GProps(); BRepGProp.SurfaceProperties_s(w, g, 1e-6, True); area = g.Mass()
vol_mesh = mesh_volume(shape, defl)
volume = vol_mesh
bb = shape.bounding_box()
size = [bb.size.X, bb.size.Y, bb.size.Z]
print(f"solids {len(shape.solids())}  faces {len(shape.faces())}  valid {BRepCheck_Analyzer(w).IsValid()}  "
      f"volume(mesh {defl}) {vol_mesh:.3f} mm3  volume(integration) {vol_int:.3f} mm3  area {area:.3f} mm2  "
      f"bbox {size[0]:.3f} x {size[1]:.3f} x {size[2]:.3f}  min ({bb.min.X:.3f},{bb.min.Y:.3f},{bb.min.Z:.3f})")
if abs(vol_int - vol_mesh) > rtol * abs(vol_mesh):
    print(f"  note: integration and mesh volumes differ by {100 * (vol_int - vol_mesh) / vol_mesh:+.3f}% "
          f"(unstable integration on spline faces?); the check uses the mesh volume")
if "--expect" in args:
    ok = True
    for kv in args[args.index("--expect") + 1:]:
        if kv.startswith("--") or "=" not in kv:
            break
        k, v = kv.split("=", 1)
        if k == "bbox":
            exp = sorted(float(x) for x in v.split(","))
            got = sorted(size)
            good = all(abs(gv - e) <= 0.05 for gv, e in zip(got, exp))
        else:
            exp = float(v)
            got = volume if k == "volume" else area
            good = abs(got - exp) <= rtol * abs(exp)
        ok &= good
        print(f"  {k}: expected {v}, got {got if k == 'bbox' else round(got, 3)} -> {'OK' if good else 'DIFF'}")
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)
