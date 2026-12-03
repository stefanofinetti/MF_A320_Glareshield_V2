import csv, re, sys, os, json
from collections import OrderedDict
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

SRC = sys.argv[1]; OUT = sys.argv[2]
BOARDS = [  # sheet, csv, copies, why
    ("FCU", "FCU", 1, "FCU section board"),
    ("EFIS", "EFIS_Left", 2, "EFIS L and R: same schematic, the R board is the mirror image"),
    ("EFIS_Back", "EFIS_Back_L", 2, "one back board per EFIS: EFIS_Back_L and EFIS_Back_R, the same schematic"),
    ("Hub_Power", "Hub_Power", 1, "FCU hub"),
    ("OLED_Carrier", "OLED_Carrier", 2, "one per strip of three OLEDs (L1-L3, R1-R3)"),
    ("OLED_Carrier_1", "OLED_Carrier_1", 2, "one-glass carrier for the EFIS QNH display, one per EFIS"),
    ("PushPull_Buttons", "PushPull_Buttons", 6, "one per knob: SPD, HDG, ALT, V/S, BARO x 2"),
    ("PushPull_Encoder", "PushPull_Encoder", 6, "one per knob: SPD, HDG, ALT, V/S, BARO x 2"),
]
# Parts on no schematic: the rockers sit in the back wall and reach the boards
# through screw terminals.
OFF_BOARD = [
    ("Rocker KCD1 DPDT ON-ON, 6-pin, 15 x 21 mm snap-in", "panel mount", 1, "Hub master switch, wired to Hub J8"),
    ("Rocker KCD1 DPDT ON-OFF-ON, 6-pin, 15 x 21 mm snap-in", "panel mount", 2, "EFIS LOCAL / OFF / FCU, wired to EFIS_Back_L/_R J6"),
]
NOTES = {
    "SATA 7P male 180 deg DIP": "Assmann A-SATA/7-M-BO-A-01-03-R or clone (in hand)",
    "G5V-2 12V": "Omron G5V-2-DC12, LCSC C28089",
    "DRV5033FA Hall switch (SOT-23)": "Ordered as DRV5033AJQDBZRQ1 (AJ thresholds fit, see docs; FA out of stock until 2027-02)",
    "LED 1206 indicator (5V LED)": "green, with a 220R (2026-12-03)",
    "LED 1206 indicator (5V LOGIC)": "green, with a 220R (2026-12-03)",
    "LED 1206 indicator (12V)": "with a 1k (2026-12-03)",
    "LED 1206 warm white": "Broadcom ASMD-CWG7-NX7J2, 3014 2700 K, on the 1206 hand-solder pads (DigiKey, 2026-11-17)",
}


def part(value, fp, desc):
    f = fp.split(":")[-1]
    if f.startswith("LED_1206"):
        for c in ("green", "orange", "warm white"):
            if value.lower().startswith(c):
                return "LED 1206 %s" % c
        return "LED 1206 indicator (%s)" % value
    if f.startswith("SATA_7P_Male"):
        return "SATA 7P male 180 deg DIP"
    if f.startswith("PinHeader"):
        m = re.search(r"PinHeader_(\d+x\d+)_P([\d.]+)mm_(\w+)", f)
        return "Pin header %s %s mm %s" % (m.group(1), m.group(2), m.group(3).lower())
    if f.startswith("JST_VH"):
        n = re.search(r"B(\d+)P-VH", f).group(1)
        return "JST VH B%sP-VH %s-pin 3.96 mm, vertical" % (n, n)
    if f.startswith("USB_A"): return "USB-A receptacle, vertical THT (Molex 105057)"
    if f.startswith("USB_B"): return "USB-B receptacle, horizontal THT"
    if f.startswith("Barrel_Jack"): return "DC jack 2.1/5.5 mm, PJ-102A footprint"
    if f.startswith("TerminalBlock"):
        return "Screw terminal %s-way 5.08 mm" % re.search(r"MKDS-1,5-(\d+)", f).group(1)
    if f.startswith("FPC_SH1106"): return "OLED 1.3in SH1106 bare glass, 30-pin FPC"
    if "APEM_MJTP1243" in f: return "APEM MJTP1243 (small Korry)"
    if f.startswith("SW_PUSH_6mm_H5mm"): return "Tactile 6 x 6 mm, H 5 mm (TE 1825910-6)"
    if f.startswith("G-Switch"): return "G-Switch PS-7054DVB-6PN"
    if f.startswith("Rotary_SW_8x1"): return "Rotary switch 1P8T"
    if f.startswith("Toggle_Switch"): return "E-Switch 100AWSP3T1B4M2RE, ON-OFF-ON"
    if value == "DRV5033FA":
        return "DRV5033FA Hall switch (%s)" % ("TO-92" if "TO-92" in f else "SOT-23")
    return value


PKG = (("_1206_", "1206"), ("CP_Radial_D6.3mm", "radial D6.3"), ("SOT-23-6", "SOT-23-6"),
       ("SOT-23-5", "SOT-23-5"), ("SOT-23", "SOT-23"), ("SOIC-16", "SOIC-16"),
       ("TSSOP-24", "TSSOP-24"), ("TSSOP-8", "TSSOP-8"), ("TQFP-48", "TQFP-48"), ("SSOP-28", "SSOP-28"),
       ("D_SMA", "SMA"), ("SOD-123", "SOD-123"), ("DO-201AD", "DO-201AD"),
       ("R_Array_SIP9", "SIP-9"), ("TO-92", "TO-92"), ("MF-RHT", "radial THT"),
       ("R-78E", "SIP-3 THT"), ("TLC5927", "SOIC-24 wide"), ("Crystal_SMD", "SMD 7 x 5"),
       ("G5V-2", "DIP-8 THT"), ("RP2040-Zero", "castellated module"))


def pkg(fp):
    f = fp.split(":")[-1]
    for k, v in PKG:
        if k in f:
            return v
    return "THT"


thin = Side(style="thin", color="BFBFBF")
BRD = Border(left=thin, right=thin, top=thin, bottom=thin)
HF = Font(name="Arial", bold=True, color="FFFFFF"); HFILL = PatternFill("solid", fgColor="1F3864")
F = Font(name="Arial", size=10); BOLD = Font(name="Arial", size=10, bold=True)
INPUT = Font(name="Arial", size=10, color="0000FF"); NOTE = Font(name="Arial", size=9, italic=True)


def header(ws, cols, widths):
    for i, (c, w) in enumerate(zip(cols, widths), 1):
        x = ws.cell(row=1, column=i, value=c); x.font = HF; x.fill = HFILL; x.border = BRD
        x.alignment = Alignment(vertical="center", wrap_text=True)
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "A2"; ws.row_dimensions[1].height = 30


wb = Workbook()
tot = wb.active; tot.title = "Total"
bs = wb.create_sheet("Boards")
header(bs, ["Board sheet", "KiCad schematic", "Copies", "Why"], [20, 34, 9, 70])
for i, (sh, src, n, why) in enumerate(BOARDS, 2):
    for c, v in enumerate([sh, "%s/%s.kicad_sch" % (src, src), n, why], 1):
        x = bs.cell(row=i, column=c, value=v); x.border = BRD; x.font = INPUT if c == 3 else F
bs.cell(row=len(BOARDS) + 3, column=1, value="Blue = copies of each board; change them and every total follows.").font = NOTE

order = OrderedDict(); check = {}
for idx, (sh, src, n, why) in enumerate(BOARDS, 2):
    ws = wb.create_sheet(sh)
    header(ws, ["Part", "Package", "Value / label", "Refs", "Description", "Qty per board", "Copies", "Total", "Footprint"],
           [44, 16, 22, 24, 50, 9, 8, 8, 46])
    rows = list(csv.DictReader(open(os.path.join(SRC, src + ".csv"), encoding="utf-8")))
    for r, d in enumerate(rows, 2):
        p = part(d["Value"], d["Footprint"], d["Description"]); k = pkg(d["Footprint"])
        vals = [p, k, d["Value"], d["Refs"], d["Description"].replace("�", " deg"), int(d["Qty"]),
                "=Boards!$C$%d" % idx, "=F%d*G%d" % (r, r), d["Footprint"].split(":")[-1]]
        for c, v in enumerate(vals, 1):
            x = ws.cell(row=r, column=c, value=v); x.font = F; x.border = BRD
        order.setdefault((p, k), None)
        check[(p, k)] = check.get((p, k), 0) + int(d["Qty"]) * n
    ws.auto_filter.ref = "A1:I%d" % (len(rows) + 1)

cols = ["Part", "Package"] + [b[0] for b in BOARDS] + ["Off-board", "Total", "Note"]
header(tot, cols, [52, 16] + [10] * len(BOARDS) + [10, 9, 60])
oc = 3 + len(BOARDS)
items = [(p, k, None, NOTES.get(p, "")) for (p, k) in order] + OFF_BOARD
for r, (p, k, q, note) in enumerate(items, 2):
    tot.cell(row=r, column=1, value=p); tot.cell(row=r, column=2, value=k)
    for j, b in enumerate(BOARDS, 3):
        sh = b[0]
        tot.cell(row=r, column=j,
                 value=0 if q is not None else
                 "=SUMIFS('%s'!$H:$H,'%s'!$A:$A,$A%d,'%s'!$B:$B,$B%d)" % (sh, sh, r, sh, r))
    tot.cell(row=r, column=oc, value=q or 0)
    tot.cell(row=r, column=oc + 1, value="=SUM(C%d:%s%d)" % (r, get_column_letter(oc), r))
    tot.cell(row=r, column=oc + 2, value=note)
    if q is not None:
        check[(p, k)] = q
    for c in range(1, len(cols) + 1):
        x = tot.cell(row=r, column=c); x.border = BRD
        x.font = INPUT if c == oc else BOLD if c == oc + 1 else F
        if 3 <= c <= oc + 1:
            x.number_format = '0;-0;"-"'
last = len(items) + 1
tot.auto_filter.ref = "A1:%s%d" % (get_column_letter(len(cols)), last)
tot.cell(row=last + 2, column=1, value="Board columns sum each board sheet (qty per board x copies from Boards). Blue Off-board = parts on no schematic. No spares included.").font = NOTE
tot.cell(row=last + 3, column=1, value="Source: kicad-cli BOM export of the V2 schematics, 2026-10-28.").font = NOTE
wb.calculation.fullCalcOnLoad = True
wb.save(OUT)
json.dump({"%s | %s" % k: v for k, v in check.items()}, open(os.path.join(SRC, "check.json"), "w"), indent=0)
print("rows", len(items))
