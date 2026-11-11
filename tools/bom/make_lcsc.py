"""Build the LCSC BOM-tool upload from BOM_Glareshield_V2.xlsx.

    python tools/bom/make_lcsc.py BOM_Glareshield_V2.xlsx BOM_Glareshield_V2_LCSC.csv

Columns follow LCSC's BomTemplate. Each BOM part maps to one LCSC part,
checked on lcsc.com on 2026-10-28; parts sharing an LCSC number merge into
one line. Parts not bought at LCSC are listed on stdout and left out.
"""
import csv, sys
from collections import OrderedDict
from openpyxl import load_workbook

SRC, OUT = sys.argv[1], sys.argv[2]

# (part, package) -> (MPN, manufacturer, LCSC number, description)
R = lambda mpn, c, v: (mpn, "UNI-ROYAL", c, "Resistor %s 1%% 1206" % v)
LCSC = {
    ("10k", "1206"): R("1206W4F1002T5E", "C17902", "10k"),
    ("10k 1%", "1206"): R("1206W4F1002T5E", "C17902", "10k"),
    ("100", "1206"): R("1206W4F1000T5E", "C17901", "100R"),
    ("100k", "1206"): R("1206W4F1003T5E", "C17900", "100k"),
    ("1k", "1206"): R("1206W4F1001T5E", "C4410", "1k"),
    ("4.7k", "1206"): R("1206W4F4701T5E", "C17936", "4.7k"),
    ("59k 1%", "1206"): R("1206W4F5902T5E", "C247222", "59k"),
    ("330", "1206"): R("1206W4F3300T5E", "C17930", "330R"),
    ("180", "1206"): R("1206W4F1800T5E", "C17924", "180R"),
    ("2k2", "1206"): R("1206W4F2201T5E", "C17948", "2.2k"),
    ("680", "1206"): R("1206W4F6800T5E", "C17975", "680R"),
    ("620", "1206"): ("1206W4J0621T5E", "UNI-ROYAL", "C25391", "Resistor 620R 5% 1206 (the 1% one is out of stock)"),
    ("2k7 1%", "1206"): R("1206W4F2701T5E", "C17950", "2.7k"),
    ("510", "1206"): R("1206W4F5100T5E", "C17991", "510R"),
    ("560k", "1206"): R("1206W4F5603T5E", "C17993", "560k"),
    ("10k", "SIP-9"): ("4609X-101-103LF", "BOURNS", "C840660", "Resistor network 8 x 10k bussed SIP-9"),
    ("10uF", "1206"): ("CL31A106KAHNNNE", "SAMSUNG", "C9807", "MLCC 10uF 25V X5R 1206"),
    ("10uF/25V", "1206"): ("CL31A106KAHNNNE", "SAMSUNG", "C9807", "MLCC 10uF 25V X5R 1206"),
    ("10uF/10V", "1206"): ("CL31A106KAHNNNE", "SAMSUNG", "C9807", "MLCC 10uF 25V X5R 1206"),
    ("100nF", "1206"): ("CL31B104KBCNNNC", "SAMSUNG", "C24497", "MLCC 100nF 50V X7R 1206"),
    ("1uF", "1206"): ("CL31B105KAHNNNE", "SAMSUNG", "C28322", "MLCC 1uF 25V X7R 1206"),
    ("1uF/25V", "1206"): ("CL31B105KAHNNNE", "SAMSUNG", "C28322", "MLCC 1uF 25V X7R 1206"),
    ("4.7uF/25V", "1206"): ("CL31A475KAHNNNE", "SAMSUNG", "C11044", "MLCC 4.7uF 25V X5R 1206"),
    ("2.2uF/25V", "1206"): ("CL31B225KAHNNNE", "SAMSUNG", "C170102", "MLCC 2.2uF 25V X7R 1206"),
    ("22pF", "1206"): ("1206CG220J500NT", "FH", "C1896", "MLCC 22pF 50V C0G 1206"),
    ("100uF/25V", "radial D6.3"): ("NXA25V100M6.3*11 2.5TP", "SAMYOUNG", "C165558", "Electrolytic 100uF 25V 6.3x11 P2.5"),
    ("100uF/16V", "radial D6.3"): ("NXA25V100M6.3*11 2.5TP", "SAMYOUNG", "C165558", "Electrolytic 100uF 25V 6.3x11 P2.5"),
    ("47uF/16V", "radial D6.3"): ("NXB16V47M5*11 2.5TP", "SAMYOUNG", "C346928", "Electrolytic 47uF 16V 5x11, leads formed to P2.5"),
    ("22uF/16V", "radial D6.3"): ("NXA25V22M5*11 2.5TP", "SAMYOUNG", "C2835672", "Electrolytic 22uF 25V 5x11, leads formed to P2.5"),
    ("LED 1206 warm white", "1206"): ("XL-3216WWC", "XINGLIGHT", "C965830", "LED warm white 2800-3400 K 1206, backlight"),
    ("LED 1206 green", "1206"): ("KT-1206G", "Hubei KENTO Elec", "C14641", "LED green 1206"),
    ("LED 1206 indicator (12V)", "1206"): ("KT-1206G", "Hubei KENTO Elec", "C14641", "LED green 1206"),
    ("LED 1206 indicator (5V LED)", "1206"): ("KT-1206G", "Hubei KENTO Elec", "C14641", "LED green 1206"),
    ("LED 1206 indicator (5V LOGIC)", "1206"): ("KT-1206G", "Hubei KENTO Elec", "C14641", "LED green 1206"),
    ("AO3401A", "SOT-23"): ("AO3401A", "AOS", "C15127", "P-MOSFET 30V 4A SOT-23"),
    ("AO3400A", "SOT-23"): ("AO3400A", "AOS", "C20917", "N-MOSFET 30V 5.7A SOT-23"),
    ("74HC165", "SOIC-16"): ("74HC165D,653", "Nexperia", "C5613", "8-bit PISO shift register SOIC-16"),
    ("TCA9548A", "TSSOP-24"): ("TCA9548APWR", "TI", "C130026", "I2C mux 8 ch TSSOP-24"),
    ("TLC5927", "SOIC-24 wide"): ("TLC5927IDWR", "TI", "C2678742", "16 ch LED sink driver SOIC-24W"),
    ("DRV5033FA Hall switch (SOT-23)", "SOT-23"): ("DRV5033FAQDBZR", "TI", "C2869057", "Omnipolar Hall switch SOT-23"),
    ("TLV758P", "SOT-23-5"): ("TLV75801PDBVR", "TI", "C2877852", "LDO 500 mA adjustable SOT-23-5"),
    ("USBLC6-2SC6", "SOT-23-6"): ("USBLC6-2SC6", "ST", "C7519", "USB ESD protection SOT-23-6"),
    ("TPS2115A", "TSSOP-8"): ("TPS2115APWR", "TI", "C70287", "Power mux TSSOP-8"),
    ("12MHz", "SMD 7 x 5"): ("7050 12M 18PF 30PPM", "SOSET", "C6071585", "Crystal 12 MHz 18 pF 7050 4-pad"),
    ("SS34", "SMA"): ("SS34", "MDD", "C8678", "Schottky 40V 3A SMA"),
    ("1N4148W", "SOD-123"): ("1N4148W-7-F", "Diodes", "C83528", "Diode 1N4148W SOD-123"),
    ("BAT43W", "SOD-123"): ("BAT43W-7-F", "Diodes", "C134398", "Schottky BAT43W SOD-123"),
    ("SB560", "DO-201AD"): ("SB560", "Good-Ark", "C180188", "Schottky 60V 5A DO-201AD"),
    ("JST VH B4P-VH 4-pin 3.96 mm, vertical", "THT"): ("B4P-VH(LF)(SN)", "JST", "C160317", "JST VH 4-pin header"),
    ("USB-A receptacle, vertical THT (Molex 105057)", "THT"): ("1050570001", "MOLEX", "", "USB-A receptacle vertical THT"),
    ("G5V-2 12V", "DIP-8 THT"): ("G5V-2-DC12", "OMRON", "C28089", "Signal relay DPDT 12 V coil"),
}
# Out of stock at LCSC on 2026-10-28, or already bought: printed, not uploaded.
ELSEWHERE = {"MF-RHT050": "in hand", "MF-RHT070": "out of stock at LCSC: the user buys them on AliExpress",
             "R-78E5.0-1.0": "in hand: 2 RECOM R-78E5.0-1.0 + 4 CUI P78A05-1000 (same pinout, 8-28 V in)",
             "APEM MJTP1243 (small Korry)": "in hand",
             "PEC11R-4230F-N0024": "already bought",
             "MF-RHT200": "in hand", "CY7C65632-48AXC": "DigiKey order (LCSC not checked)", "649 1%": "DigiKey order (LCSC not checked)", "Tactile 6 x 6 mm, H 5 mm (TE 1825910-6)": "in hand",
             "USB-B receptacle, horizontal THT": "in hand",
             "DC jack 2.1/5.5 mm, PJ-102A footprint": "in hand, same jacks as V1, RMP and OVHD"}
# Parts the user already owns (2026-11-10/11): left out of the upload even though LCSC sells them.
OWNED = {"TCA9548A": "in hand", "TLC5927": "in hand", "TPS2115A": "in hand",
         "100uF/25V": "in hand", "100uF/16V": "in hand",
         "LED 1206 green": "in hand (AliExpress)", "LED 1206 indicator (12V)": "in hand (green, AliExpress)",
         "LED 1206 indicator (5V LED)": "in hand (green, AliExpress)", "LED 1206 indicator (5V LOGIC)": "in hand (green, AliExpress)",
         "RP2040-Zero": "in hand", "SATA 7P male 180 deg DIP": "in hand",
         "LED 1206 warm white": "about 120 in hand (AliExpress), the boards need 140"}
ELSEWHERE.update(OWNED)
# Backlight LEDs: at least 200, enough for every board and for mistakes
BACKLIGHT_MIN = 200
# Pin headers are bought as 1 x 40 strips and cut.
HEADERS = {"vertical": ("2.54-1*40P", "BOOMELE", "C2337", "Pin header 1x40 2.54 mm straight, cut to length"),
           "horizontal": ("2.54-1*40P", "BOOMELE", "C2334", "Pin header 1x40 2.54 mm right angle, cut to length")}

wb = load_workbook(SRC)
copies = {r[0]: r[2] for r in wb["Boards"].iter_rows(min_row=2, values_only=True) if r[0] and isinstance(r[2], int)}
need = OrderedDict(); pins = {"vertical": 0, "horizontal": 0}; skipped = OrderedDict()
for sheet, n in copies.items():
    for r in wb[sheet].iter_rows(min_row=2, values_only=True):
        if not r[0]:
            continue
        key, qty = (r[0], r[1]), r[5] * n
        if r[0].startswith("Pin header"):
            w = int(r[0].split()[2].split("x")[1])
            pins[r[0].split()[-1]] += w * qty
        elif r[0] in OWNED:
            skipped[r[0]] = skipped.get(r[0], 0) + qty
        elif key in LCSC:
            need[LCSC[key]] = need.get(LCSC[key], 0) + qty
        else:
            skipped[r[0]] = skipped.get(r[0], 0) + qty
for k, p in pins.items():
    if p:
        need[HEADERS[k]] = -(-p // 40)
bl = LCSC[("LED 1206 warm white", "1206")]
if "LED 1206 warm white" not in OWNED:
    need[bl] = max(need.get(bl, 0), BACKLIGHT_MIN)

with open(OUT, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["Quantity", "Manufacture Part Number", "Manufacturer(optional)", "Description(optional)",
                "LCSC Part Number(optional)", "Package(optional)", "Customer Part Number(optional)"])
    for (mpn, mfr, c, desc), q in need.items():
        w.writerow([q, mpn, mfr, desc, c, "", ""])
print("lines", len(need), "| header pins", pins)
for p, q in skipped.items():
    print("not in the upload:", q, p, "-", ELSEWHERE.get(p, "not sold by LCSC or ordered already"))
