"""Write the MobiFlight board configurations (.mfmc) of the three Glareshield V2 boards, so the
devices do not have to be added by hand in the Connector: Modules > the board > Load config
from file, then Upload config.

    python tools/mfproj/build_mfmc.py            (writes Firmware/mfmc/*.mfmc)

The device names are the ones SF_Cockpit_V2.mfproj uses (build_fcu.py, build_efis.py) and
docs/mobiflight_config.md lists; the pins are the GPIO numbers of the board json files
(Firmware/SF_GSV2/Community/boards). Shift registers list latch, clock, data. The custom
device's Pins is its I2C address in decimal (0x70 = 112, 0x3C = 60), as the Connector saves it.
Encoder type 1 as on the V1 FCU (SF FCU.mfmc): change it here if the detents count wrong.
"""
import os
from xml.sax.saxutils import quoteattr

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(REPO, "Firmware", "mfmc")
ENC_TYPE = 1

BOARDS = {
    "SF GSV2 FCU": ("SF GSV2 FCU Zero", [
        ("CustomDevice", "SF GSV2 FCU", "SF_GSV2_FCU", 0x70, "SH1106"),
        ("Encoder", "FCU_SPD_ENC", 2, 3),
        ("Encoder", "FCU_HDG_ENC", 4, 5),
        ("Encoder", "FCU_ALT_ENC", 6, 7),
        ("Encoder", "FCU_VSPD_ENC", 8, 9),
        ("InputShiftRegister", "InputShifter", 10, 11, 12, 3),
        ("ShiftRegister", "FCU_ANN", 15, 14, 13, 2),
        ("Output", "FCU_INTEG", 26),
        ("Output", "FCU_ANN_DIM", 27)]),
}
for side in ("L", "R"):
    BOARDS["SF GSV2 EFIS " + side] = ("SF GSV2 EFIS Zero", [
        ("CustomDevice", "SF GSV2 EFIS", "SF_GSV2_EFIS", 0x3C, "SH1106"),
        ("Encoder", "EFIS_BARO_ENC", 2, 3),
        ("InputShiftRegister", "InputShifter", 4, 5, 6, 4),
        ("ShiftRegister", "EFIS_ANN", 9, 8, 7, 2),
        ("Output", "EFIS_INTEG", 10),
        ("Output", "EFIS_ANN_DIM", 11)])


def device(d):
    kind, name = d[0], quoteattr(d[1])
    if kind == "Encoder":
        return '  <Encoder Name=%s PinLeft="%d" PinRight="%d" EncoderType="%d" />' % (name, d[2], d[3], ENC_TYPE)
    if kind in ("InputShiftRegister", "ShiftRegister"):
        return '  <%s Name=%s LatchPin="%d" ClockPin="%d" DataPin="%d" NumModules="%d" />' % ((kind, name) + d[2:])
    if kind == "Output":
        return '  <Output Name=%s Pin="%d" />' % (name, d[2])
    if kind == "CustomDevice":
        return ('  <CustomDevice Name=%s CustomType="%s" Pins="%d" Config="%s">\n'
                '    <ConfiguredPins>\n      <string>%d</string>\n    </ConfiguredPins>\n'
                '  </CustomDevice>') % (name, d[2], d[3], d[4], d[3])
    raise ValueError(kind)


os.makedirs(OUT, exist_ok=True)
for module, (mtype, devs) in BOARDS.items():
    lines = ['<?xml version="1.0" encoding="utf-8"?>',
             '<Config xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xmlns:xsd="http://www.w3.org/2001/XMLSchema">',
             "  <ModuleType>%s</ModuleType>" % mtype,
             "  <ModuleName>%s</ModuleName>" % module,
             "  <PowerSavingTime>600</PowerSavingTime>"] + [device(d) for d in devs] + ["</Config>", ""]
    path = os.path.join(OUT, module.replace(" ", "_") + ".mfmc")
    with open(path, "w", encoding="utf-8", newline="\r\n") as f:
        f.write("\n".join(lines))
    print("wrote", os.path.relpath(path, REPO), len(devs), "devices")
