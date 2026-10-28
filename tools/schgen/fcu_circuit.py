"""FCU section board."""
import sys
import schgen as g
from schgen import place, text, R, C, CP, flag, LED1206

OUT, LIB = sys.argv[1], sys.argv[2]
g.PROJ = "FCU"
g.LOCAL_LIBS["GSV2"] = LIB

MJTP = "Button_Switch_THT:SW_PUSH_1P1T_6x3.5mm_H4.3_APEM_MJTP1243"
TE6 = "Button_Switch_THT:SW_PUSH_6mm_H5mm"
SOT23 = "Package_TO_SOT_SMD:SOT-23"
SOIC16 = "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm"
VH4 = "Connector_JST:JST_VH_B4P-VH_1x04_P3.96mm_Vertical"
XH5 = "Connector_JST:JST_XH_B5B-XH-A_1x05_P2.50mm_Vertical"
SIP9 = "Resistor_THT:R_Array_SIP9"

KORRY = [("LOC", MJTP, "small"), ("AP1", TE6, "large"), ("AP2", TE6, "large"),
         ("ATHR", TE6, "large"), ("EXPED", MJTP, "small"), ("APPR", MJTP, "small")]
BUTTONS = ["SPD_MACH", "HDG_TRK", "METRIC_ALT"]
KNOBS = ["SPD", "HDG", "ALT", "VS"]
OLEDS = ["L1", "L2", "L3", "R1", "R2", "R3"]       # two strips of three, left / right of the centre bar

# ---- 1. MCU -----------------------------------------------------------
text("1 · RP2040-ZERO", 15, 18)
text("Fed by its own USB-C from the hub. 5V pin = VBUS: unused.", 15, 23, 1.5)
place("GSV2:RP2040-Zero", "U1", "RP2040-Zero", "GSV2:RP2040-Zero", 50, 62, {
    "1": "SDA", "2": "SCL",
    "3": "SPD_ENC_A", "4": "SPD_ENC_B", "5": "HDG_ENC_A", "6": "HDG_ENC_B",
    "7": "ALT_ENC_A", "8": "ALT_ENC_B", "9": "VS_ENC_A", "10": "VS_ENC_B",
    "11": "SR_LATCH", "12": "SR_CLK", "13": "SR_DATA",
    "14": "TLC_SDI", "15": "TLC_CLK", "16": "TLC_LE",
    "17": "PWM_INTEG", "18": "PWM_ANN", "19": "TCA_RST", "20": "NC",
    "21": "+3V3", "22": "GND", "23": "NC"})
C("C1", "10uF", 15, 70, "+3V3")
C("C2", "100nF", 32, 70, "+3V3")
for i, s in enumerate(["GP0 SDA · GP1 SCL (TCA9548A)", "GP2-GP9 encoders SPD, HDG, ALT, V/S (A/B)",
                       "GP10/11/12 74HC165 latch/clock/data", "GP13/14/15 TLC5927 SDI/CLK/LE",
                       "GP26 PWM integral · GP27 PWM annunciators", "GP28 TCA9548A reset · GP29 spare"]):
    text(s, 15, 105 + i * 4, 1.5)

# ---- 2. inputs --------------------------------------------------------
text("2 · INPUTS — 3 × 74HC165, MobiFlight input shift register, 10k pull-ups, every switch to GND", 150, 18)
chips = [
    ("U2", [f"KORRY_{k}" for k, _, _ in KORRY] + ["BTN_SPD_MACH", "BTN_HDG_TRK"]),
    ("U3", ["BTN_METRIC_ALT", "SPD_PUSH", "SPD_PULL", "HDG_PUSH", "HDG_PULL", "ALT_PUSH", "ALT_PULL", "VS_PUSH"]),
    ("U4", ["VS_PULL", "ALT_100_1000", "IN_SPARE1", "IN_SPARE2", "IN_SPARE3", "IN_SPARE4", "IN_SPARE5", "IN_SPARE6"]),
]
for i, (ref, ins) in enumerate(chips):
    x, y = 150 + i * 80, 62
    ds = f"SR_CHAIN{i + 1}" if i < 2 else "GND"
    q7 = "SR_DATA" if i == 0 else f"SR_CHAIN{i}"
    nets = {"1": "SR_LATCH", "2": "SR_CLK", "7": "NC", "8": "GND", "9": q7, "10": ds, "15": "GND", "16": "+3V3"}
    for k, pin in enumerate(["11", "12", "13", "14", "3", "4", "5", "6"]):
        nets[pin] = ins[k]
    place("74xx:74HC165", ref, "74HC165", SOIC16, x, y, nets)
    rn = {"1": "+3V3"}
    for k in range(8):
        rn[str(k + 2)] = ins[k]
    place("Device:R_Network08", f"RN{i + 1}", "10k", SIP9, x, y + 48, rn, desc="8 x 10k bussed, SIP-9")
    C(f"C{3 + i}", "100nF", x + 25, y + 10, "+3V3")
text("Chain: U2 Q7 → GP12. U4 is the last, DS to GND. Bit order: U2 D0 first.", 150, 140, 1.5)

# ---- 3. backlight -----------------------------------------------------
text("3 · INTEGRAL BACKLIGHT — all warm white LED strings on +12V_SEC, one low-side MOSFET", 420, 18)
text("Korry, panel legend and button LEDs: sheet Backlight. +5V_LED now feeds the annunciators only.", 420, 23, 1.5)
place("Transistor_FET:AO3400A", "Q3", "AO3400A", SOT23, 560, 120, {"1": "BL_G", "2": "GND", "3": "BL_RET"})
R("R20", "100", 540, 115, "PWM_INTEG", "BL_G")
R("R21", "100k", 575, 130, "BL_G", "GND")

# ---- 4. switches + push/pull stacks -----------------------------------
text("4 · SWITCHES — small Korry APEM MJTP1243, large Korry (AP1/AP2/A-THR) TE 1825910-6, buttons 6 x 6 mm tactile", 150, 153)
for i, (k, fp, size) in enumerate(KORRY):
    place("Switch:SW_Push", f"SW{i + 1}", f"KORRY {k}", fp, 160 + i * 40, 172, {"1": f"KORRY_{k}", "2": "GND"},
          desc=f"{size} Korry")
for i, b in enumerate(BUTTONS):
    place("Switch:SW_Push", f"SW{7 + i}", b.replace("_", "/", 1) if b != "METRIC_ALT" else "METRIC ALT", TE6,
          160 + (6 + i) * 40, 172, {"1": f"BTN_{b}", "2": "GND"}, desc="6 x 6 mm tactile")
HDR3 = "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical"
HDR2 = "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical"
GSW = "GSV2:G-Switch_PS-7054DVB-6PN"
text("PULL pairs — two G-Switch PS-7054DVB-6PN per knob on the back of this board, either side of the shaft, in parallel", 150, 188, 1.5)
for i, k in enumerate(KNOBS):
    for j in range(2):
        place(GSW, f"SW{10 + 2 * i + j}", f"{k} PULL", GSW, 165 + (2 * i + j) * 40, 205,
              {"1": f"{k}_PULL", "2": "GND", "3": "NC", "4": "NC", "5": "NC", "6": "NC"})
text("Stacks — encoder board on 3-pin 2.54 header (A, B, GND), push board on 2-pin 2.54 header (PUSH, GND)", 150, 222, 1.5)
for i, k in enumerate(KNOBS):
    x = 170 + i * 85
    place("Connector_Generic:Conn_01x03", f"J{1 + i}", f"{k} ENC", HDR3, x, 240,
          {"1": f"{k}_ENC_A", "2": f"{k}_ENC_B", "3": "GND"})
    place("Connector_Generic:Conn_01x02", f"J{11 + i}", f"{k} PUSH", HDR2, x, 256, {"1": f"{k}_PUSH", "2": "GND"})
    R(f"R{1 + 2 * i}", "10k", x + 22, 238, "+3V3", f"{k}_ENC_A")
    R(f"R{2 + 2 * i}", "10k", x + 40, 238, "+3V3", f"{k}_ENC_B")
place("Sensor_Magnetic:DRV5033FAxDBZ", "U7", "DRV5033FA", "Package_TO_SOT_SMD:SOT-23", 520, 160,
      {"1": "+3V3", "2": "ALT_100_1000", "3": "GND"},
      desc="Omnipolar Hall switch, SOT-23 on the panel side, under the magnet of the ALT ring rotor")
C("C12", "100nF", 562, 160, "+3V3")
text("ALT 100/1000: Hall U7 (SOT-23, panel side) under", 440, 152, 1.5)
text("the magnet on the ring rotor, about 2 mm air gap.", 440, 156, 1.5)


# ---- 5. TCA9548A + OLEDs ----------------------------------------------
text("5 · OLEDs — two strips of three bare 1.3\" SH1106 glasses on carriers (L1-L3, R1-R3), TCA9548A at 0x70, channels 0-5, all at 0x3C", 15, 265)
tca = {"1": "GND", "2": "GND", "21": "GND", "3": "TCA_RST", "12": "GND", "22": "SCL", "23": "SDA", "24": "+3V3"}
for i in range(8):
    sd, sc = str(4 + 2 * i if i < 4 else 13 + 2 * (i - 4)), str(5 + 2 * i if i < 4 else 14 + 2 * (i - 4))
    tca[sd] = f"{OLEDS[i]}_SDA" if i < 6 else "NC"
    tca[sc] = f"{OLEDS[i]}_SCL" if i < 6 else "NC"
place("Interface_Expansion:TCA9548APWR", "U5", "TCA9548A", "Package_SO:TSSOP-24_4.4x7.8mm_P0.65mm", 45, 320, tca)
R("R30", "4.7k", 15, 375, "+3V3", "SDA")
R("R31", "4.7k", 32, 375, "+3V3", "SCL")
R("R32", "10k", 49, 375, "+3V3", "TCA_RST")
C("C6", "100nF", 66, 375, "+3V3")
HDR6 = "Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical"
for i, o in enumerate(OLEDS):
    x = 115 + i * 37
    R(f"R{33 + 2 * i}", "4.7k", x + 8, 330, "+3V3", f"{o}_SDA")
    R(f"R{34 + 2 * i}", "4.7k", x + 24, 330, "+3V3", f"{o}_SCL")
text("Two OLED carriers (OLED_Carrier board), one per strip. Each carrier has two 6-pin headers, on the glass seams.", 115, 272, 1.5)
for k, side in enumerate("LR"):
    a, b, c = (f"{side}{n}" for n in (1, 2, 3))
    x = 115 + k * 111
    place("Connector_Generic:Conn_01x06", f"J{15 + 2 * k}", f"STRIP {side} END A", HDR6, x, 290,
          {"1": "+3V8", "2": "GND", "3": f"{a}_SCL", "4": f"{a}_SDA", "5": f"{b}_SCL", "6": f"{b}_SDA"},
          desc="To OLED carrier J1: +3V8, GND, SCL/SDA of displays A and B")
    place("Connector_Generic:Conn_01x06", f"J{16 + 2 * k}", f"STRIP {side} END B", HDR6, x + 55, 290,
          {"1": "+3V3", "2": "GND", "3": "OLED_RST", "4": f"{c}_SCL", "5": f"{c}_SDA", "6": "GND"},
          desc="To OLED carrier J2: +3V3, GND, OLED_RST, SCL/SDA of display C")
C("C7", "10uF", 120, 365, "+3V3")
text("OLED charge pump supply: VDDB wants 3.5-4.2 V.", 225, 346, 1.5)
text("TLV758P: VOUT = 0.55 x (1 + 59k/10k) = 3.80 V, EN tied to IN.", 225, 350, 1.5)
place("Regulator_Linear:TLV75801PDBV", "U8", "TLV758P", "Package_TO_SOT_SMD:SOT-23-5", 260, 375,
      {"1": "+5V_LED", "2": "GND", "3": "+5V_LED", "4": "OLED_FB", "5": "+3V8"}, desc="500 mA adjustable LDO, 3.8 V for the OLED charge pumps")
R("R45", "59k 1%", 300, 370, "+3V8", "OLED_FB")
R("R46", "10k 1%", 317, 370, "OLED_FB", "GND")
C("C13", "10uF", 225, 380, "+5V_LED")
C("C14", "10uF", 334, 370, "+3V8")
text("Display reset: RC on power-up. GP29 stays spare.", 160, 350, 1.5)
R("R47", "10k", 165, 370, "+3V3", "OLED_RST")
C("C15", "1uF", 182, 370, "OLED_RST")
text("Each strip is one 384 x 64 canvas for the firmware: SPD, HDG, HDG-V/S/TRK-FPA, ALT, V/S are drawn where the knobs are, never on a seam.", 115, 398, 1.5)

# ---- 6. annunciators --------------------------------------------------
text("6 · ANNUNCIATORS — TLC5927 at 3.3 V, OE to GND, NO capacitor on R-EXT · anode rail dimmed as OVHD v2", 345, 265)
outs = {str(5 + i): (f"ANN_{KORRY[i][0]}" if i < len(KORRY) else "NC") for i in range(16)}
place("GSV2:TLC5927IDWR", "U6", "TLC5927", "GSV2:TLC5927_DW24-M", 370, 315, {
    "1": "GND", "2": "TLC_SDI", "3": "TLC_CLK", "4": "TLC_LE", "21": "GND", "22": "NC", "23": "R_EXT", "24": "+3V3", **outs})
R("R22", "1k", 360, 365, "R_EXT", "GND")
C("C8", "100nF", 378, 365, "+3V3")
C("C9", "10uF", 395, 365, "+3V3")
for i, (k, _, _) in enumerate(KORRY):
    place("Device:LED", f"D{1 + i}", f"green {k}", LED1206, 470 + (i % 3) * 42, 285 + (i // 3) * 22,
          {"2": "ANN_RAIL", "1": f"ANN_{k}"})
place("Transistor_FET:AO3401A", "Q1", "AO3401A", SOT23, 470, 330, {"1": "ANN_PG", "2": "+5V_LED", "3": "ANN_RAIL"})
R("R23", "10k", 490, 326, "+5V_LED", "ANN_PG")
place("Transistor_FET:AO3400A", "Q2", "AO3400A", SOT23, 528, 345, {"1": "ANN_G", "2": "GND", "3": "ANN_PG"})
R("R24", "100", 500, 357, "PWM_ANN", "ANN_G")
R("R25", "100k", 545, 360, "ANN_G", "GND")

# ---- 7. power ---------------------------------------------------------
text("7 · POWER from the hub", 515, 195)
place("Connector_Generic:Conn_01x04", "J10", "PWR FROM HUB", VH4, 520, 225,
      {"1": "+12V_SEC", "2": "GND", "3": "+5V_LED", "4": "GND"}, desc="Hub J8, straight through")
CP("C10", "22uF/16V", 540, 225, "+5V_LED")
CP("C11", "100uF/25V", 555, 225, "+12V_SEC")
flag("+5V_LED", 568, 210)
flag("+12V_SEC", 580, 210)
flag("GND", 580, 235)
text("MOUNTING HOLES — H1-H6 fix the board to the panel bosses,", 425, 80, 1.5)
text("H7-H22 take the push/pull stack pillars (4 per knob, 25 x 25 square).", 425, 84, 1.5)
for i in range(22):
    place("Mechanical:MountingHole", f"H{i + 1}", "M2.5", "MountingHole:MountingHole_2.7mm_M2.5_DIN965",
          435 + (i % 6) * 13, 95 + (i // 6) * 12, {})

TITLE = "MF A320 Glareshield V2 — FCU section"
NSTR = 14

# ---- backlight sub-sheet ----------------------------------------------
su = g.sheet("Backlight", "backlight.kicad_sch", 440, 45, 60, 25, ["+12V_SEC", "BL_RET"])
g.write(OUT, TITLE, paper="A2")
g.start_sub(su, {"+12V_SEC", "BL_RET"})
KSTR = [["LOC", "AP1", "AP2"], ["ATHR", "EXPED", "APPR"]]
g.text("KORRY LEGENDS — warm white 1206 LEDs (XL-3216WWC) in strings on +12V_SEC, one LED per Korry", 15, 18)
g.text("About 6 mA per string from 11.6 V, Vf about 2.85 V at 6 mA: 3 LEDs 510R, 2 LEDs 1k. Dim with the PWM, never above.", 15, 23, 1.5)
RV = {3: "510", 2: "1k"}
d, r, y = 101, 101, 40
for si, grp in enumerate(KSTR):
    g.led_string(si + 1, 45, y, len(grp), d, f"R{r}", RV[len(grp)], names=grp, tag=f"K{si + 1}")
    d += len(grp); r += 1; y += 22
y += 10
g.text("PANEL LEGENDS — warm white 1206 LEDs, strings of 3, 510R: ~3 V across R, ~6 mA", 15, y); y += 5
g.text("%d strings = %d LEDs, from the user's estimate of 42-44 legend LEDs (Korry LEDs excluded). Final count after the legends are drawn." % (NSTR, NSTR * 3), 15, y, 1.5); y += 15
y0 = y
for s in range(NSTR):
    g.led_string(s + 1, 45 + (s // 6) * 130, y0 + (s % 6) * 22, 3, d, f"R{r}", "510", tag=f"P{s + 1}")
    d += 3; r += 1
g.write(OUT.replace(OUT.split("/")[-1], "backlight.kicad_sch"), TITLE + " — backlight", paper="A3", sub=True)

