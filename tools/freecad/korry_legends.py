# Adds the legends and annunciator bars to 3D Files/Korry.FCStd.
#
# Run it once in the FreeCAD console, with Korry.FCStd open:
#   exec(open(r"D:/MobiFlight/MF_A320_Glareshield_V2/tools/freecad/korry_legends.py").read())
#
# Face of every Korry, from the top:
#   0 ... -white_t        white cap over the legend and bars, as on the panel legends
#   -white_t ... -mask_t  clear fill of the legend and bars, black mask around them
#   -mask_t ... -lens_t   clear lens, split by the black divider so that the green
#                         and orange light stay apart
# Each Korry gets a Part "Korry_<NAME>" with links to its cap, face, clear and
# white pieces. The FCU and EFIS assemblies link to those Parts.
import os
import FreeCAD as App
import Draft

FONT = "D:/MobiFlight/MF_A320_Glareshield_V2/3D Files/Fonts/OpenBus.ttf"
LEGENDS = [  # name, type, text
    ("LOC", "S", "LOC"), ("EXPED", "S", "EXPED"), ("APPR", "S", "APPR"),
    ("AP1", "L", "AP 1"), ("AP2", "L", "AP 2"), ("ATHR", "L", "A/THR"),
    ("FD", "S", "FD"), ("LS", "S", "LS"), ("CSTR", "S", "CSTR"), ("WPT", "S", "WPT"),
    ("VORD", "S", "VOR.D"), ("NDB", "S", "NDB"), ("ARPT", "S", "ARPT"),
]
BARS = 3

doc = [d for d in App.listDocuments().values() if os.path.basename(d.FileName) == "Korry.FCStd"][0]
sh = doc.getObject("Params")
if doc.getObject("Legends"):
    raise RuntimeError("Korry.FCStd already has the legends: this script runs only once")
App.setActiveDocument(doc.Name)  # make_shapestring works in the active document
if App.GuiUp:
    import FreeCADGui
    FreeCADGui.ActiveDocument = FreeCADGui.getDocument(doc.Name)


def add_params():
    used = [int("".join(c for c in cell if c.isdigit())) for cell in sh.getUsedCells()]
    r = max(used) + 2
    sh.set("A%d" % r, "Face")
    r += 1
    sh.set("A%d" % r, "mark_off"); sh.set("B%d" % r, "2.9"); sh.set("C%d" % r, "4.0")
    sh.set("D%d" % r, "legend below and bars above the centre, by this much")
    sh.setAlias("B%d" % r, "S_mark_off"); sh.setAlias("C%d" % r, "L_mark_off")
    r += 1
    for alias, v, note in (("mask_t", 0.8, "black mask with the legend and bars cut through"),
                           ("white_t", 0.24, "white cap on the legend and bars, two 0.12 layers"),
                           ("text_size", 3.5, "legend size, as the panel legends"),
                           ("bar_W", 6, "annunciator bar length"),
                           ("bar_h", 0.5, "annunciator bar height"),
                           ("bar_pitch", 1.1, "annunciator bar spacing")):
        sh.set("A%d" % r, alias); sh.set("B%d" % r, str(v)); sh.set("D%d" % r, note)
        sh.setAlias("B%d" % r, alias)
        r += 1
    sh.set(sh.getCellFromAlias("lens_t"), "1.6")
    doc.recompute()


def xy_plane(body):
    return [f for f in body.Origin.OriginFeatures if f.Role == "XY_Plane"][0]


def pd_box(body, name, add, L, W, z0, H, label):
    o = doc.addObject("PartDesign::AdditiveBox" if add else "PartDesign::SubtractiveBox", name)
    body.addObject(o)
    o.AttachmentSupport = [(xy_plane(body), "")]
    o.MapMode = "FlatFace"
    o.setExpression("Length", L); o.setExpression("Width", W); o.setExpression("Height", H)
    o.setExpression(".AttachmentOffset.Base.x", "-(%s)/2" % L)
    o.setExpression(".AttachmentOffset.Base.y", "-(%s)/2" % W)
    o.setExpression(".AttachmentOffset.Base.z", z0)
    o.Label = label
    return o


def round_corners(body, base, name, label):
    doc.recompute()
    edges = ["Edge%d" % (i + 1) for i, e in enumerate(base.Shape.Edges)
             if abs(e.Vertexes[0].Point.x - e.Vertexes[-1].Point.x) < 1e-6
             and abs(e.Vertexes[0].Point.y - e.Vertexes[-1].Point.y) < 1e-6]
    f = doc.addObject("PartDesign::Fillet", name)
    body.addObject(f)
    f.Base = (base, edges)
    f.setExpression("Radius", "Params.corner_r - Params.clr")
    f.Label = label
    return f


def part_box(name, L, W, H, x, y, z, label):
    b = doc.addObject("Part::Box", name)
    for prop, e in (("Length", L), ("Width", W), ("Height", H),
                    (".Placement.Base.x", x), (".Placement.Base.y", y), (".Placement.Base.z", z)):
        b.setExpression(prop, e)
    b.Label = label
    return b


def colour(obj, rgb, transparency=0):
    if App.GuiUp:
        mat = App.Material()
        mat.DiffuseColor = rgb
        mat.Transparency = transparency / 100.0
        obj.ViewObject.ShapeAppearance = (mat,)


add_params()
shared = doc.addObject("App::DocumentObjectGroup", "SharedFaces")
shared.Label = "Shared faces"
legends = doc.addObject("App::DocumentObjectGroup", "Legends")
legends.Label = "Legends"
blank = {}
for T in ("S", "L"):
    head_w = "Params.%s_open_W - 2 * Params.clr" % T
    head_h = "Params.%s_open_H - 2 * Params.clr" % T
    # the divider now runs up through the lens, to the bottom of the mask
    doc.getObject("Divider_" + T).setExpression("Height", "-Params.mask_t - Params.inner_z")
    # the old lens body becomes the plain lens, with a slot for the divider
    lens_box = doc.getObject("LensBox_" + T)
    lens_box.setExpression(".AttachmentOffset.Base.z", "-Params.lens_t")
    lens_box.setExpression("Height", "Params.lens_t - Params.mask_t")
    pd_box(doc.getObject("Lens_" + T), "LensSlot_" + T, False, "%s + 2" % head_w, "Params.div_t",
           "-Params.lens_t - 1", "Params.lens_t + 2", "DividerSlot")
    # the blank black mask, cut by every legend of this size
    plate = doc.addObject("PartDesign::Body", "Plate_" + T)
    plate.Label = "Mask_" + {"S": "Small", "L": "Large"}[T]
    shared.addObject(plate)
    pb = pd_box(plate, "PlateBox_" + T, True, head_w, head_h, "-Params.mask_t", "Params.mask_t", "Mask")
    round_corners(plate, pb, "PlateRound_" + T, "MaskCorners")
    blank[T] = plate
doc.recompute()

white_slab = part_box("WhiteSlab", "40", "40", "Params.white_t", "-20", "-20", "-Params.white_t", "WhiteSlab")
clear_slab = part_box("ClearSlab", "40", "40", "Params.mask_t - Params.white_t", "-20", "-20", "-Params.mask_t", "ClearSlab")
for o in (white_slab, clear_slab):
    shared.addObject(o)

for name, T, text in LEGENDS:
    g = doc.addObject("App::DocumentObjectGroup", "G_" + name)
    g.Label = name
    legends.addObject(g)
    ss = Draft.make_shapestring(String=text, FontFile=FONT, Size=3.5, Tracking=0)
    ss.Label = "Text_" + name
    ss.setExpression("Size", "Params.text_size")
    doc.recompute()
    bb = ss.Shape.BoundBox
    ss.Placement.Base.x = -(bb.XMin + bb.XMax) / 2
    ss.setExpression(".Placement.Base.y", "-Params.%s_mark_off - %.4f" % (T, (bb.YMin + bb.YMax) / 2))
    ext = doc.addObject("Part::Extrusion", "TextSolid_" + name)
    ext.Base = ss
    ext.DirMode = "Custom"
    ext.Dir = App.Vector(0, 0, -1)
    ext.setExpression("LengthFwd", "Params.mask_t")
    ext.Solid = True
    marks = [ext]
    for i in range(BARS):
        marks.append(part_box("Bar%d_%s" % (i + 1, name), "Params.bar_W", "Params.bar_h", "Params.mask_t",
                              "-Params.bar_W / 2",
                              "Params.%s_mark_off + (%d - %.1f) * Params.bar_pitch - Params.bar_h / 2"
                              % (T, i, (BARS - 1) / 2.0),
                              "-Params.mask_t", "Bar%d" % (i + 1)))
    fuse = doc.addObject("Part::MultiFuse", "Marks_" + name)
    fuse.Shapes = marks
    face = doc.addObject("Part::Cut", "Face_" + name)
    face.Base = blank[T]
    face.Tool = fuse
    face.Label = "Face_" + name
    white = doc.addObject("Part::MultiCommon", "White_" + name)
    white.Shapes = [fuse, white_slab]
    white.Label = "White_" + name
    fill = doc.addObject("Part::MultiCommon", "Fill_" + name)
    fill.Shapes = [fuse, clear_slab]
    clear = doc.addObject("Part::MultiFuse", "Clear_" + name)
    clear.Shapes = [fill, doc.getObject("Lens_" + T)]
    clear.Label = "Clear_" + name
    for o in [ss, ext, fuse, face, white, fill, clear] + marks[1:]:
        g.addObject(o)
    part = doc.addObject("App::Part", "Korry_" + name)
    part.Label = "Korry_" + name
    for src, lab in ((doc.getObject("Cap_" + T), "Cap"), (face, "Face"), (clear, "Clear"), (white, "White")):
        link = doc.addObject("App::Link", "%s_%s" % (lab, name))
        link.setLink(src)
        link.Label = "%s_%s" % (lab, name)
        part.addObject(link)
    doc.recompute()
    colour(face, (0.05, 0.05, 0.05))
    colour(white, (1.0, 1.0, 1.0))
    colour(clear, (0.85, 0.9, 1.0), 60)
    if App.GuiUp:
        for o in [ss, ext, fuse, fill] + marks[1:]:
            o.ViewObject.Visibility = False

if App.GuiUp:
    for o in (white_slab, clear_slab, blank["S"], blank["L"]):
        o.ViewObject.Visibility = False
doc.recompute()
bad = [o.Label for o in doc.Objects if "Invalid" in o.State or "Error" in o.State]
print("Korry legends added. Objects with errors:", bad if bad else "none")
