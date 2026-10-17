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
place("Device:D_Schottky", "D1", "SB560", DIODE, 68, 42.5, {"2": "12V_IN", "1": "+12V"},
      desc="5 A 60 V Schottky, reverse protection")
PF("F1", "MF-RHT200", "Fuse:Fuse_Bourns_MF-RHT200", 105, 40, "+12V", "12V_BUCK")
PF("F2", "MF-RHT200", "Fuse:Fuse_Bourns_MF-RHT200", 128, 40, "+12V", "+12V_SEC")
PF("F3", "MF-RHT050", "Fuse:Fuse_Bourns_MF-RHT050", 151, 40, "+12V", "12V_LOGIC")
LEDR("R1", "LED1", "2k2", 175, 40, "+12V", "12V")
flag("12V_IN", 30, 62)
flag("+12V", 45, 62)
text("F1 LED buck · F2 sections 12 V (backlight + flood) · F3 logic", 100, 62, 1.5)

# ---- 2. LED buck 12 -> 5 V --------------------------------------------
text("2 · LED SUPPLY 12 V → 5 V, 3 A (same design as V1 PSU, with D2 and the 220 uF pair)", 20, 82)
CP("C1", "100uF/25V", 22, 100, "12V_BUCK")
C("C2", "100nF", 40, 100, "12V_BUCK")
place("Regulator_Switching:LM2596S-5", "U1", "LM2596S-5", "Package_TO_SOT_SMD:TO-263-5_TabPin3",
      65, 100, {"1": "12V_BUCK", "2": "SW_LED", "3": "GND", "4": "+5V_LED", "5": "GND"})
place("Device:D_Schottky", "D2", "SB560", DIODE_V, 95, 120, {"1": "SW_LED", "2": "GND"},
      desc="catch diode, cathode on the switch node")
place("Device:L", "L1", "33uH 3.5A", "Inductor_THT:L_Toroid_Vertical_L10.0mm_W5.0mm_P5.08mm",
      110, 95, {"1": "SW_LED", "2": "+5V_LED"})
CP("C3", "220uF/16V", 135, 100, "+5V_LED", fp=CP8)
CP("C4", "220uF/16V", 155, 100, "+5V_LED", fp=CP8)
LEDR("R2", "LED2", "680", 172, 92, "+5V_LED", "5V LED")
flag("12V_BUCK", 20, 120)
flag("+5V_LED", 192, 120)

# ---- 3. logic 5 V + selector ------------------------------------------
text("3 · LOGIC 5 V — P78A05 from 12 V, TPS2115A prefers it, falls back to PC VBUS (V1 mainboard)", 20, 142)
CP("C5", "100uF/25V", 22, 160, "12V_LOGIC")
C("C6", "100nF", 38, 165, "12V_LOGIC")
place("Converter_DCDC:R-78E5.0-1.0", "U2", "P78A05-1000", "Converter_DCDC:Converter_DCDC_RECOM_R-78E-0.5_THT",
      62, 160, {"1": "12V_LOGIC", "2": "GND", "3": "5V_EXT"}, desc="P78A05-1000, same pinout as R-78E")
CP("C7", "100uF", 85, 160, "5V_EXT")
C("C8", "100nF", 100, 160, "5V_EXT")
R("R3", "100k", 115, 155, "5V_EXT", "SEL")
R("R4", "100k", 115, 178, "SEL", "GND")
place("TPS2115A:TPS2115A", "U3", "TPS2115A", "Package_SO:TSSOP-8_4.4x3mm_P0.65mm", 145, 162,
      {"8": "5V_EXT", "6": "VBUS_UP", "7": "+5V", "2": "GND", "3": "SEL", "4": "ILIM", "5": "GND", "1": "NC"},
      desc="IN1 = external 5 V whenever above ~4 V, else IN2 = USB VBUS")
R("R5", "620", 165, 172, "ILIM", "GND")
C("C9", "100nF", 178, 160, "VBUS_UP")
CP("C10", "220uF/16V", 192, 160, "+5V", fp=CP8)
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
text("5 · USB HUB FE1.1s — 4 ports, self powered, ports always on", 220, 85)
place("Interface_USB:FE1.1s", "U5", "FE1.1s", "Package_SO:SSOP-28_3.9x9.9mm_P0.635mm", 265, 132, {
    "1": "GND", "2": "XOUT", "3": "XIN",
    "4": "USB_P4_DM", "5": "USB_P4_DP", "6": "USB_P3_DM", "7": "USB_P3_DP",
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
text("6 · DOWNSTREAM USB-A → USB-C cable to each RP2040-Zero", 220, 180)
ports = [("J3", "EFIS L", 1), ("J4", "FCU", 2), ("J5", "EFIS R", 3), ("J6", "SPARE", 4)]
for i, (ref, name, n) in enumerate(ports):
    x = 225 + (i % 2) * 90
    y = 200 + (i // 2) * 36
    place("Connector:USB_A", ref, f"P{n} {name}", "Connector_USB:USB_A_Molex_67643_Horizontal", x, y,
          {"1": f"VBUS_P{n}", "2": f"USB_P{n}_DM", "3": f"USB_P{n}_DP", "4": "GND", "SH": "GND"})
    PF(f"F{3 + n}", "MF-RHT050", "Fuse:Fuse_Bourns_MF-RHT050", x + 35, y - 5, "+5V", f"VBUS_P{n}")
    C(f"C{19 + n}", "10uF", x + 50, y - 5, f"VBUS_P{n}")
    flag(f"VBUS_P{n}", x + 65, y - 5)

# ---- 7. section power -------------------------------------------------
text("7 · SECTION POWER — JST VH 3.96 mm: 1 +12V_SEC · 2 GND · 3 +5V_LED · 4 GND", 20, 205)
for i, (ref, name) in enumerate([("J7", "PWR EFIS L"), ("J8", "PWR FCU"), ("J9", "PWR EFIS R")]):
    place("Connector_Generic:Conn_01x04", ref, name, "Connector_JST:JST_VH_B4P-VH_1x04_P3.96mm_Vertical",
          35 + i * 45, 225, {"1": "+12V_SEC", "2": "GND", "3": "+5V_LED", "4": "GND"})
text("Same harness to all three. +12V_SEC = panel backlight strings + flood strip; +5V_LED = annunciators only.", 20, 245, 1.5)

# ---- mechanics --------------------------------------------------------
for i in range(4):
    place("Mechanical:MountingHole", f"H{i + 1}", "M2.5", "MountingHole:MountingHole_2.7mm_M2.5_DIN965",
          160 + i * 10, 240, {})


g.write(OUT, "MF A320 Glareshield V2 — Hub and power")
