"""Link the case and the back board into the EFIS assemblies, as FCU.FCStd links Case_FCU and
the hub (2026-11-15).

    "C:/Program Files/FreeCAD 1.1/bin/FreeCADCmd.exe" -c "exec(open('tools/freecad/efis_link_case.py').read())"

Run from the repository root, with 3D Files/EFIS_Back_L.FCStd and EFIS_Back_R.FCStd made by
import_steps.py. In EFIS_L.FCStd / EFIS_R.FCStd:
* "Case" -> Case_EFIS_<side>.FCStd, its PartDesign Body, no placement (the case is drawn in
  the panel's coordinates), as FCU.FCStd's "Case";
* "BackBoard" -> EFIS_Back_<side>.FCStd#Part, turned -90 deg about X and moved Y -30.6 (drill
  origin = case X 0, Z 0), as FCU.FCStd's "HUB_PCB" and as efis_clearance.py places the STEP.
Rerunnable: existing links of those names are replaced. The user's colours and visibility
are kept (keep_gui.py).
"""
import os
import sys
import FreeCAD as App

R = os.path.abspath(".")
D3 = os.path.join(R, "3D Files")
sys.path.insert(0, os.path.join(R, "tools", "freecad"))
import keep_gui

for side in ("L", "R"):
    out = os.path.join(D3, "EFIS_%s.FCStd" % side)
    gui = keep_gui.take(out)
    d = App.openDocument(out)
    case = App.openDocument(os.path.join(D3, "Case_EFIS_%s.FCStd" % side))
    back = App.openDocument(os.path.join(D3, "EFIS_Back_%s.FCStd" % side))
    body = [o for o in case.Objects if o.TypeId == "PartDesign::Body"][0]
    part = back.getObject("Part")
    for name in ("Case", "BackBoard"):
        old = d.getObject(name)
        if old is not None:
            d.removeObject(name)
    lc = d.addObject("App::Link", "Case")
    lc.LinkedObject = body
    lc.Label = "Case"
    lb = d.addObject("App::Link", "BackBoard")
    lb.LinkedObject = part
    lb.Label = "EFIS Back %s" % side
    lb.Placement = App.Placement(App.Vector(0, -30.6, 0), App.Rotation(App.Vector(1, 0, 0), -90))
    d.recompute()
    print("EFIS_%s: Case %s, BackBoard %s" % (side, lc.Shape.BoundBox, lb.Shape.BoundBox))
    d.save()
    for x in (d, case, back):
        App.closeDocument(x.Name)
    print("GUI settings kept:", keep_gui.put(out, gui), "view providers")
