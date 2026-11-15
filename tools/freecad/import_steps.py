"""Import the KiCad STEPs of the EFIS boards into the .FCStd files the assemblies link.

    "C:/Program Files/FreeCAD 1.1/bin/FreeCAD.exe" tools/freecad/import_steps.py

ONLY=EFIS_L_PCB,EFIS_R_PCB limits it to those files; REIMPORT=1 replaces existing ones, keeping
the user's colours and visibility (keep_gui.py).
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
    # the EFIS back boards (drill origin = case X 0, Z 0): EFIS_L/R.FCStd link "Part" as FCU.FCStd links the hub
    (os.path.join(REPO, "EFIS_Back_L", "EFIS_Back_L.step"), os.path.join(D3, "EFIS_Back_L.FCStd"), "EFIS Back L"),
    (os.path.join(REPO, "EFIS_Back_R", "EFIS_Back_R.step"), os.path.join(D3, "EFIS_Back_R.FCStd"), "EFIS Back R"),
    # FCU.step is in board coordinates (no drill origin): the FCU.FCStd link carries the offset
    (os.path.join(REPO, "FCU", "FCU.step"), os.path.join(D3, "FCU_PCB.FCStd"), "PCB_Container"),
]
LOG = os.path.join(REPO, "Renders", "import_steps.log")       # Renders/ is not committed

os.makedirs(os.path.dirname(LOG), exist_ok=True)
log = open(LOG, "w")
try:
    import ImportGui
    import sys
    sys.path.insert(0, os.path.join(REPO, "tools", "freecad"))
    import keep_gui                                   # the user's colours and visibility survive
    only = [x for x in os.environ.get("ONLY", "").split(",") if x]
    for step, out, label in JOBS:
        if only and not any(o in os.path.basename(out) for o in only):
            continue
        if os.path.exists(out) and not os.environ.get("REIMPORT"):
            log.write("%s exists, kept (REIMPORT=1 to replace it)\n" % os.path.basename(out))
            continue
        gui = keep_gui.take(out) if os.path.exists(out) else None
        name = os.path.splitext(os.path.basename(out))[0]
        doc = App.newDocument(name)
        # named on disk before the import: an unnamed document makes the GUI pop a "Save As"
        # during the long import, and a click there wrote the empty document (2026-11-15);
        # the full save below replaces it
        doc.saveAs(out)
        ImportGui.insert(step, doc.Name)
        tops = [o for o in doc.Objects if not o.InList]
        box = doc.addObject("App::Part", "Part")
        box.Label = label
        for o in tops:
            box.addObject(o)
        doc.recompute()
        doc.saveAs(out)
        if gui is not None:
            log.write("GUI settings kept: %s view providers" % keep_gui.put(out, gui) + chr(10))
        log.write("%s: %d objects, BB %s\n" % (os.path.basename(out), len(doc.Objects), Part.getShape(box).BoundBox))
        # no closeDocument: in the GUI it asks whether to save (the view providers change after
        # the save) and the run waits for a click; os._exit below drops the open documents
except Exception:
    log.write(traceback.format_exc())
log.close()
os._exit(0)
