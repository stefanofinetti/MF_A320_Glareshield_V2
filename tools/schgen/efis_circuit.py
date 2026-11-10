"""EFIS section board (left; the right one is the mirror image, same netlist)."""
import sys
import schgen as g
from schgen import place, text, R, C, CP, flag, R1206, C1206, LED1206

OUT, LIB = sys.argv[1], sys.argv[2]
g.PROJ = sys.argv[3] if len(sys.argv) > 3 else "EFIS_Left"
g.LOCAL_LIBS["GSV2"] = LIB

MJTP = "Button_Switch_THT:SW_PUSH_1P1T_6x3.5mm_H4.3_APEM_MJTP1243"
SOT23 = "Package_TO_SOT_SMD:SOT-23"
SOIC16 = "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm"
VH4 = "GSV2:JST_VH_B4P-VH_1x04_P3.96mm_Vertical"
XH5 = "Connector_JST:JST_XH_B5B-XH-A_1x05_P2.50mm_Vertical"
SIP9 = "Resistor_THT:R_Array_SIP9"

KORRY = ["FD", "LS", "CSTR", "WPT", "VORD", "NDB", "ARPT"]


def nfet(ref, x, y, drain, pwm, gate):
    """AO3400A low side, 100R series, 100k pull-down: logic level at 3.3 V."""
    place("Transistor_FET:AO3400A", ref, "AO3400A", SOT23, x, y, {"1": gate, "2": "GND", "3": drain})
    R(f"R{ref[1:]}A", "100", x - 15, y - 4, pwm, gate)
    R(f"R{ref[1:]}B", "100k", x - 6, y + 10, gate, "GND")


# ---- 1. MCU -----------------------------------------------------------
text("1 · RP2040-ZERO", 15, 18)
text("Fed by its own USB-C from the EFIS back board (short A to C cable). 5V pin = VBUS: unused.", 15, 23, 1.5)
place("GSV2:RP2040-Zero", "U1", "RP2040-Zero", "GSV2:RP2040-Zero", 50, 62, {
    "1": "SDA", "2": "SCL", "3": "BARO_ENC_A", "4": "BARO_ENC_B",
    "5": "SR_LATCH", "6": "SR_CLK", "7": "SR_DATA",
    "8": "TLC_SDI", "9": "TLC_CLK", "10": "TLC_LE",
    "11": "PWM_INTEG", "12": "PWM_ANN", "13": "NC",
    "14": "NC", "15": "NC", "16": "NC",
    "17": "NC", "18": "NC", "19": "NC", "20": "NC",
    "21": "+3V3", "22": "GND", "23": "NC"})
C("C1", "10uF", 15, 70, "+3V3")
C("C2", "100nF", 32, 70, "+3V3")
for i, s in enumerate(["GP0 SDA · GP1 SCL (OLED)", "GP2/GP3 BARO encoder A/B", "GP4/5/6 74HC165 latch/clock/data",
                       "GP7/8/9 TLC5927 SDI/CLK/LE", "GP10 PWM integral · GP11 PWM annunciators",
                       "GP12-15, GP26-29 spare (flood and pots dropped 2026-10-22)"]):
    text(s, 15, 105 + i * 4, 1.5)

# ---- 2. OLED + BARO stack ---------------------------------------------
text("2 · QNH OLED · BARO encoder, push, pull · hPa/inHg", 15, 145)
place("Connector_Generic:Conn_01x06", "J1", "OLED CARRIER", "Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical",
      25, 172, {"1": "+3V8", "2": "GND", "3": "SCL", "4": "SDA", "5": "OLED_RST", "6": "+3V3"},
      desc="To OLED_Carrier_1 J1: +3V8, GND, SCL, SDA, OLED_RST, +3V3")
R("R1", "4.7k", 45, 165, "+3V3", "SDA")
R("R2", "4.7k", 62, 165, "+3V3", "SCL")
C("C3", "10uF", 80, 170, "+3V3")
HDR3 = "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical"
HDR2 = "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical"
GSW = "GSV2:G-Switch_PS-7054DVB-6PN"
place("Connector_Generic:Conn_01x03", "J2", "BARO ENC", HDR3, 25, 200, {"1": "BARO_ENC_A", "2": "BARO_ENC_B", "3": "GND"},
      desc="To the encoder board: A, B, GND")
R("R3", "10k", 45, 196, "+3V3", "BARO_ENC_A")
R("R4", "10k", 62, 196, "+3V3", "BARO_ENC_B")
place("Connector_Generic:Conn_01x02", "J7", "BARO PUSH", HDR2, 25, 222, {"1": "BARO_PUSH", "2": "GND"},
      desc="To the push board: PUSH, GND")
for k, x in (("SW12", 40), ("SW13", 85)):
    place(GSW, k, "BARO PULL", GSW, x, 250, {"1": "BARO_PULL", "2": "GND", "3": "NC", "4": "NC", "5": "NC", "6": "NC"},
          desc="PULL pair on the back of this board, either side of the shaft, wired in parallel")
place("Sensor_Magnetic:DRV5033FAxDBZ", "U7", "DRV5033FA", SOT23, 95, 205,
      {"1": "+3V3", "2": "BARO_UNIT", "3": "GND"},
      desc="Omnipolar Hall switch, SOT-23 on the panel side, under the magnet of the BARO ring rotor (as the FCU ALT)")
C("C14", "100nF", 125, 205, "+3V3")
text("U7: hPa/inHg Hall switch (SOT-23, panel side)", 88, 226, 1.5)
text("under the magnet on the ring rotor, as the FCU ALT.", 88, 230, 1.5)
text("PULL: SW12 + SW13 on this board, in parallel. PUSH: push board via J7.", 15, 262, 1.5)


# ---- 3. inputs --------------------------------------------------------
text("3 · INPUTS — 4 × 74HC165, MobiFlight input shift register, 10k pull-ups, every switch to GND", 150, 18)
chips = [
    ("U2", ["KORRY_FD", "KORRY_LS", "KORRY_CSTR", "KORRY_WPT", "KORRY_VORD", "KORRY_NDB", "KORRY_ARPT", "BARO_PUSH"]),
    ("U3", ["BARO_PULL", "BARO_UNIT", "ADF1_ADF", "ADF1_VOR", "ADF2_ADF", "ADF2_VOR", "IN_SPARE1", "IN_SPARE2"]),
    ("U4", [f"MODE_{i}" for i in range(1, 8)] + ["IN_SPARE3"]),
    ("U5", [f"RANGE_{i}" for i in range(1, 7)] + ["IN_SPARE4", "IN_SPARE5"]),
]
for i, (ref, ins) in enumerate(chips):
    x, y = 150 + i * 70, 62
    ds = f"SR_CHAIN{i + 1}" if i < 3 else "GND"
    q7 = "SR_DATA" if i == 0 else f"SR_CHAIN{i}"
    nets = {"1": "SR_LATCH", "2": "SR_CLK", "7": "NC", "8": "GND", "9": q7, "10": ds, "15": "GND", "16": "+3V3"}
    for k, pin in enumerate(["11", "12", "13", "14", "3", "4", "5", "6"]):
        nets[pin] = ins[k]
    place("74xx:74HC165", ref, "74HC165", SOIC16, x, y, nets)
    rn = {"1": "+3V3"}
    for k in range(8):
        rn[str(k + 2)] = ins[k]
    place("Device:R_Network08", f"RN{i + 1}", "10k", SIP9, x, y + 48, rn, desc="8 x 10k bussed, SIP-9")
    C(f"C{4 + i}", "100nF", x + 25, y + 10, "+3V3")
text("Chain: U2 Q7 → GP6. U5 is the last, DS to GND. Bit order: U2 D0 first.", 150, 133, 1.5)

# ---- 4. switches ------------------------------------------------------
text("4 · SWITCHES — Korry: APEM MJTP1243 (as V1 small Korry) · MODE/RANGE: 1P8T as OVHD ADIRS · ADF-OFF-VOR: E-Switch 100 ON-OFF-ON", 150, 145)
for i, k in enumerate(KORRY):
    place("Switch:SW_Push", f"SW{i + 1}", f"KORRY {k}", MJTP, 125 + i * 38, 165, {"1": f"KORRY_{k}", "2": "GND"})
place("GSV2:Rotary_1x8", "SW8", "MODE", "GSV2:Rotary_SW_8x1_SF", 145, 215,
      {**{str(i): f"MODE_{i}" for i in range(1, 8)}, "8": "NC", "9": "GND"}, desc="7 positions used")
place("GSV2:Rotary_1x8", "SW9", "RANGE", "GSV2:Rotary_SW_8x1_SF", 215, 215,
      {**{str(i): f"RANGE_{i}" for i in range(1, 7)}, "7": "NC", "8": "NC", "9": "GND"}, desc="6 positions used")
place("GSV2:Toggle_SPDT", "SW10", "ADF-OFF-VOR 1", "GSV2:Toggle_Switch_100SP1T1B4M2QE", 290, 210,
      {"1": "ADF1_ADF", "2": "GND", "3": "ADF1_VOR"}, desc="E-Switch 100AWSP3T1B4M2RE, ON-OFF-ON")
place("GSV2:Toggle_SPDT", "SW11", "ADF-OFF-VOR 2", "GSV2:Toggle_Switch_100SP1T1B4M2QE", 350, 210,
      {"1": "ADF2_ADF", "2": "GND", "3": "ADF2_VOR"}, desc="E-Switch 100AWSP3T1B4M2RE, ON-OFF-ON")

# ---- 5. annunciators --------------------------------------------------
text("5 · ANNUNCIATORS — TLC5927 at 3.3 V (VDD from the Zero), OE to GND, NO capacitor on R-EXT (OVHD v1 fault)", 15, 270)
outs = {str(5 + i): (f"ANN_{KORRY[i]}" if i < len(KORRY) else "NC") for i in range(16)}
place("GSV2:TLC5927IDWR", "U6", "TLC5927", "GSV2:TLC5927_DW24-M", 45, 320, {
    "1": "GND", "2": "TLC_SDI", "3": "TLC_CLK", "4": "TLC_LE", "21": "GND", "22": "NC", "23": "R_EXT", "24": "+3V3", **outs})
R("R5", "1k", 60, 370, "R_EXT", "GND")
C("C8", "100nF", 78, 370, "+3V3")
C("C9", "10uF", 95, 370, "+3V3")
for i, k in enumerate(KORRY):
    place("Device:LED", f"D{i + 1}", f"green {k}", LED1206, 150 + (i % 4) * 42, 300 + (i // 4) * 25, {"2": "ANN_RAIL", "1": f"ANN_{k}"})
text("R-EXT 1k ≈ 19 mA per output, as OVHD v2", 15, 392, 1.5)
place("Transistor_FET:AO3401A", "Q1", "AO3401A", SOT23, 310, 300, {"1": "ANN_PG", "2": "+5V_LED", "3": "ANN_RAIL"})
R("R6", "10k", 330, 296, "+5V_LED", "ANN_PG")
place("Transistor_FET:AO3400A", "Q2", "AO3400A", SOT23, 355, 320, {"1": "ANN_G", "2": "GND", "3": "ANN_PG"})
R("R7", "100", 322, 330, "PWM_ANN", "ANN_G")
R("R8", "100k", 368, 335, "ANN_G", "GND")
text("ANN LT dimmer on the anode rail, as OVHD v2 (BS170 → AO3400A for 3.3 V logic). GP11 high = annunciators on.", 290, 365, 1.5)

# ---- 6. backlight -----------------------------------------------------
text("6 · INTEGRAL BACKLIGHT — all warm white LED strings on +12V_SEC, one low-side MOSFET", 420, 18)
text("Korry and panel legend LEDs: sheet Backlight. +5V_LED now feeds the annunciators only.", 420, 23, 1.5)
place("Transistor_FET:AO3400A", "Q3", "AO3400A", SOT23, 560, 120, {"1": "BL_G", "2": "GND", "3": "BL_RET"})
R("R20", "100", 540, 115, "PWM_INTEG", "BL_G")
R("R21", "100k", 575, 130, "BL_G", "GND")

# ---- 7. power ---------------------------------------------------------
text("7 · POWER from the EFIS back board (EFIS_Back J3)", 420, 145)
text("No flood strip and no side pots (dropped 2026-10-22): brightness is set in the sim only.", 420, 150, 1.5)
place("Connector_Generic:Conn_01x04", "J6", "PWR FROM BACK BOARD", VH4, 430, 175,
      {"1": "+12V_SEC", "2": "GND", "3": "+5V_LED", "4": "GND"}, desc="EFIS_Back J3, straight through")
CP("C12", "22uF/16V", 460, 175, "+5V_LED")
CP("C13", "100uF/25V", 480, 175, "+12V_SEC")
flag("+5V_LED", 495, 170)
flag("+12V_SEC", 512, 170)
flag("GND", 530, 170)
for i in range(4):
    place("Mechanical:MountingHole", f"H{i + 1}", "M2.5", "MountingHole:MountingHole_2.7mm_M2.5_DIN965", 430 + i * 12, 210, {})

# ---- 8. OLED supply and reset ----------------------------------------
text("8 · OLED — bare 1.3\" SH1106 glass on OLED_Carrier_1, as the FCU strips", 420, 250)
text("Charge pump supply: VDDB wants 3.5-4.2 V.", 420, 256, 1.5)
text("TLV758P: VOUT = 0.55 x (1 + 59k/10k) = 3.80 V, EN tied to IN.", 420, 260, 1.5)
place("Regulator_Linear:TLV75801PDBV", "U8", "TLV758P", "Package_TO_SOT_SMD:SOT-23-5", 445, 285,
      {"1": "+5V_LED", "2": "GND", "3": "+5V_LED", "4": "OLED_FB", "5": "+3V8"}, desc="500 mA adjustable LDO, 3.8 V for the OLED charge pump")
R("R9", "59k 1%", 485, 280, "+3V8", "OLED_FB")
R("R10", "10k 1%", 502, 280, "OLED_FB", "GND")
C("C15", "10uF", 519, 280, "+3V8")
C("C17", "10uF", 537, 280, "+5V_LED")   # TLV758P input, placed next to U8 (2026-11-10)
text("OLED_RST: RC power-on reset, as the FCU.", 420, 310, 1.5)
R("R11", "10k", 445, 325, "+3V3", "OLED_RST")
C("C16", "1uF", 462, 325, "OLED_RST")

TITLE = "MF A320 Glareshield V2 — EFIS section"
NSTR = 13

# ---- backlight sub-sheet ----------------------------------------------
su = g.sheet("Backlight", "backlight.kicad_sch", 440, 45, 60, 25, ["+12V_SEC", "BL_RET"])
g.write(OUT, TITLE, paper="A2")
g.start_sub(su, {"+12V_SEC", "BL_RET"})
KSTR = [["FD", "LS", "CSTR"], ["WPT", "VORD"], ["NDB", "ARPT"]]
g.text("KORRY LEGENDS — warm white 1206 LEDs (XL-3216WWC) in strings on +12V_SEC, one LED per Korry", 15, 18)
g.text("About 6 mA per string from 11.6 V, Vf about 2.85 V at 6 mA: 3 LEDs 510R, 2 LEDs 1k. Dim with the PWM, never above.", 15, 23, 1.5)
RV = {3: "510", 2: "1k"}
d, r, y = 101, 101, 40
for si, grp in enumerate(KSTR):
    g.led_string(si + 1, 45, y, len(grp), d, f"R{r}", RV[len(grp)], names=grp, tag=f"K{si + 1}")
    d += len(grp); r += 1; y += 22
y += 10
g.text("PANEL LEGENDS — warm white 1206 LEDs, strings of 3, 510R: ~3 V across R, ~6 mA", 15, y); y += 5
g.text("%d strings = %d LEDs, from the user's estimate of 38-40 legend LEDs (Korry LEDs excluded). Final count after the legends are drawn." % (NSTR, NSTR * 3), 15, y, 1.5); y += 15
y0 = y
for s in range(NSTR):
    g.led_string(s + 1, 45 + (s // 6) * 130, y0 + (s % 6) * 22, 3, d, f"R{r}", "510", tag=f"P{s + 1}")
    d += 3; r += 1
g.write(OUT.replace(OUT.split("/")[-1], "backlight.kicad_sch"), TITLE + " — backlight", paper="A3", sub=True)

