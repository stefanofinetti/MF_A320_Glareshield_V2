"""Export the FCU panel geometry the PCB needs, as JSON. Run with freecadcmd:
   freecadcmd fc_export.py   (paths below; FCSTD may be a copy of the user's file)
Coordinates: panel centre origin, Y up, mm. Polylines are discretised edges.
"""
import json, os, FreeCAD, Part
FCSTD = os.environ["FCSTD"]
OUT = os.environ["FCJSON"]
doc = FreeCAD.openDocument(FCSTD)
doc.recompute()

def polys(shape, step=0.3):
    out = []
    for w in shape.Wires:
        pts = w.discretize(Distance=step)
        out.append([(round(p.x, 3), round(p.y, 3)) for p in pts])
    return out

def sk(name):
    return doc.getObject(name).Shape

geo = {}
# board outline = the diffuser outline: outer wire of Sketch009 (largest bbox)
ws = sorted(sk("Sketch009").Wires, key=lambda w: w.BoundBox.DiagonalLength, reverse=True)
geo["outline"] = [[(round(p.x, 3), round(p.y, 3)) for p in ws[0].discretize(Distance=0.2)]]
# Korry case walls (outer and inner outlines)
geo["korry"] = polys(sk("Sketch010"))
# white legends, seen from the front: section of the white body at mid thickness
white = doc.getObject("Body002").Shape
sec = white.slice(FreeCAD.Vector(0, 0, 1), -0.12)
geo["legends"] = [[(round(p.x, 3), round(p.y, 3)) for p in w.discretize(Distance=0.15)] for w in sec]
# the same legends as weighted samples (triangle centroids and areas of the top faces),
# for placing the backlight LEDs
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
# bosses: board fixing and stack pillars (BossSketch since 2026-10-21, Sketch013 before)
boss_sk = doc.getObject("BossSketch") or doc.getObject("Sketch013")
geo["bosses"] = [(round(e.Curve.Center.x, 3), round(e.Curve.Center.y, 3), round(e.Curve.Radius, 3)) for e in boss_sk.Shape.Edges]
circ = [(round(e.Curve.Center.x, 3), round(e.Curve.Center.y, 3), round(e.Curve.Radius, 3)) for e in sk("Sketch009").Edges
        if e.Curve.TypeId == "Part::GeomCircle" and e.isClosed()]
# the four knob shafts: Ø12 holes on y -7.5 (the ALT one is Ø16 in the panel, for the ring hub);
# the section board keeps a Ø12 cut-out on all four
geo["knob_holes"] = [(x, y, 6.0) for x, y, r in circ if abs(y + 7.5) < 0.01 and (abs(r - 6.0) < 0.01 or abs(r - 8.0) < 0.01)]
geo["button_holes"] = [c for c in circ if abs(c[2] - 6.75) < 0.01]
geo["frame_holes"] = [(round(e.Curve.Center.x, 3), round(e.Curve.Center.y, 3), round(e.Curve.Radius, 3)) for e in sk("Sketch008").Edges]
geo["oled_pocket"] = polys(sk("Sketch006"))
json.dump(geo, open(OUT, "w"), indent=0)
print("exported", {k: len(v) for k, v in geo.items()})
