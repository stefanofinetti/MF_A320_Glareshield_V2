"""Envelope 3D models for parts with no published STEP.

    "C:/Program Files/FreeCAD 1.1/bin/FreeCADCmd.exe" tools/pcbgen/mk_envelopes.py

Not photorealistic: boxes and pins with the real outer size, so the board STEPs
show what each part takes up in the case. Every model is drawn in its
footprint's own coordinates (origin on the footprint origin, X right, Y up =
KiCad -y, Z up from the board's top face), so the footprints use them with zero
offset and rotation (see gsv2_fp_models.py). Sizes and their sources:

  JST VH B?P-VH vertical   footprint F.Fab body; 9.4 mm tall (JLCPCB part data
                           for B2P-VH, not yet checked on a real part)
  Molex 105057 USB-A vert. footprint F.Fab shell 13.1 x 5.72; 14.3 mm tall,
                           2.8 mm tails (Molex part page / distributor data)
  Crystal 7.0 x 5.0        package outline, 1.4 mm tall (ABMM / MQ class)
  Bourns MF-RHT070         datasheet: A 6.86 wide, B 10.8 tall, thickness 3.0,
                           leads 0.51, 5.1 apart (style 1, kinked)
  SATA 7P male vertical    Assmann A-SATA/7-M-BO: body 16.10 x 6.45, 8.4 tall
"""
import math, os
import FreeCAD as App
import Part

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(REPO, "Libraries", "3dmodels")
V = App.Vector


def box(x0, y0, x1, y1, z0, z1):
    """Box between footprint coordinates (KiCad y, down) and heights z0 ... z1."""
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, -y1, z0))


def pin_sq(x, y, s, z0, z1):
    return box(x - s / 2, y - s / 2, x + s / 2, y + s / 2, z0, z1)


def pin_rd(x, y, d, z0, z1):
    return Part.makeCylinder(d / 2, z1 - z0, V(x, -y, z0))


def save(name, shapes):
    s = shapes[0].fuse(shapes[1:]) if len(shapes) > 1 else shapes[0]
    s = s.removeSplitter()
    p = os.path.join(OUT, name + ".step")
    s.exportStep(p)
    print("wrote", p)


def jst_vh(n):
    x1 = (n - 1) * 3.96 + 1.95
    body = box(-1.95, -2.0, x1, 4.8, 0, 9.4)
    body = body.cut(box(-1.15, -1.2, x1 - 0.8, 4.0, 2.4, 9.5))     # plug opening from the top
    pins = [pin_sq(i * 3.96, 0, 1.14, -3.4, 8.4) for i in range(n)]
    save(f"JST_VH_B{n}P-VH_1x{n:02d}_P3.96mm_Vertical", [body] + pins)


def usb_a_vertical():
    shell = box(-3.05, -4.76, 10.05, 0.96, 0, 14.3)
    shell = shell.cut(box(-2.75, -4.46, 9.75, 0.66, 1.0, 14.4))     # mouth on top
    tongue = box(-1.5, -2.3, 8.5, -0.5, 1.0, 13.3)
    pins = [pin_rd(x, 0, 0.6, -2.8, 1.0) for x in (0, 2.5, 4.5, 7.0)]
    tabs = [box(x - 0.15, y - 0.9, x + 0.15, y + 0.9, -2.8, 0.5) for x, y in ((-3.07, -0.6), (10.07, -0.6))]
    tabs.append(box(2.6, -4.93, 4.4, -4.63, -2.8, 0.5))
    save("USB_A_Molex_105057_Vertical", [shell, tongue] + pins + tabs)


def crystal_7050():
    body = box(-3.5, -2.5, 3.5, 2.5, 0.05, 1.4)
    pads = [box(x - 0.7, y - 0.6, x + 0.7, y + 0.6, 0, 0.05) for x in (-2.54, 2.54) for y in (-1.32, 1.32)]
    save("Crystal_SMD_7.0x5.0mm_4Pin", [body] + pads)


def mf_rht070():
    cx, cy = 2.55, 0.6                                   # midway between the leads
    a = math.degrees(math.atan2(-1.2, 5.1))              # disc plane along pad 1 -> pad 2
    disc = Part.makeBox(6.86, 3.0, 10.8 - 3.94, V(-3.43, -1.5, 3.94))
    disc.rotate(V(0, 0, 0), V(0, 0, 1), a)
    disc.translate(V(cx, -cy, 0))
    leads = [pin_rd(x, y, 0.51, -3.0, 5.0) for x, y in ((0, 0), (5.1, 1.2))]
    save("Fuse_Bourns_MF-RHT070", [disc] + leads)


def sata_male_vertical():
    body = box(-1.635, -1.975, 14.465, 4.475, 0, 8.4)
    slot = box(0.4, 0.2, 12.4, 2.0, 1.5, 8.5)                       # the L-shaped mouth, roughly
    body = body.cut(slot)
    tongue = box(1.0, 1.0, 11.8, 1.6, 1.5, 7.6)
    pins = [pin_sq(x, y, 0.5, -3.0, 1.5) for x, y in ((2.6, 2.5), (3.87, 1.0), (5.14, 1.0), (6.41, 2.5),
                                                       (7.68, 1.0), (8.95, 1.0), (10.22, 2.5))]
    pegs = [pin_rd(x, y, 1.2, -2.5, 0.1) for x, y in ((0, 0), (12.83, 1.0))]
    save("SATA_7P_Male_Vertical_THT_Assmann_A-SATA7-M-BO", [body, tongue] + pins + pegs)


jst_vh(4)
jst_vh(5)
usb_a_vertical()
crystal_7050()
mf_rht070()
sata_male_vertical()
