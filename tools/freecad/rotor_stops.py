"""ALT rotor end stops: two lobes on the rotor rim against the panel's pillar bosses (2026-11-19).

    "C:/Program Files/FreeCAD 1.1/bin/FreeCADCmd.exe" -c "exec(open('tools/freecad/rotor_stops.py').read())"

Run from the repository root, with FreeCAD closed, after rotor_grooves.py. It adds the lobes
to the ALT rotor in `3D Files/ALT_KNOB_EXT.FCStd` (body `Body001`, label Rotor), keeping
the GUI colours, then checks the travel in `3D Files/FCU.FCStd` (read only).

Why: the detent seats alone (rotor_grooves.py) click, but nothing stops the ring past
"100" or "1000". The panel cannot be reprinted, but its four Ø6 pillar bosses (Z -8 ... -13)
stand round the ALT axis at r 17.68, 45/135/225/315 deg, 0.39 mm outside the rotor
rim, in the rotor's Z range. Two lobes on the rim stop against the two lower ones:
* the left lobe, turning counter-clockwise, meets the boss at 225 deg on "100";
* the right lobe, turning clockwise, meets the boss at 315 deg on "1000".
Each lobe is a 3 mm wide strip with a round end, out to r 17, the rotor's full 2 mm
thick. It meets the boss STOP_EARLY mm (at the ball track) before the ball reaches the
seat centre, so the 45 deg ramp of the seat holds the rotor against the stop: no
rattle. If a printed stop comes early, file the lobe's flank.

Angles (body coordinates, pointer on +Y): the rotor is linked turned (pointer - 90) deg,
so "100" (117 deg) is +27 and "1000" (58 deg) is -32.

Not on the EFIS BARO rotor: its 86.8 deg travel is longer than any free arc between two
bosses (75 deg at most), so a lobe would hit the other boss. baro_knob.py removes them
from its copy of this rotor.
"""
import math
import os
import sys

import FreeCAD as App
import Part
import Sketcher

V = App.Vector
W = 3.0                      # lobe width
R_TIP = 17.0                 # lobe tip radius
R_ROOT = 13.8                # the lobe starts inside the rotor rim (r 14.3)
Z0, T = -5.5, 2.0            # rotor body Z range: -5.5 ... -3.5
R_BOSS, BOSS_R = 17.68, 3.0  # pillar bosses round the ALT axis
STOP_EARLY = 0.2             # mm at r 13.8 (the ball track) before the seat centre
YAW_100, YAW_1000 = 27.0, -32.0
LOBES = (("StopLobeL", 225.0, YAW_100, -1), ("StopLobeR", 315.0, YAW_1000, 1))
NAMES = ("StopLobeL", "StopLobeR")
# magnet pocket for the Ø2 × 1 disc: drawn Ø2.35 it printed about 1.92 (bench, 2026-11-20;
# small holes print about 0.43 under), so it is drawn Ø2.55 for about 2.12
MAG_R = 1.275


def _seg_dist(p, a, b):
    d = b - a
    t = max(0.0, min(1.0, (p - a).dot(d) / d.dot(d)))
    return (p - a - d * t).Length


def lobe_clearance(phi, boss):
    """Gap between a lobe on panel angle `phi` and the boss at `boss` deg (2D, mm)."""
    u = V(math.cos(math.radians(phi)), math.sin(math.radians(phi)), 0)
    c = V(R_BOSS * math.cos(math.radians(boss)), R_BOSS * math.sin(math.radians(boss)), 0)
    return _seg_dist(c, u * R_ROOT, u * (R_TIP - W / 2)) - BOSS_R - W / 2


def lobe_angle(boss, yaw, side):
    """Body angle of a lobe that touches `boss` with the rotor STOP_EARLY short of `yaw`.
    side -1: the lobe comes to the boss turning counter-clockwise (it sits clockwise of it)."""
    lo, hi = (boss - 40, boss) if side < 0 else (boss, boss + 40)
    for _ in range(60):
        m = (lo + hi) / 2
        if (lobe_clearance(m, boss) > 0) == (side < 0):
            lo = m
        else:
            hi = m
    early = math.degrees(STOP_EARLY / 13.8)
    return ((lo + hi) / 2 - (yaw + side * early)) % 360.0


def _profile(sk, deg):
    """Strip from R_ROOT to a semicircle centred at R_TIP - W/2, along the radius at `deg`."""
    sk.deleteAllGeometry()
    a = math.radians(deg)
    u, n = V(math.cos(a), math.sin(a), 0), V(-math.sin(a), math.cos(a), 0)
    h, rc = W / 2, R_TIP - W / 2
    p0, p1 = u * R_ROOT - n * h, u * rc - n * h
    p2, p3 = u * rc + n * h, u * R_ROOT + n * h
    sk.addGeometry(Part.LineSegment(p0, p1))
    arc = Part.ArcOfCircle(Part.Circle(u * rc, V(0, 0, 1), h), a - math.pi / 2, a + math.pi / 2)
    sk.addGeometry(arc)
    sk.addGeometry(Part.LineSegment(p2, p3))
    sk.addGeometry(Part.LineSegment(p3, p0))
    for k in range(4):                     # closed loop; the shape is set by the points
        sk.addConstraint(Sketcher.Constraint("Coincident", k, 2, (k + 1) % 4, 1))


def apply(doc, rotor):
    """Add (or update) the two lobes on the ALT rotor body; re-run safe."""
    origin_xy = [f for f in rotor.Origin.OriginFeatures if f.Role == "XY_Plane"][0]
    angles = {}
    for name, boss, yaw, side in LOBES:
        deg = lobe_angle(boss, yaw, side)
        angles[name] = deg
        sk = doc.getObject(name + "Sketch")
        pad = doc.getObject(name)
        if sk is None:
            sk = rotor.newObject("Sketcher::SketchObject", name + "Sketch")
            pad = rotor.newObject("PartDesign::Pad", name)
            pad.Profile = sk
        sk.AttachmentSupport = [(origin_xy, "")]
        sk.MapMode = "ObjectXY"
        sk.AttachmentOffset = App.Placement(V(0, 0, Z0), App.Rotation())
        _profile(sk, deg)
        sk.Label = name + "Sketch"
        sk.Visibility = False
        pad.Label = name
        pad.Type = "Length"
        pad.Length = T
        pad.Refine = True
    rotor.Tip = doc.getObject(NAMES[-1])
    for f in rotor.Group:
        if f.isDerivedFrom("PartDesign::Feature"):
            f.Visibility = f == rotor.Tip
    doc.recompute()
    return angles


def set_magnet(doc, rotor, r=MAG_R):
    """Set the radius of the rotor's magnet pocket (the pocket drawn from one small circle)."""
    for f in rotor.Group:
        if f.TypeId != "PartDesign::Pocket" or not f.Profile:
            continue
        sk = f.Profile[0]
        geo = sk.Geometry
        if len(geo) != 1 or geo[0].__class__.__name__ != "Circle" or not 1.0 < geo[0].Radius < 1.5:
            continue
        for i, c in enumerate(sk.Constraints):
            if c.Type == "Radius":
                sk.setDatum(i, App.Units.Quantity("%f mm" % r))
            elif c.Type == "Diameter":
                sk.setDatum(i, App.Units.Quantity("%f mm" % (2 * r)))
        if abs(sk.Geometry[0].Radius - r) > 1e-6:          # no dimension: set the circle
            g = sk.Geometry[0]
            g.Radius = r
            sk.Geometry = [g]
        return sk
    raise RuntimeError("magnet pocket not found")


def remove(doc, rotor):
    """Take the lobes off a copy of the rotor (the BARO rotor)."""
    feats = [o for o in rotor.Group if o.Label.startswith(NAMES)]
    if not feats:
        return
    keep = [o for o in rotor.Group if o.isDerivedFrom("PartDesign::Feature") and o not in feats]
    rotor.Tip = keep[-1]
    for o in feats[::-1]:
        rotor.removeObject(o)
        doc.removeObject(o.Name)


def _gpl(o):
    gp = o.Placement
    par = o.getParentGeoFeatureGroup()
    while par is not None:
        gp = par.Placement.multiply(gp)
        par = par.getParentGeoFeatureGroup()
    return gp


def check_fcu(repo, lobes_shape):
    """Turn the lobes (body coordinates) through the ring travel in FCU.FCStd and print their
    gap to every fixed solid round them (panel, bosses, hardware, board parts), and where
    each lobe stops. The rest of the rotor is the same as before."""
    d = App.openDocument(os.path.join(repo, "3D Files", "FCU.FCStd"), True)
    link = [o for o in d.Objects if o.TypeId == "App::Link" and o.LinkedObject is not None
            and o.LinkedObject.Name == "Body001" and "ALT_KNOB_EXT" in o.LinkedObject.Document.FileName][0]
    gp = _gpl(link)
    axis = V(gp.Base.x, gp.Base.y, 0)
    zone = Part.makeCylinder(20, T + 2.0, V(axis.x, axis.y, gp.Base.z + Z0 - 1.0))
    fixed = []
    for o in d.Objects:
        if o is link or not hasattr(o, "Shape") or o.TypeId.startswith("App::Origin")                 or o.TypeId == "App::DocumentObjectGroup":
            continue
        if o.getParentGeoFeatureGroup() is not None and o.TypeId != "App::Link":
            continue
        if o.TypeId == "App::Link" and o.LinkedObject is not None and "ALT_KNOB_EXT" in o.LinkedObject.Document.FileName:
            continue                                   # the ring and knob turn with it
        try:
            s = Part.getShape(o)
        except Exception:
            continue
        for sol in s.Solids:
            if sol.BoundBox.intersect(zone.BoundBox) and sol.common(zone).Volume > 1e-4:
                fixed.append((o.Label, sol))
    base = App.Placement(V(gp.Base.x, gp.Base.y, gp.Base.z), App.Rotation())

    def at(yaw):
        s = lobes_shape.copy()
        s.Placement = base.multiply(App.Placement(V(), App.Rotation(V(0, 0, 1), yaw))).multiply(s.Placement)
        return s

    def gap(yaw):
        s = at(yaw)
        return min((s.distToShape(sol)[0], lab) for lab, sol in fixed)

    worst = min((gap(y) + (y,) for y in [YAW_1000 + k for k in range(int(YAW_100 - YAW_1000) + 1)]))
    print("travel 1000 ... 100 (yaw %.0f ... %.0f, 1 deg steps): smallest gap %.3f mm, %s at yaw %.1f"
          % (YAW_1000, YAW_100, worst[0], worst[1], worst[2]))
    for yaw0, out, label in ((YAW_100, 1, '"100"'), (YAW_1000, -1, '"1000"')):
        g = gap(yaw0)
        lo, hi = yaw0 - 3 * out, yaw0 + 3 * out          # lo free, hi in contact
        for _ in range(16):
            m = (lo + hi) / 2
            if gap(m)[0] > 1e-3:
                lo = m
            else:
                hi = m
        d_ = (lo - yaw0) * out
        print("  on %s: nearest %s %.3f mm; turning on, the lobe meets the boss %.2f deg = %.2f mm "
              "at the ball track %s the seat centre" % (label, g[1], g[0], abs(d_), abs(d_) * math.pi / 180 * 13.8,
                                                       "before" if d_ < 0 else "after"))
    App.closeDocument(d.Name)


if __name__ == "__main__" or "rotor_stops" not in sys.modules:
    REPO = r"D:/MobiFlight/MF_A320_Glareshield_V2"
    sys.path.insert(0, os.path.join(REPO, "tools", "freecad"))
    import keep_gui
    path = os.path.join(REPO, "3D Files", "ALT_KNOB_EXT.FCStd")
    gui = keep_gui.take(path)
    doc = App.openDocument(path)
    rotor = doc.getObject("Body001")
    angles = apply(doc, rotor)
    mag = set_magnet(doc, rotor)
    doc.recompute()
    for n, a in angles.items():
        print("%s at %.2f deg (body), gap to the other boss at the far end %.2f mm" % (
            n, a, lobe_clearance(a + (YAW_1000 if n == "StopLobeL" else YAW_100), 135.0 if n == "StopLobeL" else 45.0)))
    sh = rotor.Shape
    print("magnet pocket:", ["r %.3f" % f.Surface.Radius for f in sh.Faces
                             if f.Surface.__class__.__name__ == "Cylinder" and 1.0 < f.Surface.Radius < 1.5])
    print("ALT rotor: valid %s, %d solid(s), vol %.2f, BB %s" % (sh.isValid(), len(sh.Solids), sh.Volume, sh.BoundBox))
    print("invalid:", [o.Name for o in doc.Objects if o.State and "Invalid" in o.State])
    doc.save()
    shape = Part.makeCompound([doc.getObject(n).AddSubShape.copy() for n in NAMES])
    print("lobes: %d solids, vol %.2f" % (len(shape.Solids), shape.Volume))
    App.closeDocument(doc.Name)
    print("GUI settings kept:", keep_gui.put(path, gui), "view providers")
    check_fcu(REPO, shape)
