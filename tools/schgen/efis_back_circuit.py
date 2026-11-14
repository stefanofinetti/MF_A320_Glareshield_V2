"""EFIS back board: SATA link from the FCU, or its own USB and 12 V, selected by a rocker switch.

Writes EFIS_Back_L/EFIS_Back_L.kicad_sch; EFIS_Back_R is a copy of it (the same circuit, one
board per unit since 2026-11-14): copy it over, replacing the project name, never edit both."""
import sys
import schgen as g
from schgen import place, text, R, C, CP, PF, LEDR, flag

OUT, LIB = sys.argv[1], sys.argv[2]
g.PROJ = "EFIS_Back_L"
g.LOCAL_LIBS["GSV2"] = LIB

R78 = "Converter_DCDC:Converter_DCDC_RECOM_R-78E-0.5_THT"
SATA_FP = "GSV2:SATA_7P_Male_Vertical_THT_Assmann_A-SATA7-M-BO"
SOT23 = "Package_TO_SOT_SMD:SOT-23"
SOT236 = "Package_TO_SOT_SMD:SOT-23-6"

# ---- 1. SATA link from the FCU ----------------------------------------
text("1 · LINK FROM THE FCU — SATA data cable, straight male THT under the board, mouth down into the case floor", 15, 18)
text("S1 GND · S2 A+ = D+ · S3 A- = D- · S4 GND · S5 B- = +12 V · S6 B+ = +12 V · S7 GND (hub J4/J5)", 15, 23, 1.5)
text("NEVER plug a PC or a drive in here: two data pins carry 12 V. Footprint from the Assmann A-SATA/7-M-BO drawing.", 15, 27, 1.5)
place("Connector_Generic:Conn_01x07", "J1", "SATA FROM FCU", SATA_FP, 30, 55,
      {"1": "GND", "2": "FCU_DP", "3": "FCU_DM", "4": "GND", "5": "12V_FCU", "6": "12V_FCU", "7": "GND"},
      desc="SATA 7-pin male, straight (180°), THT, under the board (Assmann A-SATA/7-M-BO-A-01-03-R or clone)")
place("Power_Protection:USBLC6-2SC6", "U1", "USBLC6-2SC6", SOT236, 80, 55,
      {"1": "FCU_DM", "6": "FCU_DM", "3": "FCU_DP", "4": "FCU_DP", "2": "GND", "5": "VBUS_ZERO"},
      desc="ESD: this port leaves the case")
flag("12V_FCU", 120, 70)

# ---- 2. own USB and 12 V ----------------------------------------------
text("2 · LOCAL INPUTS — the EFIS works alone: its own USB-B and 12 V jack on the rear edge", 15, 90)
place("Connector:USB_B", "J4", "USB B", "GSV2:USB_B_OST_USB-B1HSxx_Horizontal", 30, 115,
      {"1": "VBUS_LOC", "2": "LOC_DM", "3": "LOC_DP", "4": "GND", "SH": "GND"})
place("Power_Protection:USBLC6-2SC6", "U4", "USBLC6-2SC6", SOT236, 80, 115,
      {"1": "LOC_DM", "6": "LOC_DM", "3": "LOC_DP", "4": "LOC_DP", "2": "GND", "5": "VBUS_LOC"},
      desc="ESD on the local USB")
text("VBUS_LOC only biases the ESD part: the Zero is always fed by U2.", 15, 135, 1.5)
place("Connector:Barrel_Jack_Switch", "J5", "12V IN", "GSV2:Barrel_Jack_5.5mmODx2.1mmID_PJ-102A",
      120, 115, {"1": "12V_JACK", "2": "GND", "3": "GND"}, desc="CUI PJ-102A footprint, 2.1/5.5 mm, centre positive (jacks in hand)")
PF("F2", "MF-RHT070", "GSV2:Fuse_Bourns_MF-RHT070", 162, 112, "12V_JACK", "12V_JACKF")
place("Device:D_Schottky", "D2", "SS34", "Diode_SMD:D_SMA", 190, 112.5, {"2": "12V_JACKF", "1": "12V_LOC"},
      desc="Reverse protection: local 12 V")
flag("12V_JACK", 120, 135)

# ---- 3. source selector ----------------------------------------------
text("3 · SOURCE — rocker KCD1 DPDT ON-OFF-ON (6-pin) in the back wall: LOCAL · OFF · FCU, wired to J6", 220, 18)
text("Pole 1: common T3 = +12V_SEC, LOCAL T1 = local 12 V, FCU T2 = SATA 12 V. Centre = off.", 220, 23, 1.5)
text("Pole 2: common T4 = relay coil, LOCAL T5 = local 12 V, FCU unused. K1 moves the Zero's D+/D- to the local USB.", 220, 27, 1.5)
place("Connector_Generic:Conn_01x05", "J6", "SOURCE ROCKER",
      "GSV2:JST_VH_B5P-VH_1x05_P3.96mm_Vertical", 240, 60,
      {"1": "12V_LOC", "2": "12V_FCU", "3": "+12V_SEC", "4": "RLY", "5": "12V_LOC"},
      desc="JST VH vertical to the rocker, plug from above")
place("Relay:G5V-2", "K1", "G5V-2 12V", "Relay_THT:Relay_DPDT_Omron_G5V-2", 320, 65, {
    "1": "RLY", "16": "GND",
    "4": "ZERO_DP", "6": "FCU_DP", "8": "LOC_DP",
    "13": "ZERO_DM", "11": "FCU_DM", "9": "LOC_DM"},
    desc="DPDT signal relay, 12 V coil. At rest the Zero talks to the FCU (SATA); energised, to the local USB-B")
place("Device:D", "D3", "1N4148W", "Diode_SMD:D_SOD-123", 290, 95, {"1": "RLY", "2": "GND"},
      desc="Coil flyback")
CP("C1", "100uF/25V", 360, 105, "+12V_SEC")
C("C2", "10uF/25V", 375, 105, "+12V_SEC")
LEDR("R1", "LED1", "2k2", 395, 100, "+12V_SEC", "12V")
flag("+12V_SEC", 345, 115)
flag("12V_LOC", 260, 100)

# ---- 4. Zero 5 V and its USB ------------------------------------------
text("4 · ZERO — R-78E5.0-1.0 for VBUS, USB-A to the Zero (short A to C cable)", 220, 125)
C("C3", "10uF/25V", 225, 145, "+12V_SEC")
place("Converter_DCDC:R-78E5.0-1.0", "U2", "R-78E5.0-1.0", R78, 255, 145,
      {"1": "+12V_SEC", "2": "GND", "3": "5V_LOGIC"}, desc="RECOM R-78E5.0-1.0, 1 A")
C("C4", "10uF/10V", 285, 145, "5V_LOGIC")
PF("F1", "MF-RHT050", "GSV2:Fuse_Bourns_MF-RHT050_Bent50", 305, 145, "5V_LOGIC", "VBUS_ZERO")
C("C5", "10uF", 325, 145, "VBUS_ZERO")
flag("VBUS_ZERO", 340, 165)
place("Connector:USB_A", "J2", "TO ZERO", "GSV2:USB_A_Molex_105057_Vertical", 370, 150,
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
place("Connector_Generic:Conn_01x04", "J3", "PWR EFIS", "GSV2:JST_VH_B4P-VH_1x04_P3.96mm_Vertical",
      30, 235, {"1": "+12V_SEC", "2": "GND", "3": "+5V_LED", "4": "GND"})

# ---- mechanics --------------------------------------------------------
for i in range(4):
    place("Mechanical:MountingHole", f"H{i + 1}", "M2.5", "MountingHole:MountingHole_2.7mm_M2.5_DIN965",
          100 + i * 12, 235, {})
text("The board lies flat, raised off the case floor. J1 is underneath, near the flank facing the FCU.", 15, 255, 1.5)
text("J4 and J5 sit on the rear edge, flush with the back face. The rocker sits in the back wall.", 15, 259, 1.5)

g.write(OUT, "MF A320 Glareshield V2 — EFIS back board", paper="A3")
