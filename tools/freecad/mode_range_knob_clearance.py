"""MODE / RANGE knobs against both complete EFIS units (2026-12-16). Reads only.

    "C:/Program Files/FreeCAD 26.3/bin/freecadcmd.exe" -c "exec(open('tools/freecad/mode_range_knob_clearance.py').read())"

Env OUT: report file. The knob sits 0.5 in front of the face, turned to each panel position
(MODE 180 ... 0 deg, RANGE 180 ... -45, every 45). The knob is wholly in front of the face, so
it is measured against everything of the assembly that comes within NEAR of its swept cylinder,
the panel and the rotary. The cylinder, run 40 mm forward, is also the way it goes on.
"""
import math, os
import FreeCAD as App, Part
V = App.Vector
R = os.path.abspath(".")
GAP, NEAR = 0.5, 12.0
out = open(os.environ["OUT"], "w", encoding="utf-8")
def w(*a):
    print(*a, flush=True); print(*a, file=out, flush=True)
k = App.openDocument(os.path.join(R, "3D Files", "MODE_RANGE_KNOB.FCStd"), True)
KNOB = [k.getObject(n).Shape.copy() for n in ("ADIRS_Knob", "ADIRS_IndexBlackL", "ADIRS_IndexWhite", "ADIRS_IndexBlackR")]
RMAX = max(math.hypot(p.x, p.y) for s in KNOB for p in s.tessellate(0.02)[0])
ZTOP = max(s.BoundBox.ZMax for s in KNOB) + GAP
w("knob: r max %.2f, top %.2f in front of the face" % (RMAX, ZTOP))
for side in ("L", "R"):
    sg = 1 if side == "L" else -1
    ax = {"MODE": (sg * 2.40, -5.90), "RANGE": (sg * 51.95, -5.80)}
    d = App.openDocument(os.path.join(R, "3D Files", "EFIS_%s.FCStd" % side), True)
    items = {}
    for o in d.Objects:
        if o.TypeId == "App::Link" or (o.TypeId in ("PartDesign::Body", "App::Part") and o.getParentGeoFeatureGroup() is None):
            if o.Name in ("MODE_Knob", "RANGE_Knob"):
                continue                       # the knobs themselves, placed below at every position
            s = Part.getShape(o)
            if not s.isNull():
                items[o.Label] = s.Solids
    w("\nEFIS %s, %d items: %s" % (side, len(items), ", ".join(sorted(items))))
    white = [s for n, ss in items.items() if "White" in n for s in ss]
    for name, (x, y) in ax.items():
        angs = [180 - 45 * i for i in range(5 if name == "MODE" else 6)]
        def at(a):
            c = [s.copy() for s in KNOB]
            for s in c:
                s.rotate(V(), V(0, 0, 1), a - 90); s.translate(V(x, y, GAP))
            return c
        pos = {a: at(a) for a in angs}
        sweep = Part.makeCylinder(RMAX, ZTOP - GAP + 40, V(x, y, GAP))
        w(" %s at X %.2f Y %.2f" % (name, x, y))
        # its own rotary
        rot = {"bushing": Part.makeCylinder(4.35, 6.5, V(x, y, -3.09)), "shaft": Part.makeCylinder(3.0, 15.0, V(x, y, -3.09))}
        for n, s in rot.items():
            w("   own %-28s gap %.2f  overlap %.3f" % (n, pos[180][0].distToShape(s)[0], pos[180][0].common(s).Volume))
        # panel: flat face at 0
        rows = []
        sb = App.BoundBox(sweep.BoundBox); sb.enlarge(NEAR)
        for n, ss in items.items():
            best, ov = 99.0, 0.0
            for s in ss:
                b = s.BoundBox
                if not sb.intersect(b) or b.ZMax < -NEAR:
                    continue
                if max(b.XLength, b.YLength) > 60 or "White" in n:      # panel bodies: all behind the face
                    best = min(best, GAP - b.ZMax); continue
                best = min(best, sweep.distToShape(s)[0])
                if best < 0.01:
                    ov += sweep.common(s).Volume
            if best < NEAR:
                rows.append((best, n, ov))
        for g, n, ov in sorted(rows):
            w("   sweep to %-28s %.2f  overlap %.2f" % (n, g, ov))
        # legends and scale covered, seen from the front, by the knob at each position
        for a in angs:
            hid = []
            prism = [Part.Face(sorted(s.slice(V(0, 0, 1), GAP + h), key=lambda q: -q.BoundBox.DiagonalLength)[0]).extrude(V(0, 0, -(h + 12)))
                     for s in pos[a][:1] for h in (1.25, 3.2)]
            for s in white:
                if sb.intersect(App.BoundBox(s.BoundBox.XMin, s.BoundBox.YMin, 0, s.BoundBox.XMax, s.BoundBox.YMax, 1)):
                    v = max(p.common(s).Volume for p in prism)
                    if v > 1e-3:
                        c = s.BoundBox.Center
                        hid.append("%.0f%% of the part at r %.1f, %.0f deg" % (100 * v / s.Volume, math.hypot(c.x - x, c.y - y), math.degrees(math.atan2(c.y - y, c.x - x))))
            w("   pointer %4d deg: hides %s" % (a, "; ".join(hid) or "nothing"))
    dd = math.hypot(ax["MODE"][0] - ax["RANGE"][0], ax["MODE"][1] - ax["RANGE"][1]) - 2 * RMAX
    w(" MODE knob to RANGE knob, any position: %.2f" % dd)
    App.closeDocument(d.Name)
w("DONE"); out.close()
