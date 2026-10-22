"""EFIS back board: SATA link in from the FCU, 5 V rails out to the EFIS section board."""
import sys
import schgen as g
from schgen import place, text, C, CP, PF, LEDR, flag

OUT = sys.argv[1]
g.PROJ = "EFIS_Back"

R78 = "Converter_DCDC:Converter_DCDC_RECOM_R-78E-0.5_THT"
SATA_FP = "Connector_PinHeader_1.27mm:PinHeader_1x07_P1.27mm_Vertical"

# ---- 1. SATA link in --------------------------------------------------
text("1 · LINK FROM THE FCU — SATA data cable, right-angle THT receptacle on the rear edge", 15, 18)
text("S1 GND · S2 A+ = D+ · S3 A- = D- · S4 GND · S5 B- = +12 V · S6 B+ = +12 V · S7 GND (hub J4/J5)", 15, 23, 1.5)
text("NEVER plug a PC or a drive in here: two data pins carry 12 V. Footprint is a placeholder.", 15, 27, 1.5)
place("Connector_Generic:Conn_01x07", "J1", "SATA FROM FCU", SATA_FP, 30, 55,
      {"1": "GND", "2": "USB_DP", "3": "USB_DM", "4": "GND", "5": "+12V_SEC", "6": "+12V_SEC", "7": "GND"},
      desc="SATA 7-pin data receptacle, right angle, THT (part to be chosen)")
place("Power_Protection:USBLC6-2SC6", "U1", "USBLC6-2SC6", "Package_TO_SOT_SMD:SOT-23-6", 80, 55,
      {"1": "USB_DM", "6": "USB_DM", "3": "USB_DP", "4": "USB_DP", "2": "GND", "5": "VBUS_ZERO"},
      desc="ESD: this port leaves the case")
CP("C1", "100uF/25V", 120, 50, "+12V_SEC")
C("C2", "10uF/25V", 135, 50, "+12V_SEC")
LEDR("R1", "LED1", "2k2", 155, 45, "+12V_SEC", "12V")
flag("+12V_SEC", 175, 50)
flag("GND", 190, 50)

# ---- 2. logic 5 V for the Zero ----------------------------------------
text("2 · ZERO 5 V — R-78E5.0-1.0, VBUS of the USB-A to the Zero", 15, 75)
C("C3", "10uF/25V", 22, 90, "+12V_SEC")
place("Converter_DCDC:R-78E5.0-1.0", "U2", "R-78E5.0-1.0", R78, 50, 90,
      {"1": "+12V_SEC", "2": "GND", "3": "5V_LOGIC"}, desc="RECOM R-78E5.0-1.0, 1 A")
C("C4", "10uF/10V", 78, 90, "5V_LOGIC")
PF("F1", "MF-RHT050", "Fuse:Fuse_Bourns_MF-RHT050", 95, 93, "5V_LOGIC", "VBUS_ZERO")
C("C5", "10uF", 115, 90, "VBUS_ZERO")
flag("VBUS_ZERO", 135, 80)
place("Connector:USB_A", "J2", "TO ZERO", "Connector_USB:USB_A_Molex_67643_Horizontal", 155, 90,
      {"1": "VBUS_ZERO", "2": "USB_DM", "3": "USB_DP", "4": "GND", "SH": "GND"},
      desc="Short USB-A to USB-C cable to the Zero on the section board")

# ---- 3. LED 5 V for the annunciators ----------------------------------
text("3 · LED 5 V — R-78E5.0-1.0, EFIS annunciators only (7 LEDs, ~0.15 A in ANN TEST)", 15, 110)
text("R-78E: max 220 uF on its output. 10 + 47 uF here, 22 + 100 uF on the section board.", 15, 115, 1.5)
C("C6", "10uF/25V", 22, 135, "+12V_SEC")
place("Converter_DCDC:R-78E5.0-1.0", "U3", "R-78E5.0-1.0", R78, 50, 135,
      {"1": "+12V_SEC", "2": "GND", "3": "+5V_LED"}, desc="RECOM R-78E5.0-1.0, 1 A")
C("C7", "10uF/10V", 78, 135, "+5V_LED")
CP("C8", "47uF/16V", 95, 135, "+5V_LED")
LEDR("R2", "LED2", "680", 115, 130, "+5V_LED", "5V LED")

# ---- 4. power to the section board ------------------------------------
text("4 · EFIS SECTION POWER — JST VH 3.96 mm: 1 +12V_SEC · 2 GND · 3 +5V_LED · 4 GND", 15, 158)
text("Same pinout as the old hub harness, so the section board connector does not change.", 15, 163, 1.5)
place("Connector_Generic:Conn_01x04", "J3", "PWR EFIS", "Connector_JST:JST_VH_B4P-VH_1x04_P3.96mm_Vertical",
      30, 178, {"1": "+12V_SEC", "2": "GND", "3": "+5V_LED", "4": "GND"})

# ---- mechanics --------------------------------------------------------
for i in range(4):
    place("Mechanical:MountingHole", f"H{i + 1}", "M2.5", "MountingHole:MountingHole_2.7mm_M2.5_DIN965",
          100 + i * 12, 176, {})
text("The board lies on the case floor; J1 sits on the rear edge, flush with the back face.", 15, 192, 1.5)

g.write(OUT, "MF A320 Glareshield V2 — EFIS back board", paper="A4")
