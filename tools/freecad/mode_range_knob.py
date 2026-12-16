"""EFIS MODE / RANGE knob: 3D Files/MODE_RANGE_KNOB.FCStd and its STLs (2026-12-16).

    "C:/Program Files/FreeCAD 26.3/bin/freecadcmd.exe" -c "exec(open('tools/freecad/mode_range_knob.py').read())"

The user printed the Overhead V3 ADIRS knob for EFIS R and it fits: same 1P8T rotary, section
board at the same -13 behind the face. This imports that knob as it is: a copy of the Overhead
file `3D Files/Knobs.FCStd` with everything but the ADIRS part removed, so bodies, sketches,
names and colours stay those of the original (drawn by the Overhead's ovhd_knobs.py; change the
shape there and run this again). The Overhead file is only read.

Frame: Z = knob axis, 0 at the knob base (0.5 in front of the panel face), pointer to +Y.

STLs as the Overhead exports them: the grey knob base down, and the index insert as three STLs,
one per colour band, lying on its side with the same transform, so the bands are layers: load
the three together in Bambu as one object with three parts.
"""
import os, re, shutil, sys
import FreeCAD as App
import Mesh

V = App.Vector
REPO = os.path.abspath(".")
sys.path.insert(0, os.path.join(REPO, "tools", "freecad"))
import keep_gui, fix_visibility

SRC = r"D:/MobiFlight/MF_A320_Overhead_V3/3D Files/Knobs.FCStd"
OUT = os.path.join(REPO, "3D Files", "MODE_RANGE_KNOB.FCStd")
STL = os.path.join(REPO, "STL Files", "MODE_RANGE_KNOB-%s.stl")
KEEP = "ADIRS"


def gui_of(path, names):
    """keep_gui.take(), only the view providers of `names` and the files they point to."""
    xml, files = keep_gui.take(path)
    xml = xml.decode("utf-8")
    xml = re.sub(r'\s*<ViewProvider name="([^"]+)".*?</ViewProvider>',
                 lambda m: m.group(0) if m.group(1) in names else "", xml, flags=re.S)
    xml = re.sub(r'<ViewProviderData Count="\d+">',
                 '<ViewProviderData Count="%d">' % xml.count("<ViewProvider "), xml, count=1)
    return xml.encode("utf-8"), {n: d for n, d in files.items() if 'file="%s"' % n in xml}


shutil.copyfile(SRC, OUT)
doc = App.openDocument(OUT, True)
part = doc.getObject(KEEP)
for p in [o for o in doc.Objects if o.TypeId == "App::Part" and o.Name != KEEP]:
    p.removeObjectsFromDocument()
    doc.removeObject(p.Name)
part.Placement = App.Placement()
part.Label = "EFIS MODE / RANGE Knob (Overhead ADIRS)"
doc.recompute()
names = {o.Name for o in doc.Objects}
bodies = [o for o in doc.Objects if o.TypeId == "PartDesign::Body"]
for o in doc.Objects:
    if hasattr(o, "isValid") and not o.isValid():
        raise SystemExit("INVALID %s" % o.Name)

src = App.openDocument(SRC, True)
for b in bodies:
    s, t = b.Shape, src.getObject(b.Name).Shape
    dv = s.cut(t).Volume + t.cut(s).Volume
    print("%-18s solids %d valid %s volume %8.2f difference from the Overhead's %.4f"
          % (b.Name, len(s.Solids), s.isValid(), s.Volume, dv))
    if dv > 0.01 or not s.isValid():
        raise SystemExit("%s differs from the original" % b.Name)
App.closeDocument(src.Name)

knob = doc.getObject("ADIRS_Knob")
Mesh.export([knob], STL % "ADIRS_Knob_grey")
bands = [b for b in bodies if b is not knob]
rot = App.Placement(V(), App.Rotation(V(0, 1, 0), -90)).toMatrix()       # +X up: the bands become layers
shapes = [b.Shape.transformGeometry(rot) for b in bands]
bb = App.BoundBox()
for s in shapes:
    bb.add(s.BoundBox)
for b, s in zip(bands, shapes):
    s.translate(V(-bb.XMin, -bb.YMin, -bb.ZMin))
    Mesh.Mesh(s.tessellate(0.02)).write(STL % (b.Name + ("_white" if "White" in b.Name else "_black")))
for f in ["ADIRS_Knob_grey"] + [b.Name + ("_white" if "White" in b.Name else "_black") for b in bands]:
    m = Mesh.Mesh(STL % f)
    o = Mesh.Mesh(os.path.join(os.path.dirname(SRC), "..", "STL Files", "Knobs", f + ".stl"))
    print("STL %-26s %5.1f x %4.1f x %4.1f closed %s  volume %.2f (the printed one %.2f)  box same %s"
          % (f, m.BoundBox.XLength, m.BoundBox.YLength, m.BoundBox.ZLength, m.isSolid(), m.Volume, o.Volume,
             max(abs(getattr(m.BoundBox, k) - getattr(o.BoundBox, k)) for k in ("XMin", "XMax", "YMin", "YMax", "ZMin", "ZMax")) < 0.02))

doc.save()
App.closeDocument(doc.Name)
print("GUI settings kept:", keep_gui.put(OUT, gui_of(SRC, names)))
fix_visibility.fix(OUT)
print("OK", OUT)
