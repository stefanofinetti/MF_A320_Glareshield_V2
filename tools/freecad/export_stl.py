"""Export the OLED spacers and the EFIS panel bodies to STL Files/, in assembly coordinates,
named <assembly>-<label>.stl as before (2026-11-15). Run from the repository root:

    "C:/Program Files/FreeCAD 1.1/bin/FreeCADCmd.exe" -c "exec(open('tools/freecad/export_stl.py').read())"

Reads the .FCStd files only; never saves them.
"""
import FreeCAD as App, Mesh, MeshPart
out = "STL Files/"
def exp(shape, name):
    m = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.01, AngularDeflection=0.0873, Relative=False)
    m.write(out + name + ".stl")
    print("OK %-40s facets %7d solid %s closed %s  %s" % (name, m.CountFacets, shape.isValid(), m.isSolid(), m.BoundBox))
d = App.openDocument("3D Files/OLED_Spacers.FCStd")
for obj, name in (("FCU_OLED_Spacer_L", "FCU-FCU OLED Spacer L"), ("FCU_OLED_Spacer_R", "FCU-FCU OLED Spacer R"),
                  ("EFIS_L_OLED_Spacer", "EFIS_L-EFIS L OLED Spacer"), ("EFIS_R_OLED_Spacer", "EFIS_R-EFIS R OLED Spacer")):
    exp(d.getObject(obj).Shape, name)
App.closeDocument(d.Name)
for s in ("L", "R"):
    d = App.openDocument("3D Files/EFIS_%s.FCStd" % s)
    for o in ("Top", "Transparent", "White", "KorryCase", "OLEDMask"):
        b = d.getObject(o); exp(b.Shape, "EFIS_%s-%s" % (s, b.Label))
    App.closeDocument(d.Name)
