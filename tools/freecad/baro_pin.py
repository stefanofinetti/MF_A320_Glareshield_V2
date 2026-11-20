"""BARO end stop: a pin in the EFIS panel back, an arc slot in the BARO rotor (2026-11-19).

    "C:/Program Files/FreeCAD 1.1/bin/FreeCADCmd.exe" -c "exec(open('tools/freecad/baro_pin.py').read())"

Run from the repository root, with FreeCAD closed, after baro_knob.py (which imports
`apply()` and cuts the slot in the BARO rotor). Run as a script it writes the drill jig,
`3D Files/BARO_PIN_JIG.FCStd`, then checks pin, slot and jig in EFIS_L.FCStd and
EFIS_R.FCStd (read only).

Why: the ALT ring stops on two lobes against the pillar bosses (rotor_stops.py), but the
BARO travel (86.8 deg) is longer than any free arc between two bosses and nothing at the
front can stop the ring. Panels printed from 2026-11-20 on have the pin printed
(efis_panel.py, BaroPin_Pad, from R_PIN, THETA_P, PIN_D and PIN_OUT here); on the user's
panels, already printed, the stop is drilled in:
* **Pin:** an M2.5 x 3 grub screw, socket outwards, screwed (self-tapping, a drop of CA)
  into a Ø2.0 hole drilled 2.4 mm deep (to the drill tip; about 1.8 at full diameter) in the
  panel back, at r 10.5 and panel angle THETA_P round the BARO axis. It does not bottom: it
  is set 1.5 mm out of the back (Z -8 ... -9.5), 1.5 mm in the panel. An x4 would not fit:
  bottomed it stands 2.2 out, into the slot floor.
  The panel there is solid from Z -8 to -5; above it lies the BARO ring's flange, so the
  hole stops 0.6 mm short of the ring's seat and is hidden under the ring.
* **Slot:** an arc in the rotor face towards the panel (rotor Z -8.5 global, 0.5 below the
  back), r 9.1 ... 11.9, SLOT_DEPTH deep, round ends. The pin meets an end STOP_EARLY mm
  (at the ball track) before the ball reaches the seat centre, as the ALT lobes, so the
  seat's 45 deg ramp holds the ring against the pin. The slot runs THETA_P +- 50 deg in rotor
  coordinates: 58 deg (8.5 mm of wall) from the magnet pocket, clear of both seats.
* **Jig:** a disc on the panel back, centred by a spigot in the Ø16 floor hole and turned
  by a peg in the ball pocket (r 13.8, 270 deg), with a guide drawn Ø2.45 (about 2.04 printed) for the drill.

Angles: panel coordinates round the BARO axis; the rotor is linked turned (pointer - 90) deg
(-43.4 on hPa, +43.4 on inHg), so a panel angle a is rotor angle a - yaw.
"""
import math
import os
import sys

import FreeCAD as App
import Part
import Sketcher

V = App.Vector
R_PIN = 10.5                 # pin circle round the BARO axis
THETA_P = 43.0               # pin panel angle
PIN_D = 2.5                  # M2.5 rod
SLOT_W = 2.8                 # slot width (pin + 0.15 a side)
SLOT_DEPTH = 1.4             # into the rotor face (rotor 2 mm thick)
Z_FACE = -3.5                # rotor face towards the panel, rotor body coordinates
HALF_TRAVEL = 43.4           # hPa 46.6 deg, inHg 133.4 deg: yaw -43.4 ... +43.4
STOP_EARLY = 0.2             # mm at the ball track (r 13.8) before the seat centre
R_BALL = 13.8
Z_BACK = -8.0                # panel back (global, Z 0 on the panel face)
PIN_OUT = 1.5                # pin out of the panel back
PIN_L = 3.0                  # M2.5 x 3 grub screw
HOLE_D, HOLE_TIP = 2.0, 2.4  # drill, depth to the tip
# jig, panel coordinates (BARO axis at the origin)
JIG_T = 6.0                  # plate thickness, Z -14 ... -8
JIG_R = 13.3                 # plate radius (the panel back is flat at Z -8 inside r 14)
SPIGOT_R, SPIGOT_H = 7.85, 2.5    # in the Ø16 floor hole
# printed sizes (bench, 2026-11-20): a Ø2.2 peg came out 2.12, a Ø2.2 hole 1.79
PEG_R, PEG_H, PEG_AT = 1.0, 1.5, 270.0   # in the ball pocket (Ø2.35 drawn, ~2.1 printed): ~1.92
TAB_R = 1.8                  # plate lobe round the peg (r 15.6: the Korry case wall is at 16.1)
GUIDE_D = 2.45               # prints ~2.04: a Ø2.0 (1.97) drill goes in with < 0.1 play
NAMES = ("PinSlotSketch", "PinSlot")


def at(r, deg, z=0.0):
    return V(r * math.cos(math.radians(deg)), r * math.sin(math.radians(deg)), z)


def slot_ends():
    """Rotor angles of the two end-cap centres."""
    early = math.degrees(STOP_EARLY / R_BALL)
    contact = math.degrees((SLOT_W - PIN_D) / 2 / R_PIN)
    e = HALF_TRAVEL - early - contact
    return THETA_P - e, THETA_P + e


def _slot_profile(sk):
    sk.deleteAllGeometry()
    a1, a2 = (math.radians(a) for a in slot_ends())
    h = SLOT_W / 2
    c1, c2 = at(R_PIN, math.degrees(a1)), at(R_PIN, math.degrees(a2))
    z = V(0, 0, 1)
    sk.addGeometry(Part.ArcOfCircle(Part.Circle(V(), z, R_PIN + h), a1, a2))            # 0 outer
    sk.addGeometry(Part.ArcOfCircle(Part.Circle(c2, z, h), a2, a2 + math.pi))            # 1 cap
    sk.addGeometry(Part.ArcOfCircle(Part.Circle(V(), z, R_PIN - h), a1, a2))            # 2 inner
    sk.addGeometry(Part.ArcOfCircle(Part.Circle(c1, z, h), a1 + math.pi, a1 + 2 * math.pi))  # 3 cap
    for g1, p1, g2, p2 in ((0, 2, 1, 1), (1, 2, 2, 2), (2, 1, 3, 1), (3, 2, 0, 1)):
        sk.addConstraint(Sketcher.Constraint("Coincident", g1, p1, g2, p2))


def apply(doc, rotor):
    """Cut (or update) the pin slot in the BARO rotor body; re-run safe."""
    origin_xy = [f for f in rotor.Origin.OriginFeatures if f.Role == "XY_Plane"][0]
    sk, pk = doc.getObject(NAMES[0]), doc.getObject(NAMES[1])
    if sk is None:
        sk = rotor.newObject("Sketcher::SketchObject", NAMES[0])
        pk = rotor.newObject("PartDesign::Pocket", NAMES[1])
        pk.Profile = sk
    sk.AttachmentSupport = [(origin_xy, "")]
    sk.MapMode = "ObjectXY"
    sk.AttachmentOffset = App.Placement(V(0, 0, Z_FACE), App.Rotation())
    _slot_profile(sk)
    sk.Label, sk.Visibility = NAMES[0], False
    pk.Label = NAMES[1]
    pk.Type = "Length"
    pk.Length = SLOT_DEPTH
    pk.Refine = True
    rotor.Tip = pk
    return slot_ends()


def _circle_sketch(body, name, z, circles):
    origin_xy = [f for f in body.Origin.OriginFeatures if f.Role == "XY_Plane"][0]
    sk = body.newObject("Sketcher::SketchObject", name)
    sk.AttachmentSupport = [(origin_xy, "")]
    sk.MapMode = "ObjectXY"
    sk.AttachmentOffset = App.Placement(V(0, 0, z), App.Rotation())
    for c, r in circles:
        i = sk.addGeometry(Part.Circle(V(c.x, c.y, 0), V(0, 0, 1), r))
        sk.addConstraint(Sketcher.Constraint("Radius", i, r))
        sk.addConstraint(Sketcher.Constraint("DistanceX", -1, 1, i, 3, c.x))
        sk.addConstraint(Sketcher.Constraint("DistanceY", -1, 1, i, 3, c.y))
    sk.Visibility = False
    return sk


def make_jig(path):
    """The drill jig, in panel coordinates round the BARO axis (Z 0 on the panel face)."""
    doc = App.newDocument("BARO_PIN_JIG")
    part = doc.addObject("App::Part", "Jig")
    part.Label = "BARO Pin Jig"
    body = doc.addObject("PartDesign::Body", "Body")
    body.Label = "JigBody"
    part.addObject(body)
    peg = at(R_BALL, PEG_AT)
    # plate: the disc and a lobe round the peg, fused by the pad
    sk = _circle_sketch(body, "PlateSketch", Z_BACK - JIG_T, [(V(), JIG_R), (peg, TAB_R)])
    pad = body.newObject("PartDesign::Pad", "Plate")
    pad.Profile, pad.Length = sk, JIG_T
    sk = _circle_sketch(body, "SpigotSketch", Z_BACK, [(V(), SPIGOT_R)])
    p2 = body.newObject("PartDesign::Pad", "Spigot")
    p2.Profile, p2.Length = sk, SPIGOT_H
    sk = _circle_sketch(body, "PegSketch", Z_BACK, [(peg, PEG_R)])
    p3 = body.newObject("PartDesign::Pad", "Peg")
    p3.Profile, p3.Length = sk, PEG_H
    sk = _circle_sketch(body, "GuideSketch", Z_BACK, [(at(R_PIN, THETA_P), GUIDE_D / 2)])
    pk = body.newObject("PartDesign::Pocket", "Guide")
    pk.Profile, pk.Type = sk, "ThroughAll"
    pk.Refine = True
    body.Tip = pk
    doc.recompute()
    for f in body.Group:
        if f.isDerivedFrom("PartDesign::Feature"):
            f.Visibility = f == body.Tip
    doc.saveAs(path)
    return doc, body


def _gpl(o):
    gp = o.Placement
    par = o.getParentGeoFeatureGroup()
    while par is not None:
        gp = par.Placement.multiply(gp)
        par = par.getParentGeoFeatureGroup()
    return gp


def check(repo, jig_shape):
    """Pin, slot and jig in EFIS_L and EFIS_R: the stops, the slot's gap to the pin over the
    travel, and every fixed solid round pin and jig."""
    for f in ("EFIS_L", "EFIS_R"):
        d = App.openDocument(os.path.join(repo, "3D Files", f + ".FCStd"), True)
        rot = [o for o in d.Objects if o.Label == "BARO_Rotor"][0]
        gp = _gpl(rot)
        ax = V(gp.Base.x, gp.Base.y, 0)
        yaw0 = gp.Rotation.toEuler()[0]
        rotor = Part.getShape(rot).copy()               # as placed: on hPa
        pin = Part.makeCylinder(PIN_D / 2, PIN_L,
                                ax + at(R_PIN, THETA_P, Z_BACK - PIN_OUT))
        hole = Part.makeCylinder(HOLE_D / 2, HOLE_TIP, ax + at(R_PIN, THETA_P, Z_BACK))
        jig = jig_shape.copy()
        jig.translate(ax)
        zone = Part.makeCylinder(18, 14, ax + V(0, 0, -16))
        fixed = []
        for o in d.Objects:
            if o is rot or not hasattr(o, "Shape") or o.TypeId in ("App::Origin", "App::DocumentObjectGroup", "App::Part"):
                continue
            if o.getParentGeoFeatureGroup() is not None and o.TypeId != "App::Link":
                continue
            try:
                s = Part.getShape(o)
            except Exception:
                continue
            if not s.BoundBox.intersect(zone.BoundBox):
                continue
            for so in s.Solids:
                if so.BoundBox.intersect(zone.BoundBox):
                    c = so.common(zone)
                    if c.Volume > 1e-3:
                        fixed.append((o.Label, c))
        print("== %s: BARO axis (%.1f, %.1f), rotor yaw %.1f" % (f, ax.x, ax.y, yaw0))

        def turned(dyaw):
            s = rotor.copy()
            s.rotate(ax, V(0, 0, 1), dyaw)
            return s

        def gap(dyaw):
            return turned(dyaw).distToShape(pin)[0]

        span = 2 * HALF_TRAVEL
        # the ring never reaches either seat centre (the pin stops it STOP_EARLY before)
        inner = [2.0 + k * (span - 4.0) / 40.0 for k in range(41)]
        worst = min((gap(a), a) for a in inner)
        print("  pin to rotor from 2 deg past hPa to 2 deg short of inHg: smallest %.3f mm at %.1f deg" % worst)
        for label, start, out in (("hPa", 0.0, -1), ("inHg", span, 1)):
            lo, hi = start - 3 * out, start + 3 * out       # lo free, hi in contact
            for _ in range(18):
                m = (lo + hi) / 2
                if gap(m) > 1e-3:
                    lo = m
                else:
                    hi = m
            print("  past %s the slot end meets the pin %.2f deg = %.2f mm at the ball track %s the seat"
                  % (label, abs(lo - start), abs(lo - start) * math.pi / 180 * R_BALL,
                     "past" if (lo - start) * out > 0 else "before"))

        print("  pin tip to slot floor %.2f mm; pin in the slot %.2f mm"
              % (Z_BACK - PIN_OUT - (gp.Base.z + Z_FACE - SLOT_DEPTH), (gp.Base.z + Z_FACE) - (Z_BACK - PIN_OUT)))
        rows = []
        for lab, c in fixed:
            if "Transparent" in lab or "Top Ral" in lab or "White" in lab:
                rows.append(("jig in panel (overlap vol)", lab, jig.common(c).Volume))
                continue
            rows.append(("pin", lab, pin.distToShape(c)[0]))
            rows.append(("hole", lab, hole.distToShape(c)[0]))
            if "BARO" in lab and "Pillar" not in lab or "PCB" in lab or "OLED" in lab:
                continue                                   # removed to drill
            rows.append(("jig", lab, jig.distToShape(c)[0]))
        best = {}
        for k, lab, v in rows:
            key = (k, lab)
            best[key] = min(best.get(key, 9e9), v)
        for (k, lab), v in sorted(best.items()):
            print("  %-28s %-28s %.3f" % (k, lab, v))
        App.closeDocument(d.Name)


if __name__ == "__main__" or "baro_pin" not in sys.modules:
    REPO = r"D:/MobiFlight/MF_A320_Glareshield_V2"
    sys.path.insert(0, os.path.join(REPO, "tools", "freecad"))
    import keep_gui
    path = os.path.join(REPO, "3D Files", "BARO_PIN_JIG.FCStd")
    gui = keep_gui.take(path)
    doc, body = make_jig(path)
    sh = body.Shape
    print("jig: valid %s, %d solid(s), vol %.2f, BB %s" % (sh.isValid(), len(sh.Solids), sh.Volume, sh.BoundBox))
    print("invalid:", [o.Name for o in doc.Objects if o.State and "Invalid" in o.State])
    jig_shape = sh.copy()
    App.closeDocument(doc.Name)
    print("GUI settings kept:", keep_gui.put(path, gui), "view providers")
    print("slot ends (rotor deg): %.2f, %.2f" % slot_ends())
    check(REPO, jig_shape)
