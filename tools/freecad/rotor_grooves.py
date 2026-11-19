"""Ring rotor detent seats: radial 90 deg V grooves instead of the drilled notches (2026-11-19).

    "C:/Program Files/FreeCAD 1.1/bin/FreeCADCmd.exe" -c "exec(open('tools/freecad/rotor_grooves.py').read())"

Run from the repository root, with FreeCAD closed. Run as a script it rewrites the ALT rotor
in `3D Files/ALT_KNOB_EXT.FCStd` (body `Body001`, label Rotor), keeping the GUI colours;
`baro_knob.py` imports `apply()` to put the BARO rotor's grooves at its own angles.

Why: the notches were a PartDesign Hole Ø2.0 × 0.5 with an angled 90 deg drill point, so
the Ø2 ball sank 1.09 mm, with its equator 0.09 mm below the notch rim. The rim then
held the ball from above: the ring locked instead of clicking. Forced, the rotor tipped
back and the ball, with only 0.41 mm left in the panel pocket, jumped out.

The seat now is a V groove, 90 deg included, A deep and 2 A wide at the rotor face, running
radially across the ball track (r R_BALL ± L/2, out through the rotor rim):
* the ball sinks A - (sqrt(2) - 1) = 0.39 mm and leaves on a 45 deg ramp, which clicks
  both ways;
* in the seat the ball centre stays 0.11 mm inside the panel pocket (the rotor face is
  0.5 mm behind the pocket mouth), its top 1.11 mm inside;
* the spring (5 mm free) works at 3.0 mm on the face and 3.39 mm in the seat;
* a radial groove forgives the radial play of the printed ring, a conical seat would not.
"""
import math
import os
import sys

import FreeCAD as App
import Part
import Sketcher

V = App.Vector
A = 0.8          # groove depth = half its width at the rotor face (90 deg V)
L = 3.0          # groove length along the radius, centred on the ball track
OVER = 0.2       # the profile runs this far above the face, so the cut is clean
Z_FACE = -3.5    # rotor face towards the panel, rotor body coordinates
R_BALL = 13.8


def seat_sink():
    """How far a Ø2 ball sinks into the groove below the rotor face."""
    return A - (math.sqrt(2) - 1)


def _profile(sk):
    sk.deleteAllGeometry()
    w = A + OVER                             # the 45 deg flanks carried up to OVER above the face
    pts = [V(-w, OVER, 0), V(w, OVER, 0), V(0, -A, 0)]
    for k in range(3):
        sk.addGeometry(Part.LineSegment(pts[k], pts[(k + 1) % 3]))
    for k in range(3):
        sk.addConstraint(Sketcher.Constraint("Coincident", k, 2, (k + 1) % 3, 1))
    sk.addConstraint(Sketcher.Constraint("DistanceX", -1, 1, 0, 1, -w))
    sk.addConstraint(Sketcher.Constraint("DistanceY", -1, 1, 0, 1, OVER))
    sk.addConstraint(Sketcher.Constraint("DistanceX", -1, 1, 0, 2, w))
    sk.addConstraint(Sketcher.Constraint("DistanceY", -1, 1, 0, 2, OVER))
    sk.addConstraint(Sketcher.Constraint("DistanceX", -1, 1, 2, 1, 0.0))
    sk.addConstraint(Sketcher.Constraint("DistanceY", -1, 1, 2, 1, -A))


def _offset(r, deg):
    """Sketch plane through the seat, normal along the radius: sketch x tangential, y = +Z."""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    m = App.Matrix(-s, 0, c, 0,
                   c, 0, s, 0,
                   0, 1, 0, 0,
                   0, 0, 0, 1)
    return App.Placement(V(r * c, r * s, Z_FACE), App.Rotation(m))


def apply(doc, rotor, angles):
    """Give `rotor` (a PartDesign Body) one V groove per angle (degrees, body coordinates),
    at r R_BALL. Removes the drilled notches if the body still has them; re-run safe."""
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
        _profile(sk)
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


def check(rotor, angles, label):
    """Drop a Ø2 ball onto each seat and print how far it sinks below the rotor face."""
    sh = rotor.Shape
    print("%s: valid %s, %d solid(s), vol %.2f" % (label, sh.isValid(), len(sh.Solids), sh.Volume))
    for deg in angles:
        x, y = R_BALL * math.cos(math.radians(deg)), R_BALL * math.sin(math.radians(deg))
        lo, hi = Z_FACE - 2.0, Z_FACE + 1.0           # ball centre: lo collides, hi is free
        for _ in range(40):
            mid = (lo + hi) / 2
            ball = Part.makeSphere(1.0, V(x, y, mid))
            if sh.common(ball).Volume > 1e-6:
                lo = mid
            else:
                hi = mid
        print("  seat at %.1f deg: ball centre %.3f, sinks %.3f below the face (expected %.3f)"
              % (deg % 360, hi, Z_FACE + 1.0 - hi, seat_sink()))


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
