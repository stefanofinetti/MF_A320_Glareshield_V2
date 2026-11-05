"""Link the OLED spacers of OLED_Spacers.FCStd into the panel files.

    FreeCADCmd -c "exec(open('tools/freecad/link_spacers.py').read())"

FCU.FCStd gets the two strip spacers, EFIS_L/EFIS_R.FCStd their own one. The spacers are
drawn in the coordinates of the panel they go in, so the links have no placement.
Rerunnable: links of the same name are replaced. Nothing else in the files changes; their
colours and visibility are kept (keep_gui). efis_panel.py carries the links over when it
rebuilds an EFIS file.
"""
import os
import sys
import FreeCAD as App

REPO = r"D:/MobiFlight/MF_A320_Glareshield_V2"
sys.path.insert(0, os.path.join(REPO, "tools", "freecad"))
import keep_gui

D3 = os.path.join(REPO, "3D Files")
TARGETS = {
    "FCU.FCStd": [("OLEDSpacerL", "FCU OLED Spacer L", "FCU_OLED_Spacer_L"),
                  ("OLEDSpacerR", "FCU OLED Spacer R", "FCU_OLED_Spacer_R")],
    "EFIS_L.FCStd": [("OLEDSpacer", "EFIS L OLED Spacer", "EFIS_L_OLED_Spacer")],
    "EFIS_R.FCStd": [("OLEDSpacer", "EFIS R OLED Spacer", "EFIS_R_OLED_Spacer")],
}
for f, links in TARGETS.items():
    path = os.path.join(D3, f)
    gui = keep_gui.take(path)
    doc = App.openDocument(path)
    n = keep_gui.put_links(doc, [(name, label, "OLED_Spacers.FCStd", obj, (0, 0, 0, 0, 0, 0, 1))
                                 for name, label, obj in links], D3)
    doc.save()
    App.closeDocument(doc.Name)
    print(f, "links", n, "GUI settings kept:", keep_gui.put(path, gui))
