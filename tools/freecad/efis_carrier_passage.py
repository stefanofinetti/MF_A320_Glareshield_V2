"""Add the carrier passage to the EFIS panels already drawn (2026-12-12).

    "C:/Program Files/FreeCAD 26.3/bin/FreeCADCmd.exe" -c "exec(open('tools/freecad/efis_carrier_passage.py').read())"

Run from the repository root. The OLED carrier is soldered to the EFIS section board and the
two go onto the panel together, straight along Z from behind. The carrier's lower edge
(y +2.85) then sweeps over the two upper BARO stack bosses (Ø6 at y +0.8, -8 ... -13, up to
y +3.8), so the board could not reach the panel. This puts the CarrierPassage pocket of
efis_panel.py (carrier_passage) at the end of the Transparent body of EFIS_L.FCStd and
EFIS_R.FCStd. Every other feature is left alone, and so are the GUI settings (keep_gui).
efis_panel.py draws the same pocket when it rebuilds the panels, so this is only for the
files as they are. Running it twice changes nothing: a body that already has the pocket is
skipped.
"""
import os
import sys
import FreeCAD as App

REPO = os.path.abspath(".")
sys.path.insert(0, os.path.join(REPO, "tools", "freecad"))
os.environ["EFIS_LEGENDS_ONLY"] = "1"        # importing efis_panel must not rebuild the panels
os.environ.setdefault("EFIS_REPORT_DIR", os.environ.get("TEMP", REPO))
import efis_panel as ep
import keep_gui

for side in ("L", "R"):
    path = ep.OUT[side]
    s = 1 if side == "L" else -1
    lay = ep.layout(side)
    qx, qy = lay["qnh"]
    gcx, gcy = qx, qy + ep.GLASS_DY
    g_x0, g_x1 = gcx - ep.GLASS[0] / 2 - 1.75, gcx + ep.GLASS[0] / 2 + 1.75
    if s > 0:
        g_x1 = min(g_x1, lay["divider"] - 0.75 - 0.3)
    else:
        g_x0 = max(g_x0, lay["divider"] + 0.75 + 0.3)
    gb = gcy - ep.GLASS[1] / 2 - ep.BOSS_FILL_CLR
    bx, by = lay["baro"]
    bosses = list(lay["pcb"]) + [(bx + dx, by + dy) for dx in (-ep.STACK, ep.STACK) for dy in (-ep.STACK, ep.STACK)]

    gui = keep_gui.take(path)
    doc = App.openDocument(path)
    tr = [b for b in doc.Objects if b.TypeId == "PartDesign::Body" and b.Name.startswith("Transparent")][0]
    if any(f.Name.startswith("CarrierPassage") for f in tr.Group):
        print("EFIS_%s: already has the carrier passage, left as it is" % side)
        App.closeDocument(doc.Name)
        continue
    car = doc.getObject("OLEDCarrier").Shape.BoundBox
    v0 = tr.Shape.Volume
    pk = ep.carrier_passage(tr, bosses, gb, g_x0, g_x1, s)
    doc.recompute()
    sh = tr.Shape
    print("EFIS_%s: carrier y %.2f, flat at y %.2f, %d mm3 removed, %d solid(s), valid %s, tip %s"
          % (side, car.YMin, gb, round(v0 - sh.Volume), len(sh.Solids), sh.isValid(), tr.Tip.Name))
    for f in tr.Group:
        if f.isDerivedFrom("App::Origin") or f.isDerivedFrom("App::DatumElement"):
            continue
        f.Visibility = f is tr.Tip
    tips = {b.Name: (b.Tip.Name, [f.Name for f in b.Group if f.TypeId.startswith("PartDesign::")])
            for b in doc.Objects if b.TypeId == "PartDesign::Body" and b.Tip}
    doc.save()
    App.closeDocument(doc.Name)
    print("  GUI settings kept:", keep_gui.put(path, gui), "view providers; tips shown:", keep_gui.show_tips(path, tips))
