"""Write the CY7C65632-48AXC (HX2VL, 4-port USB 2.0 hub, TQFP-48) symbol.

    python mk_cy7c65632.py ../../Hub_Power/CY7C65632.kicad_sym

Pin numbers and names from the Infineon datasheet 001-67568 Rev. *O, figure 4
and table 1 (48-pin TQFP). Power and configuration on the left, USB ports and
the port-power / LED pins on the right.
"""
import sys

LEFT = [  # (number, name, type)
    ("47", "VCC", "power_in"), ("48", "VREG", "power_out"),
    ("1", "VCC_A", "power_in"), ("7", "VCC_A", "power_in"), ("12", "VCC_A", "power_in"),
    ("16", "VCC_A", "power_in"), ("19", "VCC_A", "power_in"),
    ("34", "VCC_D", "power_in"), ("38", "VCC_D", "power_in"),
    ("14", "XIN", "input"), ("15", "XOUT", "output"), ("11", "RREF", "passive"),
    ("26", "~{RESET}", "input"), ("37", "SELFPWR", "input"), ("39", "GANG", "bidirectional"),
    ("25", "SEL48", "input"), ("44", "SEL27", "input"), ("27", "TEST/SCL", "bidirectional"),
    ("2", "GND", "power_in"), ("8", "GND", "power_in"), ("13", "GND", "power_in"), ("20", "GND", "power_in"),
]
RIGHT = [
    ("3", "D-", "bidirectional"), ("4", "D+", "bidirectional"),
    ("5", "DD1-", "bidirectional"), ("6", "DD1+", "bidirectional"),
    ("9", "DD2-", "bidirectional"), ("10", "DD2+", "bidirectional"),
    ("17", "DD3-", "bidirectional"), ("18", "DD3+", "bidirectional"),
    ("21", "DD4-", "bidirectional"), ("22", "DD4+", "bidirectional"),
    ("42", "~{OVR1}", "input"), ("43", "~{PWR1}/SDA", "bidirectional"),
    ("40", "~{OVR2}", "input"), ("41", "~{PWR2}", "output"),
    ("30", "~{OVR3}", "input"), ("31", "~{PWR3}", "output"),
    ("28", "~{OVR4}", "input"), ("29", "~{PWR4}", "output"),
    ("46", "AMBER1/SPI_CS", "bidirectional"), ("45", "GREEN1/SPI_SK", "bidirectional"),
    ("36", "AMBER2/PWR_POL", "bidirectional"), ("35", "GREEN2/SPI_MISO", "bidirectional"),
    ("33", "AMBER3/PORTNUM2", "bidirectional"), ("32", "GREEN3", "bidirectional"),
    ("24", "AMBER4/PORTNUM1", "bidirectional"), ("23", "GREEN4", "bidirectional"),
]
assert len(LEFT) + len(RIGHT) == 48 and len({n for n, _, _ in LEFT + RIGHT}) == 48

W, P = 15.24, 2.54
TOP = (max(len(LEFT), len(RIGHT)) - 1) * P / 2
F = '(effects (font (size 1.27 1.27)))'


def pin(num, name, typ, x, y, ang):
    return (f'\t\t\t(pin {typ} line (at {x:.2f} {y:.2f} {ang}) (length 2.54)\n'
            f'\t\t\t\t(name "{name}" {F})\n\t\t\t\t(number "{num}" {F}))\n')


def prop(k, v, y, hide=False):
    h = " (hide yes)" if hide else ""
    return f'\t\t(property "{k}" "{v}" (at 0 {y:.2f} 0){h} {F})\n'


out = ['(kicad_symbol_lib\n\t(version 20251024)\n\t(generator "mk_cy7c65632.py")\n',
       '\t(symbol "CY7C65632" (exclude_from_sim no) (in_bom yes) (on_board yes)\n',
       prop("Reference", "U", TOP + 2 * P),
       prop("Value", "CY7C65632-48AXC", -TOP - 2 * P),
       prop("Footprint", "Package_QFP:TQFP-48_7x7mm_P0.5mm", -TOP - 3 * P, True),
       prop("Datasheet", "https://www.cypress.com/file/114101/download", -TOP - 4 * P, True),
       prop("Description", "HX2VL 4-port USB 2.0 hub, internal 5 V to 3.3 V regulator, 12 MHz crystal, TQFP-48", -TOP - 5 * P, True),
       '\t\t(symbol "CY7C65632_0_1"\n',
       f'\t\t\t(rectangle (start {-W + P:.2f} {TOP + P:.2f}) (end {W - P:.2f} {-TOP - P:.2f})'
       ' (stroke (width 0.254) (type default)) (fill (type background)))\n\t\t)\n',
       '\t\t(symbol "CY7C65632_1_1"\n']
for i, (n, name, t) in enumerate(LEFT):
    out.append(pin(n, name, t, -W - P, TOP - i * P, 0))
for i, (n, name, t) in enumerate(RIGHT):
    out.append(pin(n, name, t, W + P, TOP - i * P, 180))
out.append('\t\t)\n\t\t(embedded_fonts no)\n\t)\n)\n')
open(sys.argv[1], "w", encoding="utf-8", newline="\n").write("".join(out))
print("wrote", sys.argv[1])
