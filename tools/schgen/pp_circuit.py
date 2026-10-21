"""The two push/pull stack boards: encoder board and push board."""
import sys
import schgen as g
from schgen import place, text, flag

OUT, LIB, KIND = sys.argv[1], sys.argv[2], sys.argv[3]
g.LOCAL_LIBS["GSV2"] = LIB
HDR3 = "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Horizontal"
HDR2 = "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Horizontal"
GSW = "GSV2:G-Switch_PS-7054DVB-6PN"
HOLE = "MountingHole:MountingHole_2.7mm_M2.5_DIN965"

if KIND == "encoder":
    g.PROJ = "PushPull_Encoder"
    text("PUSH/PULL STACK — ENCODER BOARD (one per knob: BARO ×2, SPD, HDG, ALT, V/S)", 15, 18)
    text("EC11, D shaft 25 mm, no push switch: the shaft slides axially through it. Pull-ups are on the section board.", 15, 24, 1.5)
    place("Device:RotaryEncoder", "SW1", "PEC11R-4230F-N0024", "GSV2:RotaryEncoder_Bourns_PEC11R-4xxxF-Nxxxx", 60, 60,
          {"A": "ENC_A", "B": "ENC_B", "C": "GND"}, desc="Bourns PEC11R-4230F-N0024: vertical, 24 detents, 30 mm flatted shaft, no switch")
    place("Connector_Generic:Conn_01x03", "J1", "TO SECTION", HDR3, 120, 60, {"1": "ENC_A", "2": "ENC_B", "3": "GND"},
          desc="Right-angle header on the back, pointing up. Dupont to the section board ENC header: 1 A, 2 B, 3 GND")
    title = "MF A320 Glareshield V2 — push/pull encoder board"
else:
    g.PROJ = "PushPull_Buttons"
    text("PUSH/PULL STACK — PUSH BOARD (one per knob)", 15, 18)
    text("Two G-Switch either side of the shaft, in parallel, for a level push. The PULL pair sits on the section board.", 15, 24, 1.5)
    for ref, x in (("SW1", 50), ("SW2", 95)):
        place(GSW, ref, "PUSH", GSW, x, 60, {"1": "PUSH", "2": "GND", "3": "NC", "4": "NC", "5": "NC", "6": "NC"})
    place("Connector_Generic:Conn_01x02", "J1", "TO SECTION", HDR2, 150, 60, {"1": "PUSH", "2": "GND"},
          desc="Right-angle header on the back, pointing up. Dupont to the section board PUSH header: 1 PUSH, 2 GND")
    title = "MF A320 Glareshield V2 — push/pull push board"
flag("GND", 150 if KIND != "encoder" else 120, 85)
for i in range(4):
    place("Mechanical:MountingHole", f"H{i + 1}", "M2.5", HOLE, 40 + i * 12, 100, {})
text("Outline, shaft hole and standoff positions come from FreeCAD.", 15, 115, 1.5)
g.write(OUT, title, paper="A4")
