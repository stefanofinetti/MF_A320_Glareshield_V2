# One-off update of 3D Files/Korry.FCStd, after korry_legends.py:
#  * 3 annunciator bars instead of 4, still centred on the mark offset;
#  * the switch block stops blk_top above the switch actuator instead of running
#    up to the lens, so it no longer shades the inner half of the legend and bars.
#    Above it only the 1 mm divider stays black, and it carries the push.
#
# Run it once in the FreeCAD console, with Korry.FCStd open:
#   exec(open(r"D:/MobiFlight/MF_A320_Glareshield_V2/tools/freecad/korry_3bars_low_block.py").read())
import os
import FreeCAD as App

BARS = 3
doc = [d for d in App.listDocuments().values() if os.path.basename(d.FileName) == "Korry.FCStd"][0]
sh = doc.getObject("Params")
if sh.getCellFromAlias("blk_top"):
    raise RuntimeError("Korry.FCStd is already updated: this script runs only once")

# --- switch block -----------------------------------------------------------
r = int("".join(c for c in sh.getCellFromAlias("preload") if c.isdigit())) + 1
sh.insertRows(str(r), 1)
sh.set("A%d" % r, "blk_top"); sh.set("B%d" % r, "1.5")
sh.set("D%d" % r, "switch block top above the actuator; above it only the divider")
sh.setAlias("B%d" % r, "blk_top")
doc.recompute()
for T in ("S", "L"):
    block = doc.getObject("Block_" + T)
    block.setExpression("Height", "Params.%s_sw_top + Params.blk_top - Params.inner_z" % T)
    # The cap prints face down, so the block now hangs from the divider. Two boxes
    # turned 45° about X cut its face side into a roof that grows out of the
    # divider at 45°: no support needed. What is left above the switch is a strip
    # 2 * (div_t / 2 + blk_top) wide, which is what presses the actuator.
    body = doc.getObject("Cap_" + T)
    xy = [f for f in body.Origin.OriginFeatures if f.Role == "XY_Plane"][0]
    half_w = "(Params.%s_sw_W + 2 * Params.sw_clr + 2 * Params.blk_wall) / 2 + 0.1" % T
    side = "((Params.%s_sw_D + 2 * Params.sw_clr + 2 * Params.blk_wall) / 2 + 0.2 - Params.div_t / 2) * sqrt(2)" % T
    top = "Params.%s_sw_top + Params.blk_top" % T
    body.Tip = block
    for sign, angle, name in ((1, -45, "RoofPos_"), (-1, 135, "RoofNeg_")):
        cut = doc.addObject("PartDesign::SubtractiveBox", name + T)
        body.addObject(cut)
        cut.AttachmentSupport = [(xy, "")]
        cut.MapMode = "FlatFace"
        cut.AttachmentOffset = App.Placement(App.Vector(), App.Rotation(App.Vector(1, 0, 0), angle))
        cut.setExpression(".AttachmentOffset.Base.x", "-(%s)" % half_w)
        cut.setExpression(".AttachmentOffset.Base.y", "%d * Params.div_t / 2" % sign)
        cut.setExpression(".AttachmentOffset.Base.z", top)
        cut.setExpression("Length", "2 * (%s)" % half_w)
        cut.setExpression("Width", side)
        cut.setExpression("Height", side)
        cut.Label = "BlockRoof"
    pocket = doc.getObject("Pocket_" + T)
    body.Tip = pocket
    doc.recompute()
    if App.GuiUp:  # show the finished cap, not the last roof cut
        for o in body.Group:
            if o.TypeId.startswith("PartDesign::"):
                o.ViewObject.Visibility = o is pocket

# --- bars -------------------------------------------------------------------
removed = 0
for fuse in [o for o in doc.Objects if o.Name.startswith("Marks_")]:
    name = fuse.Name[len("Marks_"):]
    bars = [o for o in fuse.Shapes if o.Name.startswith("Bar")]
    extra = [b for b in bars if int(b.Name[3:b.Name.index("_")]) > BARS]
    fuse.Shapes = [o for o in fuse.Shapes if o not in extra]
    for b in extra:
        for g in b.InList:
            if g.TypeId == "App::DocumentObjectGroup":
                g.removeObject(b)
        doc.removeObject(b.Name)
        removed += 1
    for b in bars:
        if b in extra:
            continue
        i = int(b.Name[3:b.Name.index("_")]) - 1
        old = dict(b.ExpressionEngine)[".Placement.Base.y"]
        T = "S" if "S_mark_off" in old else "L"
        b.setExpression(".Placement.Base.y",
                        "Params.%s_mark_off + (%d - %.1f) * Params.bar_pitch - Params.bar_h / 2"
                        % (T, i, (BARS - 1) / 2.0))
doc.recompute()
bad = [o.Label for o in doc.Objects if "Invalid" in o.State or "Error" in o.State]
print("Removed %d bars; block top now blk_top above the actuator. Objects with errors:" % removed,
      bad if bad else "none")
