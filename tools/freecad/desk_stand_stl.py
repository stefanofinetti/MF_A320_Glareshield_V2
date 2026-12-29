"""Export the desk stand (3D Files/Desk_Stand.FCStd) to STL Files/, each part as it is printed,
without supports: the head on its rear face, the frames on their outer face (beam sockets up),
the beams flat, the shoes on their sole, turned 45 degrees to fit the bed. ONLY=<text>
exports the parts with that text in their name. Reads the .FCStd only. Run from the repository root:
    "C:/Program Files/FreeCAD 26.3/bin/freecadcmd.exe" -c "exec(open('tools/freecad/desk_stand_stl.py').read())"
"""
import math, os
import FreeCAD as App, MeshPart
V = App.Vector
d = App.openDocument("3D Files/Desk_Stand.FCStd")
for name, axis, ang in (("Head", V(0, 0, 1), 0), ("Frame_L", V(0, 1, 0), -90), ("Frame_R", V(0, 1, 0), 90),
                        ("Beam_High", V(1, 0, 0), math.degrees(math.atan2(93.5, 115.0)) + 90), ("Beam_Low", V(1, 0, 0), 90), ("Shoe_L", V(1, 0, 0), 90), ("Shoe_R", V(1, 0, 0), 90)):
    if os.environ.get("ONLY", "") not in name:
        continue
    s = d.getObject(name).Shape.copy()
    s.rotate(V(), axis, ang)
    if name.startswith("Shoe"):
        s.rotate(V(), V(0, 0, 1), 45)
    b = s.optimalBoundingBox()
    s.translate(V(-b.Center.x, -b.Center.y, -b.ZMin))
    m = MeshPart.meshFromShape(Shape=s, LinearDeflection=0.01, AngularDeflection=0.0873, Relative=False)
    m.write("STL Files/Desk_Stand-%s.stl" % name)
    b = m.BoundBox
    print("OK %-10s %.1f x %.1f x %.1f closed %s nonmanifold %s" % (name, b.XLength, b.YLength, b.ZLength, m.isSolid(), m.hasNonManifolds()))
App.closeDocument(d.Name)
