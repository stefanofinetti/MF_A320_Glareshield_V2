"""Desk stand (3D Files/Desk_Stand.FCStd): it holds the three joined units 120 mm above the desk.

It uses the two bottom joint-plate seats (case_fcu_joints.py): the stand's heads take the
place of the two bottom Joint_Plates; the two back plates stay. Approved by the user on
2026-12-16 from a 3D page, before any solid was drawn.
  * Head (2, identical): a tongue in the seat, two M3 x 16 from below into the cases' own
    inserts, a top that carries the case floor over nearly its full depth, a rear lip that
    takes the push of the buttons, two cheeks for the frame. The tongue reaches 12 mm each
    side of the joint, not 15: the printed EFIS R has its seat filled past 12.2.
  * Frame (L and R, mirrored): leg and foot in one, printed flat.
  * Beam_High, Beam_Low: between the frames, ends in 2.5 deep pockets.
  * Shoe (L and R, mirrored, 2026-12-17): glued under the whole foot. It lifts the unit 10 mm more
    and brings the front support 40 mm further out, against tipping when a knob is pulled.
All screws M3 x 16 cylinder head, inserts M3 OD 4.6 x 5.7 in holes Ø4.2, as the panel's.

Run from the repository root, FreeCAD closed:
    "C:/Program Files/FreeCAD 26.3/bin/freecadcmd.exe" -c "exec(open('tools/freecad/desk_stand.py').read())"
Coordinates of FCU.FCStd: X right seen from the front, Y up, Z towards the back negative.
Sketch + Pad/Pocket only. DESK_STAND_DIR writes somewhere else for a trial.
"""
import math, os, sys
import FreeCAD as App
import Part, Sketcher
sys.path.insert(0, os.path.join(os.path.abspath("."), "tools", "freecad"))
import keep_gui, fix_visibility

V = App.Vector
OUT = os.path.join(os.environ.get("DESK_STAND_DIR", os.path.abspath("3D Files")), "Desk_Stand.FCStd")

JOINT, FLOOR, BACK = 130.0, -45.5, -69.0         # the joints at X +-130, case floor and back faces
DESK = FLOOR - 120.0
SEAT_Z, SEAT_T, SCREW_IN = -31.0, 3.0, 7.5       # the joint-plate seat
HOLE, HEAD_D, INSERT_D = 3.7, 6.5, 4.2           # drawn; small round holes print about 0.4 under

# head
HEAD_HALF, HEAD_T, HEAD_FRONT = 40.0, 12.0, -14.0
TONGUE_L, TONGUE_W, TONGUE_H = 12.0, 12.0, 2.8   # 2.8 in a 3.0 seat: the case rests on the head
LIP_GAP, LIP_T, LIP_H = 0.3, 3.7, 8.0
REAR = BACK - LIP_GAP - LIP_T                    # -73: this face goes on the bed
CHEEK_T, CHEEK_H, CHEEK_FRONT = 8.0, 20.0, -18.0
UNDER = FLOOR - HEAD_T
SCREW_SEAT = FLOOR + SEAT_T + 5.0 - 16.0         # M3 x 16: 5 mm into the 6 mm insert hole
CHEEK_Y, CHEEK_Z = UNDER - 10.0, (-28.0, -56.0)

# frame
FRAME_T, FRAME_FIT = 20.0, 0.2
SLOPE = 115.0 / 93.5
leg_in = lambda y: -41.0 + (y - UNDER) * SLOPE   # front line of the raked rear leg
leg_mid = lambda y: leg_in(y) - 14.0
FOOT = DESK + 16.0
OUTLINE = [(-17.0, UNDER), (-17.0, FOOT), (30.0, DESK + 10.5), (30.0, DESK), (-190.0, DESK), (-190.0, DESK + 12.5),
           (-184.0, DESK + 14.5), (-69.0, UNDER)]                                   # (z, y)
OUT_R = [0, 8, 2, 1, 1, 2, 4, 0]
WINDOW = [(-34.0, UNDER - 20.5), (-34.0, FOOT), (leg_in(FOOT), FOOT), (leg_in(UNDER - 20.5), UNDER - 20.5)]
WIN_R = [4, 4, 3, 4]

# beams: section (centre z, centre y, length along the leg / Z, thickness, angle), screw offsets
SOCKET, BEAM_FIT, BEAM_T = 2.5, 0.15, 12.0
BEAM_END = JOINT - FRAME_T / 2 + SOCKET          # 122.5
_y = -112.0
BEAMS = {"Beam_High": ((leg_mid(_y), _y), 40.0, math.atan2(93.5, 115.0), 12.0),
         "Beam_Low": ((-165.0, DESK + 8.5), 30.0, 0.0, 8.0)}
BEAM_INSERT_DEPTH, BEAM_GRIP = 9.5, 10.0         # the M3 x 16 goes 6 into the beam

# shoes: walls each side of the foot; the inner one starts in front of the low beam
SHOE_T, SHOE_FRONT, SHOE_FIT, SHOE_WALL, SHOE_WALL_H = 10.0, 70.0, 0.3, 3.0, 4.0
FOOT_FRONT, FOOT_REAR, SHOE_INNER_REAR = 30.0, -190.0, -147.0


def normal(sk):
    return sk.Placement.Rotation.multVec(V(0, 0, 1))


def at(body, name, plane, coord):
    """A sketch on an origin plane, moved so that it passes through global `coord`."""
    sk = body.newObject("Sketcher::SketchObject", name)
    sk.Label = name
    sk.AttachmentSupport = [([o for o in body.Origin.OriginFeatures if o.Role == plane][0], "")]
    sk.MapMode = "FlatFace"
    sk.recompute()
    n = normal(sk)
    sk.AttachmentOffset = App.Placement(V(0, 0, coord * (n.x + n.y + n.z)), App.Rotation())
    sk.recompute()
    return sk


def local(sk, p):
    q = sk.Placement.inverse().multVec(V(*p))
    return q.x, q.y


def poly(sk, pts, radii=None):
    """Closed polygon through global points. Plain: every corner dimensioned. With radii: arcs
    at the corners, blocked."""
    Q = [V(*local(sk, p), 0) for p in pts]
    n = len(Q)
    if not radii:
        ids = [sk.addGeometry(Part.LineSegment(Q[k], Q[(k + 1) % n]), False) for k in range(n)]
        for k in range(n):
            sk.addConstraint(Sketcher.Constraint("Coincident", ids[k], 2, ids[(k + 1) % n], 1))
        for k in range(n):
            sk.addConstraint(Sketcher.Constraint("DistanceX", -1, 1, ids[k], 1, Q[k].x))
            sk.addConstraint(Sketcher.Constraint("DistanceY", -1, 1, ids[k], 1, Q[k].y))
        return
    ends, ids = [], []
    for k in range(n):
        p, r = Q[k], radii[k]
        a, b = (Q[k - 1] - p).normalize(), (Q[(k + 1) % n] - p).normalize()
        if not r:
            ends.append((p, p))
            continue
        half = a.getAngle(b) / 2
        t = r / math.tan(half)
        p0, p1 = p + a * t, p + b * t
        m = p + (a + b).normalize() * (r / math.sin(half) - r)
        ids.append(sk.addGeometry(Part.Arc(p0, m, p1), False))
        ends.append((p0, p1))
    for k in range(n):
        ids.append(sk.addGeometry(Part.LineSegment(ends[k][1], ends[(k + 1) % n][0]), False))
    for i in ids:
        sk.addConstraint(Sketcher.Constraint("Block", i))


def circle(sk, c, d):
    x, y = local(sk, c)
    i = sk.addGeometry(Part.Circle(V(x, y, 0), V(0, 0, 1), d / 2), False)
    sk.addConstraint(Sketcher.Constraint("Diameter", i, d))
    sk.addConstraint(Sketcher.Constraint("DistanceX", -1, 1, i, 3, x))
    sk.addConstraint(Sketcher.Constraint("DistanceY", -1, 1, i, 3, y))


def extrude(body, kind, sk, length, direction):
    f = body.newObject("PartDesign::" + kind, sk.Name + "_" + kind)
    f.Label = f.Name
    f.Profile = sk
    f.Length = length
    along = normal(sk).dot(direction) > 0
    f.Reversed = (not along) if kind == "Pad" else along
    body.Tip = f
    return f


def rect(x, c, w, t, ang):
    """Corners, at global X, of a w x t section centred at c = (z, y), its length at ang from -Z."""
    d, n = (-math.cos(ang), -math.sin(ang)), (math.sin(ang), -math.cos(ang))
    return [(x, c[1] + d[1] * a + n[1] * b, c[0] + d[0] * a + n[0] * b)
            for a, b in ((-w / 2, -t / 2), (w / 2, -t / 2), (w / 2, t / 2), (-w / 2, t / 2))]


def along(c, a, ang):
    return c[0] - math.cos(ang) * a, c[1] - math.sin(ang) * a


gui = keep_gui.take(OUT) if os.path.exists(OUT) else None
doc = App.newDocument("Desk_Stand")
top = doc.addObject("App::Part", "Desk_Stand")
top.Label = "Desk Stand"


def new_body(name):
    b = doc.addObject("PartDesign::Body", name)
    b.Label = name
    top.addObject(b)
    return b


XP = V(1, 0, 0)
# ---- head, drawn at the left joint
b = head = new_body("Head")
x0, x1 = -JOINT - HEAD_HALF, -JOINT + HEAD_HALF
sk = at(b, "Plate", "YZ_Plane", x0)
poly(sk, [(x0, y, z) for z, y in ((HEAD_FRONT, FLOOR), (BACK - LIP_GAP, FLOOR), (BACK - LIP_GAP, FLOOR + LIP_H),
                                  (REAR, FLOOR + LIP_H), (REAR, UNDER), (HEAD_FRONT, UNDER))])
extrude(b, "Pad", sk, 2 * HEAD_HALF, XP)
xt = -JOINT - TONGUE_L
sk = at(b, "Tongue", "YZ_Plane", xt)             # 45 deg on its back edge: it prints without support
zf, zb = SEAT_Z + TONGUE_W / 2, SEAT_Z - TONGUE_W / 2
poly(sk, [(xt, FLOOR - 0.5, zf), (xt, FLOOR + TONGUE_H, zf), (xt, FLOOR + TONGUE_H, zb + TONGUE_H),
          (xt, FLOOR, zb), (xt, FLOOR - 0.5, zb)])
extrude(b, "Pad", sk, 2 * TONGUE_L, XP)
for s, n in ((-1, "A"), (1, "B")):
    xa = -JOINT + s * (FRAME_T / 2 + FRAME_FIT)
    sk = at(b, "Cheek" + n, "YZ_Plane", xa)
    poly(sk, [(xa, UNDER + 0.5, CHEEK_FRONT), (xa, UNDER + 0.5, REAR), (xa, UNDER - CHEEK_H, REAR), (xa, UNDER - CHEEK_H, CHEEK_FRONT)])
    extrude(b, "Pad", sk, CHEEK_T, V(s, 0, 0))
sk = at(b, "UnitScrews", "XZ_Plane", UNDER)
for s in (-1, 1):
    circle(sk, (-JOINT + s * SCREW_IN, UNDER, SEAT_Z), HOLE)
extrude(b, "Pocket", sk, HEAD_T + SEAT_T + 1, V(0, 1, 0))
sk = at(b, "UnitScrewHeads", "XZ_Plane", UNDER)
for s in (-1, 1):
    circle(sk, (-JOINT + s * SCREW_IN, UNDER, SEAT_Z), HEAD_D)
extrude(b, "Pocket", sk, SCREW_SEAT - UNDER, V(0, 1, 0))
xa = -JOINT - FRAME_T / 2 - FRAME_FIT - CHEEK_T
sk = at(b, "FrameScrews", "YZ_Plane", xa)
for z in CHEEK_Z:
    circle(sk, (xa, CHEEK_Y, z), HOLE)
extrude(b, "Pocket", sk, FRAME_T + 2 * (FRAME_FIT + CHEEK_T), XP)
ln = doc.addObject("App::Link", "Head_R")
ln.Label = "Head_R"
ln.LinkedObject = head
ln.Placement = App.Placement(V(2 * JOINT, 0, 0), App.Rotation())
top.addObject(ln)

# ---- frames
for side, s in (("L", -1), ("R", 1)):
    b = new_body("Frame_" + side)
    xo, xi = s * (JOINT + FRAME_T / 2), s * (JOINT - FRAME_T / 2)      # outer and inner faces
    inw = V(-s, 0, 0)
    sk = at(b, "Outline", "YZ_Plane", xo)
    poly(sk, [(xo, y, z) for z, y in OUTLINE], OUT_R)
    extrude(b, "Pad", sk, FRAME_T, inw)
    sk = at(b, "Window", "YZ_Plane", xo)
    poly(sk, [(xo, y, z) for z, y in WINDOW], WIN_R)
    extrude(b, "Pocket", sk, FRAME_T, inw)
    sk = at(b, "HeadInserts", "YZ_Plane", xo)
    for z in CHEEK_Z:
        circle(sk, (xo, CHEEK_Y, z), INSERT_D)
    extrude(b, "Pocket", sk, FRAME_T, inw)
    sk = at(b, "BeamSockets", "YZ_Plane", xi)
    for c, w, ang, off in BEAMS.values():
        poly(sk, rect(xi, c, w + 2 * BEAM_FIT, BEAM_T + 2 * BEAM_FIT, ang))
    extrude(b, "Pocket", sk, SOCKET, V(s, 0, 0))
    for nm, d, depth in (("BeamScrews", HOLE, FRAME_T), ("BeamScrewHeads", HEAD_D, FRAME_T - SOCKET - BEAM_GRIP)):
        sk = at(b, nm, "YZ_Plane", xo)
        for c, w, ang, off in BEAMS.values():
            for a in (-off, off):
                z, y = along(c, a, ang)
                circle(sk, (xo, y, z), d)
        extrude(b, "Pocket", sk, depth, inw)

# ---- beams
for nm, (c, w, ang, off) in BEAMS.items():
    b = new_body(nm)
    sk = at(b, "Section", "YZ_Plane", -BEAM_END)
    poly(sk, rect(-BEAM_END, c, w, BEAM_T, ang))
    extrude(b, "Pad", sk, 2 * BEAM_END, XP)
    for s, n in ((-1, "L"), (1, "R")):
        sk = at(b, "Inserts" + n, "YZ_Plane", s * BEAM_END)
        for a in (-off, off):
            z, y = along(c, a, ang)
            circle(sk, (s * BEAM_END, y, z), INSERT_D)
        extrude(b, "Pocket", sk, BEAM_INSERT_DEPTH, V(-s, 0, 0))

# ---- shoes
for side, s in (("L", -1), ("R", 1)):
    b = new_body("Shoe_" + side)
    xo = s * (JOINT + FRAME_T / 2 + SHOE_FIT + SHOE_WALL)               # outer face
    xi = s * (JOINT - FRAME_T / 2 - SHOE_FIT - SHOE_WALL)               # inner face
    inw, z0 = V(-s, 0, 0), FOOT_FRONT + SHOE_FIT
    sk = at(b, "Profile", "YZ_Plane", xo)
    poly(sk, [(xo, y, z) for z, y in ((FOOT_REAR, DESK - SHOE_T), (SHOE_FRONT, DESK - SHOE_T), (SHOE_FRONT, DESK + 1.0),
                                      (z0, DESK + 9.0), (z0, DESK), (FOOT_REAR, DESK))])
    extrude(b, "Pad", sk, abs(xo - xi), inw)
    for nm, x, zr, way in (("OuterWall", xo, FOOT_REAR, inw), ("InnerWall", xi, SHOE_INNER_REAR, V(s, 0, 0))):
        sk = at(b, nm, "YZ_Plane", x)
        poly(sk, [(x, y, z) for z, y in ((zr, DESK - 1.0), (z0 + 1.0, DESK - 1.0), (z0 + 1.0, DESK + SHOE_WALL_H), (zr, DESK + SHOE_WALL_H))])
        extrude(b, "Pad", sk, SHOE_WALL, way)

doc.recompute()
bad = 0
for b in [o for o in doc.Objects if o.TypeId == "PartDesign::Body"]:
    for o in b.Group:
        o.Visibility = o is b.Tip
    inv = [o.Name for o in b.Group if not o.isValid()]
    sh, bb = b.Shape, b.Shape.BoundBox
    bad += bool(inv) or not sh.isValid() or len(sh.Solids) != 1
    print("%-10s invalid %s valid %s solids %d vol %.0f  X %.1f..%.1f Y %.1f..%.1f Z %.1f..%.1f" % (
        b.Label, inv or "none", sh.isValid(), len(sh.Solids), sh.Volume, bb.XMin, bb.XMax, bb.YMin, bb.YMax, bb.ZMin, bb.ZMax))
if bad:
    raise SystemExit("not saved: %d bad bodies" % bad)
doc.saveAs(OUT)
App.closeDocument(doc.Name)
if gui:
    keep_gui.put(OUT, gui)
fix_visibility.fix(OUT)
print("saved", OUT)
