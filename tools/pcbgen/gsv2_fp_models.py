"""Copy KiCad library footprints into GSV2 with a 3D model that exists.

    python tools/pcbgen/gsv2_fp_models.py

Many KiCad 10 footprints point at a STEP that was never published upstream, so
the board renders and the case STEPs miss those parts. Each entry copies the
library footprint into Libraries/GSV2.pretty under the same name and points it
at a model in Libraries/3dmodels, with the offset, scale and rotation that were
fitted on an earlier board (named in the comment). Schematics then use GSV2:.
"""
import os, re

KFP = r"C:\Program Files\KiCad\10.0\share\kicad\footprints"
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(REPO, "Libraries", "GSV2.pretty")
MODELS = "${KIPRJMOD}/../Libraries/3dmodels/"

FPS = [  # (library, footprint, model file, offset, scale, rotate, fitted on)
    ("Connector_USB", "USB_B_OST_USB-B1HSxx_Horizontal", "USB_B_SameSky_UJ2-BH-1-TH.step",
     (13.9, -1.2, 0.5), (0.95, 0.95, 0.95), (-90, 0, -90), "FCU V1 mainboard"),
    ("Fuse", "Fuse_Bourns_MF-RHT050", "Fuse_Bourns_MF-RHT050.step",
     (2.55, -0.5, 10), (1, 1, 1), (-90, 0, -7), "FCU V1 PSU"),
    ("Fuse", "Fuse_Bourns_MF-RHT200", "Fuse_Bourns_MF-RHT200.step",
     (0, 0, 0), (1, 1, 1), (0, 0, 0), "OVHD mainboard"),
] + [(lib, name, model + ".step", (0, 0, 0), (1, 1, 1), (0, 0, 0), "envelope drawn by mk_envelopes.py")
     for lib, name, model in (                     # no STEP published: envelopes drawn in FreeCAD
    ("Connector_JST", "JST_VH_B4P-VH_1x04_P3.96mm_Vertical", "JST_VH_B4P-VH_1x04_P3.96mm_Vertical"),
    ("Connector_JST", "JST_VH_B5P-VH_1x05_P3.96mm_Vertical", "JST_VH_B5P-VH_1x05_P3.96mm_Vertical"),
    ("Connector_USB", "USB_A_Molex_105057_Vertical", "USB_A_Molex_105057_Vertical"),
    ("Crystal", "Crystal_SMD_EuroQuartz_MQ-4Pin_7.0x5.0mm_HandSoldering", "Crystal_SMD_7.0x5.0mm_4Pin"),
    ("Fuse", "Fuse_Bourns_MF-RHT070", "Fuse_Bourns_MF-RHT070"),
)]


def model_block(f, off, sc, rot):
    t = lambda v: " ".join(f"{x:g}" for x in v)
    return (f'\t(model "{MODELS}{f}"\n\t\t(offset\n\t\t\t(xyz {t(off)})\n\t\t)\n'
            f'\t\t(scale\n\t\t\t(xyz {t(sc)})\n\t\t)\n\t\t(rotate\n\t\t\t(xyz {t(rot)})\n\t\t)\n\t)\n')


for lib, name, model, off, sc, rot, src in FPS:
    s = open(os.path.join(KFP, lib + ".pretty", name + ".kicad_mod"), encoding="utf-8").read()
    s = re.sub(r"\n\t\(model .*?\n\t\)\n", "\n", s, flags=re.S)        # drop the dead model
    i = s.rstrip().rfind(")")
    s = s[:i] + model_block(model, off, sc, rot) + s[i:]
    s = s.replace('(descr "', f'(descr "GSV2 copy of {lib}:{name} with a 3D model ({src}). ', 1)
    open(os.path.join(OUT, name + ".kicad_mod"), "w", encoding="utf-8", newline="\n").write(s)
    print("wrote GSV2:" + name)
