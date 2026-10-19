"""First FCU board: outline, holes and every part whose place the panel fixes.

  "C:/Program Files/KiCad/10.0/bin/python.exe" fcu_pcb.py <netlist> <geo.json> <out.kicad_pcb>

The netlist is `kicad-cli sch export netlist --format kicadsexpr` of FCU.kicad_sch, and
geo.json comes from fc_export.py. The KiCad top side faces the panel, so the top view
is the front view. Parts with no fixed place yet are parked off the board, on the side
they belong to. Regenerating overwrites the board: once it is edited by hand, the
.kicad_pcb is the source.
"""
import json, sys
from pcbkit import Kit, refkey, EDGE, LEG, KOR, OLED, STK

NET, GEO, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
k = Kit(NET, OUT)
geo = json.load(open(GEO))

# outline = the clear diffuser, shaft holes as cut-outs
k.poly(geo["outline"][0], EDGE)
for X, Y, r in geo["knob_holes"]:
    k.circle(X, Y, r, EDGE)
# reference drawings, all seen from the front
for p in geo["legends"]:
    k.poly(p, LEG, 0.05)
for X, Y, r in geo["button_holes"]:
    k.circle(X, Y, r, LEG, 0.05)
for p in geo["korry"]:
    k.poly(p, KOR, 0.1)
for p in geo["oled_pocket"]:
    k.poly(p, OLED, 0.1)
for x1, x2 in [(-106.75, -3.25), (3.25, 106.75)]:       # three 34.5 mm glasses butted, per strip
    k.rect(x1, 16.35, x2, 39.35, OLED, 0.15)
    for n in (1, 2):
        k.poly([(x1 + 34.5 * n, 16.35), (x1 + 34.5 * n, 39.35)], OLED, 0.05, closed=False)
    k.note("OLED carrier = glass strip, parts on its back, FPCs fold round the bottom edge", x1 + 3, 41.5, OLED, 1.2)
for X, Y, r in geo["knob_holes"]:
    k.circle(X, Y, 14.0, STK, 0.1)                       # disc Ø26 + 1 mm, back side
    k.note("disc zone", X - 3, Y - 15.5, STK, 1.0)
k.note("Dwgs.User = panel legends and button holes · Cmts.User = Korry walls (copper + vias under them, no pads) · "
       "Eco1.User = OLED glasses / carriers · Eco2.User = push/pull disc Ø26 + 1 mm, back side: G-Switches only",
       -128, -50, LEG, 1.5)

# mounting holes: H1-H6 panel bosses, H7-H22 stack pillars
bosses = sorted(b for b in geo["bosses"] if b[2] > 2.9)
pillars = [b for b in geo["bosses"] if b[2] < 2.9]
knobs = sorted(geo["knob_holes"])                          # SPD, HDG, ALT, V/S from left
pillars.sort(key=lambda b: (min(range(4), key=lambda i: abs(b[0] - knobs[i][0])), -b[1], b[0]))
for i, (X, Y, _) in enumerate(bosses + pillars):
    k.put(f"H{i + 1}", X, Y)

# Korry: switch under the septum, green annunciator above, legend LED below (as on the real unit)
KORRY = {"LOC": (-45.5, -35.5, 3.9), "AP1": (-11.55, -13.25, 5.6), "AP2": (11.55, -13.25, 5.6),
         "ATHR": (0.0, -33.25, 5.6), "EXPED": (46.0, -35.5, 3.9), "APPR": (99.0, -35.5, 3.9)}
for name, (X, Y, d) in KORRY.items():
    k.put(k.one(f"KORRY {name}"), X, Y)
    k.put(k.one(f"green {name}"), X, Y + d)
    k.put(k.one(f"orange {name}"), X, Y - d)

# 6 x 6 tactiles in the button holes
for v, (X, Y, _) in zip(["SPD/MACH", "HDG/TRK", "METRIC ALT"], sorted(geo["button_holes"])):
    k.put(k.one(v), X, Y)

# push/pull: PULL G-Switch pair above and below each shaft on the back, stack headers above
for name, (X, Y, _) in zip(["SPD", "HDG", "ALT", "VS"], knobs):
    refs = sorted(k.comps, key=refkey)
    pulls = [r for r in refs if r.startswith("SW") and k.comps[r]["value"].upper().startswith(name + " PULL")]
    for r, dy in zip(pulls, (10.0, -10.0)):
        k.put(r, X, Y + dy, back=True)
    hdr = [r for r in refs if r.startswith("J") and k.comps[r]["value"].upper().startswith(name + " ")]
    for r, dx in zip(hdr, (-5.0, 5.0)):                    # clear of the pillars and the Korry
        k.put(r, X + dx, Y + 18.5, rot=90, back=True)

# OLED carrier headers on the glass seams (strip centre ± 17.25)
for r, X in zip(["J15", "J16", "J17", "J18"], [-72.25, -37.75, 37.75, 72.25]):
    k.put(r, X, 27.85)

# everything else waits off the board: panel-side LEDs below it, back-side parts to the right
leds = [r for r in sorted(k.comps, key=refkey) if r not in k.placed and r.startswith("D")]
for i, r in enumerate(leds):
    k.put(r, -125 + (i % 25) * 10, -62 - (i // 25) * 6)
for r in sorted(k.comps, key=refkey):
    if r not in k.placed:
        k.park(r, 140, 260, 44)
k.save()
