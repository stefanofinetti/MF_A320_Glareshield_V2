"""Clearance check of one whole EFIS unit: assembly, case, back board, hardware, plugs, wires.

    set SIDE=L & set CASE=<Case_EFIS_L.FCStd> & set BACK=<EFIS_Back_L.step> & set FP=<fp_L.json>
    set OUT=<report.txt>   [set SECTION=<EFIS_Left.step>: the section board STEP instead of the
    assembly's EFIS PCB link, placed at Z -14.6 as the link is]
    "C:/Program Files/FreeCAD 1.1/bin/FreeCADCmd.exe" -c "exec(open('tools/freecad/efis_clearance.py').read())"

Always run it with DRY=1 first: it lists the items (source, solids, bounding box), flags
two items with the same bounding box (a part loaded twice) and stops after about a minute.
Run from the repository root. FP comes from tools/pcbgen/footprint_rects.py (it names the
solids of the board STEP). Nothing is written but OUT, which is flushed line by line.

Items (case coordinates, X right seen from the front, Y up, Z back):
  * every link / body of 3D Files/EFIS_<SIDE>.FCStd (BARO stack, section board, Korry...);
  * the case;
  * the back board STEP, rotated -90 deg about X and moved Y -30.6 (drill origin = case
    X 0, Z 0), split into its footprints (and the bare board);
  * what no file models: M2.5 pan heads on the four holes (Ø5 x 2), the KCD1 rocker body
    (18.76 x 12.89, 20 deep from the wall's outer face) and 10 mm of wires behind it, the
    wire bundle from J6 up to the rocker, the J3 plug with 10 mm of wire bend, the straight
    USB-A plug in J2 (17 x 9, 30 mm above the receptacle), the SATA plug head and relief
    under J1, and any footprint the STEP has no model for (its courtyard, 11.5 mm high).
Every new item (all but the assembly's own links) is measured against every item with
distToShape, solid by solid; pairs closer than 3 mm are listed with the overlap volume.
Contacts by design (the board on its bosses, mated plugs...) are labelled "by design";
an overlap is always a fault.
"""
import json, os, time
import FreeCAD as App
import Part
import sys as _sys
_sys.path.insert(0, os.path.join(os.path.abspath("."), "tools", "freecad"))
from clearance_lib import Record, fingerprint, mesh_dist

V = App.Vector
SIDE = os.environ["SIDE"]
OUT = open(os.environ["OUT"], "w", buffering=1)
R = os.path.abspath(".")
NEAR = 3.0


def w(s=""):
    OUT.write(s + "\n")
    OUT.flush()


def pieces(sh):
    """Solids, plus shells and faces that belong to no solid (KiCad STEPs carry loose shells)."""
    res = list(sh.Solids)
    inside = set(x.hashCode() for s in sh.Solids for x in s.Shells)
    res += [x for x in sh.Shells if x.hashCode() not in inside]
    used = set(f.hashCode() for p in res for f in p.Faces)
    loose = [f for f in sh.Faces if f.hashCode() not in used]
    if loose:
        res.append(Part.makeCompound(loose))
    return [p for p in res if p.BoundBox.isValid()]


def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


t0 = time.time()
items = {}           # name -> (group, [pieces])

# ---- the assembly
d = App.openDocument(os.path.join(R, "3D Files", "EFIS_%s.FCStd" % SIDE))
for o in d.Objects:
    top = o.getParentGeoFeatureGroup() is None
    if o.TypeId == "App::Link" or (o.TypeId in ("PartDesign::Body", "App::Part") and top):
        try:
            sh = Part.getShape(o)
        except Exception as e:
            w("skip %s: %s" % (o.Label, e))
            continue
        if sh.isNull():
            continue
        p = pieces(sh)
        if p and o.Label not in items:
            items[o.Label] = ("asm", p)
App.closeDocument(d.Name)
for k in [k for k in items if k.startswith("EFIS Back ") or k == "Case"]:
    del items[k]                   # the assembly's own case / back board links: loaded below from their files
if os.environ.get("SECTION"):
    sec = Part.Shape()
    sec.read(os.environ["SECTION"])
    sec.translate(V(0, 0, -14.6))
    old = Part.makeCompound(items["EFIS PCB"][1]).BoundBox
    items["EFIS PCB"] = ("new", pieces(sec))     # a changed board: measured against the assembly too
    nb = Part.makeCompound(items["EFIS PCB"][1]).BoundBox
    w("EFIS PCB from %s: bbox %s (the link's was %s)" % (os.path.basename(os.environ["SECTION"]), nb, old))

# the MODE / RANGE rotaries on the section board front (Adafruit 2925 drawing, the user's
# clones): body Ø16 x 10 from the board, the tab (2 x 1, 2 tall, measured by the user) 7.95
# left of the axis, the M9 bushing (Ø8.7 measured) 6.5 and the Ø6 shaft 15 above the body.
# The printed knobs are not modelled.
import Part as _P
for _n, (_x, _y) in (("MODE", (2.40, -5.90)), ("RANGE", (51.95, -5.80))):
    _x = _x if SIDE == "L" else -_x
    _b0 = -13.09
    items["%s rotary" % _n] = ("new", [
        _P.makeCylinder(8.0, 10.0, V(_x, _y, _b0)),
        box(_x - 7.95 - 0.5, _x - 7.95 + 0.5, _y - 1.0, _y + 1.0, _b0 + 10.0, _b0 + 12.0),
        _P.makeCylinder(8.7 / 2, 6.5, V(_x, _y, _b0 + 10.0)),
        _P.makeCylinder(3.0, 15.0, V(_x, _y, _b0 + 10.0))])

# the VH plug in the section board's power header (mounted on the back), and its wires:
# the housing 10 mm behind the header body (as on the back board), then 10 mm of wire bend;
# the VHR housing sits on the header's pins, no wider than its body (the user, 2026-11-15).
# Pad positions from tools/pcbgen/tail_pads.py (env TAILS).
_tails = json.load(open(os.environ["TAILS"]))["EFIS_" + SIDE]
_pp = [(p[2], p[3]) for p in _tails if p[0] == "J6"]
if not _pp:
    w("ERROR: power header not in TAILS"); OUT.close()
    raise SystemExit(1)
_cx, _cy = sum(p[0] for p in _pp) / len(_pp), sum(p[1] for p in _pp) / len(_pp)
_hb = [p for p in items["EFIS PCB"][1] if p.BoundBox.XMin < _cx < p.BoundBox.XMax and p.BoundBox.YMin < _cy < p.BoundBox.YMax
       and p.BoundBox.ZMin < -18.0]                      # the body behind the board (its pins come through)
if not _hb:
    w("ERROR: power header body not found in the section STEP"); OUT.close()
    raise SystemExit(1)
_hb = max(_hb, key=lambda p: p.Volume).BoundBox
_hb = App.BoundBox(_hb.XMin, _hb.YMin, _hb.ZMin, _hb.XMax, _hb.YMax, min(_hb.ZMax, -14.6))   # body only
w("section power header J6 body: X %.2f..%.2f Y %.2f..%.2f Z %.2f..%.2f" % (_hb.XMin, _hb.XMax, _hb.YMin, _hb.YMax, _hb.ZMin, _hb.ZMax))
items["Section J6 plug + wires"] = ("new", [box(_hb.XMin, _hb.XMax, _hb.YMin, _hb.YMax, _hb.ZMin - 20.0, _hb.ZMin)])

# ---- the case
cd = App.openDocument(os.environ["CASE"])
case = [o for o in cd.Objects if o.TypeId == "PartDesign::Body"][0].Shape.copy()
App.closeDocument(cd.Name)
items["Case"] = ("new", [case])

# ---- the back board, by footprint
fp = json.load(open(os.environ["FP"]))
back = Part.Shape()
back.read(os.environ["BACK"])
back.rotate(V(), V(1, 0, 0), -90)
back.translate(V(0, -30.6, 0))
TOP, UNDER = -29.0, -30.6
byref = {}
for p in pieces(back):
    bb = p.BoundBox
    cx, cz = (bb.XMin + bb.XMax) / 2, (bb.ZMin + bb.ZMax) / 2
    if bb.YMin > UNDER - 0.05 and bb.YMax < TOP + 0.05 and bb.XLength > 40:
        byref.setdefault("board", []).append(p)
        continue
    under = (bb.YMin + bb.YMax) / 2 < (TOP + UNDER) / 2      # leads stick through: use the centre
    hit = None
    for ref, f in fp.items():
        x1, y1, x2, y2 = f["rect"]               # y = -Z
        if x1 - 0.3 <= cx <= x2 + 0.3 and y1 - 0.3 <= -cz <= y2 + 0.3 and (f["back"] == under or ref.startswith("J1")):
            if hit is None or (x2 - x1) * (y2 - y1) < (fp[hit]["rect"][2] - fp[hit]["rect"][0]) * (fp[hit]["rect"][3] - fp[hit]["rect"][1]):
                hit = ref
    byref.setdefault(hit or "board?", []).append(p)
# Bent PTC fuses (mk_bent_fuse_fp.py): the STEP model of a flipped one leans the wrong way in
# plane (2.6 mm off its silkscreen), so the body is drawn here from the pads, as the user bends
# it: upright body w x t from h0 to h1 below the board, tilted TILT towards its Fab outline.
import math, re
_src = open(os.path.join(R, "tools", "pcbgen", "mk_bent_fuse_fp.py"), encoding="utf-8").read()
_f = _src.index("FUSES = [")
FUSES = eval(_src[_f + 8:_src.index("]\n", _f) + 1])
TILT = 50.0
bent = {}
for ref, f in fp.items():
    for base, name, model, fw, ft, h0, h1, what in FUSES:
        if f["fpid"].endswith(":" + name):
            (p1x, p1y), (p2x, p2y) = f["pads"][:2]
            L = math.hypot(p2x - p1x, p2y - p1y)
            ux, uz = (p2x - p1x) / L, -(p2y - p1y) / L
            nx, nz = -uz, ux
            mx, mz = (p1x + p2x) / 2, -(p1y + p2y) / 2
            fx0, fy0, fx1, fy1 = f["fab"]
            if ((fx0 + fx1) / 2 - mx) * nx + (-(fy0 + fy1) / 2 - mz) * nz < 0:
                nx, nz = -nx, -nz
            b = Part.makeBox(fw, ft, h1 - h0, V(-fw / 2, -ft / 2, h0))
            b.rotate(V(), V(1, 0, 0), -TILT)                 # depth (z) leans towards +n (y)
            m = App.Matrix(ux, nx, 0, mx, 0, 0, -1, UNDER, uz, nz, 0, mz, 0, 0, 0, 1)
            bent[ref] = b.transformGeometry(m)
for ref, ps in byref.items():
    if ref in bent:
        items["BB " + ref + " (body from pads)"] = ("new", [bent[ref]])
        continue
    items["BB " + ref] = ("new", ps)
nomodel = [r for r in fp if r not in byref and not r.startswith("H")]
for ref in nomodel:
    x1, y1, x2, y2 = fp[ref]["rect"]
    b = box(x1, x2, UNDER - 11.5, UNDER, -y2, -y1) if fp[ref]["back"] else box(x1, x2, TOP, TOP + 11.5, -y2, -y1)
    items["BB " + ref + " (no model: courtyard x 11.5)"] = ("new", [b])


def top_of(ref):
    return max(p.BoundBox.YMax for p in byref[ref]) if ref in byref else TOP + 11.5


def rect(ref):
    x1, y1, x2, y2 = fp[ref]["rect"]
    return x1, x2, -y2, -y1                      # X0, X1, Z0, Z1


# ---- what no file models
import importlib.util
spec = importlib.util.spec_from_file_location("bl", os.path.join(R, "tools", "pcbgen", "efis_back_layout.py"))
BL = importlib.util.module_from_spec(spec)
spec.loader.exec_module(BL)
unit = BL.UNIT[SIDE]
heads = []
for hx, hz in BL.holes(SIDE):
    heads.append(Part.makeCylinder(2.5, 2.0, V(hx, TOP, hz), V(0, 1, 0)))
items["M2.5 pan heads (4)"] = ("new", heads)
RW, RH = 18.76, 12.89
rx = unit["rocker"]
items["Rocker KCD1 body"] = ("new", [box(rx - RW / 2, rx + RW / 2, -RH / 2, RH / 2, -69.0, -49.0)])
items["Rocker wires 10 mm"] = ("new", [box(rx - RW / 2, rx + RW / 2, -RH / 2, RH / 2, -49.0, -39.0)])
VH_PLUG = 10.0                                  # VHR housing above the header's top
jx0, jx1, jz0, jz1 = rect("J6")
pt = top_of("J6") + VH_PLUG
items["J6 plug"] = ("new", [box(jx0, jx1, top_of("J6"), pt, jz0, jz1)])
items["J6 wires to rocker"] = ("new", [box(min(jx0, rx - RW / 2), max(jx1, rx + RW / 2), pt, -RH / 2, -49.0, jz1)])
jx0, jx1, jz0, jz1 = rect("J3")
items["J3 plug + 10 mm wire bend"] = ("new", [box(jx0, jx1, top_of("J3"), top_of("J3") + VH_PLUG + 10.0, jz0, jz1)])
jb = Part.makeCompound(byref["J2"]).BoundBox
cx, cz = (jb.XMin + jb.XMax) / 2, (jb.ZMin + jb.ZMax) / 2
items["USB-A plug in J2"] = ("new", [box(cx - 8.5, cx + 8.5, jb.YMax, jb.YMax + 30.0, cz - 4.5, cz + 4.5)])
jx = unit["j1"]
j1b = Part.makeCompound(byref["J1"]).BoundBox
s = 1 if SIDE == "L" else -1                    # the cable leaves towards the FCU
rel = (jx + 3.0, jx + 3.0 + 6.5) if s > 0 else (jx - 3.0 - 6.5, jx - 3.0)
items["SATA plug head + relief"] = ("new", [box(jx - 3.0, jx + 3.0, -45.2, j1b.YMin, -52.0 - 7.15, -52.0 + 7.15),
                                           box(rel[0], rel[1], -45.2, -45.2 + 6.0, -52.0 - 5.35, -52.0 + 5.35)])

# the Zero's USB-C on the section board: receptacle centre X +-27 (U1 at the board's X +-27),
# mouth at Y -11.04, centre Z -16.94 (Waveshare model, 2.34 mm off the board's back).
# A generic 90-degree plug, taken large: overmold 12.4 wide, 6.5 thick, 4.5 below the mouth,
# its head running 10 mm back from the plug centre, then 10 mm of cable straight back.
zx = 27.0 if SIDE == "L" else -27.0
ZC, MOUTH = -16.94, -11.04
items["USB-C 90 plug in the Zero"] = ("new", [box(zx - 6.2, zx + 6.2, MOUTH - 4.5, MOUTH, ZC - 10.0, ZC + 3.25),
                                            box(zx - 3.0, zx + 3.0, MOUTH - 4.0, MOUTH - 0.5, ZC - 20.0, ZC - 10.0)])

BY_DESIGN = {("EFIS PCB", "Section J6 plug + wires"): "mated VH plug in the section board power header",
             ("BB board", "Case"): "board on its bosses",
             ("M2.5 pan heads (4)", "BB board"): "screw heads on the board",
             ("BB J1", "SATA plug head + relief"): "mated SATA",
             ("SATA plug head + relief", "Case"): "plug in its floor pocket",
             ("Rocker KCD1 body", "Case"): "rocker in its wall cut",
             ("Rocker KCD1 body", "Rocker wires 10 mm"): "same harness",
             ("Rocker wires 10 mm", "J6 wires to rocker"): "same harness",
             ("Rocker KCD1 body", "J6 wires to rocker"): "same harness",
             ("J6 plug", "J6 wires to rocker"): "same harness",
             ("BB J6", "J6 plug"): "mated VH plug",
             ("BB J1", "Case"): "J1 over the SATA rib: the fixed, printed SATA geometry",
             ("BB J3", "J3 plug + 10 mm wire bend"): "mated VH plug",
             ("BB J2", "USB-A plug in J2"): "mated USB-A",
             ("EFIS PCB", "USB-C 90 plug in the Zero"): "mated USB-C (plug body in the slot)",
             ("BB J4", "Case"): "USB-B in its wall opening",
             ("BB J5", "Case"): "jack in its wall opening"}


def board_fit(a, b, board):
    """Assembly parts that sit on, in or through the section board by design (distance only:
    an overlap is still a fault)."""
    if board not in (a, b):
        return None
    o = b if a == board else a
    for key, why in (("Pillar", "stack pillar on the board"), ("BoardScrew", "screw through its board hole"),
                     ("Korry_", "Korry cap over its switch"), ("OLED Carrier", "carrier on its header"), ("OLED_LEFT_PCB", "carrier on its header"),
                     ("OLED_RIGHT_PCB", "carrier on its header"),
                     ("KorryCase", "printed part resting on the board"), ("OLED Spacer", "printed part resting on the board"),
                     ("Transparent Body", "printed part resting on the board"), ("Shaft", "knob shaft in its board hole"),
                     ("Top Ral 7031 Body", "toggle lever in its panel hole"), ("Button_", "key cap resting on its tact switch plunger")):
        if key in o:
            return why
    return None


MOUNTED = "mounted on the board"
dd_now = [0.0]


def by_design(a, b):
    if any(n.endswith(" rotary") for n in (a, b)):
        o = b if a.endswith(" rotary") else a
        if o == "EFIS PCB":
            return "rotary soldered on the section board"
        if "Top Ral 7031 Body" in o or "Transparent Body" in o:
            return "rotary in its panel pocket / bushing hole"
    if "BB board" in (a, b) and (a.startswith("BB ") and b.startswith("BB ")):
        return MOUNTED                            # a part on its own board (leads go through it)
    if "Case" in (a, b) and ("Top Ral 7031 Body" in a + b):
        return "panel on the case"
    if "Case" in (a, b) and "EFIS PCB" in (a, b) and abs(dd_now[0] - 0.30) < 0.02:
        return "section board edge in the case lip (as printed)"
    return BY_DESIGN.get((a, b)) or BY_DESIGN.get((b, a)) or board_fit(a, b, "EFIS PCB")


def big(s):
    """a large detailed body (panel, case): measured on its mesh (clearance_lib.mesh_dist)"""
    bb = s.BoundBox
    return len(s.Faces) >= 300 and max(bb.XLength, bb.YLength) >= 40 and plate_faces(s) is None


def plate_faces(s):
    """A bare board (a flat solid over 40 mm wide, under 2.5 mm thick): its two big faces.
    distToShape on the whole drilled plate against a large printed body never ends (OCC,
    2026-11-15); the faces carry the outline and every hole edge, so the distance to them is
    the distance to the board except inside its thickness, where common() catches overlaps."""
    bb = s.BoundBox
    if s.ShapeType != "Solid" or max(bb.XLength, bb.YLength) < 40 or bb.ZLength > 2.5:
        return None
    fs = sorted(s.Faces, key=lambda f: -f.Area)[:2]
    return Part.makeCompound(fs)


def on(p, sh):
    return Part.Vertex(p).distToShape(sh)[0] < 1e-3


def dist(x, y):
    """distToShape, checked: both returned points must lie on their shapes (OCC sometimes
    returns 0 with a point 40 mm off the other shape). Otherwise the other way round,
    otherwise the smallest vertex / edge distance, flagged."""
    px, py = plate_faces(x), plate_faces(y)
    if px is not None or py is not None:
        a, b = (px, y) if px is not None else (x, py)
        return a.distToShape(b)[0], True
    for a, b in ((x, y), (y, x)):
        dd, pts, _ = a.distToShape(b)
        if pts and on(pts[0][0], a) and on(pts[0][1], b):
            return dd, True
    best = min(e.distToShape(y)[0] for e in x.Edges) if x.Edges else 99.0
    return best, False


w("EFIS %s, case %s, board %s" % (SIDE, os.path.basename(os.environ["CASE"]), os.path.basename(os.environ["BACK"])))
w("loaded in %.0f s: %d items (%d assembly), board pieces %s" % (time.time() - t0, len(items), sum(1 for v in items.values() if v[0] == "asm"),
  ", ".join("%s:%d" % (k, len(v)) for k, v in sorted(byref.items()))))
w("footprints with no 3D model in the STEP: %s" % (nomodel or "none"))
for k, (g, ps) in sorted(items.items()):
    bb = Part.makeCompound(ps).BoundBox
    if g == "new":
        w("  item %-40s X %7.1f..%7.1f Y %6.1f..%6.1f Z %6.1f..%6.1f" % (k, bb.XMin, bb.XMax, bb.YMin, bb.YMax, bb.ZMin, bb.ZMax))

# ---- DRY=1: list what is loaded and stop, before a long run (2026-11-15: a duplicate hub cost 40 min)
if os.environ.get("DRY"):
    keys = sorted(items)
    w("DRY RUN: %d items" % len(keys))
    for k in keys:
        g, ps = items[k]
        bb = Part.makeCompound(ps).BoundBox
        w("  %-4s %-36s %4d solids  X %7.1f..%7.1f Y %6.1f..%6.1f Z %6.1f..%6.1f" % (g, k, len(ps), bb.XMin, bb.XMax, bb.YMin, bb.YMax, bb.ZMin, bb.ZMax))
    boxes = {k: Part.makeCompound(items[k][1]).BoundBox for k in keys}
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            A, B = boxes[a], boxes[b]
            if all(abs(u - v) < 1.0 for u, v in ((A.XMin, B.XMin), (A.XMax, B.XMax), (A.YMin, B.YMin), (A.YMax, B.YMax), (A.ZMin, B.ZMin), (A.ZMax, B.ZMax))):
                w("  DUPLICATE? %s and %s have the same bounding box" % (a, b))
    n = sum(1 for i, a in enumerate(keys) for b in keys[i + 1:] if not (items[a][0] == "asm" and items[b][0] == "asm"))
    sp = sum(len(items[a][1]) * len(items[b][1]) for i, a in enumerate(keys) for b in keys[i + 1:]
             if not (items[a][0] == "asm" and items[b][0] == "asm"))
    w("item pairs to measure %d, solid pairs before the bounding-box filter %d" % (n, sp))
    OUT.close()
    raise SystemExit(0)

def measure(xs, ys):
    """distance (and whether it is verified) and overlap volume of two solids"""
    pl = xs if plate_faces(xs) is not None else (ys if plate_faces(ys) is not None else None)
    other = None if pl is None else (ys if pl is xs else xs)
    if pl is not None and not big(other):         # a board: the other only within NEAR of its slab
        sb = App.BoundBox(pl.BoundBox)
        sb.enlarge(NEAR)
        try:
            q = other.common(box(sb.XMin, sb.XMax, sb.YMin, sb.YMax, sb.ZMin, sb.ZMax)) if other.Solids else other
        except Exception:
            q = other
        if not q.Faces:
            return 99.0, True, 0.0
        dd, ok = dist(pl, q)
    elif big(xs) or big(ys):
        dd, ok = mesh_dist(xs, ys, NEAR), True
    else:
        dd, ok = dist(xs, ys)
    c = 0.0
    if xs.ShapeType == "Solid" and ys.ShapeType == "Solid":
        inside = False
        if dd > 0.05:
            small, large = (xs, ys) if xs.BoundBox.DiagonalLength < ys.BoundBox.DiagonalLength else (ys, xs)
            inside = large.BoundBox.isInside(small.Vertexes[0].Point) and large.isInside(small.Vertexes[0].Point, 1e-6, False)
        if dd <= 0.05 or inside:
            try:
                c = xs.common(ys).Volume
            except Exception:
                c = -1.0
    return dd, ok, c


REC = Record(os.path.join(R, "tools", "freecad", "clearance_cache", "EFIS_" + SIDE + ".json"))
names = sorted(items)
rows = []
npairs = 0
for i, a in enumerate(names):
    for b in names[i + 1:]:
        ga, pa = items[a]
        gb, pb = items[b]
        if ga == "asm" and gb == "asm":
            continue                              # the assembly's own fit is not changed here
        print("pair %s x %s  %.0f s" % (a, b, time.time() - t0), flush=True)   # progress, in the console log
        best, where, ov = 99.0, None, 0.0
        for xs in pa:
            fx = None
            for ys in pb:
                xb = App.BoundBox(xs.BoundBox)
                xb.enlarge(NEAR)
                if not xb.intersect(ys.BoundBox):
                    continue
                fx = fx or fingerprint(xs)
                fy = fingerprint(ys)
                r = REC.get(a, fx, b, fy)
                if r is None:
                    dd, ok, c = measure(xs, ys)
                    REC.put(a, fx, b, fy, dd, ok, c)
                else:
                    dd, ok, c = r
                npairs += 1
                if not ok:
                    w("    unverified distance %.3f between %s and %s" % (dd, a, b))
                if dd < best:
                    best, where = dd, (xs.BoundBox, ys.BoundBox)
                ov = -1 if c < 0 or ov < 0 else ov + c
        REC.save()
        if best < NEAR:
            rows.append((best, a, b, ov, where))
            w("    %-34s x %-34s %.2f" % (a, b, best))
REC.save(prune=True)
w("solid pairs %d: %d from the record, %d measured now, %.0f s" % (npairs, REC.hits, REC.miss, time.time() - t0))
w()
w("PAIRS UNDER %.0f mm (distance, overlap mm3):" % NEAR)
bad = 0
for dd, a, b, ov, (ba, bb) in sorted(rows):
    dd_now[0] = dd
    tag = by_design(a, b)
    fix = (ov > 0.01 and tag != MOUNTED) or ov < 0 or (dd < 1.0 and not tag)   # by design never overlaps (leads excepted)
    flag = "**FIX**" if fix else ("by design: " + tag if tag else "")
    bad += 1 if fix else 0
    w("  %5.2f  %8.2f  %-36s %-36s %s" % (dd, ov, a, b, flag))
    w("         at X %.1f..%.1f Y %.1f..%.1f Z %.1f..%.1f / X %.1f..%.1f Y %.1f..%.1f Z %.1f..%.1f" %
      (ba.XMin, ba.XMax, ba.YMin, ba.YMax, ba.ZMin, ba.ZMax, bb.XMin, bb.XMax, bb.YMin, bb.YMax, bb.ZMin, bb.ZMax))
w()
w("RESULT: %d pair(s) to fix" % bad)
w("DONE in %.0f s" % (time.time() - t0))
OUT.close()
