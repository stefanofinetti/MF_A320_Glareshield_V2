"""EFIS BARO ring, rotor and knob: 3D Files/BARO_KNOB.FCStd (2026-11-09).

    FreeCADCmd -c "exec(open('tools/freecad/baro_knob.py').read())"

Built from the FCU parts, which are only read (never saved):
* **Ring:** the FCU ALT ring as it is (ALT_KNOB_EXT.FCStd, body Ring). The EFIS panel has
  the same ring hole, halo, Ø16 floor hole and ball pocket (r 13.8 at 270 deg).
* **Rotor:** the ALT rotor without its end-stop lobes, magnet and seats moved for the BARO ring:
  - the pointer reads "hPa" at 46.6 deg and "inHg" at 133.4 deg (the inner ends of the
    legends), so the ring travels 86.8 deg;
  - the notches sit where the ball (panel 270 deg) meets the rotor in those two positions:
    ring angles 313.4 and 226.6 deg, r 13.8 (ring coordinates: pointer on +Y);
  - an arc slot in its face for the end-stop pin in the panel back (baro_pin.py);
  - the magnet goes over U7, which is at r 12, 100 deg on the EFIS board (moved there by
    tools/pcbgen/efis_move_u7.py): ring angle 143.4 deg, 53.4 deg counter-clockwise of the
    pointer. On "hPa" it is over U7 (input low); on "inHg" it is 16.5 mm away.
* **Knob:** the ALT lower piece (it sits inside the ring) with the SPD cap on top, 5 mm
  higher as on the ALT (19 ... 26), without the white ring groove, and "PULL" over "STD"
  engraved 0.4 mm into the top for white in Bambu Studio.
All parts are on the BARO axis, Z 0 on the panel face; link them as the FCU ALT parts:
ring and rotor at Z -5 turned to the pointer angle less 90 deg, the knob turned 90 deg.
"""
import math
import os
import sys
import FreeCAD as App
import Part
import Sketcher

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)) if "__file__" in dir() else
                                    r"D:/MobiFlight/MF_A320_Glareshield_V2/tools/freecad", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tools", "freecad"))
import keep_gui
import rotor_grooves
import rotor_stops
import baro_pin
import Draft

V = App.Vector
D3 = os.path.join(REPO, "3D Files")
OUT = os.path.join(D3, "BARO_KNOB.FCStd")
FONT = os.path.join(D3, "Fonts", "OpenBus.ttf").replace("\\", "/")

HPA, INHG, U7 = 46.6, 133.4, 100.0           # pointer angles and U7, panel degrees
BALL, R_BALL, R_MAG = 270.0, 13.8, 12.0
MAG_R = rotor_stops.MAG_R                    # as the ALT rotor (printed size, rotor_stops.py)
CAP_DZ = 5.0                                 # SPD cap 14 ... 21 -> 19 ... 26 on the ALT neck
TEXT = (("PULL", 2.2), ("STD", -2.2))        # line, baseline offset of its cap-height middle
TEXT_H, TEXT_DEPTH = 3.2, 0.4


def ring_angle(panel_deg, pointer_deg):
    """Angle in ring coordinates (pointer on +Y) of a panel angle, with the ring on `pointer_deg`."""
    return (panel_deg - (pointer_deg - 90.0)) % 360.0


def at(r, deg):
    return V(r * math.cos(math.radians(deg)), r * math.sin(math.radians(deg)), 0)


def reset_circles(sk, centres_global, radius):
    """Replace a sketch's geometry by circles at global XY centres (its own plane)."""
    sk.deleteAllGeometry()
    inv = sk.getGlobalPlacement().inverse()
    for c in centres_global:
        p = inv.multVec(V(c.x, c.y, sk.getGlobalPlacement().Base.z))
        i = sk.addGeometry(Part.Circle(V(p.x, p.y, 0), V(0, 0, 1), radius))
        sk.addConstraint(Sketcher.Constraint("Radius", i, radius))
        sk.addConstraint(Sketcher.Constraint("DistanceX", -1, 1, i, 3, p.x))
        sk.addConstraint(Sketcher.Constraint("DistanceY", -1, 1, i, 3, p.y))


gui = keep_gui.take(OUT)
alt = App.openDocument(os.path.join(D3, "ALT_KNOB_EXT.FCStd"), True)     # hidden, read only
spd = App.openDocument(os.path.join(D3, "SPD_KNOB.FCStd"), True)
doc = App.newDocument("BARO_KNOB")
doc.saveAs(OUT)                              # a link to another file needs a saved document

# ---- ring and rotor ------------------------------------------------------------------------
# The ring is the ALT ring itself: a link, so the two stay one part. Its sketches have
# external references FreeCAD lost (Sketch003 "malformed"), so a copy would not rebuild.
ring = doc.addObject("App::Link", "Ring")
ring.LinkedObject = alt.getObject("Body")
ring.Label = "BARO Ring (ALT ring)"
# The rotor is a copy; its binder of the ring is detached, so it keeps the ring faces it was
# drawn on and the copied ring can go.
doc.copyObject(alt.getObject("Body001"), True)
byname = {o.Label: o for o in doc.Objects}
rotor, ring_copy = byname["Rotor"], byname["Ring"]
rotor.Label = "BARO Rotor"
binder = [o for o in rotor.Group if o.TypeId == "PartDesign::SubShapeBinder"][0]
binder.BindMode = "Detached"
for o in ring_copy.Group[::-1]:
    if o.TypeId != "App::Origin":
        doc.removeObject(o.Name)
left = [ring_copy.Origin.Name] + [f.Name for f in ring_copy.Origin.OriginFeatures]
doc.removeObject(ring_copy.Name)
for n in left:                               # the origin, if removing the body left it
    if doc.getObject(n):
        doc.removeObject(n)
mag = [o for o in rotor.Group if o.TypeId == "Sketcher::SketchObject" and
       any(f.TypeId == "PartDesign::Pocket" and f.Profile and f.Profile[0] == o for f in rotor.Group)][0]
reset_circles(mag, [at(R_MAG, ring_angle(U7, HPA))], MAG_R)
# no end-stop lobes: the BARO travel (86.8 deg) is longer than the free arc between two
# bosses, so the ALT rotor's lobes would hit them (rotor_stops.py)
rotor_stops.remove(doc, rotor)
# detent seats: asymmetric radial grooves (rotor_grooves.py), where the ball meets the rotor on hPa and inHg
seats = [ring_angle(BALL, HPA), ring_angle(BALL, INHG)]
rotor_grooves.apply(doc, rotor, seats)
# end stop: an arc slot for the pin in the panel back (baro_pin.py)
baro_pin.apply(doc, rotor)
for f in rotor.Group:
    if f is not binder:
        f.touch()
doc.recompute()
rotor_grooves.check(rotor, seats, "BARO rotor")
for f in rotor.Shape.Faces:
    sf = f.Surface
    if sf.__class__.__name__ == "Cylinder" and abs(sf.Radius - MAG_R) < 1e-3:
        c = sf.Center
        print("  magnet pocket r %.3f at r %.2f, %.1f deg" % (sf.Radius, math.hypot(c.x, c.y), math.degrees(math.atan2(c.y, c.x)) % 360))

# ---- knob: ALT lower piece + SPD cap ---------------------------------------------------------
knob = doc.addObject("App::Part", "Knob")
knob.Label = "BARO Knob"
main = doc.copyObject(alt.getObject("Body002"), True)
main.Label = "MainBody"
head = doc.copyObject(spd.getObject("Body001"), True)
head.Label = "Head"
knob.addObject(main)
knob.addObject(head)
head.Placement = App.Placement(V(0, 0, CAP_DZ), App.Rotation())
groove = [o for o in head.Group if o.TypeId == "PartDesign::Pocket"][-1]   # the white ring groove
gsk = groove.Profile[0]
pp = [o for o in head.Group if o.TypeId == "PartDesign::PolarPattern"][0]
head.Tip = pp
head.removeObject(groove)
head.removeObject(gsk)
doc.removeObject(groove.Name)
doc.removeObject(gsk.Name)
doc.recompute()
ztop = head.Shape.BoundBox.ZMax - CAP_DZ     # body coordinates

# "PULL" over "STD", engraved; turned -90 deg so it reads upright once the knob is linked
# turned 90 deg, as the FCU knobs
for k, (t, dy) in enumerate(TEXT):
    ss = Draft.make_shapestring(String=t, FontFile=FONT, Size=TEXT_H, Tracking=0)
    ss.Justification = "Middle-Center"
    ss.JustificationReference = "Cap Height"
    ss.Placement = App.Placement(V(dy, 0, ztop), App.Rotation(V(0, 0, 1), -90))
    ss.Label = "Text_" + t
    head.addObject(ss)
    pk = head.newObject("PartDesign::Pocket", "Text_%s_Pocket" % t)
    pk.Profile = ss
    pk.Length = TEXT_DEPTH
    ss.Visibility = False
doc.recompute()

for o in doc.Objects:
    if o.TypeId == "Sketcher::SketchObject" or o.TypeId.startswith("Part::Part2DObject") or "ShapeString" in o.TypeId:
        o.Visibility = False
bad = [o.Name for o in doc.Objects if o.State and o.State != ["Up-to-date"] and o.TypeId != "App::Link"]
print("not up to date:", bad)
for b in (ring, rotor, main, head):
    for f in getattr(b, "Group", []):
        if hasattr(f, "Visibility") and f.isDerivedFrom("PartDesign::Feature"):
            f.Visibility = f == b.Tip
    print(f"{b.Label}: valid {b.Shape.isValid()} solids {len(b.Shape.Solids)} vol {b.Shape.Volume:.1f} "
          f"BB {b.Shape.BoundBox}")
App.closeDocument(alt.Name)
App.closeDocument(spd.Name)
doc.saveAs(OUT)
print("GUI settings kept:", keep_gui.put(OUT, gui), "view providers")
