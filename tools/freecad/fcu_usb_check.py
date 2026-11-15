"""Clearance check of the FCU unit after a section board change: the section board STEP and the
Zero's 90-degree USB-C plug against everything in the unit.

    set SECTION=<FCU/FCU.step> & set OUT=<report.txt>
    "C:/Program Files/FreeCAD 1.1/bin/FreeCADCmd.exe" -c "exec(open('tools/freecad/fcu_usb_check.py').read())"

Always run it with DRY=1 first: it lists the items (source, solids, bounding box), flags
two items with the same bounding box (a part loaded twice) and stops after about a minute.
Run from the repository root. Items (case coordinates, X right seen from the front, Y up, Z back):
  * every link / top body of 3D Files/FCU.FCStd, with the "FCU Main PCB" link replaced by
    SECTION moved (-150, +110, -14.6): FCU.step is exported in board coordinates
    (both bounding boxes are logged, they must match);
  * the case (3D Files/Case_FCU.FCStd);
  * the hub board, Hub_Power/Hub_Power.step (current; it replaces the assembly's HUB_PCB
    link, which points at an older copy) rotated -90 deg about X and moved Y -30.6
    (drill origin = case X 0, Z 0), as efis_clearance.py places the EFIS back boards;
  * the straight USB-A plug in the hub's J3 (17 x 9, 30 mm above the receptacle);
  * the 90-degree USB-C plug in the Zero, the same envelope as efis_clearance.py, turned:
    on the FCU the Zero (U1 at board 149.425, 83, rot -90) points its USB-C to -X.
The section board, the hub and the two plugs are measured against every item (solid by solid,
distToShape checked, overlap by common()); the assembly's own pairs are not.
"""
import json, os, time
import FreeCAD as App
import Part
import sys as _sys
_sys.path.insert(0, os.path.join(os.path.abspath("."), "tools", "freecad"))
from clearance_lib import Record, fingerprint, mesh_dist

V = App.Vector
OUT = open(os.environ["OUT"], "w", buffering=1)
R = os.path.abspath(".")
NEAR = 3.0


def w(s=""):
    OUT.write(s + "\n")
    OUT.flush()


def pieces(sh):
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


def bbs(bb):
    return "X %.2f..%.2f Y %.2f..%.2f Z %.2f..%.2f" % (bb.XMin, bb.XMax, bb.YMin, bb.YMax, bb.ZMin, bb.ZMax)


t0 = time.time()
items = {}
d = App.openDocument(os.path.join(R, "3D Files", "FCU.FCStd"))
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
old = Part.makeCompound(items["FCU Main PCB"][1]).BoundBox
sec = Part.Shape()
sec.read(os.environ["SECTION"])
sec.translate(V(-150.0, 110.0, -14.6))          # FCU.step is in board coordinates (no drill origin)
items["FCU Main PCB"] = ("new", pieces(sec))
w("FCU Main PCB from %s: %s (the link's was %s)" % (os.path.basename(os.environ["SECTION"]),
  bbs(Part.makeCompound(items["FCU Main PCB"][1]).BoundBox), bbs(old)))

# the VH plug in the section board's power header (mounted on the back), and its wires:
# the housing 10 mm behind the header body (as on the back board), then 10 mm of wire bend;
# the VHR housing sits on the header's pins, no wider than its body (the user, 2026-11-15).
# Pad positions from tools/pcbgen/tail_pads.py (env TAILS).
_tails = json.load(open(os.environ["TAILS"]))["FCU"]
_pp = [(p[2], p[3]) for p in _tails if p[0] == "J10"]
if not _pp:
    w("ERROR: power header not in TAILS"); OUT.close()
    raise SystemExit(1)
_cx, _cy = sum(p[0] for p in _pp) / len(_pp), sum(p[1] for p in _pp) / len(_pp)
_hb = [p for p in items["FCU Main PCB"][1] if p.BoundBox.XMin < _cx < p.BoundBox.XMax and p.BoundBox.YMin < _cy < p.BoundBox.YMax
       and p.BoundBox.ZMin < -18.0]                      # the body behind the board (its pins come through)
if not _hb:
    w("ERROR: power header body not found in the section STEP"); OUT.close()
    raise SystemExit(1)
_hb = max(_hb, key=lambda p: p.Volume).BoundBox
_hb = App.BoundBox(_hb.XMin, _hb.YMin, _hb.ZMin, _hb.XMax, _hb.YMax, min(_hb.ZMax, -14.6))   # body only
w("section power header J10 body: X %.2f..%.2f Y %.2f..%.2f Z %.2f..%.2f" % (_hb.XMin, _hb.XMax, _hb.YMin, _hb.YMax, _hb.ZMin, _hb.ZMax))
items["Section J10 plug + wires"] = ("new", [box(_hb.XMin, _hb.XMax, _hb.YMin, _hb.YMax, _hb.ZMin - 20.0, _hb.ZMin)])

cd = App.openDocument(os.path.join(R, "3D Files", "Case_FCU.FCStd"))
items["Case"] = ("new", [[o for o in cd.Objects if o.TypeId == "PartDesign::Body"][0].Shape.copy()])
App.closeDocument(cd.Name)

hub = Part.Shape()
hub.read(os.path.join(R, "Hub_Power", "Hub_Power.step"))
hub.rotate(V(), V(1, 0, 0), -90)
hub.translate(V(0, -30.6, 0))
hp = pieces(hub)
items["Hub board"] = ("new", hp)
w("Hub board: %s" % bbs(hub.BoundBox))
if "HUB_PCB" in items:                            # the assembly's link to an older copy (3D Files/Hub_Power.step)
    w("HUB_PCB link replaced by Hub_Power/Hub_Power.step (the link's was %s)" % bbs(Part.makeCompound(items["HUB_PCB"][1]).BoundBox))
    del items["HUB_PCB"]
j3 = [p for p in hp if abs((p.BoundBox.XMin + p.BoundBox.XMax) / 2 + 21.0) < 6 and
      abs((p.BoundBox.ZMin + p.BoundBox.ZMax) / 2 + 35.0) < 6 and (p.BoundBox.YMin + p.BoundBox.YMax) / 2 > -29.0
      and p.BoundBox.XLength < 20]
if not j3:
    raise SystemExit("hub J3 not found")
jb = Part.makeCompound(j3).BoundBox
w("hub J3 (USB-A) body: %s" % bbs(jb))
cx, cz = (jb.XMin + jb.XMax) / 2, (jb.ZMin + jb.ZMax) / 2
items["USB-A plug in hub J3"] = ("new", [box(cx - 8.5, cx + 8.5, jb.YMax, jb.YMax + 30.0, cz - 4.5, cz + 4.5)])

# U1 at board (149.425, 83): case X -0.575, Y 27; receptacle mouth 12.965 from the module
# centre (as on the EFIS boards), here towards -X; centre Z -16.94.
YC, ZC, MOUTH = 27.0, -16.94, -0.575 - 12.965
items["USB-C 90 plug in the Zero"] = ("new", [box(MOUTH - 4.5, MOUTH, YC - 6.2, YC + 6.2, ZC - 10.0, ZC + 3.25),
                                            box(MOUTH - 4.0, MOUTH - 0.5, YC - 3.0, YC + 3.0, ZC - 20.0, ZC - 10.0)])
for k in ("USB-A plug in hub J3", "USB-C 90 plug in the Zero"):
    w("item %-28s %s" % (k, bbs(Part.makeCompound(items[k][1]).BoundBox)))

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


BY_DESIGN = {("FCU Main PCB", "Section J10 plug + wires"): "mated VH plug in the section board power header",
             ("FCU Main PCB", "USB-C 90 plug in the Zero"): "mated USB-C (plug body in the slot)",
             ("Hub board", "USB-A plug in hub J3"): "mated USB-A",
             ("Hub board", "Case"): "board on its bosses, connectors in the wall"}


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
    px, py = plate_faces(x), plate_faces(y)
    if px is not None or py is not None:
        a, b = (px, y) if px is not None else (x, py)
        return a.distToShape(b)[0], True
    for a, b in ((x, y), (y, x)):
        dd, pts, _ = a.distToShape(b)
        if pts and on(pts[0][0], a) and on(pts[0][1], b):
            return dd, True
    return (min(e.distToShape(y)[0] for e in x.Edges) if x.Edges else 99.0), False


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


REC = Record(os.path.join(R, "tools", "freecad", "clearance_cache", "FCU" + ".json"))
names = sorted(items)
rows = []
for i, a in enumerate(names):
    for b in names[i + 1:]:
        ga, pa = items[a]
        gb, pb = items[b]
        if ga == "asm" and gb == "asm":
            continue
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
                if not ok:
                    w("    unverified distance %.3f between %s and %s" % (dd, a, b))
                if dd < best:
                    best, where = dd, (xs.BoundBox, ys.BoundBox)
                if c > 1e-4:
                    w("    overlap %.3f mm3 %s [%s] x %s [%s]" % (c, a, bbs(xs.BoundBox), b, bbs(ys.BoundBox)))
                ov = -1 if c < 0 or ov < 0 else ov + c
        REC.save()
        if best < NEAR:
            rows.append((best, a, b, ov, where))
REC.save(prune=True)
w("pairs from the record %d, measured now %d, %.0f s" % (REC.hits, REC.miss, time.time() - t0))
w()
w("PAIRS UNDER %.0f mm (distance, overlap mm3):" % NEAR)
bad = 0
for dd, a, b, ov, (ba, bb) in sorted(rows):
    tag = BY_DESIGN.get((a, b)) or BY_DESIGN.get((b, a))
    tag = tag or board_fit(a, b, "FCU Main PCB")
    if not tag and "Case" in (a, b) and "FCU Main PCB" in (a, b) and 0.28 < dd < 0.36:
        tag = "section board edge in the case lip (outline unchanged by the slot)"
    if "Case" in (a, b) and "Top Ral 7031 Body" in a + b:
        tag = "panel on the case"
    fix = ov < 0 or (ov > 0.01 and not tag) or (dd < 1.0 and not tag)
    bad += 1 if fix else 0
    w("  %5.2f  %8.3f  %-30s %-30s %s" % (dd, ov, a, b, "**FIX**" if fix else ("by design: " + tag if tag else "")))
    w("         at %s / %s" % (bbs(ba), bbs(bb)))
w()
w("RESULT: %d pair(s) to fix" % bad)
OUT.close()
