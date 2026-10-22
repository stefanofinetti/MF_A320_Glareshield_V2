"""EFIS back board: SATA link from the FCU, or its own USB and 12 V, selected by a slide switch."""
import sys
import schgen as g
from schgen import place, text, R, C, CP, PF, LEDR, flag

OUT, LIB = sys.argv[1], sys.argv[2]
g.PROJ = "EFIS_Back"
g.LOCAL_LIBS["GSV2"] = LIB

R78 = "Converter_DCDC:Converter_DCDC_RECOM_R-78E-0.5_THT"
SATA_FP = "Connector_PinHeader_1.27mm:PinHeader_1x07_P1.27mm_Vertical"
SOT23 = "Package_TO_SOT_SMD:SOT-23"
SOT236 = "Package_TO_SOT_SMD:SOT-23-6"

# ---- 1. SATA link from the FCU ----------------------------------------
text("1 · LINK FROM THE FCU — SATA data cable, straight male THT under the board, mouth down into the case floor", 15, 18)
text("S1 GND · S2 A+ = D+ · S3 A- = D- · S4 GND · S5 B- = +12 V · S6 B+ = +12 V · S7 GND (hub J4/J5)", 15, 23, 1.5)
text("NEVER plug a PC or a drive in here: two data pins carry 12 V. Footprint is a placeholder.", 15, 27, 1.5)
place("Connector_Generic:Conn_01x07", "J1", "SATA FROM FCU", SATA_FP, 30, 55,
      {"1": "GND", "2": "FCU_DP", "3": "FCU_DM", "4": "GND", "5": "12V_FCU", "6": "12V_FCU", "7": "GND"},
      desc="SATA 7-pin male, straight (180°), THT, under the board (part to be chosen)")
place("Power_Protection:USBLC6-2SC6", "U1", "USBLC6-2SC6", SOT236, 80, 55,
      {"1": "FCU_DM", "6": "FCU_DM", "3": "FCU_DP", "4": "FCU_DP", "2": "GND", "5": "VBUS_ZERO"},
      desc="ESD: this port leaves the case")
place("Device:D_Schottky", "D1", "SS34", "Diode_SMD:D_SMA", 120, 50, {"2": "12V_FCU", "1": "12V_OR"},
      desc="Power OR: 12 V from the FCU")
flag("12V_FCU", 120, 70)

# ---- 2. own USB and 12 V ----------------------------------------------
text("2 · LOCAL INPUTS — the EFIS works alone: its own USB-B and 12 V jack on the rear edge", 15, 90)
place("Connector:USB_B", "J4", "USB B", "Connector_USB:USB_B_OST_USB-B1HSxx_Horizontal", 30, 115,
      {"1": "VBUS_LOC", "2": "LOC_DM", "3": "LOC_DP", "4": "GND", "SH": "GND"})
place("Power_Protection:USBLC6-2SC6", "U4", "USBLC6-2SC6", SOT236, 80, 115,
      {"1": "LOC_DM", "6": "LOC_DM", "3": "LOC_DP", "4": "LOC_DP", "2": "GND", "5": "VBUS_LOC"},
      desc="ESD on the local USB")
text("VBUS_LOC only biases the ESD part: the Zero is always fed by U2.", 15, 135, 1.5)
place("Connector:Barrel_Jack_Switch", "J5", "12V IN", "Connector_BarrelJack:BarrelJack_Horizontal",
      120, 115, {"1": "12V_JACK", "2": "GND", "3": "GND"}, desc="2.1/5.5 mm, centre positive")
PF("F2", "MF-RHT070", "Fuse:Fuse_Bourns_MF-RHT070", 162, 112, "12V_JACK", "12V_JACKF")
place("Device:D_Schottky", "D2", "SS34", "Diode_SMD:D_SMA", 190, 112.5, {"2": "12V_JACKF", "1": "12V_OR"},
      desc="Power OR and reverse protection: local 12 V")
flag("12V_JACK", 120, 135)

# ---- 3. source selector and power switch ------------------------------
text("3 · SOURCE — slide 3P3T on the rear edge: LOCAL · OFF · FCU", 220, 18)
text("Poles 1-2 pick the Zero's D+/D-. Pole 3 turns Q2 on in both side positions, off in the centre.", 220, 23, 1.5)
text("12 V comes from whichever input is live (D1/D2); OFF cuts it after the OR, so OFF means off.", 220, 27, 1.5)
place("GSV2:SW_Slide_3P3T", "SW1", "SOURCE", "Connector_PinHeader_2.54mm:PinHeader_2x06_P2.54mm_Vertical", 255, 60, {
    "1": "LOC_DP", "2": "ZERO_DP", "3": "NC", "4": "FCU_DP",
    "5": "LOC_DM", "6": "ZERO_DM", "7": "NC", "8": "FCU_DM",
    "9": "GND", "10": "PSW", "11": "NC", "12": "GND"},
    desc="Slide 3P3T, right angle. Footprint is a placeholder until the part is chosen.")
place("Transistor_FET:AO3401A", "Q2", "AO3401A", SOT23, 330, 60,
      {"1": "PGATE", "2": "12V_OR", "3": "+12V_SEC"}, desc="P-MOSFET high side, -30 V 4 A")
R("R3", "100k", 305, 45, "12V_OR", "PGATE")
R("R4", "100k", 305, 75, "PGATE", "PSW")
text("Vgs = -6 V when on, inside the AO3401A +-12 V limit.", 290, 92, 1.5)
CP("C1", "100uF/25V", 360, 55, "+12V_SEC")
C("C2", "10uF/25V", 375, 55, "+12V_SEC")
LEDR("R1", "LED1", "2k2", 395, 50, "+12V_SEC", "12V")
flag("12V_OR", 305, 100)
flag("+12V_SEC", 345, 100)

# ---- 4. Zero 5 V and its USB ------------------------------------------
text("4 · ZERO — R-78E5.0-1.0 for VBUS, USB-A to the Zero (short A to C cable)", 220, 125)
C("C3", "10uF/25V", 225, 145, "+12V_SEC")
place("Converter_DCDC:R-78E5.0-1.0", "U2", "R-78E5.0-1.0", R78, 255, 145,
      {"1": "+12V_SEC", "2": "GND", "3": "5V_LOGIC"}, desc="RECOM R-78E5.0-1.0, 1 A")
C("C4", "10uF/10V", 285, 145, "5V_LOGIC")
PF("F1", "MF-RHT050", "Fuse:Fuse_Bourns_MF-RHT050", 305, 145, "5V_LOGIC", "VBUS_ZERO")
C("C5", "10uF", 325, 145, "VBUS_ZERO")
flag("VBUS_ZERO", 340, 165)
place("Connector:USB_A", "J2", "TO ZERO", "Connector_USB:USB_A_Molex_67643_Horizontal", 370, 150,
      {"1": "VBUS_ZERO", "2": "ZERO_DM", "3": "ZERO_DP", "4": "GND", "SH": "GND"},
      desc="Short USB-A to USB-C cable to the Zero on the section board")

# ---- 5. LED 5 V for the annunciators ----------------------------------
text("5 · LED 5 V — R-78E5.0-1.0, EFIS annunciators only (7 LEDs, ~0.15 A in ANN TEST)", 15, 160)
text("R-78E: max 220 uF on its output. 10 + 47 uF here, 22 + 100 uF on the section board.", 15, 165, 1.5)
C("C6", "10uF/25V", 22, 185, "+12V_SEC")
place("Converter_DCDC:R-78E5.0-1.0", "U3", "R-78E5.0-1.0", R78, 50, 185,
      {"1": "+12V_SEC", "2": "GND", "3": "+5V_LED"}, desc="RECOM R-78E5.0-1.0, 1 A")
C("C7", "10uF/10V", 78, 185, "+5V_LED")
CP("C8", "47uF/16V", 95, 185, "+5V_LED")
LEDR("R2", "LED2", "680", 115, 180, "+5V_LED", "5V LED")

# ---- 6. power to the section board ------------------------------------
text("6 · EFIS SECTION POWER — JST VH 3.96 mm: 1 +12V_SEC · 2 GND · 3 +5V_LED · 4 GND", 15, 215)
text("Same pinout as the old hub harness, so the section board connector does not change.", 15, 220, 1.5)
place("Connector_Generic:Conn_01x04", "J3", "PWR EFIS", "Connector_JST:JST_VH_B4P-VH_1x04_P3.96mm_Vertical",
      30, 235, {"1": "+12V_SEC", "2": "GND", "3": "+5V_LED", "4": "GND"})

# ---- mechanics --------------------------------------------------------
for i in range(4):
    place("Mechanical:MountingHole", f"H{i + 1}", "M2.5", "MountingHole:MountingHole_2.7mm_M2.5_DIN965",
          100 + i * 12, 235, {})
text("The board lies flat, raised off the case floor. J1 is underneath, near the flank facing the FCU.", 15, 255, 1.5)
text("J4, J5 and SW1 sit on the rear edge, flush with the back face.", 15, 259, 1.5)

g.write(OUT, "MF A320 Glareshield V2 — EFIS back board", paper="A3")
