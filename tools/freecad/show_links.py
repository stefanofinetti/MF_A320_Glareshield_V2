"""Show the assembly links of EFIS_L/EFIS_R.FCStd in the FreeCAD GUI, save, and render views.

    "C:/Program Files/FreeCAD 1.1/bin/FreeCAD.exe" tools/freecad/show_links.py

FreeCADCmd (efis_assembly.py, link_spacers.py) writes links without view providers, and the
GUI opens them hidden. This opens each file in the GUI, shows the assembly groups and every
link in them plus the OLED spacer, saves (a GUI save: the user's colours stay, the new links
get theirs from the linked files), and writes four PNG views to Renders/ (not committed).
The window opens and closes by itself.
"""
import os
import traceback
import FreeCAD as App
import FreeCADGui as Gui
from PySide import QtCore

REPO = r"D:/MobiFlight/MF_A320_Glareshield_V2"
D3 = os.path.join(REPO, "3D Files")
OUT = os.path.join(REPO, "Renders")
GROUPS = ("AsmPCB", "AsmKorry", "AsmBARO", "AsmHardware")
SOURCES = ("BARO_KNOB.FCStd", "OLED_Spacers.FCStd")      # written by FreeCADCmd scripts
LOG = os.path.join(OUT, "show_links.log")


def views(v):
    # front three-quarter from below-left, front, back, and a low front view
    yield "iso", lambda: v.viewIsometric()
    yield "front", lambda: v.viewTop()
    yield "back", lambda: v.viewBottom()
    yield "low", lambda: v.setCameraOrientation(App.Rotation(V(1, 0, 0), 60).multiply(App.Rotation(V(0, 0, 1), -25)))


V = App.Vector


def go():
    os.makedirs(OUT, exist_ok=True)
    log = open(LOG, "w")
    try:
        # the linked files written by FreeCADCmd open with their bodies hidden too, and a link
        # to an App::Part shows only the children shown in their own file: show each body and
        # its Tip only (the sketches stay hidden), and the parts
        for f in SOURCES:
            doc = App.openDocument(os.path.join(D3, f))
            for o in doc.Objects:
                if o.TypeId == "App::Part":
                    o.ViewObject.Visibility = True
                elif o.TypeId == "PartDesign::Body":
                    o.ViewObject.Visibility = True
                    for feat in o.Group:
                        if feat.isDerivedFrom("PartDesign::Feature"):
                            feat.ViewObject.Visibility = feat == o.Tip
            doc.save()
            log.write("%s: bodies shown, saved\n" % f)
            # not closed: the GUI would ask whether to save; os._exit drops it
        for side in "LR":
            doc = App.openDocument(os.path.join(D3, "EFIS_%s.FCStd" % side))
            Gui.setActiveDocument(doc.Name)
            Gui.updateGui()
            shown = 0
            for g in GROUPS:
                grp = doc.getObject(g)
                if grp is None:
                    continue
                grp.ViewObject.Visibility = True
                for o in grp.Group:
                    o.ViewObject.Visibility = True
                    shown += 1
            sp = doc.getObject("OLEDSpacer")
            if sp is not None:
                sp.ViewObject.Visibility = True
            doc.save()
            log.write("EFIS_%s: %d links shown, saved\n" % (side, shown))
            v = Gui.activeDocument().activeView()
            for name, set_view in views(v):
                set_view()
                v.fitAll()
                Gui.updateGui()
                f = os.path.join(OUT, "EFIS_%s_%s.png" % (side, name))
                v.saveImage(f, 1800, 1100, "#FFFFFF")
                log.write("  %s\n" % f)
            # not closed: the GUI would ask whether to save; os._exit drops it
    except Exception:
        log.write(traceback.format_exc())
    log.close()
    os._exit(0)


QtCore.QTimer.singleShot(3000, go)
