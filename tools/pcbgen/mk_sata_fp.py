"""Write the SATA 7-pin male, straight (180 deg) THT footprint into GSV2.pretty.

    python tools/pcbgen/mk_sata_fp.py

From the Assmann A-SATA/7-M-BO-A-01-03-R drawing, "Recommended PCB layout"
(the user's parts are Chinese clones of it). Origin: the left mounting hole.
X to the right, Y down, as in KiCad. Pins 1-7 left to right; 1, 4 and 7 are
the grounds in the lower row. Both mounting holes sit on the line of the upper
(signal) pin row, Y 1.00. The drawing's "Recommended PCB layout" puts the left
hole 1.00 higher (Y 0): wrong on the user's parts (2026-12-03, the first boards
needed the left peg cut off). The origin stays where the left hole was, so the
pads do not move on the boards. Body 16.10 x 6.45 mm, 8.40 mm proud of the
board, mouth away from it.
"""
import os

OUT = os.path.join(os.path.dirname(__file__), "..", "..", "Libraries", "GSV2.pretty",
                   "SATA_7P_Male_Vertical_THT_Assmann_A-SATA7-M-BO.kicad_mod")
PINS = [(1, 2.60, 2.50), (2, 3.87, 1.00), (3, 5.14, 1.00), (4, 6.41, 2.50),
        (5, 7.68, 1.00), (6, 8.95, 1.00), (7, 10.22, 2.50)]
MOUNT = [(0.0, 1.00), (12.83, 1.00)]   # both on the signal row line (the user's parts, 2026-12-03)
CX = 12.83 / 2                     # body centred between the mounting holes
BY0, BY1 = 1.25 - 6.45 / 2, 1.25 + 6.45 / 2   # body across the two pin rows


def line(x0, y0, x1, y1, layer, w):
    return (f'\t(fp_line (start {x0:.3f} {y0:.3f}) (end {x1:.3f} {y1:.3f}) '
            f'(stroke (width {w}) (type solid)) (layer "{layer}"))\n')


def rect(x0, y0, x1, y1, layer, w):
    return (f'\t(fp_rect (start {x0:.3f} {y0:.3f}) (end {x1:.3f} {y1:.3f}) '
            f'(stroke (width {w}) (type solid)) (fill no) (layer "{layer}"))\n')


bx0, bx1 = CX - 16.10 / 2, CX + 16.10 / 2
s = ['(footprint "SATA_7P_Male_Vertical_THT_Assmann_A-SATA7-M-BO"\n\t(version 20241229)\n\t(generator "mk_sata_fp.py")\n',
     '\t(layer "F.Cu")\n',
     '\t(descr "SATA 7-pin male data receptacle, straight 180 deg, THT, Assmann A-SATA/7-M-BO-A-01-03-R and clones. '
     'Body 16.10 x 6.45, 8.40 mm proud. Glareshield V2: S1 GND, S2 D+, S3 D-, S4 GND, S5/S6 +12 V, S7 GND")\n',
     '\t(tags "SATA 7P male DIP 180")\n\t(attr through_hole)\n',
     f'\t(property "Reference" "REF**" (at {CX:.3f} {BY0 - 1.5:.3f} 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))\n',
     f'\t(property "Value" "SATA_7P_Male" (at {CX:.3f} {BY1 + 1.5:.3f} 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))\n',
     rect(bx0, BY0, bx1, BY1, "F.Fab", 0.1),
     rect(bx0 - 0.5, BY0 - 0.5, bx1 + 0.5, BY1 + 0.5, "F.CrtYd", 0.05),
     line(bx0 - 0.12, BY0 - 0.12, bx1 + 0.12, BY0 - 0.12, "F.SilkS", 0.12),
     line(bx0 - 0.12, BY1 + 0.12, bx1 + 0.12, BY1 + 0.12, "F.SilkS", 0.12),
     line(bx0 - 0.12, BY0 - 0.12, bx0 - 0.12, BY1 + 0.12, "F.SilkS", 0.12),
     line(bx1 + 0.12, BY0 - 0.12, bx1 + 0.12, BY1 + 0.12, "F.SilkS", 0.12),
     f'\t(fp_text user "S1" (at 2.60 {BY1 - 0.9:.3f} 0) (layer "F.SilkS") (effects (font (size 0.8 0.8) (thickness 0.12))))\n']
for n, x, y in PINS:
    shape = "rect" if n == 1 else "circle"
    s.append(f'\t(pad "{n}" thru_hole {shape} (at {x:.3f} {y:.3f}) (size 1.05 1.05) (drill 0.75) (layers "*.Cu" "*.Mask"))\n')
for x, y in MOUNT:
    s.append(f'\t(pad "" thru_hole circle (at {x:.3f} {y:.3f}) (size 2.0 2.0) (drill 1.4) (layers "*.Cu" "*.Mask"))\n')
s.append('\t(model "${KIPRJMOD}/../Libraries/3dmodels/SATA_7P_Male_Vertical_THT_Assmann_A-SATA7-M-BO.step"\n'
         '\t\t(offset\n\t\t\t(xyz 0 0 0)\n\t\t)\n\t\t(scale\n\t\t\t(xyz 1 1 1)\n\t\t)\n'
         '\t\t(rotate\n\t\t\t(xyz 0 0 0)\n\t\t)\n\t)\n')     # envelope drawn by mk_envelopes.py
s.append(')\n')
open(OUT, "w", encoding="utf-8", newline="\n").write("".join(s))
print("wrote", os.path.abspath(OUT))
