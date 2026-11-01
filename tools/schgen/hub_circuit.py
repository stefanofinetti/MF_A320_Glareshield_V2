"""Hub and power board."""
import sys
import schgen as g
from schgen import *

OUT = sys.argv[1]
g.PROJ = "Hub_Power"
g.LOCAL_LIBS["TPS2115A"] = sys.argv[2]
g.LOCAL_LIBS["CY7C65632"] = sys.argv[2].replace("TPS2115A.kicad_sym", "CY7C65632.kicad_sym")

# ================================================================ circuit
# ---- 1. 12 V input -----------------------------------------------------
text("1 · 12 V INPUT — reverse protection, one fuse per branch", 20, 22)
place("Connector:Barrel_Jack_Switch", "J1", "12V IN", "GSV2:Barrel_Jack_5.5mmODx2.1mmID_PJ-102A",
      30, 45, {"1": "12V_IN", "2": "GND", "3": "GND"}, desc="CUI PJ-102A footprint, 2.1/5.5 mm, centre positive (jacks in hand)")
place("Device:D_Schottky", "D1", "SB560", DIODE, 73, 42.5, {"2": "12V_IN", "1": "+12V_RAW"},
      desc="5 A 60 V Schottky, reverse protection")
PF("F1", "MF-RHT070", "Fuse:Fuse_Bourns_MF-RHT070", 105, 40, "+12V", "12V_LEDREG")
PF("F2", "MF-RHT200", "Fuse:Fuse_Bourns_MF-RHT200", 128, 40, "+12V", "+12V_SEC")
PF("F3", "MF-RHT050", "Fuse:Fuse_Bourns_MF-RHT050", 151, 40, "+12V", "12V_LOGIC")
LEDR("R1", "LED1", "2k2", 175, 40, "+12V", "12V")
flag("12V_IN", 30, 62)
flag("+12V", 45, 62)
text("F1 LED 5 V · F2 sections 12 V (FCU backlight + both EFIS over SATA) · F3 logic 5 V", 100, 70, 1.5)

# ---- 2. LED 5 V -------------------------------------------------------
R78 = "Converter_DCDC:Converter_DCDC_RECOM_R-78E-0.5_THT"
text("2 · LED 5 V — RECOM R-78E5.0-1.0 (annunciators only, ~0.4 A worst case in ANN TEST)", 20, 82)
text("R-78E: 8-28 V in, 1 A, max 220 uF on its output. Hub 57 uF + 22 uF on each section board.", 20, 87, 1.5)
CP("C1", "100uF/25V", 22, 105, "12V_LEDREG")
C("C2", "10uF/25V", 40, 105, "12V_LEDREG")
place("Converter_DCDC:R-78E5.0-1.0", "U1", "R-78E5.0-1.0", R78,
      65, 105, {"1": "12V_LEDREG", "2": "GND", "3": "+5V_LED"}, desc="RECOM R-78E5.0-1.0, 1 A")
C("C3", "10uF/10V", 97, 105, "+5V_LED")
CP("C4", "47uF/16V", 115, 105, "+5V_LED")
LEDR("R2", "LED2", "680", 140, 97, "+5V_LED", "5V LED")
flag("12V_LEDREG", 20, 125)

# ---- 3. logic 5 V + selector ------------------------------------------
text("3 · LOGIC 5 V — R-78E5.0-1.0 from 12 V, TPS2115A prefers it, falls back to PC VBUS (V1 mainboard)", 20, 142)
text("Capacitance on the R-78E output stays under its 220 uF: 10 uF here, 100 uF after the TPS2115A, 4 x 10 uF on the ports.", 20, 147, 1.5)
CP("C5", "100uF/25V", 22, 165, "12V_LOGIC")
C("C6", "10uF/25V", 38, 165, "12V_LOGIC")
place("Converter_DCDC:R-78E5.0-1.0", "U2", "R-78E5.0-1.0", R78,
      62, 160, {"1": "12V_LOGIC", "2": "GND", "3": "5V_EXT"}, desc="RECOM R-78E5.0-1.0, 1 A")
C("C7", "10uF/10V", 88, 165, "5V_EXT")
C("C8", "100nF", 101, 165, "5V_EXT")
R("R3", "100k", 116, 162, "5V_EXT", "SEL")
R("R4", "100k", 116, 185, "SEL", "GND")
place("TPS2115A:TPS2115A", "U3", "TPS2115A", "Package_SO:TSSOP-8_4.4x3mm_P0.65mm", 145, 162,
      {"8": "5V_EXT", "6": "VBUS_UP", "7": "+5V", "2": "OFF_X", "3": "SEL", "4": "ILIM", "5": "GND", "1": "NC"},
      desc="IN1 = external 5 V whenever above ~4 V, else IN2 = USB VBUS")
R("R5", "620", 165, 172, "ILIM", "GND")
C("C9", "100nF", 178, 160, "VBUS_UP")
CP("C10", "100uF/16V", 192, 160, "+5V")
LEDR("R6", "LED3", "680", 190, 172, "+5V", "5V LOGIC")
flag("12V_LOGIC", 20, 185)
text("ILIM = 500/R5 ≈ 0.8 A. STAT unused (open drain, low on IN1).", 110, 200, 1.5)

# ---- 4. upstream USB --------------------------------------------------
text("4 · UPSTREAM USB to the PC (rear panel)", 220, 22)
place("Connector:USB_B", "J2", "USB B", "Connector_USB:USB_B_OST_USB-B1HSxx_Horizontal", 235, 50,
      {"1": "VBUS_UP", "2": "USB_UP_DM", "3": "USB_UP_DP", "4": "GND", "SH": "GND"})
place("Power_Protection:USBLC6-2SC6", "U4", "USBLC6-2SC6", "Package_TO_SOT_SMD:SOT-23-6", 298, 50,
      {"1": "USB_UP_DM", "6": "USB_UP_DM", "3": "USB_UP_DP", "4": "USB_UP_DP", "2": "GND", "5": "VBUS_UP"},
      desc="ESD on the only port that leaves the case")
R("R7", "4.7k", 335, 38, "VBUS_UP", "HUB_RST")
R("R8", "10k", 335, 62, "HUB_RST", "GND")
C("C13", "1uF", 350, 62, "HUB_RST")
text("HUB_RST: PC VBUS through 4.7k/10k (3.4 V) and 1 uF holds the hub in reset while the PC is off (datasheet fig. 9)", 300, 76, 1.5)

# ---- 5. hub -----------------------------------------------------------
text("5 · USB HUB CY7C65632-48AXC (HX2VL, TQFP-48 0.5 mm) — 3 ports reported, self powered, ports always on", 220, 85)
NC_PINS = ["21", "22", "23", "27", "28", "29", "30", "31", "32", "33", "35", "36", "40", "41", "42", "43", "45", "46"]
pins = {"47": "+5V", "48": "3V3_HUB", "1": "3V3_HUB", "7": "3V3_HUB", "12": "3V3_HUB", "16": "3V3_HUB", "19": "3V3_HUB",
        "34": "3V3_HUB", "38": "3V3_HUB", "14": "XIN", "15": "XOUT", "11": "RREF", "26": "HUB_RST",
        "37": "HUB_SELFPWR", "39": "HUB_GANG", "25": "3V3_HUB", "44": "3V3_HUB", "24": "HUB_PORTNUM1",
        "2": "GND", "8": "GND", "13": "GND", "20": "GND",
        "3": "USB_UP_DM", "4": "USB_UP_DP", "5": "USB_P1_DM", "6": "USB_P1_DP",
        "9": "USB_P2_DM", "10": "USB_P2_DP", "17": "USB_P3_DM", "18": "USB_P3_DP"}
pins.update({n: "NC" for n in NC_PINS})
place("CY7C65632:CY7C65632", "U5", "CY7C65632-48AXC", "Package_QFP:TQFP-48_7x7mm_P0.5mm", 275, 132, pins,
      desc="Infineon HX2VL 4-port USB 2.0 hub, internal 3.3 V regulator")
place("Device:Crystal_GND24", "Y1", "12MHz", "Crystal:Crystal_SMD_EuroQuartz_MQ-4Pin_7.0x5.0mm_HandSoldering",
      212, 116, {"1": "XIN", "3": "XOUT", "2": "GND", "4": "GND"}, desc="Abracon ABMM-12.000MHZ-B2-T, 18 pF, 7.0 x 5.0 mm")
C("C11", "22pF", 200, 135, "XIN")
C("C12", "22pF", 226, 135, "XOUT")
R("R9", "649 1%", 213, 162, "RREF", "GND")
R("R10", "10k", 345, 100, "3V3_HUB", "HUB_SELFPWR")
R("R11", "10k", 360, 100, "3V3_HUB", "HUB_PORTNUM1")
R("R12", "560k", 375, 100, "HUB_GANG", "GND")
C("C14", "10uF", 320, 145, "3V3_HUB")
C("C15", "100nF", 333, 145, "3V3_HUB")
C("C16", "100nF", 346, 145, "3V3_HUB")
C("C17", "100nF", 359, 145, "3V3_HUB")
C("C18", "10uF", 372, 145, "+5V")
C("C19", "100nF", 385, 145, "+5V")
text("VREG (pin 48) feeds every VCC_A/VCC_D pin; one 100 nF per side of the chip. RREF 649R 1%. SEL48 = SEL27 = 1: 12 MHz crystal.", 225, 170, 1.5)
text("SELFPWR = 1 self powered · PORTNUM1 = 1, PORTNUM2 = 0 (internal pull-down): 3 ports reported · GANG 560k down: individual mode.", 225, 173.5, 1.5)
text("No EEPROM, no port LEDs, no power switches: PWR#/OVR# open (OVR# has an internal pull-up). USB pull-ups/downs and series R are internal.", 225, 177, 1.5)

# ---- 6. downstream ports ----------------------------------------------
text("6 · DOWNSTREAM — P1 USB-A to the FCU Zero, P2/P3 SATA to the EFIS units, P4 not reported", 220, 182)
place("Connector:USB_A", "J3", "P1 FCU", "Connector_USB:USB_A_Molex_105057_Vertical", 225, 200,
      {"1": "VBUS_P1", "2": "USB_P1_DM", "3": "USB_P1_DP", "4": "GND", "SH": "GND"})
PF("F4", "MF-RHT050", "Fuse:Fuse_Bourns_MF-RHT050", 260, 195, "+5V", "VBUS_P1")
C("C20", "10uF", 275, 195, "VBUS_P1")
flag("VBUS_P1", 290, 195)
text("J4/J5: SATA data cable, used as the link to an EFIS unit. Straight male THT under the board, mouth down into the case floor.", 20, 258, 1.5)
text("S1 GND · S2 A+ = D+ · S3 A- = D- · S4 GND · S5 B- = +12 V · S6 B+ = +12 V · S7 GND", 20, 262, 1.5)
text("NEVER plug a PC or a drive into these: two data pins carry 12 V. Footprint from the Assmann A-SATA/7-M-BO drawing.", 20, 266, 1.5)
SATA_FP = "GSV2:SATA_7P_Male_Vertical_THT_Assmann_A-SATA7-M-BO"
for i, (ref, side, n) in enumerate([("J4", "L", 2), ("J5", "R", 3)]):
    x = 225 + i * 95
    place("Connector_Generic:Conn_01x07", ref, f"SATA EFIS {side}", SATA_FP, x, 236,
          {"1": "GND", "2": f"USB_P{n}_DP", "3": f"USB_P{n}_DM", "4": "GND",
           "5": f"12V_EFIS_{side}", "6": f"12V_EFIS_{side}", "7": "GND"},
          desc="SATA 7-pin male, straight (180°), THT, under the board (Assmann A-SATA/7-M-BO-A-01-03-R or clone)")
    PF(f"F{3 + n}", "MF-RHT070", "Fuse:Fuse_Bourns_MF-RHT070", x + 28, 224, "+12V_SEC", f"12V_EFIS_{side}")
    place("Power_Protection:USBLC6-2SC6", f"U{4 + n}", "USBLC6-2SC6", "Package_TO_SOT_SMD:SOT-23-6", x + 48, 244,
          {"1": f"USB_P{n}_DM", "6": f"USB_P{n}_DM", "3": f"USB_P{n}_DP", "4": f"USB_P{n}_DP", "2": "GND", "5": "+5V"},
          desc="ESD: this port leaves the case")
    flag(f"12V_EFIS_{side}", 100 + i * 30, 225)

# ---- 7. section power -------------------------------------------------
text("7 · FCU SECTION POWER — JST VH 3.96 mm: 1 +12V_SEC · 2 GND · 3 +5V_LED · 4 GND", 20, 205)
place("Connector_Generic:Conn_01x04", "J7", "PWR FCU", "Connector_JST:JST_VH_B4P-VH_1x04_P3.96mm_Vertical",
      35, 225, {"1": "+12V_SEC", "2": "GND", "3": "+5V_LED", "4": "GND"})
text("+12V_SEC = FCU backlight strings, and the EFIS units through F5/F6. +5V_LED = FCU annunciators only.", 20, 245, 1.5)
text("Each EFIS makes its own 5 V on its back board.", 20, 249, 1.5)

# ---- mechanics --------------------------------------------------------
for i in range(4):
    place("Mechanical:MountingHole", f"H{i + 1}", "M2.5", "MountingHole:MountingHole_2.7mm_M2.5_DIN965",
          160 + i * 10, 240, {})


# ---- 8. master switch -------------------------------------------------
text("8 · MASTER SWITCH — rocker KCD1 DPDT ON-ON (6-pin, common + ON contact of each pole) in the back wall, wired to J8", 20, 290)
text("Pole 1 (T1-T2) switches the 12 V input directly. Pole 2 (T3-T4) holds OFF_X at GND while ON.", 20, 295, 1.5)
text("OFF: R14 pulls OFF_X high, so TPS2115A D0 = 1 and, through D2, D1 = 1: OUT goes Hi-Z (datasheet Table 1).", 20, 299, 1.5)
text("The hub cannot run on PC VBUS either, so OFF means everything off, both EFIS units included.", 20, 303, 1.5)
place("Connector_Generic:Conn_01x04", "J8", "MASTER ROCKER",
      "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-4-5.08_1x04_P5.08mm_Horizontal", 40, 330,
      {"1": "+12V_RAW", "2": "+12V", "3": "OFF_X", "4": "GND"},
      desc="Screw terminal 5.08 mm. T1-T2 rocker pole 1, T3-T4 rocker pole 2")
R("R14", "10k", 100, 325, "VBUS_UP", "OFF_X")
place("Device:D_Schottky", "D2", "BAT43W", "Diode_SMD:D_SOD-123", 135, 335, {"2": "OFF_X", "1": "SEL"},
      desc="Lifts D1 when OFF")
flag("+12V_RAW", 70, 345)

g.write(OUT, "MF A320 Glareshield V2 — Hub and power", paper="A2")
