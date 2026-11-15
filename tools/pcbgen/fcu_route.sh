#!/bin/sh
# Route the FCU section board from an unrouted copy (placement, keepouts and the USB-C slot on
# it), 2026-11-15. Run from the repository root:
#   sh tools/pcbgen/fcu_route.sh unrouted.kicad_pcb out.kicad_pcb workdir
# What the plain route_board.sh misses on the FCU:
#  * Freerouting ignores the 0.5 mm copper-to-edge rule: edge_strips.py gives it rule areas
#    along every outline line, removed again after the import (thousands of them slow the DRC);
#  * GND stays only on the U and J pins (dsn_drop_net.py KEEP=U,J); the pins it drops lose
#    the power class, so the DSN clearance goes from 0.2 to 0.25 everywhere (GND is 0.25);
#  * what Freerouting leaves open, grid-routed before the fence and pours close the way;
#  * the fence round the Korry cavities (fence.py, the FCU's own list);
#  * the corridor between the slot and the Zero window (slot_corridor.py), Freerouting's
#    neck-downs under 0.15 mm widened, the GND pads and islands the pours miss (finish_board.py,
#    gnd_islands.py).
set -e
IN=$1; OUT=$2; W=$3
KPY="C:/Program Files/KiCad/10.0/bin/python.exe"
KCLI="/c/Program Files/KiCad/10.0/bin/kicad-cli.exe"
FR=$(ls /c/Users/sfine/Documents/KiCad/10.0/3rdparty/plugins/app_freerouting_kicad-plugin/jar/freerouting-*.jar | tail -1)
D=tools/pcbgen
Q='image handler\|duplicate image\|memory leak\|destructor'
mkdir -p "$W"
cp "$IN" "$OUT"
"$KPY" -u $D/edge_strips.py "$OUT" 0.6 2>&1 | grep -v "$Q"
"$KPY" -c "import pcbnew; b=pcbnew.LoadBoard(r'$OUT'); pcbnew.ExportSpecctraDSN(b, r'$W/board.dsn')" 2>&1 | grep -v "$Q" || true
python $D/dsn_drop_net.py "$W/board.dsn" "$W/nognd.dsn" GND "${KEEP:-U,J}"
python - "$W/nognd.dsn" <<'EOF'
import sys
p = sys.argv[1]; s = open(p).read()
print("DSN clearance 0.2 -> 0.25 in", s.count("(clearance 200)"), "rules")
open(p, "w").write(s.replace("(clearance 200)", "(clearance 250)"))
EOF
java -jar "$FR" --gui.enabled=false --router.optimizer.enabled=false -de "$W/nognd.dsn" -do "$W/board.ses" -mp 40 > "$W/fr.log" 2>&1
grep "Auto-routing stage completed" "$W/fr.log" | sed 's/.*completed: /freerouting: /'
"$KPY" -u $D/ses_import.py "$OUT" "$W/board.ses" 2>&1 | grep -v "$Q" | tail -1
# what Freerouting left open: a grid route now, before the fence and the pours close the way
"$KCLI" pcb drc --format json --schematic-parity -o "$W/drc0.json" "$OUT" > /dev/null 2>&1 || true
python - "$W/drc0.json" > "$W/open.txt" <<'EOF2'
import json, re, sys
seen = set()
for v in json.load(open(sys.argv[1]))["unconnected_items"]:
    for i in v["items"]:
        m = re.match(r"Pad (\S+) \[([^\]]+)\] of (\S+) on", i["description"])
        if m and m.group(2) != "GND" and (m.group(3), m.group(1)) not in seen:
            seen.add((m.group(3), m.group(1)))
            print(m.group(3), m.group(1))
EOF2
while read REF PAD; do
    "$KPY" -u $D/astar_route.py "$OUT" "$REF" "$PAD" 0.25 0.2 0.6 0.3 2>&1 | grep -E "NO PATH|path len" | sed "s/^/open $REF.$PAD: /"
done < "$W/open.txt"
"$KPY" -u $D/fence.py "$OUT" 2>&1 | grep -v "$Q" | tail -1
"$KPY" -u $D/stitch.py "$OUT" 4 2>&1 | grep -v "$Q" | tail -1
"$KPY" -u $D/pour.py "$OUT" 2>&1 | grep -v "$Q" | tail -1
"$KPY" -u $D/stitch.py "$OUT" 4 2>&1 | grep -v "$Q" | tail -1
"$KPY" -u $D/rule_area_vias.py "$OUT" 2>&1 | grep -v "$Q"
"$KPY" -u $D/edge_strips.py "$OUT" --remove 2>&1 | grep -v "$Q"
"$KPY" -u $D/slot_corridor.py "$OUT" 2>&1 | grep -v "$Q"
"$KPY" - "$OUT" <<'EOF' 2>&1 | grep -v "image handler\|memory leak\|destructor"
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); n = 0
for t in b.GetTracks():
    if t.GetClass() == "PCB_TRACK" and t.GetWidth() < pcbnew.FromMM(0.15):
        t.SetWidth(pcbnew.FromMM(0.15)); n += 1
b.Save(sys.argv[1]); print("neck-downs widened to 0.15:", n)
EOF
"$KCLI" pcb drc --format json --schematic-parity --refill-zones --save-board -o "$W/drc1.json" "$OUT" > /dev/null 2>&1 || true
"$KPY" -u $D/finish_board.py "$OUT" "$W/drc1.json" 2>&1 | grep -v "$Q" | tail -8
"$KPY" -u $D/gnd_islands.py "$OUT" 2>&1 | grep -v "$Q" | tail -4
"$KPY" -u $D/silk_values.py "$OUT" 2>&1 | grep -v "$Q" | tail -1
"$KPY" -u $D/slot_silk.py "$OUT" 2>&1 | grep -v "$Q" | tail -1
"$KCLI" pcb drc --format json --schematic-parity --refill-zones --save-board -o "$W/drc.json" "$OUT" > /dev/null 2>&1 || true
python - "$W/drc.json" <<'EOF'
import json, sys, collections
d = json.load(open(sys.argv[1]))
for k in ("violations", "unconnected_items", "schematic_parity"):
    v = d.get(k, [])
    print(k, len(v), collections.Counter(x["type"] for x in v).most_common(8))
for v in d["violations"] + d["unconnected_items"]:
    print("  ", v["type"], " | ".join("%s @(%.2f,%.2f)" % (i["description"][:60], i["pos"]["x"], i["pos"]["y"]) for i in v["items"]))
EOF
