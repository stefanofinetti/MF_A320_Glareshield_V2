"""Printed spacers that hold each OLED carrier at its height: 3D Files/OLED_Spacers.FCStd.

    FreeCADCmd -c "exec(open('tools/freecad/oled_spacers.py').read())"
    (needs CARRIER_JSON from tools/pcbgen/carrier_keepouts.py, env KEEPOUTS, and the lead
    tails of the section boards from tools/pcbgen/tail_pads.py, env TAILS)

The carrier floats on the long pins of the section-board header: nothing else set its
height (2026-11-05). Each spacer stands on the section board front (Z -13) and holds the
carrier back at Z -7.1, so 5.9 mm tall (6.9 until 2026-12-05: the header pins, 5.5 over
the body, stopped inside the carrier holes and the joints did not hold), everywhere the back
of the carrier is free:
* a block round each header, with a pocket for the header body (2.5 mm) and a hole per pin;
* a rail along the top edge, above the top row of parts;
* rails down the two short sides (EFIS: the side away from the header);
* never under a part (courtyard + 0.3), nor under the folded FPC (bottom edge up to the top
  of its pads), nor on a panel boss (r 3 + 0.5);
* a recess on the board side over every lead tail of a part mounted on the back of the
  section board (EFIS R J6, 2026-11-15): pad radius + 0.5, TAIL_DEPTH deep, so the spacer
  sits flat on the board over the solder joints (leads cut to 1.5 mm at most).
Once the panel is screwed on, section board, spacer, carrier, foam and glass are clamped
together, so the carrier cannot tilt even where it has a single header (EFIS).

Four Parts, each a PartDesign Body, drawn in the coordinates of the panel it goes in, so
the links in FCU.FCStd / EFIS_L.FCStd / EFIS_R.FCStd have no placement. The two EFIS
spacers are the same shape: both EFIS use the same carrier, header 15 right of the glass
centre seen from the front, so they are not mirror images.
"""
import json
import os
import FreeCAD as App
import Part
import Sketcher

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)) if "__file__" in dir() else
                                    r"D:/MobiFlight/MF_A320_Glareshield_V2/tools/freecad", "..", ".."))
import sys
sys.path.insert(0, os.path.join(REPO, "tools", "freecad"))
import keep_gui

OUT = os.path.join(REPO, "3D Files", "OLED_Spacers.FCStd")
KO = json.load(open(os.environ["KEEPOUTS"]))
TAILS = json.load(open(os.environ["TAILS"]))
TAIL_DEPTH = 2.0                    # cut lead + solder joint, 1.5 at most, plus 0.5

Z0, H = -13.0, 5.9                  # section board front .. carrier back (-7.1), 2026-12-05:
                                    # a 2.54 header's long pin is 5.5 over its 2.5 body, so it
                                    # now ends 0.5 out of the carrier front (it stopped 0.5 short)
CLR = 0.3                           # round every courtyard
RAIL = 1.6                          # rail width on the carrier back
SIDE_OUT, TOP_OUT = 1.0, 0.25       # into the glass pocket gap (1.75 at the sides, 0.55 above)
HDR_ZONE = 4.0                      # half width of the block round a header
HDR_BODY = (2.54 + 0.3, 15.24 + 0.3, 2.5 + 0.2)   # 1x6 body pocket: x, y, height
PIN_D = 1.5     # 0.64 square pin (0.9 diagonal); 1.2 printed too tight in PETG (2026-11-05)
OPEN = 0.5                          # drop strips thinner than 2 x OPEN
# panel bosses, centre and radius (BossSketch of each panel, 2026-11-05)
FCU_BOSSES = [(-122.5, -38), (122.5, -38), (-122.5, 31), (122.5, 31), (-20, -38), (20, -38)] + \
             [(x, y) for x in (-105.12, -80.12, -62.74, -37.74, 34.59, 59.59, 87.67, 112.67) for y in (-20, 5)]
EFIS_BOSSES = {"L": [(-70, 15), (70, 10), (-70, -28), (70, -28), (25, -38), (-60.9, -24.2), (-60.9, 0.8), (-35.9, -24.2), (-35.9, 0.8)]}
EFIS_BOSSES["R"] = [(-x, y) for x, y in EFIS_BOSSES["L"]]
BOSS_R = 3.0 + 0.5

SPACERS = [  # name, label, carrier, centre X, centre Y, bosses, section board (tail_pads.py)
    ("FCU_OLED_Spacer_L", "FCU OLED Spacer L", "OLED_Carrier", -55.0, 27.85, FCU_BOSSES, "FCU"),
    ("FCU_OLED_Spacer_R", "FCU OLED Spacer R", "OLED_Carrier", 55.0, 27.85, FCU_BOSSES, "FCU"),
    ("EFIS_L_OLED_Spacer", "EFIS L OLED Spacer", "OLED_Carrier_1", -48.1, 14.35, EFIS_BOSSES["L"], "EFIS_L"),
    ("EFIS_R_OLED_Spacer", "EFIS R OLED Spacer", "OLED_Carrier_1", 48.1, 14.35, EFIS_BOSSES["R"], "EFIS_R"),
]
DIMS = {"OLED_Carrier": (103.5, 23.0), "OLED_Carrier_1": (34.5, 23.0)}


def rect(x0, y0, x1, y1):
    x0, x1 = min(x0, x1), max(x0, x1)
    y0, y1 = min(y0, y1), max(y0, y1)
    V = App.Vector
    return Part.Face(Part.makePolygon([V(x0, y0, Z0), V(x1, y0, Z0), V(x1, y1, Z0), V(x0, y1, Z0), V(x0, y0, Z0)]))


def outline(carrier, cx, cy, bosses):
    """The spacer footprint in panel coordinates, one face."""
    k = KO[carrier]
    W, Hh = DIMS[carrier]
    hw, hh = W / 2, Hh / 2
    X = lambda x: cx - x                                   # back view is mirrored
    Y = lambda y: cy + y
    hx = sorted(set(p[0] for p in k["headers"]))
    # where the spacer may go: bands on the back of the carrier
    bands = [rect(X(-hw - SIDE_OUT), Y(hh - RAIL), X(hw + SIDE_OUT), Y(hh + TOP_OUT))]           # top rail
    for x in hx:
        bands.append(rect(X(x - HDR_ZONE), Y(-hh), X(x + HDR_ZONE), Y(hh + TOP_OUT)))           # header blocks
    sides = (-1, 1) if len(hx) > 1 else ((1,) if hx[0] < 0 else (-1,))                          # EFIS: away from J1
    for n in sides:
        bands.append(rect(X(n * (hw - RAIL)), Y(-hh), X(n * (hw + SIDE_OUT)), Y(hh + TOP_OUT)))
    f = bands[0].fuse(bands[1:]).removeSplitter()
    # never past the board by more than SIDE_OUT / TOP_OUT: the pocket wall is 1.75 / 0.55 away
    f = f.common(rect(X(-hw - SIDE_OUT), Y(-hh), X(hw + SIDE_OUT), Y(hh + TOP_OUT))).removeSplitter()
    # what it must keep clear of
    cut = [rect(X(a - CLR), Y(b - CLR), X(c + CLR), Y(d + CLR)) for a, b, c, d in k["parts"]]
    cut += [rect(X(a - CLR), Y(-hh - 1), X(c + CLR), Y(top + CLR)) for a, c, top in k["fpc"]]
    cut += [Part.Face(Part.Wire(Part.makeCircle(BOSS_R, App.Vector(bx, by, Z0)))) for bx, by in bosses]
    f = f.cut(Part.makeCompound(cut)).removeSplitter()
    # no slivers: shrink and grow again, keep the largest piece
    faces = []
    for q in f.Faces:
        try:
            g = q.makeOffset2D(-OPEN, join=0)   # join=2 fails on the strip (OCC)
        except (Part.OCCError, ValueError):              # the whole piece is thinner than 2 x OPEN
            continue
        faces += [r for r in Part.makeCompound(g.Faces).makeOffset2D(OPEN, join=0).Faces] if g.Faces else []
    faces = sorted(faces, key=lambda q: -q.Area)
    if len(faces) > 1:
        print("  dropped", len(faces) - 1, "small pieces:", [round(q.Area, 1) for q in faces[1:]])
    return faces[0], [(X(x), Y(y)) for x, y in k["headers"]]


def sketch(body, name, z=Z0):
    sk = body.newObject("Sketcher::SketchObject", name)
    sk.AttachmentSupport = [(body.Origin.OriginFeatures[3], "")]     # XY_Plane
    sk.MapMode = "FlatFace"
    sk.AttachmentOffset = App.Placement(App.Vector(0, 0, z), App.Rotation())
    sk.Visibility = False
    return sk


def add_face(sk, face):
    for w in [face.OuterWire] + [w for w in face.Wires if not w.isSame(face.OuterWire)]:
        for e in w.Edges:
            a, b = e.Vertexes[0].Point, e.Vertexes[-1].Point
            if isinstance(e.Curve, Part.Line):
                sk.addGeometry(Part.LineSegment(App.Vector(a.x, a.y, 0), App.Vector(b.x, b.y, 0)))
            else:                                          # the rounded corners of the offset
                m = e.valueAt((e.FirstParameter + e.LastParameter) / 2)
                sk.addGeometry(Part.Arc(App.Vector(a.x, a.y, 0), App.Vector(m.x, m.y, 0), App.Vector(b.x, b.y, 0)))


gui = keep_gui.take(OUT)
doc = App.newDocument("OLED_Spacers")
for name, label, carrier, cx, cy, bosses, unit in SPACERS:
    face, pins = outline(carrier, cx, cy, bosses)
    part = doc.addObject("App::Part", name)
    part.Label = label
    body = doc.addObject("PartDesign::Body", name + "_Body")
    body.Label = label + " Body"
    part.addObject(body)
    sk = sketch(body, name + "_Outline")
    add_face(sk, face)
    pad = body.newObject("PartDesign::Pad", name + "_Pad")
    pad.Profile = sk
    pad.Length = H
    sk.Visibility = False
    # header body pocket, from the board side up
    hs = sketch(body, name + "_HeaderBody")
    for x in sorted(set(round(p[0], 3) for p in pins)):
        ys = [p[1] for p in pins if abs(p[0] - x) < 0.01]
        yc = (min(ys) + max(ys)) / 2
        w, h = HDR_BODY[0] / 2, HDR_BODY[1] / 2
        V = App.Vector
        for a, b in (((x - w, yc - h), (x + w, yc - h)), ((x + w, yc - h), (x + w, yc + h)),
                     ((x + w, yc + h), (x - w, yc + h)), ((x - w, yc + h), (x - w, yc - h))):
            hs.addGeometry(Part.LineSegment(V(a[0], a[1], 0), V(b[0], b[1], 0)))
    hp = body.newObject("PartDesign::Pocket", name + "_HeaderBodyPocket")
    hp.Profile = hs
    hp.Length = HDR_BODY[2]
    hp.Reversed = True
    hs.Visibility = False
    # a hole per pin
    ps = sketch(body, name + "_Pins")
    for x, y in pins:
        ps.addGeometry(Part.Circle(App.Vector(x, y, 0), App.Vector(0, 0, 1), PIN_D / 2))
    pp = body.newObject("PartDesign::Pocket", name + "_PinHoles")
    pp.Profile = ps
    pp.Type = "ThroughAll"
    pp.Reversed = True                                   # up from the board side
    ps.Visibility = False
    # recesses over the lead tails of back-mounted parts
    doc.recompute()
    under = []
    for ref, num, tx, ty, tr in TAILS[unit]:
        disc = Part.Face(Part.Wire(Part.makeCircle(tr + 0.5, App.Vector(tx, ty, Z0))))
        if disc.common(face).Area > 1e-3:
            under.append((ref, num, tx, ty, tr + 0.5))
    tl = None
    if under:
        ts = sketch(body, name + "_Tails")
        for ref, num, tx, ty, r in under:
            ts.addGeometry(Part.Circle(App.Vector(tx, ty, 0), App.Vector(0, 0, 1), r))
        tl = body.newObject("PartDesign::Pocket", name + "_TailRecesses")
        tl.Profile = ts
        tl.Length = TAIL_DEPTH
        tl.Reversed = True
        ts.Visibility = False
        print("  %s: tail recesses %s" % (label, ", ".join("%s.%s" % (r, p) for r, p, *_ in under)))
    doc.recompute()
    s = body.Shape
    bb = s.BoundBox
    print(f"{label}: valid {s.isValid()} solids {len(s.Solids)} vol {s.Volume:.0f} "
          f"X {bb.XMin:.2f}..{bb.XMax:.2f} Y {bb.YMin:.2f}..{bb.YMax:.2f} Z {bb.ZMin:.2f}..{bb.ZMax:.2f}")
    for o in (sk, hs, ps, pad, hp):
        o.Visibility = False
    if tl is not None:
        pp.Visibility = False
        tl.Visibility = True
    else:
        pp.Visibility = True
doc.recompute()
doc.saveAs(OUT)
print("GUI settings kept:", keep_gui.put(OUT, gui), "view providers")
