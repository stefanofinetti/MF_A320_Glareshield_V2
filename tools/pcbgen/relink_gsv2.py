"""Point a board's footprints at their GSV2 copies and take over their 3D models.

    python.exe tools/pcbgen/relink_gsv2.py FCU/FCU.kicad_pcb [more boards]

Run after gsv2_fp_models.py / mk_sata_fp.py and after the schematic switched to
GSV2:. Every footprint whose name exists in Libraries/GSV2.pretty gets the GSV2
library id and the GSV2 model list; pads, placement and routing are untouched
(the copies have the same pads), so no re-routing is needed.
"""
import os, sys
import pcbnew

GSV2 = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "Libraries", "GSV2.pretty"))
names = {f[:-10] for f in os.listdir(GSV2) if f.endswith(".kicad_mod")}
for path in sys.argv[1:]:
    b = pcbnew.LoadBoard(path)
    n = 0
    for fp in b.GetFootprints():
        name = str(fp.GetFPID().GetLibItemName())
        if name not in names:
            continue
        lib = pcbnew.FootprintLoad(GSV2, name)
        fp.SetFPID(pcbnew.LIB_ID("GSV2", name))
        fp.Models().clear()
        for m in lib.Models():
            fp.Models().push_back(m)
        n += 1
    b.Save(path)
    print(path, n, "footprints relinked")
