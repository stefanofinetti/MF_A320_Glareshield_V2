"""Make Libraries/3dmodels/100SP3T1B4M2QE.step from E-Switch's 100SP3T1B2M2QE STEP.

    "C:/Program Files/FreeCAD 1.1/bin/FreeCAD.exe" tools/freecad/toggle_b4_step.py

E-Switch gives no STEP for the B4 bushing. B4 is the B2 plain bushing made shorter: the user
measured 6.9 mm from the body on their own B4 switch (2026-11-10), against 8.89 on the B2
model. The bushing keeps its top end and loses BUSH_CUT at the body, and the lever comes down
by the same amount. Runs in the GUI (it opens and closes by itself), as only ImportGui keeps
the STEP colours. Log in Renders/toggle_b4_step.log.
"""
import os
import traceback
import FreeCAD as App
import Part

REPO = r"D:/MobiFlight/MF_A320_Glareshield_V2"
SRC = os.path.join(REPO, "Libraries", "3dmodels", "100SP3T1B2M2QE.step")
OUT = os.path.join(REPO, "Libraries", "3dmodels", "100SP3T1B4M2QE.step")
BODY_TOP, B2_BUSH, B4_BUSH = 8.89, 8.89, 6.9
BUSH_CUT = B2_BUSH - B4_BUSH
LOG = os.path.join(REPO, "Renders", "toggle_b4_step.log")

os.makedirs(os.path.dirname(LOG), exist_ok=True)
log = open(LOG, "w")
try:
    import ImportGui
    doc = App.newDocument("toggle_b4")
    ImportGui.insert(SRC, doc.Name)
    down = App.Vector(0, 0, -BUSH_CUT)
    feats = [o for o in doc.Objects if o.TypeId == "Part::Feature" and not o.Shape.isNull()]
    for o in feats:
        bb = o.Shape.BoundBox
        if bb.ZMin >= BODY_TOP - 1e-3 and bb.ZMax < 20:          # the bushing
            sh = o.Shape.copy()
            sh.translate(down)
            keep = Part.makeBox(40, 40, 40, App.Vector(-20, -20, BODY_TOP))
            o.Shape = sh.common(keep)
            log.write("bushing %s: Z %.2f..%.2f -> %.2f..%.2f\n" % (o.Label, bb.ZMin, bb.ZMax, o.Shape.BoundBox.ZMin, o.Shape.BoundBox.ZMax))
        elif bb.ZMax > 20:                                        # the lever
            sh = o.Shape.copy()
            sh.translate(down)
            o.Shape = sh
            log.write("lever %s: Z %.2f..%.2f -> %.2f..%.2f\n" % (o.Label, bb.ZMin, bb.ZMax, o.Shape.BoundBox.ZMin, o.Shape.BoundBox.ZMax))
    doc.recompute()
    tops = [o for o in doc.Objects if not o.InList]
    ImportGui.export(tops, OUT)
    log.write("written %s\n" % OUT)
except Exception:
    log.write(traceback.format_exc())
log.close()
os._exit(0)
