"""Ring rotor detent seats: radial grooves, a 45 deg ramp towards the other seat and a steep
wall on the far side (2026-11-19).

    "C:/Program Files/FreeCAD 1.1/bin/FreeCADCmd.exe" -c "exec(open('tools/freecad/rotor_grooves.py').read())"

Run from the repository root, with FreeCAD closed. Run as a script it rewrites the ALT rotor
in `3D Files/ALT_KNOB_EXT.FCStd` (body `Body001`, label Rotor), keeping the GUI colours;
`baro_knob.py` imports `apply()` to put the BARO rotor's seats at its own angles.

History: the first notches were a PartDesign Hole Ø2.0 × 0.5 with an angled 90 deg drill
point; the Ø2 ball sank 1.09 mm, its equator under the rim, so the ring locked and, forced,
the rotor tipped back and the ball jumped out. They became symmetric 90 deg V grooves
(sink 0.39), which click both ways but let the ring run past its end as easily as it leaves
towards the other position.

Each seat now is asymmetric, seen along the radius (tangential section):
* towards the other seat (inner side) a **45 deg ramp**, as the V had: a felt but light
  click on the way to the other position;
* on the far side (outer side) a **steep wall** (WALL deg). The ball never touches the wall
  face, only its top edge, so what holds it is how deep the ball sits: at sink S the edge
  acts as a ramp of acos(1 - S) = 58 deg. Its push-out force is about 1.8 times the 45 deg
  side's (friction 0.25), against 1.0 for the V.
* the ball sinks S = 0.47 mm, its centre on the seat angle, 0.03 mm inside the panel pocket
  (the rotor face is 0.5 mm behind the pocket mouth). At 0.5 the centre would leave the
  pocket and the pocket rim would wedge the ball against the wall. The ball cannot get out:
  the rotor is glued, 0.5 mm from the panel, and the ball is Ø2;
* a flat floor at FLOOR keeps the pit shallow; the ball never reaches it;
* spring (5 mm free) at 3.0 mm on the face and 3.47 in a seat;
* radial, from r R_BALL - L/2 out through the rotor rim: it forgives the radial play of the
  printed ring.
"""
import math
import os
import sys

import FreeCAD as App
import Part
import Sketcher

V = App.Vector
S = 0.47         # ball sink below the rotor face, in the seat
RAMP = 45.0      # inner flank, degrees from the face
WALL = 75.0      # outer wall, degrees from the face (any wall over acos(1 - S) acts the same)
FLOOR = 0.7      # pit floor below the face
L = 3.0          # seat length along the radius, centred on the ball track
OVER = 0.2       # the profile runs this far above the face, so the cut is clean
Z_FACE = -3.5    # rotor face towards the panel, rotor body coordinates
R_BALL = 13.8


def seat_sink():
    """How far the Ø2 ball sinks below the rotor face in a seat."""
    return S


def _points(sign):
    """Seat profile, x tangential with the outer wall on the +x side (sign +1) or -x (-1),
    y = up out of the rotor face; the ball centre sits at x 0."""
    c = 1.0 - S                                  # ball centre above the face
    xi = c - math.sqrt(2.0)                      # inner edge: the 45 deg flank tangent to the ball
    xo = math.sqrt(1.0 - c * c)                  # outer edge: the ball rests on it
    t = math.tan(math.radians(WALL))
    pts = [(xi - OVER, OVER), (xi + FLOOR, -FLOOR), (xo - FLOOR / t, -FLOOR), (xo + OVER / t, OVER)]
    return [V(sign * x, y, 0) for x, y in pts]


def _profile(sk, sign):
    sk.deleteAllGeometry()
    pts = _points(sign)
    n = len(pts)
    for k in range(n):
        sk.addGeometry(Part.LineSegment(pts[k], pts[(k + 1) % n]))
    for k in range(n):
        sk.addConstraint(Sketcher.Constraint("Coincident", k, 2, (k + 1) % n, 1))
    for k in range(n):
        sk.addConstraint(Sketcher.Constraint("DistanceX", -1, 1, k, 1, pts[k].x))
        sk.addConstraint(Sketcher.Constraint("DistanceY", -1, 1, k, 1, pts[k].y))


def _offset(r, deg):
    """Sketch plane through the seat, normal along the radius: sketch x tangential
    (counter-clockwise), y = +Z."""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    m = App.Matrix(-s, 0, c, 0,
                   c, 0, s, 0,
                   0, 1, 0, 0,
                   0, 0, 0, 1)
    return App.Placement(V(r * c, r * s, Z_FACE), App.Rotation(m))


def _outer_sign(deg, other):
    """+1 when the far side of the seat at `deg` is counter-clockwise (the other seat is
    clockwise of it, along the short arc)."""
    d = (other - deg + 180.0) % 360.0 - 180.0
    return -1 if d > 0 else 1


def apply(doc, rotor, angles):
    """Give `rotor` (a PartDesign Body) one seat per angle (two angles, degrees, body
    coordinates) at r R_BALL, each with its ramp towards the other and its wall on the far
    side. Removes the drilled notches if the body still has them; re-run safe."""
    for h in [o for o in rotor.Group if o.TypeId == "PartDesign::Hole"]:
        sk = h.Profile[0] if h.Profile else None
        if rotor.Tip == h:
            rotor.Tip = h.BaseFeature
        rotor.removeObject(h)
        doc.removeObject(h.Name)
        if sk is not None:
            rotor.removeObject(sk)
            doc.removeObject(sk.Name)
    origin_xy = [f for f in rotor.Origin.OriginFeatures if f.Role == "XY_Plane"][0]
    for k, deg in enumerate(angles, 1):
        sk = doc.getObject("SeatSketch%d" % k)
        pk = doc.getObject("Seat%d" % k)
        if sk is None:
            sk = rotor.newObject("Sketcher::SketchObject", "SeatSketch%d" % k)
            pk = rotor.newObject("PartDesign::Pocket", "Seat%d" % k)
            pk.Profile = sk
        sk.AttachmentSupport = [(origin_xy, "")]
        sk.MapMode = "ObjectXY"
        sk.AttachmentOffset = _offset(R_BALL, deg)
        _profile(sk, _outer_sign(deg, angles[1 - (k - 1)]))
        sk.Label = "SeatSketch%d" % k
        sk.Visibility = False
        pk.Label = "Seat%d" % k
        pk.Type = "Length"
        pk.Length = L
        if "SideType" in pk.PropertiesList:
            pk.SideType = "Symmetric"
        else:
            pk.Midplane = True
        pk.Refine = True
    rotor.Tip = doc.getObject("Seat%d" % len(angles))
    for f in rotor.Group:
        if f.isDerivedFrom("PartDesign::Feature"):
            f.Visibility = f == rotor.Tip
    doc.recompute()


def _drop(sh, x, y):
    lo, hi = Z_FACE - 2.0, Z_FACE + 1.0               # ball centre: lo collides, hi is free
    for _ in range(40):
        mid = (lo + hi) / 2
        if sh.common(Part.makeSphere(1.0, V(x, y, mid))).Volume > 1e-6:
            lo = mid
        else:
            hi = mid
    return Z_FACE + 1.0 - hi                          # sink below the face


def check(rotor, angles, label):
    """Drop a Ø2 ball onto each seat and print how far it sinks below the rotor face, on the
    seat angle and 0.4 mm either side along the track (the outer side rises faster)."""
    sh = rotor.Shape
    print("%s: valid %s, %d solid(s), vol %.2f" % (label, sh.isValid(), len(sh.Solids), sh.Volume))
    for k, deg in enumerate(angles):
        sign = _outer_sign(deg, angles[1 - k]) if len(angles) == 2 else 1
        out = []
        for dx in (-0.4, 0.0, 0.4):                   # mm along the track, + = outer side
            a = math.radians(deg) + sign * dx / R_BALL
            out.append(_drop(sh, R_BALL * math.cos(a), R_BALL * math.sin(a)))
        print("  seat at %.1f deg: sink %.3f (expected %.3f); 0.4 mm inner %.3f, outer %.3f"
              % (deg % 360, out[1], seat_sink(), out[0], out[2]))


if __name__ == "__main__" or "rotor_grooves" not in sys.modules:
    REPO = r"D:/MobiFlight/MF_A320_Glareshield_V2"
    sys.path.insert(0, os.path.join(REPO, "tools", "freecad"))
    import keep_gui
    path = os.path.join(REPO, "3D Files", "ALT_KNOB_EXT.FCStd")
    gui = keep_gui.take(path)
    doc = App.openDocument(path)
    rotor = doc.getObject("Body001")
    holes = [o for o in rotor.Group if o.TypeId == "PartDesign::Hole"]
    if holes:          # the seats go where the drilled notches were
        sk = holes[0].Profile[0]
        gp = sk.getGlobalPlacement()
        angles = [math.degrees(math.atan2(c.y, c.x)) for c in
                  (gp.multVec(g.Center) for g in sk.Geometry if isinstance(g, Part.Circle))]
    else:
        angles = [math.degrees(math.atan2(o.AttachmentOffset.Base.y, o.AttachmentOffset.Base.x))
                  for o in sorted((o for o in rotor.Group if o.Name.startswith("SeatSketch")), key=lambda o: o.Name)]
    print("ALT notch angles:", ["%.2f" % a for a in angles])
    check(rotor, angles, "ALT rotor as it was")
    apply(doc, rotor, angles)
    check(rotor, angles, "ALT rotor")
    bad = [o.Name for o in doc.Objects if o.State and "Invalid" in o.State]
    print("invalid:", bad)
    doc.save()
    App.closeDocument(doc.Name)
    print("GUI settings kept:", keep_gui.put(path, gui), "view providers")
