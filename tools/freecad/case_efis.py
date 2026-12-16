"""Draw the EFIS cases (3D Files/Case_EFIS_L.FCStd, Case_EFIS_R.FCStd) the way the FCU case is built.

    "C:/Program Files/FreeCAD 1.1/bin/FreeCADCmd.exe" -c "exec(open('tools/freecad/case_efis.py').read())"

Run from the repository root, FreeCAD closed. Both files are written from scratch (an
App::Part holding one PartDesign Body, every feature a sketch + Pad/Pocket); the
user's colours and visibility survive through keep_gui. CASE_EFIS_DIR writes them
somewhere else (a trial run).

Case coordinates as the panel's: X to the right seen from the front (Captain: +X
towards the FCU), Y up, Z towards the back (negative). The outline is the panel's
(efis_panel.py, read from it), from Z -12 (the panel skirt ends there) to the back
face at -69, with the FCU case's sections:
  * walls 2.5 (inner face inset 2.5 from Z -15.5 to the back wall, Z -66 ... -69),
    floor outer face Y -45.5, inner -43;
  * a lip for the section board, inset 1.15, from -12 to -15.5;
  * the panel's four M3 screws, at the corners where the board is notched 7 x 7:
    each corner is a column from the walls to 0.3 inside the notch, full depth,
    with an M3 insert hole (OD 4.6 x 5.7, hole 4.2 x 7, as the FCU's bottom ones);
  * on the flank that touches the FCU: the Ø4 dowel holes (Y +-30, Z -25, Ø4.1 x 6,
    teardrop bosses inside) and the two joint-plate seats with their inserts and
    bosses, all as on the FCU case, so the FCU's pins and plates meet them;
  * the back board (EFIS_Back_L / EFIS_Back_R, placed by tools/pcbgen/efis_back_layout.py):
    a slide, no screws: two rails it rests on (underside Y -30.6), a corner lip at the
    back of each rail over its back corners, teeth in front of its front edge; the board
    goes in tilted, back corners under the lips, front down behind the teeth. The DC jack
    and USB-B openings and the source rocker
    (KCD1) in the back wall, all clear of the unit's BARO stack;
  * the SATA plug pocket under the back board's J1 and the cable channel from it
    to the FCU-side flank, covered inside by a rib, as on the FCU case.
Check the whole unit with tools/freecad/efis_clearance.py before printing.
The case prints with its back wall on the bed: nothing overhangs towards -Z beyond
45 deg (teardrop bosses, 45 deg rib fillet and channel roof).
"""
import math, os, sys
import FreeCAD as App
import Part, Sketcher

V = App.Vector
REPO = os.path.abspath(".")
sys.path.insert(0, os.path.join(REPO, "tools", "freecad"))
import keep_gui                      # keeps the user's colours and visibility across runs

# ---- the panel geometry, from the panel script itself (its definitions only, not its run)
_src = os.path.join(REPO, "tools", "freecad", "efis_panel.py")
P = {"__name__": "efis_panel_defs", "__file__": _src}
exec(compile(open(_src, encoding="utf-8").read().split("\nLEGEND_GAP = 1.0")[0], _src, "exec"), P)
HALF_W, BOT, TOP_FCU = P["HALF_W"], P["BOT"], P["TOP_FCU"]

OUT_DIR = os.environ.get("CASE_EFIS_DIR", os.path.join(REPO, "3D Files"))
FRONT, LIP_TO, BACK_IN, BACK_OUT = -12.0, -15.5, -66.0, -69.0
WALL, LIP_INSET = 2.5, 1.15
FLOOR_OUT, FLOOR_IN = BOT, BOT + WALL
FLANK_IN = HALF_W - WALL

# panel screws: the board notch is 7 x 7 from the board edge (1.5 inside the panel edge),
# its sides 4 from the screw axis; the corner column stays NOTCH_GAP inside it
NOTCH, BOARD_INSET, NOTCH_GAP, CORNER_CHAMFER = 7.0, 1.5, 0.3, 1.5
PANEL_INSERT_D, PANEL_INSERT_DEPTH = 4.2, 7.0

# dowels and joint plates: the FCU case's numbers (case_fcu_joints.py, Sketch006/007)
DOWEL_Y, DOWEL_Z, DOWEL_HOLE_D, DOWEL_DEPTH, DOWEL_BOSS_R, DOWEL_BOSS_L = (-30.0, 30.0), -25.0, 4.1, 6.0, 4.0, 4.0
PLATE_L, PLATE_W, PLATE_T, FIT = 30.0, 12.0, 3.0, 0.2
SCREW_IN = 7.5
INSERT_D, INSERT_DEPTH, BOSS_FLOOR, BOSS_HALF = 4.0, 6.0, 1.5, 5.25
BOTTOM_Z, BACK_Y = -31.0, 20.0

# The back board's J1 (the SATA socket): from the panel centre, towards the FCU, per unit (s = +1 Captain, -1 F/O). The FCU's
# receptacles are not symmetric: J4 (EFIS L) at X -49 is 81 mm from its flank, J5 (EFIS R) at
# X +45 is 85 mm; their pockets end (the plug's stop) 84.4 and 88.4 mm from the flanks. Both
# SATA cables are 181 mm head to head, outside to outside (measured 2026-11-14), so on both
# joints the two pocket ends must be 181 + 2 x 0.4 = 181.8 mm apart: the EFIS pocket ends at
# 97.4 (Captain) and 93.4 mm (F/O) from the FCU-side flank, J1 at 94 and 90 mm.
FCU_POCKET_END = {1: 84.4, -1: 88.4}
SATA_RUN = 181.0 + 2 * 0.4           # pocket end to pocket end
SATA_X = {k: SATA_RUN - e - 3.0 - 0.4 - 76.5 for k, e in FCU_POCKET_END.items()}   # 17.5, 13.5
# The back boards: EFIS_Back_L / EFIS_Back_R, one per unit (2026-11-14), drawn in case
# coordinates (tools/pcbgen/efis_back_layout.py): each stops short of its own BARO stack.
sys.path.insert(0, os.path.join(REPO, "tools", "pcbgen"))
import efis_back_layout as BL
BOARD_UNDER, BOARD_TOP = -30.6, -29.0
# The slide (the user's design, 2026-12-12; screws into bosses were a pain and the back ones
# could not be started at all): two rails the board rests on, a corner lip at the back end of
# each rail that the back edge goes under, teeth in front of the front edge.
RAIL_SUPPORT, RAIL_GAP, RAIL_WALL = 2.5, 0.3, 2.0   # under the board edge, side play, outer wall
RAIL_WALL_TOP = BOARD_TOP - 0.2                      # the wall stops at the board's top face
RAIL_FRONT = BL.FRONT_Z + 0.3                        # rails end where the teeth start
BLIP_OVER, BLIP_UNDER, BLIP_TOP = 2.0, BOARD_TOP + 0.2, BOARD_TOP + 1.4   # corner lip: 2.0 over the board, 0.2 play
BLIP_TO = BL.BACK_Z + 1.5                            # the back edge goes 1.5 under it
TOOTH_Z0, TOOTH_Z1, TOOTH_TOP = BL.FRONT_Z + 0.3, BL.FRONT_Z + 2.3, BOARD_UNDER + 1.2
# Teeth (X from, X to, Z of the front face). A corner tooth spans the rail's outer wall too, so the
# two merge (touching along one edge only, they made the mesh non-manifold). A tooth is swept by everything under the board as it
# slides in from the front, so it stands where no bottom part or THT lead passes, over the whole
# depth. On the corners where the section board leaves room in front; on EFIS L the FCU-side
# corner has a Korry body 0.8 from the edge (X 44.9 ... 57.6, from Z -18.7) and F1 / C8 under
# the board, so that tooth stands alone at X 26.0 ... 27.6, between U2's and J5's leads, 1.8 deep
# (1.1 behind a section-board screw, BoardScrew5, from Z -16.3); a rib under the board (0.2 below
# it) runs back from it to Z -24 (1.0 from U2's leads) to stiffen it: nothing passes over that
# strip on the way in.
TEETH = {"L": [(-33.3, -28.0, TOOTH_Z1), (26.0, 27.6, TOOTH_Z0 + 1.8)],
         "R": [(-64.3, -59.0, TOOTH_Z1), (28.0, 33.3, TOOTH_Z1)]}
TOOTH_RIBS = {"L": [(26.0, 27.6, -24.0)], "R": []}      # (X from, X to, Z of the back end)
# openings: the connector body plus 0.5, from the X the board puts the part at
# (jack J5: body -2.6 ... +6.9 from it; USB-B J4: +-6.0)
OPENINGS = {"Jack": (-3.1, 7.4, BOARD_TOP - 0.5, -17.5, "jack"), "USB_B": (-6.5, 6.5, BOARD_TOP - 0.5, -17.6, "usb_b")}
ROCKER_Y, ROCKER_CUT = 0.0, (19.1, 13.2)          # KCD1 snap-in cut; X per unit (BL.UNIT rocker)
ROCKER_WALL, ROCKER_THIN_MARGIN = 2.5, 3.0
# SATA plug and channel, as case_fcu_hub.py (the user's plug, 2026-11-02)
SATA_Z, HEAD, RELIEF, GAP = -52.0, (6.0, 14.3), (6.5, 10.7), 0.4
CHANNEL_W, CHANNEL_TOP = 6.0, FLOOR_OUT + 4.0
RIB_TOP, RIB_WALL = CHANNEL_TOP + 1.5, 1.6
# Room to pull the plug out (the user, 2026-12-12: with 0.4 all round nothing could grip it).
# The head stands free between the floor and the receptacle (Y -45.2 ... -39.2), so the
# opening grows round it: PULL_END at both ends of the head (along Z) for the tips of a pair
# of pliers, PULL_SIDE on the face away from the cable for a thin blade, and a 45 deg
# chamfer on the outer edge to lead the tips in. The cable side (strain relief, channel,
# the stop that sets the 181.8 mm run) does not change.
PULL_END, PULL_SIDE, PULL_CHAMFER = 3.0, 2.5, 0.8


# ---- sketch helpers (as case_fcu_joints.py) ---------------------------------------------------
def sketch(body, name, plane, offset):
    """A sketch on an origin plane, moved `offset` along its normal."""
    sk = body.newObject("Sketcher::SketchObject", name)
    sk.Label = name
    feat = [o for o in body.Origin.OriginFeatures if o.Role == plane][0]
    sk.AttachmentSupport = [(feat, "")]
    sk.MapMode = "FlatFace"
    sk.AttachmentOffset = App.Placement(V(0, 0, offset), App.Rotation())
    sk.recompute()
    return sk


def at(body, name, plane, coord):
    """A sketch on an origin plane placed so that it passes through global `coord` along its normal."""
    sk = sketch(body, name, plane, 0.0)
    n = normal(sk)
    sk.AttachmentOffset = App.Placement(V(0, 0, coord * (n.x + n.y + n.z)), App.Rotation())
    sk.recompute()
    return sk


def normal(sk):
    return sk.Placement.Rotation.multVec(V(0, 0, 1))


def local(sk, p):
    q = sk.Placement.inverse().multVec(V(*p))
    return q.x, q.y


def poly(sk, pts):
    """Closed polygon through global points (all on the sketch plane), fully constrained."""
    Q = [local(sk, p) for p in pts]
    n = len(Q)
    ids = [sk.addGeometry(Part.LineSegment(V(*Q[k], 0), V(*Q[(k + 1) % n], 0)), False) for k in range(n)]
    for k in range(n):
        sk.addConstraint(Sketcher.Constraint("Coincident", ids[k], 2, ids[(k + 1) % n], 1))
    for k in range(n):
        sk.addConstraint(Sketcher.Constraint("DistanceX", -1, 1, ids[k], 1, Q[k][0]))
        sk.addConstraint(Sketcher.Constraint("DistanceY", -1, 1, ids[k], 1, Q[k][1]))
    return ids


def circle(sk, c, r):
    x, y = local(sk, c)
    i = sk.addGeometry(Part.Circle(V(x, y, 0), V(0, 0, 1), r), False)
    sk.addConstraint(Sketcher.Constraint("Diameter", i, 2 * r))
    sk.addConstraint(Sketcher.Constraint("DistanceX", -1, 1, i, 3, x))
    sk.addConstraint(Sketcher.Constraint("DistanceY", -1, 1, i, 3, y))


def teardrop(sk, c, r, tip_dir):
    """Circle of radius r round global point c, with a 90 deg point towards the global unit
    vector tip_dir (the -Z overhang rule): a 270 deg arc and two tangent lines, blocked."""
    cx, cy = local(sk, c)
    tip = V(*c) + tip_dir * (r * math.sqrt(2))
    tx, ty = local(sk, (tip.x, tip.y, tip.z))
    phi = math.atan2(ty - cy, tx - cx)
    a0, a1 = phi + math.pi / 4, phi - math.pi / 4 + 2 * math.pi
    arc = sk.addGeometry(Part.ArcOfCircle(Part.Circle(V(cx, cy, 0), V(0, 0, 1), r), a0, a1), False)
    p0 = V(cx + r * math.cos(a0), cy + r * math.sin(a0), 0)
    p1 = V(cx + r * math.cos(a1), cy + r * math.sin(a1), 0)
    l0 = sk.addGeometry(Part.LineSegment(V(tx, ty, 0), p0), False)
    l1 = sk.addGeometry(Part.LineSegment(p1, V(tx, ty, 0)), False)
    for i in (arc, l0, l1):
        sk.addConstraint(Sketcher.Constraint("Block", i))


def path(sk, segs):
    """Closed path of ('L', p, q) / ('A', c, r, a0, a1) items in XY global coordinates (an XY
    sketch at any Z: local = global), blocked."""
    ids = []
    for s in segs:
        if s[0] == "L":
            ids.append(sk.addGeometry(Part.LineSegment(V(s[1][0], s[1][1], 0), V(s[2][0], s[2][1], 0)), False))
        else:
            _, c, r, a0, a1 = s
            ids.append(sk.addGeometry(Part.ArcOfCircle(Part.Circle(V(c[0], c[1], 0), V(0, 0, 1), r), a0, a1), False))
    for i in ids:
        sk.addConstraint(Sketcher.Constraint("Block", i))


def extrude(body, kind, name, sk, length, direction):
    """Pad or Pocket `length` along the global unit vector `direction`."""
    f = body.newObject("PartDesign::" + kind, name)
    f.Label = name
    f.Profile = sk
    f.Length = length
    along = normal(sk).dot(direction) > 0          # a Pad goes along the normal, a Pocket against it
    f.Reversed = (not along) if kind == "Pad" else along
    sk.Visibility = False
    return f


# ---- one case ---------------------------------------------------------------------------------
def build(side):
    s = 1 if side == "L" else -1                   # +1 Captain (FCU at +X), -1 F/O (FCU at -X)
    lay = P["layout"](side)
    path_out = os.path.join(OUT_DIR, "Case_EFIS_%s.FCStd" % side)
    gui = keep_gui.take(path_out)
    doc = App.newDocument("Case_EFIS_%s" % side)
    part = doc.addObject("App::Part", "Case_EFIS_%s" % side)
    part.Label = "Case EFIS %s" % side
    body = doc.addObject("PartDesign::Body", "Body")
    body.Label = "Case"
    part.addObject(body)
    feats = []
    xy = lambda name, z: sketch(body, name, "XY_Plane", z)

    # shell: outline, board lip, cavity (the panel's outline at three insets)
    for name, inset, z, kind, L in (("Outline", 0.0, FRONT, "Pad", FRONT - BACK_OUT),
                                    ("Lip", LIP_INSET, FRONT, "Pocket", FRONT - LIP_TO),
                                    ("Cavity", WALL, LIP_TO, "Pocket", LIP_TO - BACK_IN)):
        sk = xy(name, z)
        path(sk, outline_segs(lay, inset))
        feats.append(extrude(body, kind, name + "_" + kind, sk, L, V(0, 0, -1)))

    # panel screw corners
    screws = P["screw_xy"](lay)
    p = P["top_profile"]()
    sk = xy("PanelCorners", FRONT)
    a, b, c = HALF_W - P["CASE_SCREWS_IN"] - 4.0 + NOTCH_GAP, HALF_W, CORNER_CHAMFER
    for x, y in screws:
        sx = 1 if x > 0 else -1
        X = lambda v: sx * v
        if y < 0:                                   # bottom corners
            yt = BOT + BOARD_INSET + NOTCH - NOTCH_GAP
            pts = [(X(a), BOT), (X(b), BOT), (X(b), yt), (X(a + c), yt), (X(a), yt - c)]
        elif sx == s:                               # top corner on the FCU side: the top is flat
            yb = TOP_FCU - BOARD_INSET - NOTCH + NOTCH_GAP     # from p["xa"], an arc before it
            top = [(X(b), TOP_FCU)] + ([(X(p["xa"]), TOP_FCU)] if p["xa"] > a else []) + [(X(a), P["top_y"](min(a, p["xa"]), p))]
            pts = [(X(a), yb + c), (X(a + c), yb), (X(b), yb)] + top
        else:                                       # outer top corner, under the sloping top
            yb = inset_top(P["top_profile"](), a - NOTCH_GAP, BOARD_INSET) - NOTCH + NOTCH_GAP
            pts = [(X(a), yb + c), (X(a), P["top_y"](-a, p)), (X(b), P["top_y"](-b, p)), (X(b), yb), (X(a + c), yb)]
        if sx < 0:
            pts = pts[::-1]
        poly(sk, [(u, v, FRONT) for u, v in pts])
    feats.append(extrude(body, "Pad", "PanelCorners_Pad", sk, FRONT - BACK_IN, V(0, 0, -1)))
    sk = xy("PanelInserts", FRONT)
    for x, y in screws:
        circle(sk, (x, y, FRONT), PANEL_INSERT_D / 2)
    feats.append(extrude(body, "Pocket", "PanelInserts_Pocket", sk, PANEL_INSERT_DEPTH, V(0, 0, -1)))

    # FCU-side flank: dowel bosses and holes
    fx = s * HALF_W                                 # outer face of that flank
    sk = at(body, "DowelBosses", "YZ_Plane", s * FLANK_IN)
    for y in DOWEL_Y:
        teardrop(sk, (s * FLANK_IN, y, DOWEL_Z), DOWEL_BOSS_R, V(0, 0, -1))
    feats.append(extrude(body, "Pad", "DowelBosses_Pad", sk, DOWEL_BOSS_L, V(-s, 0, 0)))
    sk = at(body, "DowelHoles", "YZ_Plane", fx)
    for y in DOWEL_Y:
        circle(sk, (fx, y, DOWEL_Z), DOWEL_HOLE_D / 2)
    feats.append(extrude(body, "Pocket", "DowelHoles_Pocket", sk, DOWEL_DEPTH, V(-s, 0, 0)))

    # FCU-side flank: joint plate seats (case_fcu_joints.py, with the flank at s * HALF_W)
    seat_l, seat_w = PLATE_L / 2 + FIT, PLATE_W + 2 * FIT
    sxw = s * (HALF_W - SCREW_IN)
    x_in = s * (HALF_W - SCREW_IN - BOSS_HALF)
    x_s = s * (FLANK_IN + 0.5)
    y_top = FLOOR_OUT + PLATE_T + INSERT_DEPTH + BOSS_FLOOR
    z0, z1 = BOTTOM_Z + BOSS_HALF + 1.5, BOTTOM_Z - BOSS_HALF - 1.5
    y_wall, z_foot = FLOOR_IN - 1.0, z1 - (y_top - FLOOR_IN)
    sk = at(body, "Joint_BottomBoss", "YZ_Plane", x_s)
    poly(sk, [(x_s, y_wall, z0), (x_s, y_top, z0), (x_s, y_top, z1), (x_s, FLOOR_IN, z_foot), (x_s, y_wall, z_foot)])
    feats.append(extrude(body, "Pad", "Joint_BottomBoss_Pad", sk, abs(x_s - x_in), V(-s, 0, 0)))
    z_s = BACK_IN - 0.5
    sk = xy("Joint_BackBoss", z_s)
    poly(sk, [(x_in, BACK_Y - BOSS_HALF - 1.5, z_s), (x_s, BACK_Y - BOSS_HALF - 1.5, z_s),
              (x_s, BACK_Y + BOSS_HALF + 1.5, z_s), (x_in, BACK_Y + BOSS_HALF + 1.5, z_s)])
    feats.append(extrude(body, "Pad", "Joint_BackBoss_Pad", sk, BACK_OUT + PLATE_T + INSERT_DEPTH + BOSS_FLOOR - z_s, V(0, 0, 1)))

    # back board (EFIS_Back_L / _R): its holes, in case coordinates
    jx = -s * SATA_X[s]                             # J1 (Captain -17.5, F/O +13.5)
    unit = BL.UNIT[side]
    if abs(unit["j1"] - jx) > 1e-6:
        raise SystemExit("efis_back_layout.py puts J1 at %.2f, the SATA cable at %.2f" % (unit["j1"], jx))
    # the back board slide (the user's design, 2026-12-12; it replaces four bosses and screws):
    # it goes in slightly tilted, its back corners under the two corner lips at the back of the
    # rails, then the front goes down behind the teeth. The rails carry it, the lips stop it
    # lifting, the teeth stop the cables pushing it forwards.
    x0, x1 = unit["x0"], unit["x1"]
    sk = at(body, "BackBoard_Rails", "XY_Plane", BACK_IN - 0.5)
    for e, d_ in ((x0, -1), (x1, 1)):
        xi, xg, xo = e - d_ * RAIL_SUPPORT, e + d_ * RAIL_GAP, e + d_ * (RAIL_GAP + RAIL_WALL)
        zs = BACK_IN - 0.5
        poly(sk, [(xi, FLOOR_IN - 0.5, zs), (xo, FLOOR_IN - 0.5, zs), (xo, RAIL_WALL_TOP, zs),
                  (xg, RAIL_WALL_TOP, zs), (xg, BOARD_UNDER, zs), (xi, BOARD_UNDER, zs)])
    feats.append(extrude(body, "Pad", "BackBoard_Rails_Pad", sk, RAIL_FRONT - (BACK_IN - 0.5), V(0, 0, 1)))
    sk = at(body, "BackBoard_Lips", "XY_Plane", BACK_IN - 0.5)
    for e, d_ in ((x0, -1), (x1, 1)):
        xi, xg, xo = e - d_ * BLIP_OVER, e + d_ * RAIL_GAP, e + d_ * (RAIL_GAP + RAIL_WALL)
        zs = BACK_IN - 0.5
        poly(sk, [(xi, BLIP_UNDER, zs), (xg, BLIP_UNDER, zs), (xg, RAIL_WALL_TOP, zs), (xo, RAIL_WALL_TOP, zs),
                  (xo, BLIP_TOP, zs), (xi, BLIP_TOP, zs)])
    feats.append(extrude(body, "Pad", "BackBoard_Lips_Pad", sk, BLIP_TO - (BACK_IN - 0.5), V(0, 0, 1)))
    for i, (a, b, zf) in enumerate(TEETH[side], 1):
        sk = at(body, "BackBoard_Tooth%d" % i, "XY_Plane", TOOTH_Z0)
        poly(sk, [(a, FLOOR_IN - 0.5, TOOTH_Z0), (b, FLOOR_IN - 0.5, TOOTH_Z0), (b, TOOTH_TOP, TOOTH_Z0), (a, TOOTH_TOP, TOOTH_Z0)])
        feats.append(extrude(body, "Pad", "BackBoard_Tooth%d_Pad" % i, sk, zf - TOOTH_Z0, V(0, 0, 1)))
    for i, (a, b, zb) in enumerate(TOOTH_RIBS[side], 1):
        sk = at(body, "BackBoard_ToothRib%d" % i, "XY_Plane", zb)
        poly(sk, [(a, FLOOR_IN - 0.5, zb), (b, FLOOR_IN - 0.5, zb), (b, BOARD_UNDER - 0.2, zb), (a, BOARD_UNDER - 0.2, zb)])
        feats.append(extrude(body, "Pad", "BackBoard_ToothRib%d_Pad" % i, sk, TOOTH_Z0 - zb, V(0, 0, 1)))

    # joint plate seats and inserts, cut after the slide: the F/O's left rail stands over the end
    # of the bottom seat, and drawn after it it filled the last 3 mm (the user had to cut the
    # plate on 2026-12-15)
    x_o = s * (HALF_W + 1.0)
    sk = at(body, "Joint_BottomSeat", "YZ_Plane", x_o)
    poly(sk, [(x_o, FLOOR_OUT - 1.0, BOTTOM_Z - seat_w / 2), (x_o, FLOOR_OUT + PLATE_T, BOTTOM_Z - seat_w / 2),
              (x_o, FLOOR_OUT + PLATE_T, BOTTOM_Z + seat_w / 2), (x_o, FLOOR_OUT - 1.0, BOTTOM_Z + seat_w / 2)])
    feats.append(extrude(body, "Pocket", "Joint_BottomSeat_Pocket", sk, seat_l + 1.0, V(-s, 0, 0)))
    z_s = BACK_OUT - 1.0
    sk = xy("Joint_BackSeat", z_s)
    xa = s * (HALF_W - seat_l)
    poly(sk, [(xa, BACK_Y - seat_w / 2, z_s), (x_o, BACK_Y - seat_w / 2, z_s),
              (x_o, BACK_Y + seat_w / 2, z_s), (xa, BACK_Y + seat_w / 2, z_s)])
    feats.append(extrude(body, "Pocket", "Joint_BackSeat_Pocket", sk, PLATE_T + 1.0, V(0, 0, 1)))
    off = FLOOR_OUT + PLATE_T
    sk = at(body, "Joint_BottomInsert", "XZ_Plane", off)
    circle(sk, (sxw, off, BOTTOM_Z), INSERT_D / 2)
    feats.append(extrude(body, "Pocket", "Joint_BottomInsert_Pocket", sk, INSERT_DEPTH, V(0, 1, 0)))
    sk = xy("Joint_BackInsert", BACK_OUT + PLATE_T)
    circle(sk, (sxw, BACK_Y, BACK_OUT + PLATE_T), INSERT_D / 2)
    feats.append(extrude(body, "Pocket", "Joint_BackInsert_Pocket", sk, INSERT_DEPTH, V(0, 0, 1)))

    # back wall: jack, USB-B, rocker
    z_s = BACK_OUT - 1.0
    sk = xy("BackWall_Openings", z_s)
    for x0, x1, y0, y1, key in OPENINGS.values():
        c = unit[key]
        poly(sk, [(c + x0, y0, z_s), (c + x1, y0, z_s), (c + x1, y1, z_s), (c + x0, y1, z_s)])
    w, h = ROCKER_CUT
    rx = unit["rocker"]
    poly(sk, [(rx - w / 2, ROCKER_Y - h / 2, z_s), (rx + w / 2, ROCKER_Y - h / 2, z_s),
              (rx + w / 2, ROCKER_Y + h / 2, z_s), (rx - w / 2, ROCKER_Y + h / 2, z_s)])
    feats.append(extrude(body, "Pocket", "BackWall_Openings_Pocket", sk, (BACK_IN + 1.0) - z_s, V(0, 0, 1)))
    z_s = BACK_IN + 0.1
    sk = xy("BackWall_RockerThin", z_s)                 # the KCD1's snap tabs need a 2.5 wall
    tw, th = w + 2 * ROCKER_THIN_MARGIN, h + 2 * ROCKER_THIN_MARGIN
    poly(sk, [(rx - tw / 2, ROCKER_Y - th / 2, z_s), (rx + tw / 2, ROCKER_Y - th / 2, z_s),
              (rx + tw / 2, ROCKER_Y + th / 2, z_s), (rx - tw / 2, ROCKER_Y + th / 2, z_s)])
    feats.append(extrude(body, "Pocket", "BackWall_RockerThin_Pocket", sk, z_s - (BACK_OUT + ROCKER_WALL), V(0, 0, -1)))

    # SATA: rib over the channel, plug pocket, channel out through the FCU-side flank
    d = s                                           # the cable runs towards the FCU
    hx0, hx1 = jx - HEAD[0] / 2 - GAP, jx + HEAD[0] / 2 + GAP
    rxe = (hx1 + RELIEF[0]) if d > 0 else (hx0 - RELIEF[0])
    px0, px1 = min(hx0, hx1, rxe), max(hx0, hx1, rxe)
    rib_x0, rib_x1 = (px0 - RIB_WALL, FLANK_IN + 1.5) if d > 0 else (-FLANK_IN - 1.5, px1 + RIB_WALL)
    rz0, rz1 = SATA_Z - HEAD[1] / 2 - GAP - RIB_WALL, SATA_Z + HEAD[1] / 2 + GAP + RIB_WALL
    sk = at(body, "SATA_Rib", "YZ_Plane", rib_x0)
    poly(sk, [(rib_x0, FLOOR_IN - 0.5, rz0 - (RIB_TOP - (FLOOR_IN - 0.5))), (rib_x0, RIB_TOP, rz0),
              (rib_x0, RIB_TOP, rz1), (rib_x0, FLOOR_IN - 0.5, rz1)])          # 45 deg under its -Z face
    feats.append(extrude(body, "Pad", "SATA_Rib_Pad", sk, rib_x1 - rib_x0, V(1, 0, 0)))
    # the wider opening for pulling the plug: on the side away from the cable and at both ends
    ox0, ox1 = (hx0 - PULL_SIDE, hx1) if d > 0 else (hx0, hx1 + PULL_SIDE)
    oz0, oz1 = SATA_Z - HEAD[1] / 2 - GAP - PULL_END, SATA_Z + HEAD[1] / 2 + GAP + PULL_END
    fx0, fx1 = ox0 - RIB_WALL, ox1 + RIB_WALL           # the rib frames it, 45 deg under its -Z face
    fz0, fz1 = oz0 - RIB_WALL, oz1 + RIB_WALL
    sk = at(body, "SATA_PullFrame", "YZ_Plane", fx0)
    poly(sk, [(fx0, FLOOR_IN - 0.5, fz0 - (RIB_TOP - (FLOOR_IN - 0.5))), (fx0, RIB_TOP, fz0),
              (fx0, RIB_TOP, fz1), (fx0, FLOOR_IN - 0.5, fz1)])
    feats.append(extrude(body, "Pad", "SATA_PullFrame_Pad", sk, fx1 - fx0, V(1, 0, 0)))
    y_s = FLOOR_OUT - 1.0
    sk = at(body, "SATA_PlugPocket", "XZ_Plane", y_s)
    poly(sk, [(ox0, y_s, oz0), (ox1, y_s, oz0), (ox1, y_s, oz1), (ox0, y_s, oz1)])
    ra, rb = (hx1, rxe) if d > 0 else (rxe, hx0)
    poly(sk, [(ra, y_s, SATA_Z - RELIEF[1] / 2 - GAP), (rb, y_s, SATA_Z - RELIEF[1] / 2 - GAP),
              (rb, y_s, SATA_Z + RELIEF[1] / 2 + GAP), (ra, y_s, SATA_Z + RELIEF[1] / 2 + GAP)])
    feats.append(extrude(body, "Pocket", "SATA_PlugPocket_Pocket", sk, (RIB_TOP + 1.0) - y_s, V(0, 1, 0)))
    sk = at(body, "SATA_Channel", "YZ_Plane", rxe)
    zc0, zc1 = SATA_Z - CHANNEL_W / 2, SATA_Z + CHANNEL_W / 2
    poly(sk, [(rxe, y_s, zc0), (rxe, CHANNEL_TOP, zc0), (rxe, CHANNEL_TOP, zc1),
              (rxe, y_s, zc1 + (CHANNEL_TOP - y_s))])          # roof at 45 deg to the outer face
    feats.append(extrude(body, "Pocket", "SATA_Channel_Pocket", sk, abs(s * HALF_W - rxe) + 1.0, V(d, 0, 0)))
    # 45 deg chamfer round the pull opening on the outer face: a pocket from the face,
    # PULL_CHAMFER wider all round, tapered back to the opening at PULL_CHAMFER deep
    c = PULL_CHAMFER
    sk = at(body, "SATA_PullChamfer", "XZ_Plane", FLOOR_OUT)
    poly(sk, [(ox0 - c, FLOOR_OUT, oz0 - c), (ox1 + c, FLOOR_OUT, oz0 - c),
              (ox1 + c, FLOOR_OUT, oz1 + c), (ox0 - c, FLOOR_OUT, oz1 + c)])
    f = extrude(body, "Pocket", "SATA_PullChamfer_Pocket", sk, c, V(0, 1, 0))
    f.TaperAngle = -45.0
    feats.append(f)

    body.Tip = feats[-1]
    doc.recompute()
    for o in body.Group:
        if o.TypeId == "Sketcher::SketchObject" or o.TypeId == "App::Origin":
            o.Visibility = False
        elif o.TypeId.startswith("PartDesign::") and o is not body.Tip:
            o.Visibility = False
    bad = [o.Label for o in body.Group if hasattr(o, "isValid") and not o.isValid()]
    sh = body.Shape
    rep = ["Case_EFIS_%s: invalid %s, valid %s, solids %d, volume %.0f mm3, bbox %s" %
           (side, bad or "none", sh.isValid(), len(sh.Solids), sh.Volume, sh.BoundBox),
           "  back board X %.1f ... %.1f, J1 X %.1f, rocker X %.1f, channel to X %.1f" % (unit["x0"], unit["x1"], jx, unit["rocker"], s * HALF_W)]
    # nothing may stand in the two joint plate seats, whatever is drawn later
    xb = min(s * HALF_W, s * (HALF_W - seat_l))
    for what, seat in (("bottom", Part.makeBox(seat_l, PLATE_T, seat_w, V(xb, FLOOR_OUT, BOTTOM_Z - seat_w / 2))),
                       ("back", Part.makeBox(seat_l, seat_w, PLATE_T, V(xb, BACK_Y - seat_w / 2, BACK_OUT)))):
        left = sh.common(seat).Volume
        if left > 0.01:
            raise SystemExit("Case_EFIS_%s: %.2f mm3 inside the %s joint plate seat" % (side, left, what))
    rep.append("  joint plate seats: clear")
    doc.saveAs(path_out)
    App.closeDocument(doc.Name)
    keep_gui.put(path_out, gui)
    return rep


def inset_top(p, x_abs, inset):
    """Height of the top edge offset `inset` inwards, at Captain X = -x_abs (on the ramp)."""
    R = p["R"] - inset
    cxa, cya, th = p["xa"], TOP_FCU - p["R"], p["th"]
    xb_in, yb_in = cxa - R * math.sin(th), cya + R * math.cos(th)
    return yb_in - (xb_in + x_abs) * p["slope"]


def outline_segs(lay, inset):
    """The panel's outline() segments, captured from a stand-in sketch object."""
    class Grab:
        def __init__(self):
            self.segs = None

        def path(self, segs):
            self.segs = segs
            return []
    g = Grab()
    P["outline"](g, lay, inset)
    return g.segs


report = []
for side in ("L", "R"):
    report += build(side)
print("\n".join(report))
