"""Move the left SATA mounting hole onto the signal-row line in placed boards (2026-12-03).

    python tools/pcbgen/fix_sata_pegs.py Hub_Power/Hub_Power.kicad_pcb EFIS_Back_L/EFIS_Back_L.kicad_pcb ...

The first footprint (mk_sata_fp.py before 2026-12-03) had the left hole at (0, 0) and the
right one at (12.83, 1.00); on the user's parts both pegs sit on the signal-row line. This
puts the left hole at the right one's Y in every placed SATA footprint (back-side ones are
mirrored, Y -1.00), so the pads and the routing do not move. Run with the board closed in
KiCad, then run DRC. Re-run safe.
"""
import re
import sys

FP = '(footprint "GSV2:SATA_7P_Male_Vertical_THT_Assmann_A-SATA7-M-BO"'
PAD = re.compile(r'(\(pad "" thru_hole circle\s*\(at )([-\d.]+) ([-\d.]+)((?: [-\d.]+)?\))')

for path in sys.argv[1:]:
    s = open(path, encoding="utf-8").read()
    out, pos, n = [], 0, 0
    while True:
        i = s.find(FP, pos)
        if i < 0:
            break
        j = s.find("\n\t(footprint ", i + len(FP))
        j = len(s) if j < 0 else j
        fp = s[i:j]
        pads = PAD.findall(fp)
        if len(pads) != 2:
            raise SystemExit("%s: %d mounting pads in a SATA footprint" % (path, len(pads)))
        y_right = [p[2] for p in pads if abs(float(p[1])) > 1][0]
        fp = PAD.sub(lambda m: m.group(1) + m.group(2) + " " + (y_right if float(m.group(2)) == 0 else m.group(3)) + m.group(4), fp)
        out += [s[pos:i], fp]
        pos, n = j, n + 1
    out.append(s[pos:])
    open(path, "w", encoding="utf-8", newline="").write("".join(out))
    print("%s: %d SATA footprint(s), left hole moved to the signal-row line" % (path, n))
