"""OLED carriers for bare 1.3in SH1106 glasses.

  strip  (default): three glasses, the FCU left and right strips -> OLED_Carrier
  single          : one glass, the EFIS QNH display              -> OLED_Carrier_1
"""
import sys
import schgen as g
from schgen import place, text, R, C, flag

OUT, LIB = sys.argv[1], sys.argv[2]
SINGLE = len(sys.argv) > 3 and sys.argv[3] == "single"
g.PROJ = "OLED_Carrier_1" if SINGLE else "OLED_Carrier"
g.LOCAL_LIBS["GSV2"] = LIB

FPC = "GSV2:FPC_SH1106_1.3in_30P_P0.70mm_Solder"
HDR6 = "Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical"
C25 = g.C1206

if SINGLE:
    text("OLED CARRIER 1 — one bare 1.3\" SH1106 glass (EFIS QNH), I2C at 0x3C, internal charge pump", 15, 18)
    text("The board sits right behind the glass, the same size as the glass. The FPC folds round its bottom edge and is soldered on the back.", 15, 23, 1.5)
    text("All parts on the back (KiCad top). The front touches the glass: no parts. Same board for both EFIS.", 15, 27, 1.5)
    text("Header to the EFIS board:", 15, 40)
    text("plated holes only", 15, 44)
    place("Connector_Generic:Conn_01x06", "J1", "TO SECTION", HDR6, 30, 60,
          {"1": "+3V8", "2": "GND", "3": "SCL_A", "4": "SDA_A", "5": "OLED_RST", "6": "+3V3"},
          desc="1 +3V8, 2 GND, 3 SCL, 4 SDA, 5 OLED_RST, 6 +3V3")
else:
    text("OLED CARRIER — one strip of three bare 1.3\" SH1106 glasses, I2C at 0x3C, internal charge pump", 15, 18)
    text("The board sits right behind the glasses, the same size as the strip. Each FPC folds round its bottom edge and is soldered on the back.", 15, 23, 1.5)
    text("All parts on the back (KiCad top). The front touches the glasses: no parts. Same board for both strips.", 15, 27, 1.5)

    # header pins -> carrier nets; the section board decides which TCA channel each display gets
    text("Headers to the section board,", 15, 40)
    text("on the glass seams: plated holes only", 15, 44)
    place("Connector_Generic:Conn_01x06", "J1", "TO SECTION A", HDR6, 30, 60,
          {"1": "+3V8", "2": "GND", "3": "SCL_A", "4": "SDA_A", "5": "SCL_B", "6": "SDA_B"},
          desc="1 +3V8, 2 GND, 3 SCL_A, 4 SDA_A, 5 SCL_B, 6 SDA_B")
    place("Connector_Generic:Conn_01x06", "J2", "TO SECTION B", HDR6, 30, 100,
          {"1": "+3V3", "2": "GND", "3": "OLED_RST", "4": "SCL_C", "5": "SDA_C", "6": "GND"},
          desc="1 +3V3, 2 GND, 3 OLED_RST, 4 SCL_C, 5 SDA_C, 6 GND")
C("C1", "10uF", 15, 130, "+3V8")
C("C2", "10uF", 32, 130, "+3V3")
flag("+3V8", 15, 145)
flag("+3V3", 32, 145)
flag("GND", 49, 145)

text("%s: the section board header sits on the section board; its long pins enter these holes, trimmed to stop inside the board, soldered from the back."
     % ("J1" if SINGLE else "J1/J2"), 15, 32, 1.5)
text("Per display (datasheet 3.3.5.2): C1P/C1N and C2P/C2N 1 uF flying caps, VCC 4.7 uF, VCOMH 2.2 uF, VDD and VBAT 1 uF, IREF 560k.", 95, 40, 1.5)
text("BS0/BS1/BS2 = 0/1/0 (I2C). D/C# = SA0 to GND: 0x3C. D1 and D2 together are SDA, D0 is SCL. Unused interface pins to GND.", 95, 44, 1.5)
text("Pins 7 and 29: one table says NC/VSS, another VSS/VLSS. Both go to GND, right in either reading.", 95, 48, 1.5)
for i, d in enumerate("A" if SINGLE else "ABC"):
    x = 100 + i * 105
    n = lambda s: f"{d}_{s}"
    pins = {"1": "GND", "2": n("C2P"), "3": n("C2N"), "4": n("C1P"), "5": n("C1N"), "6": "+3V8", "7": "GND",
            "8": "GND", "9": "+3V3", "10": "GND", "11": "+3V3", "12": "GND", "13": "GND", "14": "OLED_RST",
            "15": "GND", "16": "GND", "17": "GND", "18": f"SCL_{d}", "19": f"SDA_{d}", "20": f"SDA_{d}",
            "21": "GND", "22": "GND", "23": "GND", "24": "GND", "25": "GND", "26": n("IREF"), "27": n("VCOMH"),
            "28": n("VCC"), "29": "GND", "30": "GND"}
    text(f"DISPLAY {d}", x + 8, 72)
    place("Connector_Generic:Conn_01x30", f"J{3 + i}", f"OLED {d}", FPC, x, 100, pins,
          desc="Bare 1.3in SH1106 glass, 30-pin FPC soldered to the carrier")
    k = 10 * (i + 1)
    C(f"C{k}", "1uF/25V", x + 45, 75, n("C1P"), n("C1N"))
    C(f"C{k + 1}", "1uF/25V", x + 62, 75, n("C2P"), n("C2N"))
    C(f"C{k + 2}", "4.7uF/25V", x + 45, 105, n("VCC"))
    C(f"C{k + 3}", "2.2uF/25V", x + 62, 105, n("VCOMH"))
    C(f"C{k + 4}", "1uF", x + 45, 135, "+3V3")
    C(f"C{k + 5}", "1uF", x + 62, 135, "+3V8")
    R(f"R{i + 1}", "560k", x + 79, 105, n("IREF"), "GND")

text("Which of C3 (2.2 uF) and C4 (4.7 uF / 16 V) the datasheet puts on VCC and which on VCOMH is read from its text, not its figure:", 15, 175, 1.5)
text("4.7 uF goes on VCC, the pump output, and 2.2 uF on VCOMH. All four high-side caps are 25 V parts, so the order does not matter for voltage.", 15, 179, 1.5)
g.write(OUT, "MF A320 Glareshield V2 — OLED carrier (%s)" % ("one glass, EFIS" if SINGLE else "one strip of three"), paper="A3")
