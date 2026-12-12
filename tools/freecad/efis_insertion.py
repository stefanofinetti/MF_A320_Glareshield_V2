"""Insertion check of the EFIS section board: can it reach the panel? (2026-12-12)

    "C:/Program Files/FreeCAD 26.3/bin/FreeCADCmd.exe" -c "exec(open('tools/freecad/efis_insertion.py').read())"

Run from the repository root. Writes efis_insertion_report.txt in TEMP (or EFIS_REPORT_DIR).

The static clearance check (efis_clearance.py) measures every part where it ends up. That is
not enough: on 2026-12-12 the OLED carrier, soldered to the section board, could not get past
the upper BARO stack bosses, although both sat clear of each other once in place.

The board goes on as docs/assembly.md, step 6, says: one rigid block (the section board with
everything soldered on it, the OLED carrier and its printed spacer), straight along Z from
behind, onto a panel that already has its Korry caps and the BARO ring and rotor. The pillars,
board screws, shaft, knob and stack boards come after, so they are not in the way.

The block is moved back by t (0 = drawn position, up to past every obstacle) in STEP steps
and its solids are intersected with the obstacles' at every step. Any volume over VOL_MIN is
a collision. Pairs that also overlap at t = 0 are parts fitted into each other by design
(a Korry cap over its switch, a lever in its hole): they are listed apart, and a pair whose
overlap grows as the block moves back is still flagged.
"""
import os
import FreeCAD as App

V = App.Vector
R = os.path.abspath(".")
STEP, VOL_MIN = 0.25, 0.01
MOVING = ("PCB", "OLEDCarrier", "OLEDSpacer")
OBSTACLE_BODIES = ("Top", "Transparent", "White", "KorryCase", "OLEDMask")
OBSTACLE_LINKS = ("Korry_", "BARO_Ring", "BARO_Rotor")
out = []


def solids(o):
    sh = o.Shape
    return [s for s in (sh.Solids or []) if s.Volume > 1e-6]


def xy_overlap(a, b):
    return a.XMin < b.XMax and b.XMin < a.XMax and a.YMin < b.YMax and b.YMin < a.YMax


for side in ("L", "R"):
    # EFIS_NAME lets the check run on another copy in 3D Files (its links are relative)
    doc = App.openDocument(os.path.join(R, "3D Files", os.environ.get("EFIS_NAME", "EFIS_%s.FCStd") % side), True)
    doc.recompute()
    mov = [(o.Label, s) for n in MOVING if doc.getObject(n) for o in [doc.getObject(n)] for s in solids(o)]
    obs = []
    for o in doc.Objects:
        if o.TypeId == "PartDesign::Body" and o.Name in OBSTACLE_BODIES or \
                o.TypeId == "App::Link" and o.Name.startswith(OBSTACLE_LINKS):
            obs += [(o.Label, s) for s in solids(o)]
    out.append("== EFIS_%s: %d moving solids (%s), %d obstacle solids" %
               (side, len(mov), ", ".join(n for n in MOVING if doc.getObject(n)), len(obs)))
    hits, fitted, pairs = {}, {}, 0
    for ml, ms in mov:
        mb = ms.BoundBox
        for ol, os_ in obs:
            ob = os_.BoundBox
            # the block only ever sits further back than drawn: it can meet what lies in front
            # of its back face, over the same XY
            if not xy_overlap(mb, ob):
                continue
            if ob.ZMin >= mb.ZMax:
                continue        # obstacle wholly in front of this solid's drawn position: never reached
            pairs += 1
            reach = mb.ZMax - ob.ZMin + STEP           # past this, the solid is wholly behind the obstacle
            v0 = ms.common(os_).Volume
            worst, at = 0.0, 0.0
            t = STEP
            while t <= reach:
                m = ms.copy()
                m.translate(V(0, 0, -t))
                v = m.common(os_).Volume
                if v > worst:
                    worst, at = v, t
                t += STEP
            key = (ml, ol)
            if v0 > VOL_MIN:
                fitted.setdefault(key, [0, 0, 0.0, 0.0])
                f = fitted[key]
                f[0] += 1; f[2] = max(f[2], v0)
                if worst > v0 + VOL_MIN:
                    f[1] += 1; f[3] = max(f[3], worst)
            elif worst > VOL_MIN:
                h = hits.setdefault(key, [0, 0.0, 0.0, None])
                h[0] += 1
                if worst > h[1]:
                    h[1], h[2], h[3] = worst, at, (ms.BoundBox, os_.BoundBox)
    out.append("  solid pairs swept: %d" % pairs)
    if hits:
        out.append("  COLLISIONS on the way in (block moved back by t):")
        for (ml, ol), (n, v, t, bbs) in sorted(hits.items(), key=lambda kv: -kv[1][1]):
            mb, ob = bbs
            out.append("    %-22s x %-28s %2d solid pair(s), worst %.2f mm3 at t %.2f;"
                       " moving x %.2f..%.2f y %.2f..%.2f, obstacle x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f"
                       % (ml, ol, n, v, t, mb.XMin, mb.XMax, mb.YMin, mb.YMax, ob.XMin, ob.XMax, ob.YMin, ob.YMax, ob.ZMin, ob.ZMax))
    else:
        out.append("  no collision on the way in")
    for (ml, ol), (n, grow, v0, vw) in sorted(fitted.items()):
        out.append("  fitted by design: %-22s x %-28s %2d pair(s), %.2f mm3 in place%s"
                   % (ml, ol, n, v0, (", GROWS to %.2f on the way in: CHECK" % vw) if grow else ""))
    App.closeDocument(doc.Name)

rep = os.path.join(os.environ.get("EFIS_REPORT_DIR", os.environ.get("TEMP", R)), "efis_insertion_report.txt")
open(rep, "w").write("\n".join(out))
print("\n".join(out))
print("report:", rep)
