# Fix for korry_3bars_low_block.py: the roof started at the divider, so on the
# large Korry it left the switch pocket open to both halves (bleeding). Now the
# block keeps a solid ceiling blk_top thick over the whole pocket, and the 45°
# roof rises from the pocket edges to the divider.
#
# Run it once in the FreeCAD console, with Korry.FCStd open:
#   exec(open(r"D:/MobiFlight/MF_A320_Glareshield_V2/tools/freecad/korry_roof_fix.py").read())
import os
import FreeCAD as App

doc = [d for d in App.listDocuments().values() if os.path.basename(d.FileName) == "Korry.FCStd"][0]
sh = doc.getObject("Params")
cell = sh.getCellFromAlias("blk_top")
sh.set(cell, "1")
sh.set("D" + cell[1:], "solid ceiling over the switch pocket; the 45° roof rises from its edges to the divider")
for T in ("S", "L"):
    # pocket half width minus half the divider: how far the roof climbs
    climb = "((Params.%s_sw_D + 2 * Params.sw_clr) / 2 - Params.div_t / 2)" % T
    top = "Params.%s_sw_top + Params.blk_top + %s" % (T, climb)
    doc.getObject("Block_" + T).setExpression("Height", "%s - Params.inner_z" % top)
    for name in ("RoofPos_", "RoofNeg_"):
        doc.getObject(name + T).setExpression(".AttachmentOffset.Base.z", top)
doc.recompute()
bad = [o.Label for o in doc.Objects if "Invalid" in o.State or "Error" in o.State]
print("Roof fixed. Objects with errors:", bad if bad else "none")
