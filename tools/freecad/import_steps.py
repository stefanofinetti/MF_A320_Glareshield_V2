"""Import the KiCad STEPs of the EFIS boards into the .FCStd files the assemblies link.

    "C:/Program Files/FreeCAD 1.1/bin/FreeCAD.exe" tools/freecad/import_steps.py

Runs in the FreeCAD GUI (it opens, imports and closes by itself): only ImportGui keeps the
STEP colours, FreeCADCmd loses them. Each file gets one App::Part "Part" holding the
imported board, as the user's EFIS_L_PCB.FCStd and FCU_PCB.FCStd, so the links point at
"Part" and survive a re-import. Run it again after a board's STEP is re-exported.
"""
import os
import traceback
import FreeCAD as App
import Part

REPO = r"D:/MobiFlight/MF_A320_Glareshield_V2"
D3 = os.path.join(REPO, "3D Files")
JOBS = [  # (step, output, label of the container)
    (os.path.join(REPO, "EFIS_Left", "EFIS_Left.step"), os.path.join(D3, "EFIS_L_PCB.FCStd"), "EFIS PCB"),
    (os.path.join(REPO, "EFIS_Right", "EFIS_Right.step"), os.path.join(D3, "EFIS_R_PCB.FCStd"), "EFIS PCB"),
    (os.path.join(D3, "OLED_Carrier_1.step"), os.path.join(D3, "OLED_Carrier_1.FCStd"), "EFIS OLED Carrier"),
]
LOG = os.path.join(REPO, "Renders", "import_steps.log")       # Renders/ is not committed

os.makedirs(os.path.dirname(LOG), exist_ok=True)
log = open(LOG, "w")
try:
    import ImportGui
    for step, out, label in JOBS:
        if os.path.exists(out) and not os.environ.get("REIMPORT"):
            log.write("%s exists, kept (REIMPORT=1 to replace it)\n" % os.path.basename(out))
            continue
        name = os.path.splitext(os.path.basename(out))[0]
        doc = App.newDocument(name)
        ImportGui.insert(step, doc.Name)
        tops = [o for o in doc.Objects if not o.InList]
        box = doc.addObject("App::Part", "Part")
        box.Label = label
        for o in tops:
            box.addObject(o)
        doc.recompute()
        doc.saveAs(out)
        log.write("%s: %d objects, BB %s\n" % (os.path.basename(out), len(doc.Objects), Part.getShape(box).BoundBox))
        # no closeDocument: in the GUI it asks whether to save (the view providers change after
        # the save) and the run waits for a click; os._exit below drops the open documents
except Exception:
    log.write(traceback.format_exc())
log.close()
os._exit(0)
