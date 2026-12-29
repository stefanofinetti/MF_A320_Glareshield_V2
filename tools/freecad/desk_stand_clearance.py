"""Clearances of the desk stand (Desk_Stand.FCStd) against the three complete units, joined.

    set OUT=<report.txt> [set DRY=1: item list only] [set CASE_R=<the printed Case_EFIS_R>]
    "C:/Program Files/FreeCAD 26.3/bin/freecadcmd.exe" -c "exec(open('tools/freecad/desk_stand_clearance.py').read())"

Run from the repository root. Items: every link and body of FCU, EFIS_L and EFIS_R.FCStd at
their joined positions, the cases from their files, the two back joint plates, the SATA cables
in their channels, the plugs in the back openings (opening + 2 mm, 40 mm behind the wall), and
the stand with its 20 screws. Solids whose bounding boxes are more than NEAR apart are not
measured: their box gap is a lower bound. Then the assembly path: heads up onto the units,
frames and beams up into the heads, the shoes up onto the feet, the screwdriver under each unit screw.
"""
import math, os, re, sys
import FreeCAD as App
import Part
sys.path.insert(0, os.path.join(os.path.abspath("."), "tools", "pcbgen"))
import efis_back_layout as BL
V = App.Vector
NEAR = 3.0
out = open(os.environ["OUT"], "w", buffering=1)
w = lambda s="": out.write(s + "\n")
D = "3D Files/"


def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def moved(s, *v):
    s = s.copy()
    s.translate(V(*v))
    return s


def body(path):
    d = App.openDocument(path)
    s = [o for o in d.Objects if o.TypeId == "PartDesign::Body"][0].Shape.copy()
    App.closeDocument(d.Name)
    return s


UNITS = (("FCU", 0.0), ("EFIS_L", -206.5), ("EFIS_R", 206.5))
unit = {}
for n, dx in UNITS:
    d = App.openDocument(D + n + ".FCStd")
    for o in d.Objects:
        # every link or body, where it stands in the document (links inside linked parts come with them)
        if o.TypeId not in ("App::Link", "PartDesign::Body") or o.Label == "Case":
            continue
        s = Part.getShape(o)
        g = o.getParentGeoFeatureGroup()
        while g is not None:
            s = s.copy(); s.Placement = g.Placement.multiply(s.Placement)
            g = g.getParentGeoFeatureGroup()
        if not s.isNull() and s.BoundBox.isValid():
            unit["%s %s" % (n, o.Label)] = moved(s, dx, 0, 0)
    App.closeDocument(d.Name)
unit["FCU Case"] = body(D + "Case_FCU.FCStd")
unit["EFIS_L Case"] = moved(body(D + "Case_EFIS_L.FCStd"), -206.5, 0, 0)
unit["EFIS_R Case"] = moved(body(D + "Case_EFIS_R.FCStd"), 206.5, 0, 0)
if os.environ.get("CASE_R"):
    unit["EFIS_R Case as printed"] = moved(body(os.environ["CASE_R"]), 206.5, 0, 0)
pl = body(D + "Joint_Plate.FCStd")
for s in (-1, 1):
    unit["Back joint plate %+d" % s] = moved(pl, s * 130.0, 20.0, -69.0 - pl.BoundBox.ZMin)
    # the flat cable: 5.1 wide, 2 to 3.5 above the floor's outer face (measured 2026-11-01)
    unit["SATA cable %+d" % s] = box(min(s * 50, s * 220), max(s * 50, s * 220), -43.5, -42.0, -54.55, -49.45)
src = open("tools/freecad/case_fcu_hub.py", encoding="utf-8").read()
m = re.search(r"^OPENINGS = \{.*?^\}", src, re.S | re.M)
ns = {"BOARD_TOP": -29.0}
for k in re.findall(r"[A-Z][A-Z_]+", m.group(0)[10:]):
    v = re.search(r"^%s\s*=\s*([-\d.]+)" % k, src, re.M)
    if v:
        ns.setdefault(k, float(v.group(1)))
exec(m.group(0), ns)
for k, (x0, x1, y0, y1) in ns["OPENINGS"].items():
    unit["FCU back plug " + k] = box(x0 - 2, x1 + 2, y0 - 2, y1 + 2, -109, -69)
for side, dx in (("L", -206.5), ("R", 206.5)):
    u = BL.UNIT[side]
    unit["EFIS_%s back plug jack" % side] = box(dx + u["jack"] - 5.1, dx + u["jack"] + 9.4, -31.5, -15.5, -109, -69)
    unit["EFIS_%s back plug USB-B" % side] = box(dx + u["usb_b"] - 8.5, dx + u["usb_b"] + 8.5, -31.5, -15.6, -109, -69)

stand = {}
d = App.openDocument(os.path.join(os.environ.get("DESK_STAND_DIR", D), "Desk_Stand.FCStd"))
for o in d.Objects:
    if o.TypeId == "PartDesign::Body":
        stand[o.Label] = o.Shape.copy()
App.closeDocument(d.Name)
stand["Head_L"] = stand.pop("Head")
stand["Head_R"] = moved(stand["Head_L"], 260, 0, 0)


def screw(p, dr):
    """M3 x 16 cylinder head: p under the head, dr the way the thread goes."""
    dr = V(*dr)
    return Part.makeCylinder(1.5, 16, V(*p), dr).fuse(Part.makeCylinder(2.75, 3, V(*p), dr * -1))


scr = {}
for s in (-1, 1):
    t = "LR"[s > 0]
    for q in (-1, 1):
        scr["unit screw %s%+d" % (t, q)] = screw((s * 130 + q * 7.5, -53.5, -31), (0, 1, 0))
        for z in (-28.0, -56.0):
            scr["frame screw %s%+d Z%.0f" % (t, q, z)] = screw((s * 130 + q * 18.2, -67.5, z), (-q, 0, 0))
    a = math.atan2(93.5, 115.0)
    cz = -41.0 + (-112.0 + 57.5) * 115 / 93.5 - 14
    for q in (-1, 1):
        scr["high beam screw %s%+d" % (t, q)] = screw((s * 132.5, -112 - q * 12 * math.sin(a), cz - q * 12 * math.cos(a)), (-s, 0, 0))
        scr["low beam screw %s%+d" % (t, q)] = screw((s * 132.5, -157, -165 - q * 8), (-s, 0, 0))

w("ITEMS, units:")
for k, s in unit.items():
    b = s.BoundBox
    w("  %-34s solids %3d  X %.1f..%.1f Y %.1f..%.1f Z %.1f..%.1f" % (k, len(s.Solids), b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax))
w("ITEMS, stand: " + ", ".join(stand))
w("ITEMS, screws: " + ", ".join(scr))
if os.environ.get("DRY"):
    out.close(); os._exit(0)


def bgap(a, b):
    g = [max(0, a.XMin - b.XMax, b.XMin - a.XMax), max(0, a.YMin - b.YMax, b.YMin - a.YMax), max(0, a.ZMin - b.ZMax, b.ZMin - a.ZMax)]
    return math.sqrt(sum(x * x for x in g))


def boxes(name, s):
    """The boxes a part fills: a head is an L with a tongue, its own bounding box holds the case."""
    b = s.BoundBox
    if not name.startswith("Head"):
        return [b]
    c, y = (b.XMin + b.XMax) / 2, b.YMin            # y: cheeks' underside, -77.5 in place
    B = App.BoundBox
    return [B(b.XMin, y + 20, b.ZMin, b.XMax, y + 32, b.ZMax), B(b.XMin, y + 32, b.ZMin, b.XMax, y + 40, b.ZMin + 3.7),
            B(c - 12, y + 32, -37, c + 12, y + 34.8, -25), B(c - 18.2, y, b.ZMin, c + 18.2, y + 20, -18)]


SIMPLE = ("Case", "cable", "plug", "plate")         # measured exactly; the rest is inside the cases


def gap(na, a, b):
    return min(bgap(x, b.BoundBox) for x in boxes(na, a))


def pair(na, a, nb, b):
    """(distance, overlap, exact?) over the solids of b near a. What sits inside the cases is
    only bounded from below by its box, and measured only if that bound is under 0.5."""
    best, ov, exact = 1e9, 0.0, True
    for s in b.Solids:
        g = gap(na, a, s)
        if g > NEAR or (g >= 0.5 and not any(k in nb for k in SIMPLE) and nb in unit):
            if g < best:
                best, exact = g, False
            continue
        dd = a.distToShape(s)[0]
        if dd < best:
            best, exact = dd, True
        if dd < 0.01:
            ov += a.common(s).Volume
    return best, ov, exact


w("\nSTAND AND SCREWS AGAINST THE UNITS (distance, overlap mm3), pairs under %.0f mm; >= is a lower bound" % NEAR)
far = {}
for group in (stand, scr):
    for na, a in group.items():
        for nb, b in unit.items():
            dd, ov, ex = pair(na, a, nb, b)
            if dd > NEAR:
                far[nb] = min(far.get(nb, 1e9), dd)
            else:
                w("  %-22s %-34s %s%6.2f  %8.3f" % (na, nb, "  " if ex else ">=", dd, ov))
w("\nSTAND AGAINST ITSELF")
allst = dict(stand); allst.update(scr)
names = list(allst)
for i, na in enumerate(names):
    for nb in names[i + 1:]:
        if min(gap(na, allst[na], allst[nb]), gap(nb, allst[nb], allst[na])) > NEAR:
            continue
        dd, ov, ex = pair(na, allst[na], nb, allst[nb])
        if dd < NEAR:
            w("  %-22s %-22s %6.2f  %8.3f" % (na, nb, dd, ov))
w("\nASSEMBLY PATH, overlap mm3 at each step")
solids = [(k, x) for k, s in unit.items() for x in s.Solids if x.BoundBox.YMin < -37]
for k in (20, 10, 5, 3, 2, 1, 0.5, 0):
    tot = 0.0
    for h in ("Head_L", "Head_R"):
        m_ = moved(stand[h], 0, -k, 0)
        tot += sum(m_.common(x).Volume for _, x in solids if gap(h, m_, x) < 0.01)
    w("  heads %4.1f below: %.3f" % (k, tot))
for k in (30, 20, 10, 5, 0):
    tot = 0.0
    for p in ("Frame_L", "Frame_R", "Beam_High", "Beam_Low"):
        m_ = moved(stand[p], 0, -k, 0)
        for s in [stand["Head_L"], stand["Head_R"]] + [x for n_, x in scr.items() if n_.startswith("unit")] + [x for _, x in solids]:
            if bgap(m_.BoundBox, s.BoundBox) < 0.01:
                tot += m_.common(s).Volume
    w("  frames and beams %4.1f below: %.3f" % (k, tot))
for k in (10, 5, 3, 1, 0):
    tot = 0.0
    for n_ in ("Shoe_L", "Shoe_R"):
        m_ = moved(stand[n_], 0, -k, 0)
        tot += sum(m_.common(x).Volume for p_, x in list(stand.items()) + list(scr.items()) if p_[:4] != "Shoe")
    w("  shoes %4.1f below: %.3f" % (k, tot))
for s in (-1, 1):
    for q in (-1, 1):
        c = Part.makeCylinder(2.5, 100, V(s * 130 + q * 7.5, -56.6, -31), V(0, -1, 0))
        h = stand["Head_L" if s < 0 else "Head_R"]
        w("  screwdriver dia 5 under unit screw %+d%+d: %.2f from the head, overlap %.3f" % (s, q, c.distToShape(h)[0], c.common(h).Volume))
w("\nNOT NEAR (box gap, lower bound): " + ", ".join("%s %.0f" % (k, v) for k, v in sorted(far.items(), key=lambda t: t[1])[:20]))
w("DONE")
out.close()
os._exit(0)
