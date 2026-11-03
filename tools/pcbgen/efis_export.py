"""Export the EFIS panel geometry the section board needs, as JSON. Run with freecadcmd:
   FCSTD=copy_of_EFIS_L.FCStd FCJSON=efis_l_geo.json freecadcmd tools/pcbgen/efis_export.py
The panel is the one written by tools/freecad/efis_panel.py, so the sketch names are
fixed. Coordinates: panel origin, Y up, mm. Polylines are discretised edges.
"""
import json, os, FreeCAD

FCSTD = os.environ["FCSTD"]
OUT = os.environ["FCJSON"]
doc = FreeCAD.openDocument(FCSTD)
doc.recompute()


def ob(name):
    o = doc.getObject(name)
    if o is None:
        raise SystemExit(f"{name} not found in {FCSTD}")
    return o


def polys(shape, step=0.3):
    return [[(round(p.x, 3), round(p.y, 3)) for p in w.discretize(Distance=step)] for w in shape.Wires]


def circles(shape):
    return [(round(e.Curve.Center.x, 3), round(e.Curve.Center.y, 3), round(e.Curve.Radius, 3))
            for e in shape.Edges if e.Curve.TypeId == "Part::GeomCircle" and e.isClosed()]


geo = {}
# board outline = the second diffuser layer (-5 ... -8): the skirt's inner face with the
# corner notches round the case screws; its holes are the Korry rows, the glass and BARO
ws = sorted(ob("Diffuser2").Shape.Wires, key=lambda w: w.BoundBox.DiagonalLength, reverse=True)
geo["outline"] = [[(round(p.x, 3), round(p.y, 3)) for p in ws[0].discretize(Distance=0.2)]]
# Korry case walls: the outer outline of each row and every cavity
geo["korry"] = polys(ob("Cases").Shape)
# glass pocket (the carrier sits in it)
geo["glass_pocket"] = polys(ob("GlassPocket").Shape)
# white legends seen from the front, and as weighted samples for the backlight LEDs
white = ob("White").Shape
sec = white.slice(FreeCAD.Vector(0, 0, 1), -0.12)
geo["legends"] = [[(round(p.x, 3), round(p.y, 3)) for p in w.discretize(Distance=0.15)] for w in sec]
samples = []
for f in white.Faces:
    if abs(f.BoundBox.ZMin) > 1e-3 or abs(f.BoundBox.ZMax) > 1e-3:
        continue
    pts, tris = f.tessellate(0.05)
    for a, b, c in tris:
        A, B, C = pts[a], pts[b], pts[c]
        area = abs((B - A).cross(C - A).z) / 2
        if area > 1e-6:
            samples.append((round((A.x + B.x + C.x) / 3, 3), round((A.y + B.y + C.y) / 3, 3), round(area, 5)))
geo["legend_samples"] = samples
# bosses: board fixing and the BARO stack pillars, all Ø6
geo["bosses"] = circles(ob("BossSketch").Shape)
# BARO: the ring hole in the face (r 13) gives the shaft
baro = [c for c in circles(ob("Halo").Shape) if abs(c[2] - 13.0) < 0.01][0]
geo["baro"] = baro[:2]
geo["hall"] = circles(ob("HallChannel").Shape)[0][:2]
# rotary and lever holes in the face: the two largest round holes below the Korry row are
# MODE and RANGE, the two small ones the levers (sizes come from the EFISParams sheet)
face = circles(ob("Face").Shape)
p = ob("EFISParams")
rd, td = float(p.get("rotary_hole_d")), float(p.get("toggle_hole_d"))
geo["rotaries"] = sorted(c[:2] for c in face if abs(c[2] - rd / 2) < 0.01)
geo["levers"] = sorted(c[:2] for c in face if abs(c[2] - td / 2) < 0.01)
json.dump(geo, open(OUT, "w"), indent=0)
print("exported", {k: len(v) for k, v in geo.items()})
