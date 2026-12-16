"""Link the EFIS parts into EFIS_L.FCStd and EFIS_R.FCStd, as the FCU parts are linked in FCU.FCStd.

    FreeCADCmd -c "exec(open('tools/freecad/efis_assembly.py').read())"

Everything is placed from the panel geometry of efis_panel.py (panel coordinates, Z 0 on the
face, the F/O unit with every block at its mirrored X, unmirrored):
* **PCB:** EFIS_L_PCB / EFIS_R_PCB.FCStd (STEP imports, tools/freecad/import_steps.py) at Z -14.6.
* **OLED carrier:** OLED_Carrier_1.FCStd, turned over as the FCU strips, glass centre 15.0 left
  of the board's J1 and 0.5 under its pin centre (tools/pcbgen/efis_pcb.py), Z -4.5.
* **Korry:** the seven caps of Korry.FCStd on their openings.
* **BARO:** ring and rotor (BARO_KNOB.FCStd) at Z -5 turned to "hPa", knob turned 90 deg, the
  FCU shaft turned 180 deg, the push and encoder boards of PushPull_PCB.FCStd at -43.4 and
  -58.0, four pillars on the 25 mm stack square.
* **Board screws:** Hardware BoardScrew on the five panel bosses.
Not here: the case and the back board (efis_link_case.py), the MODE/RANGE knobs (efis_link_knobs.py).
Rerunnable: the links it makes are replaced by name, in the groups PCB, Korry, BARO and
Hardware; nothing else in the files changes, and their GUI settings are kept (keep_gui).
FreeCADCmd writes no view providers for the new links, and the GUI then opens them hidden:
run tools/freecad/show_links.py in the FreeCAD GUI afterwards (it shows them and saves).
"""
import math
import os
import sys
import FreeCAD as App

REPO = r"D:/MobiFlight/MF_A320_Glareshield_V2"
sys.path.insert(0, os.path.join(REPO, "tools", "freecad"))
import keep_gui

V = App.Vector
D3 = os.path.join(REPO, "3D Files")

# efis_panel.py, Captain's unit (the F/O's mirrors X)
KORRY_ROW = [("CSTR", -12.7), ("WPT", 6.3), ("VORD", 25.3), ("NDB", 44.3), ("ARPT", 63.3)]
KORRY_Y = 24.0
KORRY_LOW = [("FD", -56.7), ("LS", -37.8)]
KORRY_LOW_Y = -35.3
BARO = (-48.4, -11.7)
STACK = 12.5
PCB_BOSSES = [(-70.0, 15.0), (70.0, 10.0), (-70.0, -28.0), (70.0, -28.0), (25.0, -38.0)]
# As FCU.FCStd
Z_PCB, Z_CARRIER, Z_RING, Z_PUSH, Z_ENC = -14.6, -4.5, -5.0, -43.4, -58.0
HPA = 46.6                                   # the ring's pointer on "hPa" (baro_knob.py)
CARRIER_DX, CARRIER_DY = 15.0, 0.5           # J1 from the glass centre (efis_pcb.py)
J1 = {"L": (-33.1, 21.2 - 2.5 * 2.54), "R": (63.1, 21.2 - 2.5 * 2.54)}   # pin 1 at 21.2, six pins down

FLIP = App.Rotation(V(0, 1, 0), 180)         # the carrier turned over, as the FCU strips (180, 0, 180)


def yaw(deg):
    return App.Rotation(V(0, 0, 1), deg)


def links(side):
    s = 1 if side == "L" else -1
    m = lambda x, y: (s * x, y)
    bx, by = m(*BARO)
    gx, gy = J1[side][0] - CARRIER_DX, J1[side][1] - CARRIER_DY
    out = [  # (group, name, label, file, object label, x, y, z, rotation)
        ("PCB", "PCB", "EFIS PCB", "EFIS_%s_PCB.FCStd" % side, "EFIS PCB", 0, 0, Z_PCB, yaw(0)),
        ("PCB", "OLEDCarrier", "EFIS OLED Carrier", "OLED_Carrier_1.FCStd", "EFIS OLED Carrier", gx, gy, Z_CARRIER, FLIP),
    ]
    for n, x in KORRY_ROW:
        out.append(("Korry", "Korry_" + n, "Korry_" + n, "Korry.FCStd", "Korry_" + n, *m(x, KORRY_Y), 0, yaw(0)))
    for n, x in KORRY_LOW:
        out.append(("Korry", "Korry_" + n, "Korry_" + n, "Korry.FCStd", "Korry_" + n, *m(x, KORRY_LOW_Y), 0, yaw(0)))
    out += [
        ("BARO", "BARO_Ring", "BARO_Ring", "BARO_KNOB.FCStd", "BARO Ring (ALT ring)", bx, by, Z_RING, yaw(HPA - 90)),
        ("BARO", "BARO_Rotor", "BARO_Rotor", "BARO_KNOB.FCStd", "BARO Rotor", bx, by, Z_RING, yaw(HPA - 90)),
        ("BARO", "BARO_Knob", "BARO_Knob", "BARO_KNOB.FCStd", "BARO Knob", bx, by, 0, yaw(90)),
        ("BARO", "BARO_Shaft", "BARO_Shaft", "Shaft.FCStd", "MainShaftBody", bx, by, 0, yaw(180)),
        ("BARO", "BARO_PushPCB", "BARO_PushPCB", "PushPull_PCB.FCStd", "PushPCB_Container", bx, by, Z_PUSH, yaw(0)),
        ("BARO", "BARO_EncPCB", "BARO_EncPCB", "PushPull_PCB.FCStd", "EncoderPCB_Container", bx, by, Z_ENC, yaw(0)),
    ]
    for i, (dx, dy) in enumerate([(-1, 1), (1, 1), (-1, -1), (1, -1)], 1):
        out.append(("Hardware", "BARO_Pillar%d" % i, "BARO_Pillar%d" % i, "Hardware.FCStd", "Pillar",
                    bx + dx * STACK, by + dy * STACK, 0, yaw(0)))
    for i, (x, y) in enumerate(PCB_BOSSES, 1):
        out.append(("Hardware", "BoardScrew%d" % i, "BoardScrew%d" % i, "Hardware.FCStd", "BoardScrew", *m(x, y), 0, yaw(0)))
    return out


opened = {}


def source(f):
    p = os.path.join(D3, f)
    if p not in opened:
        d = next((d for d in App.listDocuments().values()
                  if os.path.normcase(os.path.abspath(d.FileName)) == os.path.normcase(os.path.abspath(p))), None)
        opened[p] = d or App.openDocument(p, True)
    return opened[p]


for side in ("L", "R"):
    path = os.path.join(D3, "EFIS_%s.FCStd" % side)
    gui = keep_gui.take(path)
    doc = App.openDocument(path)
    # the user's first PCB link (EFIS_L "Link") becomes "PCB"
    for o in list(doc.Objects):
        if o.TypeId == "App::Link" and o.Name != "PCB" and o.LinkedObject and \
                os.path.basename(o.LinkedObject.Document.FileName).startswith("EFIS_%s_PCB" % side):
            doc.removeObject(o.Name)
    groups = {}
    made = []
    for g, name, label, f, obj, x, y, z, rot in links(side):
        src = source(f)
        target = [o for o in src.Objects if o.Label == obj]
        if len(target) != 1:
            raise RuntimeError("%s: %d objects labelled %r" % (f, len(target), obj))
        if doc.getObject(name):
            doc.removeObject(name)
        if g not in groups:
            groups[g] = doc.getObject("Asm" + g) or doc.addObject("App::DocumentObjectGroup", "Asm" + g)
            groups[g].Label = g
        lk = doc.addObject("App::Link", name)
        lk.LinkedObject = target[0]
        lk.Label = label
        lk.Placement = App.Placement(V(x, y, z), rot)
        groups[g].addObject(lk)
        lk.Visibility = True
        made.append(name)
    doc.recompute()
    doc.save()
    print("EFIS_%s: %d links (%s)" % (side, len(made), ", ".join(made)))
    App.closeDocument(doc.Name)
    print("  GUI settings kept:", keep_gui.put(path, gui))
for d in opened.values():
    App.closeDocument(d.Name)
