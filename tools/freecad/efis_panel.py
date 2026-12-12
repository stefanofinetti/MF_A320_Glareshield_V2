"""Draw the EFIS panels (3D Files/EFIS_L.FCStd, EFIS_R.FCStd) the way the FCU panel is built.

    "C:/Program Files/FreeCAD 1.1/bin/FreeCADCmd.exe" -c "exec(open('tools/freecad/efis_panel.py').read())"

Run from the repository root. It writes both files from scratch, so edits made
by hand in them are lost on the next run: change this script instead, or stop
running it once the panels are edited by hand.

Same structure and depths as the "Panel" group of FCU.FCStd (read from it,
2026-11-02). Every body is PartDesign, every feature comes from a sketch (or a
ShapeString for the legends), no solid booleans:
  Top         navy face 0 ... -3, skirt 1.5 thick to -12, counterbored M3 holes,
              legends pocketed 5 mm, 1 mm chamfer on the top edge of each Korry
              opening, R0.8 on the outer corners, 0.5 chamfer on the FCU-side edge
  Transparent diffuser -3 ... -5 and -5 ... -8, fills in the face slots and the
              legends up to -0.24, halo ring round BARO, glass pocket, Ø6 bosses
              -8 ... -13 with Ø3.35 x 6 insert holes, Hall channel under BARO,
              BARO end-stop pin Ø2.58 x 1.5 on the back (-8 ... -9.5)
  White       0.24 caps on every lit slot and legend
  KorryCase   black, -3 ... -13, 0.9 walls (19 x 15 outside, 17.2 x 13.2 inside);
              each row is one block, neighbours share a 1.8 (1.7) wall
  OLED Mask   -1 ... -3, in the recess behind the QNH window
Layout: docs/architecture.md, "EFIS panel layout" (Captain coordinates, +X
towards the FCU). The F/O panel puts every block at its mirrored X without
mirroring the block itself, as the real aircraft does; the ADF/VOR "1" stays left.
"""
import math, os, sys
import FreeCAD as App
import Part, Sketcher, Draft

V = App.Vector
REPO = os.path.abspath(".")
sys.path.insert(0, os.path.join(REPO, "tools", "freecad"))
import keep_gui                      # keeps the user's colours and visibility across runs
import baro_pin                      # BARO end stop: pin place and height
OUT = {"L": os.path.join(REPO, "3D Files", "EFIS_L.FCStd"), "R": os.path.join(REPO, "3D Files", "EFIS_R.FCStd")}
FONT = os.path.join(REPO, "3D Files", "Fonts", "OpenBus.ttf").replace("\\", "/")

# ---- panel outline (the user, from the real A320: 153 wide, 91 at the FCU side, 80 outside)
HALF_W, BOT, TOP_FCU, TOP_OUT = 76.5, -45.5, 45.5, 34.5
SKIRT, SKIRT_TO = 1.5, -12.0
# ---- controls, Captain coordinates (docs/architecture.md)
KORRY_ROW = [("CSTR", -12.7), ("WPT", 6.3), ("VOR D", 25.3), ("NDB", 44.3), ("ARPT", 63.3)]
KORRY_Y = 24.0
# The left block (FD, LS, QNH, BARO, divider) sits 3.5 outboard of the reference and MODE with
# lever 1 sits 1.5 towards the FCU: on the F/O panel, where MODE is not mirrored, PLAN would
# otherwise run into the divider. Lever 2 stays; RANGE only moves 0.35, the 160 legend ends
# 1.5 from the panel edge.
KORRY_LOW = [("FD", -56.7), ("LS", -37.8)]      # reference -53.2, -34.3
KORRY_LOW_Y = -35.3
QNH = (-48.1, 16.4)                 # glass active area centre; reference -44.6
BARO = (-48.4, -11.7)               # reference (-43.4, -10.9): 1.5 further out and 0.8 lower than the
                                    # block, so inHg / hPa clear the ring by 1 mm (stack bosses 0.6 over LS)
MODE = (2.4, -5.9)                  # reference 0.9
RANGE = (51.95, -5.8)               # reference 51.6: 0.35 out, so PLAN and 10 keep 1 mm apart
LEVERS = [(1.0, -31.8), (51.3, -32.0)]          # reference -0.5 for lever 1
DIVIDER_X, DIVIDER_Y = -27.5, (-41.6, 14.6)     # 1.5 of navy past the LS opening, so its 1 mm chamfer
                                                # does not run into the line (reference -25.6)
# ---- sizes, as on the FCU
KORRY_OPEN, KORRY_R = (16.0, 12.0), 1.0
KORRY_OUT, KORRY_IN = (19.0, 15.0), (17.2, 13.2)
BARO_HOLE_R, HALO_R, BARO_L2_R = 13.0, 12.25, 8.0      # as the FCU ALT (ring selector)
HALL_DY, HALL_R = -13.8, 1.175
AA = (29.42, 14.7)
WINDOW = (AA[0] + 1.3, 16.0)        # the FCU window is 16 high on a 14.7 active area
MASK = (WINDOW[0], 18.0)
GLASS, GLASS_DY = (34.5, 23.0), -2.05          # glass centre below the active area (FPC side)
BOSS_FILL_CLR = 0.3                 # pocket fill under the upper BARO bosses stops this far under the glass
SLOT_W, TICK_L = 0.6, 2.0
SCALE_R = 13.4                      # 13.9 on the reference; 0.5 less makes room for a navy gap
                                    # round every legend (the MODE and RANGE knobs must stay inside r 13.1)
PIN_PRINT_D = baro_pin.PIN_D + 0.08   # a printed peg comes out ~0.08 under (2.2 -> 2.12): ~2.5
STACK = 12.5                        # BARO stack bosses, a 25 x 25 square as the FCU stacks
PCB_BOSSES = [(-70.0, 15.0), (70.0, 10.0), (-70.0, -28.0), (70.0, -28.0), (25.0, -38.0)]   # provisional
CASE_SCREWS_IN = 4.5                # from the side and from the top/bottom edge, as the FCU
FONT_SIZE = 3.5
BARO_FONT, BARO_ARC, BARO_ARC_R = 2.8, (55, 125), 15.5     # inHg / hPa are smaller on the real panel
BARO_LABEL_DX, BARO_LABEL_TOP = 10.7, 1.0      # inner label end from the shaft; top just under the glass pocket (1.2)
# legends round MODE and RANGE: offsets from the shaft, set so each keeps LEGEND_GAP of navy
# round it (the report lists the gaps); the ROSE label sits in a gap of its bracket
MODE_LEGENDS = [("LS", -20.1, -0.39), ("VOR", -13.85, 14.24), ("NAV", 0.0, 18.3), ("ARC", 14.55, 14.84), ("PLAN", 22.2, 0.88), ("ROSE", -16.6, 19.6)]
RANGE_LEGENDS = [("10", -18.8, 0.1), ("20", -13.5, 13.69), ("40", 0.0, 18.35), ("80", 13.74, 13.55), ("160", 19.77, 0.0), ("320", 16.59, -11.91)]
ROSE_R, ROSE_BRACKET = 22.6, ((100, 115), (146, 172))
ROTARY_HOLE_D, TOGGLE_HOLE_D = 10.0, 6.9        # to measure on the parts (EFISParams sheet); the
# lever hole takes the switch's Ø6.4 collar (Z -2.6 ... -1.6), and printed holes come out ~0.2 small
# ADF/VOR lever bodies (E-Switch 100AWSP3T1B4M2RE, sealed, 12.7 x 6.6, pins along X): straight
# pins, the body sits on its epoxy feet and reaches Z -2.6, so a pocket from the board up to -2.2
# runs through the diffuser and 0.8 into the navy. Drawn for the 6.86 of the 100SP body it
# replaced: 0.45 a side on the length, 0.58 on the width
LEVER_BODY, LEVER_CLEAR, LEVER_TOP, LEVER_R = (12.7, 6.86), 0.45, -2.2, 0.5
# The ADR rotary's locating tab, left of the shaft on both panels (the block is not mirrored),
# its centre 7.95 from the axis (2.6 from the Ø8.7 thread); its pocket is 1.6 wide and 2.6
# tall (the user, 2026-11-03: the first one was drawn lying, the wrong way). Soldered to the board, the body meets the diffuser at -8 and the tab would
# hold it off, so the diffuser gets a pocket: the tab plus 0.3 a side, its 2 mm height plus 0.5.
ROTARY_TAB_DX, ROTARY_TAB, ROTARY_TAB_DEPTH = 8.7 / 2 + 2.6 + 1.0, (1.6, 2.6), 2.5   # (wide, tall)
# The body is Ø16 and 10 tall on the board (drawing of the original, Adafruit 2925, which the
# user's clones copy, 2026-11-15; the "-8" above was an assumption): the body reaches Z -3.09
# and the tab 2 more. Pocket for the body from the board up to -2.8 (0.4 round, 0.3 above),
# for the tab up to -0.8: through the diffuser, 0.2 / 2.2 into the navy, 0.8 left over the tab.
ROTARY_BODY_D, ROTARY_BODY_CLEAR, ROTARY_BODY_TOP, ROTARY_TAB_TOP = 16.0, 0.4, -2.8, -0.8


# ---------------------------------------------------------------------------------------------
def top_profile():
    """Flat at 91 from the FCU side to just past ARPT, a tangent arc to just past CSTR,
    then a straight ramp to 80 at the outer end (Captain coordinates)."""
    xa = KORRY_ROW[-1][1] + KORRY_OUT[0] / 2 + 1.0          # arc start, just past ARPT
    xb = KORRY_ROW[0][1] - KORRY_OUT[0] / 2 - 1.0           # arc end, just past CSTR
    span, run, drop = xa - xb, xb + HALF_W, TOP_FCU - TOP_OUT
    lo, hi = 1e-4, 0.5
    for _ in range(80):                                     # solve the tangent angle
        th = (lo + hi) / 2
        f = drop - span * math.tan(th / 2) - run * math.tan(th)
        lo, hi = (th, hi) if f > 0 else (lo, th)
    R = span / math.sin(th)
    yb = TOP_FCU - R * (1 - math.cos(th))
    return dict(xa=xa, xb=xb, R=R, th=th, yb=yb, slope=math.tan(th))


def top_y(x, p):
    """Top edge height at Captain X."""
    if x >= p["xa"]:
        return TOP_FCU
    if x >= p["xb"]:
        cy = TOP_FCU - p["R"]
        return cy + math.sqrt(p["R"] ** 2 - (x - p["xa"]) ** 2)
    return TOP_OUT + (x + HALF_W) * p["slope"]


class Sk:
    """A sketch with helpers that also constrain what they draw."""

    def __init__(self, body, name, z, s):
        self.sk = body.newObject("Sketcher::SketchObject", name)
        self.sk.Label = name
        self.sk.AttachmentSupport = [([o for o in body.Origin.OriginFeatures if o.Role == "XY_Plane"][0], "")]
        self.sk.MapMode = "FlatFace"
        self.sk.AttachmentOffset = App.Placement(V(0, 0, z), App.Rotation())
        self.s = s                          # +1 Captain, -1 F/O: X of block anchors is multiplied by s

    def X(self, x):
        return self.s * x

    def add(self, g):
        return self.sk.addGeometry(g, False)

    def block(self, ids):
        for i in ids:
            self.sk.addConstraint(Sketcher.Constraint("Block", i))

    def circle(self, cx, cy, r, expr=None):
        i = self.add(Part.Circle(V(cx, cy, 0), V(0, 0, 1), r))
        c = self.sk.addConstraint(Sketcher.Constraint("Radius", i, r))
        if expr:
            self.sk.setExpression("Constraints[%d]" % c, expr)
        self.sk.addConstraint(Sketcher.Constraint("DistanceX", -1, 1, i, 3, cx))
        self.sk.addConstraint(Sketcher.Constraint("DistanceY", -1, 1, i, 3, cy))
        return i

    def rect(self, cx, cy, w, h, r=0.0):
        """Axis-aligned rectangle, rounded when r > 0, fully constrained on its centre."""
        x0, x1, y0, y1 = cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2
        if r <= 0:
            p = [V(x0, y0, 0), V(x1, y0, 0), V(x1, y1, 0), V(x0, y1, 0)]
            L = [self.add(Part.LineSegment(p[k], p[(k + 1) % 4])) for k in range(4)]
            for k in range(4):
                self.sk.addConstraint(Sketcher.Constraint("Coincident", L[k], 2, L[(k + 1) % 4], 1))
            self.sk.addConstraint(Sketcher.Constraint("Horizontal", L[0]))
            self.sk.addConstraint(Sketcher.Constraint("Horizontal", L[2]))
            self.sk.addConstraint(Sketcher.Constraint("Vertical", L[1]))
            self.sk.addConstraint(Sketcher.Constraint("Vertical", L[3]))
            self.sk.addConstraint(Sketcher.Constraint("DistanceX", L[0], 1, L[0], 2, w))
            self.sk.addConstraint(Sketcher.Constraint("DistanceY", L[1], 1, L[1], 2, h))
            self.sk.addConstraint(Sketcher.Constraint("DistanceX", -1, 1, L[0], 1, x0))
            self.sk.addConstraint(Sketcher.Constraint("DistanceY", -1, 1, L[0], 1, y0))
            return L
        lines = [((x0 + r, y0), (x1 - r, y0)), ((x1, y0 + r), (x1, y1 - r)),
                 ((x1 - r, y1), (x0 + r, y1)), ((x0, y1 - r), (x0, y0 + r))]
        corners = [((x1 - r, y0 + r), -90, 0), ((x1 - r, y1 - r), 0, 90), ((x0 + r, y1 - r), 90, 180), ((x0 + r, y0 + r), 180, 270)]
        L = [self.add(Part.LineSegment(V(a[0], a[1], 0), V(b[0], b[1], 0))) for a, b in lines]
        A = [self.add(Part.ArcOfCircle(Part.Circle(V(c[0], c[1], 0), V(0, 0, 1), r), math.radians(a0), math.radians(a1)))
             for c, a0, a1 in corners]
        for k in range(4):              # line k ends where arc k starts; arc k ends where line k+1 starts
            self.sk.addConstraint(Sketcher.Constraint("Tangent", L[k], 2, A[k], 1))
            self.sk.addConstraint(Sketcher.Constraint("Tangent", A[k], 2, L[(k + 1) % 4], 1))
        self.sk.addConstraint(Sketcher.Constraint("Horizontal", L[0]))
        self.sk.addConstraint(Sketcher.Constraint("Horizontal", L[2]))
        self.sk.addConstraint(Sketcher.Constraint("Vertical", L[1]))
        self.sk.addConstraint(Sketcher.Constraint("Vertical", L[3]))
        for k in range(1, 4):
            self.sk.addConstraint(Sketcher.Constraint("Equal", A[0], A[k]))
        self.sk.addConstraint(Sketcher.Constraint("Radius", A[0], r))
        self.sk.addConstraint(Sketcher.Constraint("DistanceX", A[3], 3, A[0], 3, w - 2 * r))
        self.sk.addConstraint(Sketcher.Constraint("DistanceY", A[0], 3, A[1], 3, h - 2 * r))
        self.sk.addConstraint(Sketcher.Constraint("DistanceX", -1, 1, A[3], 3, x0 + r))
        self.sk.addConstraint(Sketcher.Constraint("DistanceY", -1, 1, A[3], 3, y0 + r))
        return L + A

    def path(self, segs):
        """A closed path of ('L', p, q) and ('A', c, r, a0, a1) items (radians, CCW), blocked."""
        ids = []
        for s in segs:
            if s[0] == "L":
                ids.append(self.add(Part.LineSegment(V(s[1][0], s[1][1], 0), V(s[2][0], s[2][1], 0))))
            else:
                _, c, r, a0, a1 = s
                ids.append(self.add(Part.ArcOfCircle(Part.Circle(V(c[0], c[1], 0), V(0, 0, 1), r), a0, a1)))
        self.block(ids)
        return ids


def pol(c, r, a):
    return (c[0] + r * math.cos(a), c[1] + r * math.sin(a))


def arc_slot(c, r, a0, a1, ticks=(), end_ticks=(False, False), w=SLOT_W, L=TICK_L):
    """A lit scale line: a band r +- w/2 from a0 to a1 degrees (CCW), with radial ticks
    of width w reaching L past the band, at the given angles and optionally at each end."""
    ri, ro = r - w / 2, r + w / 2
    a0, a1 = math.radians(a0), math.radians(a1)
    hw = w / 2
    do, di = math.asin(hw / ro), math.asin(hw / ri)

    def tick_pts(a):
        u, v = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
        P = lambda t, k: (c[0] + t * u[0] + k * v[0], c[1] + t * u[1] + k * v[1])
        to, tl = math.sqrt(ro * ro - hw * hw), ro + L
        return P(to, -hw), P(tl, -hw), P(tl, hw), P(to, hw)

    segs = []
    # start
    if end_ticks[0]:
        u = (math.cos(a0), math.sin(a0)); v = (-math.sin(a0), math.cos(a0))
        ti = math.sqrt(ri * ri - hw * hw)
        p_in_a = (c[0] + ti * u[0] - hw * v[0], c[1] + ti * u[1] - hw * v[1])
        p_in_b = (c[0] + ti * u[0] + hw * v[0], c[1] + ti * u[1] + hw * v[1])
        _, q1, q2, q3 = tick_pts(a0)
        q1 = (q1[0], q1[1])
        segs += [("L", p_in_a, q1), ("L", q1, q2), ("L", q2, q3)]
        cur_o, start_in, start_ang_in = a0 + do, p_in_b, a0 + di
        first = p_in_a
    else:
        p_in, p_out = pol(c, ri, a0), pol(c, ro, a0)
        segs.append(("L", p_in, p_out))
        cur_o, start_in, start_ang_in = a0, p_in, a0
        first = p_in
    # outer side with the middle ticks
    for a in sorted(t for t in (math.radians(x) for x in ticks) if a0 < t < a1):
        segs.append(("A", c, ro, cur_o, a - do))
        q0, q1, q2, q3 = tick_pts(a)
        segs += [("L", q0, q1), ("L", q1, q2), ("L", q2, q3)]
        cur_o = a + do
    # end
    if end_ticks[1]:
        segs.append(("A", c, ro, cur_o, a1 - do))
        q0, q1, q2, _ = tick_pts(a1)
        u = (math.cos(a1), math.sin(a1)); v = (-math.sin(a1), math.cos(a1))
        ti = math.sqrt(ri * ri - hw * hw)
        e_in_b = (c[0] + ti * u[0] + hw * v[0], c[1] + ti * u[1] + hw * v[1])
        e_in_a = (c[0] + ti * u[0] - hw * v[0], c[1] + ti * u[1] - hw * v[1])
        segs += [("L", q0, q1), ("L", q1, q2), ("L", q2, e_in_b), ("L", e_in_b, e_in_a)]
        end_ang_in = a1 - di
    else:
        segs.append(("A", c, ro, cur_o, a1))
        segs.append(("L", pol(c, ro, a1), pol(c, ri, a1)))
        end_ang_in = a1
    segs.append(("A", c, ri, start_ang_in, end_ang_in))      # inner side (direction does not matter)
    if end_ticks[0]:
        segs.append(("L", start_in, first))
    return segs


# ---------------------------------------------------------------------------------------------
def korry_rows(lay):
    """Neighbouring Korrys closer than one case width share their walls: one block per row,
    (x0, x1, y, [centres]). Their pitch (19.0 and 18.9) leaves no room for two walls."""
    rows = {}
    for n, x, y in lay["korry"]:
        rows.setdefault(y, []).append(x)
    out = []
    for y, xs in rows.items():
        xs.sort()
        out.append((xs[0] - KORRY_OUT[0] / 2, xs[-1] + KORRY_OUT[0] / 2, y, xs))
    return out


def layout(side):
    """Every element at its X for this side (s = +1 Captain, -1 F/O), blocks unmirrored."""
    s = 1 if side == "L" else -1
    m = lambda p: (s * p[0], p[1])
    lv = [m(p) for p in LEVERS]
    order = sorted(range(2), key=lambda k: lv[k][0])                 # "1" is the left one
    numbers = {order[0]: "1", order[1]: "2"}
    return dict(s=s,
                korry=[(n, s * x, KORRY_Y) for n, x in KORRY_ROW] + [(n, s * x, KORRY_LOW_Y) for n, x in KORRY_LOW],
                qnh=m(QNH), baro=m(BARO), mode=m(MODE), range=m(RANGE), levers=lv, numbers=numbers,
                divider=s * DIVIDER_X,
                screws=[(s * (HALF_W - CASE_SCREWS_IN), TOP_FCU - CASE_SCREWS_IN), (s * (HALF_W - CASE_SCREWS_IN), BOT + CASE_SCREWS_IN),
                        (-s * (HALF_W - CASE_SCREWS_IN), None), (-s * (HALF_W - CASE_SCREWS_IN), BOT + CASE_SCREWS_IN)],
                pcb=[m(p) for p in PCB_BOSSES])


def legends(lay):
    """(text, x, y, justification) at the panel face."""
    M, Rg, B = lay["mode"], lay["range"], lay["baro"]
    out = [(t, M[0] + dx, M[1] + dy, "Middle-Center") for t, dx, dy in MODE_LEGENDS]
    out += [(t, Rg[0] + dx, Rg[1] + dy, "Middle-Center") for t, dx, dy in RANGE_LEGENDS]
    for k, (x, y) in enumerate(lay["levers"]):
        # 1.2 clear of the ring (r 6.3 outside); OFF ends 1.0 above the skirt's inner face
        out += [("ADF", x - 11.45, y + 0.4, "Middle-Center"), ("VOR", x + 11.6, y + 0.3, "Middle-Center"),
                ("OFF", x + 0.6, y - 9.25, "Middle-Center"), (lay["numbers"][k], x + 0.2, y + 9.3, "Middle-Center")]
    ey = BARO_LABEL_TOP - 1.39          # Middle justification: the cap top is 1.39 over the anchor
    # below the glass pocket, or a letter fill floats; the side ends stay where the divider allows
    out += [("inHg", B[0] - BARO_LABEL_DX, ey, "Middle-Right", BARO_FONT),
            ("hPa", B[0] + BARO_LABEL_DX, ey, "Middle-Left", BARO_FONT)]
    return out


def lit_slots(sk, lay):
    """The lit lines on the face, as closed slots: drawn the same in Top, Transparent and White."""
    M, Rg, B, d = lay["mode"], lay["range"], lay["baro"], lay["divider"]
    sk.rect(d, sum(DIVIDER_Y) / 2, 1.5, DIVIDER_Y[1] - DIVIDER_Y[0])
    sk.path(arc_slot(M, SCALE_R, 0, 180, ticks=(45, 90, 135), end_ticks=(True, True)))
    # ROSE bracket, either side of the label; r 22.6 keeps it 1.35 under WPT on the F/O panel,
    # where the Korrys swap sides but the MODE block does not (the openings carry a 1 mm chamfer)
    sk.path(arc_slot(M, ROSE_R, ROSE_BRACKET[1][0], ROSE_BRACKET[1][1]))
    sk.path(arc_slot(M, ROSE_R, ROSE_BRACKET[0][0], ROSE_BRACKET[0][1]))
    sk.path(arc_slot(Rg, SCALE_R, -45, 180, ticks=(0, 45, 90, 135), end_ticks=(True, True)))
    sk.path(arc_slot(B, BARO_ARC_R, BARO_ARC[0], BARO_ARC[1]))     # inHg - hPa
    for x, y in lay["levers"]:                               # ring round each lever
        sk.circle(x, y, 6.0 + SLOT_W / 2)
        sk.circle(x, y, 6.0 - SLOT_W / 2)


def outline(sk, lay, inset=0.0, notches=False):
    """The panel outline (inset > 0: the skirt's inner face), constrained by Block.
    With notches the skirt grows inwards at the four corners, 7 deep, round the case
    screws, as the FCU skirt does."""
    s, p = lay["s"], top_profile()
    X = lambda x: s * x
    w, b = HALF_W - inset, BOT + inset
    R = p["R"] - inset
    cxa, cya = p["xa"], TOP_FCU - p["R"]
    th = p["th"]
    xb_in, yb_in = cxa - R * math.sin(th), cya + R * math.cos(th)    # tangent point, offset inwards
    top_fcu = TOP_FCU - inset

    def yi(x):
        if x >= cxa:
            return top_fcu
        if x >= xb_in:
            return cya + math.sqrt(R * R - (x - cxa) ** 2)
        return yb_in - (xb_in - x) * p["slope"]

    def top_run(x_from, x_to):
        """Along the top from x_from leftwards to x_to (both on the top edge)."""
        seq, x = [], x_from
        if x > cxa:
            seq.append(("L", (x, top_fcu), (cxa, top_fcu))); x = cxa
        if x > xb_in:
            a_start = math.pi / 2 + math.asin((cxa - x) / R)
            seq.append(("A", (cxa, cya), R, a_start, math.pi / 2 + th)); x = xb_in
        seq.append(("L", (x, yi(x)), (x_to, yi(x_to))))
        return seq

    if notches:
        nx = HALF_W - CASE_SCREWS_IN - 4.0                 # notch side, 4 from the screw axis
        nb, ny_fcu, ny_out = b + 7.0, top_fcu - 7.0, yi(-nx) - 7.0
        seq = [("L", (-w, nb), (-nx, nb)), ("L", (-nx, nb), (-nx, b)), ("L", (-nx, b), (nx, b)),
               ("L", (nx, b), (nx, nb)), ("L", (nx, nb), (w, nb)),
               ("L", (w, nb), (w, ny_fcu)), ("L", (w, ny_fcu), (nx, ny_fcu)), ("L", (nx, ny_fcu), (nx, yi(nx)))]
        seq += top_run(nx, -nx)
        seq += [("L", (-nx, yi(-nx)), (-nx, ny_out)), ("L", (-nx, ny_out), (-w, ny_out)), ("L", (-w, ny_out), (-w, nb))]
    else:
        seq = [("L", (-w, b), (w, b)), ("L", (w, b), (w, top_fcu))]
        seq += top_run(w, -w)
        seq.append(("L", (-w, yi(-w)), (-w, b)))
    out = []
    for it in seq:
        if it is None:
            continue
        if it[0] == "L":
            out.append(("L", (X(it[1][0]), it[1][1]), (X(it[2][0]), it[2][1])))
        else:
            _, c, r, a0, a1 = it
            if s > 0:
                out.append(("A", (c[0], c[1]), r, a0, a1))
            else:
                out.append(("A", (-c[0], c[1]), r, math.pi - a1, math.pi - a0))
    return sk.path(out)


def screw_xy(lay):
    p = top_profile()
    out = []
    for x, y in lay["screws"]:
        if y is None:
            y = top_y(lay["s"] * x, p) - CASE_SCREWS_IN
        out.append((x, y))
    return out


def shapestring(doc, body, text, x, y, z, just, size=FONT_SIZE):
    ss = Draft.make_shapestring(String=text, FontFile=FONT, Size=size, Tracking=0)
    ss.Justification = just
    ss.JustificationReference = "Cap Height"
    ss.Placement = App.Placement(V(x, y, z), App.Rotation())
    body.addObject(ss)
    return ss


def lever_pocket(body, lay, s):
    """Pocket for the ADF/VOR lever bodies, from the board (Z -13) up to LEVER_TOP."""
    lp = Sk(body, "LeverPocket", -13.0, s)
    w, h = LEVER_BODY[0] + 2 * LEVER_CLEAR, LEVER_BODY[1] + 2 * LEVER_CLEAR
    for x, y in lay["levers"]:
        lp.rect(x, y, w, h, LEVER_R)
    pk = body.newObject("PartDesign::Pocket", "LeverPocket_Pocket"); pk.Profile = lp.sk
    pk.Length = LEVER_TOP + 13.0; pk.Reversed = True
    return pk


def rotary_pocket(body, lay, s):
    """Pocket for the MODE / RANGE rotary bodies (Ø16 x 10) and their tab, from the board up."""
    rb = Sk(body, "RotaryBody", -13.0, s)
    for x, y in (lay["mode"], lay["range"]):
        rb.circle(x, y, ROTARY_BODY_D / 2 + ROTARY_BODY_CLEAR)
    pb = body.newObject("PartDesign::Pocket", "RotaryBody_Pocket"); pb.Profile = rb.sk
    pb.Length = ROTARY_BODY_TOP + 13.0; pb.Reversed = True
    rt = Sk(body, "RotaryTabTop", -13.0, s)
    for x, y in (lay["mode"], lay["range"]):
        rt.rect(x - ROTARY_TAB_DX, y, *ROTARY_TAB)
    pt = body.newObject("PartDesign::Pocket", "RotaryTabTop_Pocket"); pt.Profile = rt.sk
    pt.Length = ROTARY_TAB_TOP + 13.0; pt.Reversed = True
    return pb, pt


def carrier_passage(body, bosses, gb, x0, x1, s):
    """Flat on the upper BARO stack bosses, at the line the OLED carrier's lower edge
    sweeps (2026-12-12). The carrier comes in soldered to the section board, both straight
    along Z from behind, so its edge (y +2.85, the glass bottom) passes over the bosses
    (-8 ... -13, up to y +3.8): with them round, the board could not reach the panel. Cut
    from -13.5 to -8, from gb (0.3 under the carrier, the line the BossFill stops at) up
    past the boss. The Ø3.35 insert hole tops out at y +2.475, so 0.075 of wall is left
    there and the Ø3.5 insert's knurl comes flush with the flat: it still holds round
    the other three quarters and stays 0.3 clear of the carrier."""
    cp = Sk(body, "CarrierPassage", -13.5, s)
    n = 0
    for x, y in bosses:
        if y + 3.0 > gb and y - 3.0 < gb and x0 < x < x1:
            top = y + 3.0 + 0.5
            cp.rect(x, (gb + top) / 2, 7.0, top - gb); n += 1
    if not n:
        body.Document.removeObject(cp.sk.Name)
        return None
    pk = body.newObject("PartDesign::Pocket", "CarrierPassage_Pocket"); pk.Profile = cp.sk
    pk.Length = 5.5; pk.Reversed = True
    return pk


def build(side):
    gui = keep_gui.take(OUT[side])      # before anything overwrites the file
    links = keep_gui.take_links(OUT[side])   # the user's links (PCB, OLED spacer) come back too
    lay = layout(side)
    doc = App.newDocument("EFIS_" + side)
    sheet = doc.addObject("Spreadsheet::Sheet", "EFISParams")
    for row, (alias, val, note) in enumerate((("rotary_hole_d", ROTARY_HOLE_D, "MODE / RANGE bushing hole, to measure"),
                                              ("toggle_hole_d", TOGGLE_HOLE_D, "ADF/VOR lever bushing hole, to measure")), 1):
        sheet.set("A%d" % row, alias); sheet.set("B%d" % row, str(val)); sheet.set("C%d" % row, note)
        sheet.setAlias("B%d" % row, alias)
    doc.recompute()
    grp = doc.addObject("App::DocumentObjectGroup", "Panel")
    s = lay["s"]
    holes_round = [(lay["mode"], "rotary"), (lay["range"], "rotary")] + [(p, "toggle") for p in lay["levers"]]

    def round_holes(sk, r_baro):
        sk.circle(lay["baro"][0], lay["baro"][1], r_baro)
        for (x, y), kind in holes_round:
            d = ROTARY_HOLE_D if kind == "rotary" else TOGGLE_HOLE_D
            sk.circle(x, y, d / 2, expr="EFISParams.%s_hole_d / 2" % kind)

    qx, qy = lay["qnh"]
    gcx, gcy = qx, qy + GLASS_DY
    # glass pocket: the FCU leaves 1.75 at the sides and 0.55 above, 1.65 below for the FPC bend
    g_x0, g_x1 = gcx - GLASS[0] / 2 - 1.75, gcx + GLASS[0] / 2 + 1.75
    if s > 0:
        g_x1 = min(g_x1, lay["divider"] - 0.75 - 0.3)
    else:
        g_x0 = max(g_x0, lay["divider"] + 0.75 + 0.3)
    g_y0, g_y1 = gcy - GLASS[1] / 2 - 1.65, gcy + GLASS[1] / 2 + 0.55
    texts = legends(lay)

    # ---- Top ------------------------------------------------------------------------------
    top = doc.addObject("PartDesign::Body", "Top"); top.Label = "EFIS %s Top Ral 7031 Body" % side; grp.addObject(top)
    sk = Sk(top, "Face", 0.0, s)
    outline(sk, lay)
    for n, x, y in lay["korry"]:
        sk.rect(x, y, KORRY_OPEN[0], KORRY_OPEN[1], KORRY_R)
    round_holes(sk, BARO_HOLE_R)
    sk.rect(qx, qy, WINDOW[0], WINDOW[1], 1.0)
    lit_slots(sk, lay)
    pad = top.newObject("PartDesign::Pad", "Pad"); pad.Profile = sk.sk; pad.Length = 3.0; pad.Reversed = True; pad.Refine = True
    sk2 = Sk(top, "Skirt", -2.0, s)
    outline(sk2, lay)
    outline(sk2, lay, inset=SKIRT, notches=True)
    pad1 = top.newObject("PartDesign::Pad", "SkirtPad"); pad1.Profile = sk2.sk; pad1.Length = -SKIRT_TO - 2.0; pad1.Reversed = True
    pad1.Refine = True
    sk3 = Sk(top, "ScrewHoles", 0.0, s)
    for x, y in screw_xy(lay):
        sk3.circle(x, y, 1.5)
    doc.recompute()                     # the Hole computes as soon as its sizes are set
    hole = top.newObject("PartDesign::Hole", "Hole"); hole.Profile = sk3.sk
    hole.Diameter = 3.4; hole.Depth = 25.0; hole.DepthType = "Dimension"; hole.Threaded = False
    hole.HoleCutType = "Counterbore"; hole.HoleCutDiameter = 6.0; hole.HoleCutDepth = 3.1; hole.DrillPoint = "Angled"
    sk4 = Sk(top, "MaskRecess", -1.0, s)
    sk4.rect(qx, qy, MASK[0], MASK[1])
    rec = top.newObject("PartDesign::Pocket", "MaskRecess_Pocket"); rec.Profile = sk4.sk; rec.Length = 2.0
    lever_pocket(top, lay, s)
    rotary_pocket(top, lay, s)
    for k, (t, x, y, j, *sz) in enumerate(texts):
        ss = shapestring(doc, top, t, x, y, 0.0, j, *sz); ss.Label = "%s_%d" % (t.replace(" ", ""), k)
        pk = top.newObject("PartDesign::Pocket", "Legend%02d" % k); pk.Profile = ss; pk.Length = 5.0
    doc.recompute()
    broken = ["%s (%s)" % (o.Label, o.getStatusString()) for o in top.Group if hasattr(o, "isValid") and not o.isValid()]
    if broken:
        raise RuntimeError("Top: " + "; ".join(broken))
    # 1 mm chamfer on the top edge of every Korry opening at the face, as the FCU
    tip = top.Tip
    edges = []
    for i, e in enumerate(tip.Shape.Edges, 1):
        if not isinstance(e.Curve, Part.Line):
            continue
        a, b = e.Vertexes[0].Point, e.Vertexes[-1].Point
        if abs(a.z) > 1e-6 or abs(b.z) > 1e-6 or abs(a.y - b.y) > 1e-6:
            continue
        for n, x, y in lay["korry"]:
            if abs(a.y - (y + KORRY_OPEN[1] / 2)) < 1e-4 and abs((a.x + b.x) / 2 - x) < 1e-3 and abs(e.Length - (KORRY_OPEN[0] - 2)) < 1e-3:
                edges.append("Edge%d" % i)
    ch = top.newObject("PartDesign::Chamfer", "Chamfer"); ch.Base = (tip, edges); ch.Size = 1.0
    doc.recompute()
    corner = []
    p = top_profile()
    tips = {(s * HALF_W, BOT), (s * HALF_W, TOP_FCU), (-s * HALF_W, BOT), (-s * HALF_W, top_y(-HALF_W, p))}
    for i, e in enumerate(ch.Shape.Edges, 1):
        a, b = e.Vertexes[0].Point, e.Vertexes[-1].Point
        if isinstance(e.Curve, Part.Line) and abs(a.x - b.x) < 1e-6 and abs(a.y - b.y) < 1e-6:
            if any(abs(a.x - tx) < 1e-3 and abs(a.y - ty) < 1e-3 for tx, ty in tips):
                corner.append("Edge%d" % i)
    fil = top.newObject("PartDesign::Fillet", "Fillet"); fil.Base = (ch, corner); fil.Radius = 0.8
    doc.recompute()
    fcu_edge = []
    for i, e in enumerate(fil.Shape.Edges, 1):
        a, b = e.Vertexes[0].Point, e.Vertexes[-1].Point
        if isinstance(e.Curve, Part.Line) and abs(a.z) < 1e-6 and abs(b.z) < 1e-6 and abs(a.x - s * HALF_W) < 1e-6 and abs(b.x - s * HALF_W) < 1e-6:
            fcu_edge.append("Edge%d" % i)
    ch1 = top.newObject("PartDesign::Chamfer", "Chamfer_FCU_side"); ch1.Base = (fil, fcu_edge); ch1.Size = 0.5

    # ---- Transparent ----------------------------------------------------------------------
    tr = doc.addObject("PartDesign::Body", "Transparent"); tr.Label = "EFIS %s Transparent Body" % side; grp.addObject(tr)
    d1 = Sk(tr, "Diffuser1", -3.0, s)
    outline(d1, lay, inset=SKIRT, notches=True)
    for x0, x1, y, xs in korry_rows(lay):
        d1.rect((x0 + x1) / 2, y, x1 - x0, KORRY_OUT[1])
    round_holes(d1, HALO_R)
    p2 = tr.newObject("PartDesign::Pad", "Diffuser1_Pad"); p2.Profile = d1.sk; p2.Length = 2.0; p2.Reversed = True
    f1 = Sk(tr, "SlotFills", -3.0, s)
    lit_slots(f1, lay)
    p3 = tr.newObject("PartDesign::Pad", "SlotFills_Pad"); p3.Profile = f1.sk; p3.Length = 2.76
    h1 = Sk(tr, "Halo", -3.0, s)
    h1.circle(lay["baro"][0], lay["baro"][1], BARO_HOLE_R)
    h1.circle(lay["baro"][0], lay["baro"][1], HALO_R)
    p4 = tr.newObject("PartDesign::Pad", "Halo_Pad"); p4.Profile = h1.sk; p4.Length = 2.76
    gp = Sk(tr, "GlassPocket", -3.0, s)
    gp.rect((g_x0 + g_x1) / 2, (g_y0 + g_y1) / 2, g_x1 - g_x0, g_y1 - g_y0)
    pk = tr.newObject("PartDesign::Pocket", "GlassPocket_Pocket"); pk.Profile = gp.sk; pk.Type = "ThroughAll"
    d2 = Sk(tr, "Diffuser2", -5.0, s)
    outline(d2, lay, inset=SKIRT, notches=True)
    for x0, x1, y, xs in korry_rows(lay):
        d2.rect((x0 + x1) / 2, y, x1 - x0, KORRY_OUT[1])
    d2.rect((g_x0 + g_x1) / 2, (g_y0 + g_y1) / 2, g_x1 - g_x0, g_y1 - g_y0)
    round_holes(d2, BARO_L2_R)
    p6 = tr.newObject("PartDesign::Pad", "Diffuser2_Pad"); p6.Profile = d2.sk; p6.Length = 3.0; p6.Reversed = True
    for k, (t, x, y, j, *sz) in enumerate(texts):
        ss = shapestring(doc, tr, t, x, y, -0.24, j, *sz); ss.Label = "%s_T%d" % (t.replace(" ", ""), k)
        pd = tr.newObject("PartDesign::Pad", "LegendFill%02d" % k); pd.Profile = ss; pd.Length = 2.76; pd.Reversed = True
    bx, by = lay["baro"]
    bosses = list(lay["pcb"]) + [(bx + dx, by + dy) for dx in (-STACK, STACK) for dy in (-STACK, STACK)]
    bs = Sk(tr, "BossSketch", -8.0, s)
    for x, y in bosses:
        bs.circle(x, y, 3.0)
    bp = tr.newObject("PartDesign::Pad", "BossPad"); bp.Profile = bs.sk; bp.Length = 5.0; bp.Reversed = True
    # The upper BARO stack bosses reach y +3.8 and the glass pocket goes down to g_y0 (1.65 under
    # the glass, for the FPC bend): fill the pocket in front of them, -3 ... -8, up to 0.3 under
    # the glass, so they stand on material (2026-11-15). The FPC is 12 wide on the glass centre,
    # the bosses 12.5 either side of BARO, outside it.
    gb = gcy - GLASS[1] / 2 - BOSS_FILL_CLR
    bf = Sk(tr, "BossFill", -3.0, s)
    nf = 0
    for x, y in bosses:
        if y + 3.0 > g_y0 and y - 3.0 < gb and g_x0 < x < g_x1:
            bf.rect(x, (g_y0 + gb) / 2, 6.0, gb - g_y0); nf += 1
    if nf:
        bfp = tr.newObject("PartDesign::Pad", "BossFill_Pad"); bfp.Profile = bf.sk; bfp.Length = 5.0; bfp.Reversed = True
    ih = Sk(tr, "InsertHoleSketch", -13.0, s)
    for x, y in bosses:
        ih.circle(x, y, 1.0)
    doc.recompute()
    ins = tr.newObject("PartDesign::Hole", "InsertHole"); ins.Profile = ih.sk
    ins.Diameter = 3.35; ins.Depth = 6.0; ins.DepthType = "Dimension"; ins.Threaded = False
    ins.HoleCutType = "None"; ins.DrillPoint = "Flat"; ins.Reversed = True
    hc = Sk(tr, "HallChannel", -8.0, s)
    hc.circle(bx, by + HALL_DY, HALL_R)
    hp = tr.newObject("PartDesign::Pocket", "HallChannel_Pocket"); hp.Profile = hc.sk; hp.Length = 4.5; hp.Reversed = True
    # BARO end-stop pin, printed on the diffuser back (2026-11-20; panels printed before have
    # it drilled in, docs/assembly.md 5b): it runs in the arc slot of the BARO rotor
    # (baro_pin.py). Same place on both panels, the BARO block is not mirrored.
    pp = Sk(tr, "BaroPin", -8.0, s)
    pa = math.radians(baro_pin.THETA_P)
    pp.circle(bx + baro_pin.R_PIN * math.cos(pa), by + baro_pin.R_PIN * math.sin(pa), PIN_PRINT_D / 2)
    ppd = tr.newObject("PartDesign::Pad", "BaroPin_Pad"); ppd.Profile = pp.sk
    ppd.Length = baro_pin.PIN_OUT; ppd.Reversed = True
    rt = Sk(tr, "RotaryTab", -8.0, s)
    for x, y in (lay["mode"], lay["range"]):
        rt.rect(x - ROTARY_TAB_DX, y, *ROTARY_TAB)
    rp = tr.newObject("PartDesign::Pocket", "RotaryTab_Pocket"); rp.Profile = rt.sk
    rp.Length = ROTARY_TAB_DEPTH; rp.Reversed = True
    lever_pocket(tr, lay, s)
    rotary_pocket(tr, lay, s)
    carrier_passage(tr, bosses, gb, g_x0, g_x1, s)

    # ---- White ----------------------------------------------------------------------------
    wh = doc.addObject("PartDesign::Body", "White"); wh.Label = "EFIS %s White Parts" % side; grp.addObject(wh)
    w1 = Sk(wh, "WhiteCaps", -0.24, s)
    w1.circle(bx, by, BARO_HOLE_R)
    w1.circle(bx, by, HALO_R)
    lit_slots(w1, lay)
    pw = wh.newObject("PartDesign::Pad", "WhiteCaps_Pad"); pw.Profile = w1.sk; pw.Length = 0.24
    for k, (t, x, y, j, *sz) in enumerate(texts):
        ss = shapestring(doc, wh, t, x, y, 0.0, j, *sz); ss.Label = "%s_W%d" % (t.replace(" ", ""), k)
        pd = wh.newObject("PartDesign::Pad", "LegendCap%02d" % k); pd.Profile = ss; pd.Length = 0.24; pd.Reversed = True

    # ---- Korry cases ----------------------------------------------------------------------
    kc = doc.addObject("PartDesign::Body", "KorryCase"); kc.Label = "EFIS %s KorryCase" % side; grp.addObject(kc)
    k1 = Sk(kc, "Cases", -3.0, s)
    for x0, x1, y, xs in korry_rows(lay):
        k1.rect((x0 + x1) / 2, y, x1 - x0, KORRY_OUT[1])
        for x in xs:
            k1.rect(x, y, KORRY_IN[0], KORRY_IN[1])
    pk = kc.newObject("PartDesign::Pad", "Cases_Pad"); pk.Profile = k1.sk; pk.Length = 10.0; pk.Reversed = True

    # ---- OLED mask ------------------------------------------------------------------------
    om = doc.addObject("PartDesign::Body", "OLEDMask"); om.Label = "EFIS %s OLED Mask" % side; grp.addObject(om)
    m1 = Sk(om, "Mask", -1.0, s)
    m1.rect(qx, qy, MASK[0], MASK[1])
    pm = om.newObject("PartDesign::Pad", "Mask_Pad"); pm.Profile = m1.sk; pm.Length = 2.0; pm.Reversed = True

    doc.recompute()
    bad = [o.Label for o in doc.Objects if hasattr(o, "isValid") and not o.isValid()]
    rep = ["EFIS_%s: invalid %s" % (side, bad or "none")]
    for b in (top, tr, wh, kc, om):
        sh = b.Shape
        bb = sh.BoundBox
        rep.append("  %-28s solids %d valid %s vol %8.0f  X %.1f..%.1f Y %.1f..%.1f Z %.2f..%.2f" %
                   (b.Label, len(sh.Solids), sh.isValid(), sh.Volume, bb.XMin, bb.XMax, bb.YMin, bb.YMax, bb.ZMin, bb.ZMax))
    for o in doc.Objects:
        if o.TypeId == "Sketcher::SketchObject":
            try:
                dof = o.solve()
            except Exception:
                dof = "?"
            if dof != 0:
                rep.append("  sketch %s solve -> %s" % (o.Label, dof))
    rep.append("  chamfer edges %d, fillet corners %d, FCU-side edge %d" % (len(edges), len(corner), len(fcu_edge)))
    for b in (top, tr, wh, kc, om):     # only each body's Tip shows, as when drawn in the GUI
        for o in b.Group:
            if o.isDerivedFrom("App::Origin") or o.isDerivedFrom("App::DatumElement"):
                continue
            o.Visibility = o is b.Tip
    doc.saveAs(OUT[side])                # a link to another file needs a saved document
    nl = keep_gui.put_links(doc, links, os.path.dirname(OUT[side]))
    rep.append("  links kept: %d of %d" % (nl, len(links)))
    doc.saveAs(OUT[side])
    tips = {b.Name: (b.Tip.Name, [f.Name for f in b.Group if f.TypeId.startswith("PartDesign::")])
            for b in doc.Objects if b.TypeId == "PartDesign::Body" and b.Tip}
    App.closeDocument(doc.Name)
    n = keep_gui.put(OUT[side], gui)
    print("  tip visibility set on %d view providers" % keep_gui.show_tips(OUT[side], tips))
    rep.append("  GUI settings kept: %s" % ("%d view providers" % n if n else "none in the old file, FreeCAD defaults"))
    return rep


def legend_gaps(side):
    """Navy left between each legend and the face cut-outs and lit lines (the Face sketch),
    and between legends. Quick: a throwaway document, no solids."""
    lay = layout(side)
    doc = App.newDocument("Gaps_" + side)
    body = doc.addObject("PartDesign::Body", "B")
    sk = Sk(body, "Face", 0.0, lay["s"])
    outline(sk, lay)
    for n, x, y in lay["korry"]:
        sk.rect(x, y, KORRY_OPEN[0], KORRY_OPEN[1], KORRY_R)
    sk.circle(lay["baro"][0], lay["baro"][1], BARO_HOLE_R)
    for p in (lay["mode"], lay["range"]):
        sk.circle(p[0], p[1], ROTARY_HOLE_D / 2)
    for p in lay["levers"]:
        sk.circle(p[0], p[1], TOGGLE_HOLE_D / 2)
    sk.rect(lay["qnh"][0], lay["qnh"][1], WINDOW[0], WINDOW[1], 1.0)
    lit_slots(sk, lay)
    doc.recompute()
    edges = Part.Compound(sk.sk.Shape.Edges)
    shapes = []
    for t, x, y, j, *sz in legends(lay):
        ss = shapestring(doc, body, t, x, y, 0.0, j, *sz)
        doc.recompute()
        shapes.append((t, ss.Shape))
    out = []
    for k, (t, sh) in enumerate(shapes):
        g = sh.distToShape(edges)[0]
        g2 = min([sh.distToShape(o)[0] for i, (_, o) in enumerate(shapes) if i != k] or [99])
        out.append((t, g, g2))
    App.closeDocument(doc.Name)
    return out


LEGEND_GAP = 1.0                    # least navy round a legend
report = []
p = top_profile()
report.append("top: arc from X %.1f to %.1f, R %.0f, ramp %.2f deg, top at CSTR side %.2f" % (p["xa"], p["xb"], p["R"], math.degrees(p["th"]), p["yb"]))
for side in ("L", "R"):
    for t, g, g2 in legend_gaps(side):
        report.append("  legend %s %-5s gap %.2f, to other legends %.2f%s" % (side, t, g, g2, "  <-- tight" if min(g, g2) < LEGEND_GAP - 0.01 else ""))
for side in (() if os.environ.get("EFIS_LEGENDS_ONLY") else ("L", "R")):
    report += build(side)
print("\n".join(report))
open(os.path.join(os.environ.get("EFIS_REPORT_DIR", REPO), "efis_panel_report.txt"), "w").write("\n".join(report))
