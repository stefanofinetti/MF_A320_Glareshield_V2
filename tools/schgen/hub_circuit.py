"""Hub and power board."""
import sys
import schgen as g
from schgen import *

OUT = sys.argv[1]
g.PROJ = "Hub_Power"
g.LOCAL_LIBS["TPS2115A"] = sys.argv[2]

# ================================================================ circuit
# ---- 1. 12 V input -----------------------------------------------------
text("1 · 12 V INPUT — reverse protection, one fuse per branch", 20, 22)
place("Connector:Barrel_Jack_Switch", "J1", "12V IN", "Connector_BarrelJack:BarrelJack_Horizontal",
      30, 45, {"1": "12V_IN", "2": "GND", "3": "GND"}, desc="2.1/5.5 mm, centre positive")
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
R("R7", "100k", 335, 38, "VBUS_UP", "VBUSM")
R("R8", "100k", 335, 62, "VBUSM", "GND")
text("VBUSM: hub detaches when the PC is off", 300, 76, 1.5)

# ---- 5. hub -----------------------------------------------------------
text("5 · USB HUB FE1.1s — 3 of 4 ports used, self powered, ports always on", 220, 85)
place("Interface_USB:FE1.1s", "U5", "FE1.1s", "Package_SO:SSOP-28_3.9x9.9mm_P0.635mm", 265, 132, {
    "1": "GND", "2": "XOUT", "3": "XIN",
    "4": "NC", "5": "NC", "6": "USB_P3_DM", "7": "USB_P3_DP",
    "8": "USB_P2_DM", "9": "USB_P2_DP", "10": "USB_P1_DM", "11": "USB_P1_DP",
    "12": "VD18", "28": "VD18", "13": "VD33", "21": "VD33", "14": "REXT",
    "15": "USB_UP_DM", "16": "USB_UP_DP", "17": "XRSTJ", "18": "VBUSM", "19": "VD33",
    "20": "+5V", "22": "NC", "23": "NC", "24": "NC", "25": "NC", "26": "OVCJ", "27": "NC"})
place("Device:Crystal_GND24", "Y1", "12MHz", "Crystal:Crystal_SMD_EuroQuartz_MQ-4Pin_7.0x5.0mm_HandSoldering",
      212, 116, {"1": "XIN", "3": "XOUT", "2": "GND", "4": "GND"})
C("C11", "22pF", 200, 135, "XIN")
C("C12", "22pF", 226, 135, "XOUT")
R("R9", "2k7 1%", 213, 162, "REXT", "GND")
R("R10", "10k", 330, 100, "VD33", "XRSTJ")
C("C13", "1uF", 330, 124, "XRSTJ")
R("R11", "10k", 350, 100, "VD33", "OVCJ")
C("C14", "10uF", 300, 150, "VD33")
C("C15", "100nF", 315, 150, "VD33")
C("C16", "10uF", 330, 150, "VD18")
C("C17", "100nF", 345, 150, "VD18")
C("C18", "10uF", 360, 150, "+5V")
C("C19", "100nF", 375, 150, "+5V")
text("REXT 2.7k 1% · 10 uF on VD33_O and VD18_O (datasheet) · BUSJ high = self powered", 225, 168, 1.5)
text("LED/EEPROM pins unused: no LEDs, no EEPROM (TESTJ has its own pull-up). PWRJ unused: ports always powered.", 225, 172, 1.5)

# ---- 6. downstream ports ----------------------------------------------
text("6 · DOWNSTREAM — P1 USB-A to the FCU Zero, P2/P3 SATA to the EFIS units, P4 unused (DM/DP open)", 220, 180)
place("Connector:USB_A", "J3", "P1 FCU", "Connector_USB:USB_A_Molex_67643_Horizontal", 225, 200,
      {"1": "VBUS_P1", "2": "USB_P1_DM", "3": "USB_P1_DP", "4": "GND", "SH": "GND"})
PF("F4", "MF-RHT050", "Fuse:Fuse_Bourns_MF-RHT050", 260, 195, "+5V", "VBUS_P1")
C("C20", "10uF", 275, 195, "VBUS_P1")
flag("VBUS_P1", 290, 195)
text("J4/J5: SATA data cable, used as the link to an EFIS unit. Straight male THT under the board, mouth down into the case floor.", 20, 258, 1.5)
text("S1 GND · S2 A+ = D+ · S3 A- = D- · S4 GND · S5 B- = +12 V · S6 B+ = +12 V · S7 GND", 20, 262, 1.5)
text("NEVER plug a PC or a drive into these: two data pins carry 12 V. Footprint is a placeholder.", 20, 266, 1.5)
SATA_FP = "Connector_PinHeader_1.27mm:PinHeader_1x07_P1.27mm_Vertical"
for i, (ref, side, n) in enumerate([("J4", "L", 2), ("J5", "R", 3)]):
    x = 225 + i * 95
    place("Connector_Generic:Conn_01x07", ref, f"SATA EFIS {side}", SATA_FP, x, 236,
          {"1": "GND", "2": f"USB_P{n}_DP", "3": f"USB_P{n}_DM", "4": "GND",
           "5": f"12V_EFIS_{side}", "6": f"12V_EFIS_{side}", "7": "GND"},
          desc="SATA 7-pin male, straight (180°), THT, under the board (part to be chosen)")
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
text("8 · MASTER SWITCH — slide DPDT on the rear edge: ON = everything on, OFF = everything off", 20, 290)
text("Pole 1 switches the 12 V input through Q1 (the slide only carries the gate current).", 20, 295, 1.5)
text("Pole 2 forces TPS2115A D0 = D1 = 1 when OFF: OUT goes Hi-Z, so the hub cannot run on PC VBUS either (datasheet Table 1).", 20, 299, 1.5)
text("When ON, OFF_X is pulled down by R15: D0 = 0 and D1 = SEL as before (external 5 V first, else VBUS).", 20, 303, 1.5)
place("Transistor_FET:AO3401A", "Q1", "AO3401A", "Package_TO_SOT_SMD:SOT-23", 70, 330,
      {"1": "MGATE", "2": "+12V_RAW", "3": "+12V"}, desc="P-MOSFET high side, -30 V 4 A")
R("R12", "100k", 40, 320, "+12V_RAW", "MGATE")
R("R13", "100k", 40, 345, "MGATE", "MSW")
text("R12/R13: Vgs = -6 V when ON, inside the AO3401A +-12 V limit.", 20, 362, 1.5)
place("Switch:SW_Slide_DPDT", "SW1", "MASTER", "Button_Switch_THT:SW_CK_JS202011AQN_DPDT_Angled", 120, 335,
      {"1": "GND", "2": "MSW", "3": "NC", "4": "NC", "5": "PU_OFF", "6": "OFF_X"},
      desc="Slide DPDT, right angle: A side = ON, C side = OFF. Part to be confirmed.")
R("R14", "10k", 165, 320, "VBUS_UP", "PU_OFF")
R("R15", "100k", 165, 345, "OFF_X", "GND")
place("Device:D_Schottky", "D2", "BAT43W", "Diode_SMD:D_SOD-123", 200, 335, {"2": "OFF_X", "1": "SEL"},
      desc="Lifts D1 when OFF")
flag("+12V_RAW", 95, 320)

g.write(OUT, "MF A320 Glareshield V2 — Hub and power", paper="A2")
