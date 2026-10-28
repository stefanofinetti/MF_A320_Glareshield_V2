#!/bin/sh
# Export each V2 schematic's BOM with kicad-cli, then build BOM_Glareshield_V2.xlsx
# and the LCSC upload BOM_Glareshield_V2_LCSC.csv.
#   sh tools/bom/export_bom.sh
set -e
cd "$(dirname "$0")/../.."
KICAD_CLI=${KICAD_CLI:-"/c/Program Files/KiCad/10.0/bin/kicad-cli.exe"}
OUT=$(mktemp -d)
for d in FCU EFIS_Left EFIS_Back Hub_Power OLED_Carrier OLED_Carrier_1 PushPull_Buttons PushPull_Encoder; do
  "$KICAD_CLI" sch export bom --fields 'Reference,Value,Footprint,${QUANTITY},${DNP},Description' \
    --labels 'Refs,Value,Footprint,Qty,DNP,Description' --group-by 'Value,Footprint' \
    --exclude-dnp -o "$OUT/$d.csv" "$d/$d.kicad_sch"
done
python tools/bom/make_bom.py "$OUT" BOM_Glareshield_V2.xlsx
python tools/bom/make_lcsc.py BOM_Glareshield_V2.xlsx BOM_Glareshield_V2_LCSC.csv
