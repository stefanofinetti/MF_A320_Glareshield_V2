# Architecture

Started 2026-10-17. All three units are built and working (2026-12-29).
The sections below are dated: a later section overrides an earlier one where
they differ, and the summary at the top is kept current.

## Fixed points

* KiCad 10+, FreeCAD 1.1+ (no SketchUp).
* MobiFlight custom firmware, a custom device per section like `SF_FCU`.
* OLEDs: bare 1.3" SH1106 glasses, 128 × 64, I2C at 0x3C, **white** (the
  orange acrylic in front gives the colour). The FCU has six on two carrier
  boards, each EFIS has one on its own carrier.
* **Three separate units** (EFIS L, FCU, EFIS R), each with its own case.
  They butt together flush, joined by plates and locating pins, and the
  EFIS hang off the FCU on SATA cables. EFIS L and R are mirror images, in
  the 3D and in the PCB.
* Everything is hand soldered: generous spacing, no fine-pitch QFN.

## Architecture

```
     12 V adapter      PC (USB-B)
          │                │
   ┌──────▼────────────────▼──────────────── FCU unit ──┐
   │ HUB board (floor, rear): DC jack · USB-B · CY7C65632 │
   │ 2 × R-78E 12→5 V (LED, logic) · TPS2115A           │
   │ master rocker (12 V + TPS2115A off)                │
   │   P1 USB-A ─→ FCU Zero        J7 ─→ FCU power      │
   │   P2 SATA ─┐                  P3 SATA ─┐           │
   └────────────┼───────────────────────────┼───────────┘
     floor      │ D+/D− + 12 V              │ floor channel
     channel    ▼                           ▼
   EFIS L back board                  EFIS R back board
   SATA in · own USB-B + 12 V jack · LOCAL/OFF/FCU rocker
   relay for D+/D− · R-78E 12→5 V · USB-A ─→ EFIS Zero
```

* Details in *Modular units and the SATA link*, *Hub_Power* and *EFIS back
  board*.
* **Each Zero is fed and enumerated through its own USB-C**, by a short
  USB-A → USB-C cable from the hub (FCU) or from the back board (EFIS). Its 5V pin is used only as an output
  (OLED supply). It is never tied to the LED rail, so nothing can back-feed
  VBUS.
* **LED power travels on a separate harness**, and only GND is shared with
  logic.
* **The Zero's port is a vertical USB-A** (Molex 105057, 2026-10-28) on the
  hub or back board, so the short cable rises straight to the section board: through-hole,
  easy to hand solder, and the A→C cable carries its own CC pull-up. A USB-C
  source receptacle would need the 16-pin fine-pitch part plus CC resistors.

## Supply

12 V in. Today's FCU uses 9 V. 12 V lets the backlight run in strings of
four, and adapters are everywhere. (The flood strip, the first reason for
12 V, was dropped on 2026-10-22.)

| Rail | From | Feeds |
|---|---|---|
| 12 V (`+12V_SEC`) | adapter, F2 2 A on the hub; F5/F6 0.7 A per EFIS | panel and Korry backlight strings, both EFIS units |
| 5 V_LED | R-78E5.0-1.0 on the hub (FCU) and on each EFIS back board | annunciators only |
| 5 V logic | R-78E5.0-1.0 on the hub, TPS2115A fallback to PC VBUS (FCU); R-78E on each EFIS back board | hub chip, Zero VBUS, OLEDs |

Current budget: TBD once the backlight LEDs are placed on the legends.

## Lighting channels and Fenix LVars

Source: the aircraft's own `Cockpit_Behavior.xml`
(`fnx-aircraft-320\SimObjects\Airplanes\FNX_32X\attachments\fnx\Part_Interior_Cockpit\model`).
Fenix points to this file as the reference for its variables. **Not yet
tested in the sim.**

| Channel | Pot writes (knob position) | Hardware follows (lit level) | Driven on |
|---|---|---|---|
| Integral (panel + Korry legends) | `L:A_FCU_LIGHTING` 0..1 (`MainPanel_FCU_Lighting_Knob`) | `L:N_FCU_LIGHTING`, which lights `Integral_FCU_Glareshield` and the EFIS knobs | every section |
| Annunciators | — | `L:N_BRIGHTNESS_ANNUNCIATORS`; the switch is `L:S_OH_IN_LT_ANN_LT` 0 DIM / 1 BRT / 2 TEST | every section |
| OLED brightness | sim only | `L:A_FCU_LIGHTING_TEXT` 0..1 → SSD1306/SH1106 contrast, pre-charge and VCOM (cmds 0x81, 0xD9, 0xDB; contrast alone did not visibly dim them, 2026-12-16), displays off when `L:B_FCU_POWER` = 0. Fenix keeps a floor (`VAR_MIN` 0.03–0.1) while powered. **Not** the integral light | every section, via custom device |

* **`A_` is the knob position, `N_` is the lit level.** The RMP already
  dims on `L:N_PED_LIGHTING_PEDESTAL`.
* **Fenix squares the level**: its emissive code is `(L:N_...) 2.0 pow`.
  The PWM should use the same curve, so the hardware matches the virtual
  cockpit.
* **Still to check in the sim:**
  * whether the `N_` values drop to 0 with the aircraft cold & dark;
  * whether ANN LT TEST raises the annunciator `I_` variables itself, or the
    firmware has to light everything.
* **No flood strip and no pots (2026-10-22, the user's decision).**
  * On a desk unit, the desk lamp is the flood. V1's strip was only ever
    switched on to test it, and neither MOZA nor WinCtrl has one.
  * Integral brightness is set **in the sim only**, as on WinCtrl. The
    hardware follows the sim's knob `L:A_FCU_LIGHTING` (0..1), squared like
    Fenix does, and goes dark when `L:N_FCU_LIGHTING` is 0. `N_` itself
    reaches 1 at half travel and keeps rising, so it cannot drive the PWM:
    above 255 the byte wraps and the light flickers max/dim (seen 2026-12-08).
  * A dedicated brightness panel, or a future overhead, may add a knob
    later.

## Per-section I/O

Only the 20 **edge** GPIOs of the Zero are usable: GP0–GP15 and GP26–GP29.
The 9 pads underneath cannot be hand soldered with the module flat on the
board. Verify against the real module before layout.

Inputs go through **74HC165** (MobiFlight input shift register, 3 pins for
any count). The CD74HC4067 mux would cost 4 select pins + 1 per mux, and
the FCU would not fit in 20 pins.

Annunciators go through a **TLC5927**, as on OVHD v2:
* VDD at **3.3 V**, so the 3.3 V logic meets VIH = 0.7·VDD;
* OE tied to GND, dimming on the anode rail;
* **no capacitor on R-EXT**, which is the OVHD v1 fault.

### EFIS (×2, mirrored)

| Group | Count |
|---|---|
| Korry FD, LS, CSTR, WPT, VOR.D, NDB, ARPT | 7 in, 7 annunciators |
| BARO push / pull | 2 in |
| hPa / inHg ring | 1 in |
| ND mode rotary | 7 in |
| ND range rotary | 6 in |
| ADF-OFF-VOR 1, 2 | 4 in |
| BARO encoder | 2 GPIO |
| OLED | 1, I2C |
| **Inputs via 165** | **27 → 4 × 74HC165** |

| GPIO | Function |
|---|---|
| GP0 / GP1 | I2C0 SDA / SCL (OLED) |
| GP2 / GP3 | BARO encoder A / B |
| GP4 / GP5 / GP6 | 165 latch / clock / data |
| GP7 / GP8 / GP9 | TLC5927 SDI / CLK / LE |
| GP10 | PWM integral |
| GP11 | PWM annunciators |
| GP12–15, GP26–29 | spare (GP12 was the flood PWM and GP26/27 the pots, dropped 2026-10-22) |

### FCU

| Group | Count |
|---|---|
| Korry LOC, AP1, AP2, A/THR, EXPED, APPR | 6 in, 6 annunciators |
| SPD/MACH, HDG-V/S/TRK-FPA, METRIC ALT (tactile) | 3 in |
| SPD, HDG, ALT, V/S push / pull | 8 in |
| ALT 100 / 1000 ring | 1 in |
| Encoders SPD, HDG, ALT, V/S | 8 GPIO |
| OLEDs: six glasses, one 384 × 64 canvas per strip of three | 6, behind a TCA9548A |
| **Inputs via 165** | **18 → 3 × 74HC165** |

| GPIO | Function |
|---|---|
| GP0 / GP1 | I2C0 SDA / SCL (TCA9548A) |
| GP2–GP9 | encoders SPD, HDG, ALT, V/S (A/B pairs) |
| GP10 / GP11 / GP12 | 165 latch / clock / data |
| GP13 / GP14 / GP15 | TLC5927 SDI / CLK / LE |
| GP26 | PWM integral |
| GP27 | PWM annunciators |
| GP28 | TCA9548A reset (optional) |
| GP29 | spare |

The FCU uses 19 of the 20 pins. Each push/pull stack reaches its section
board on two Dupont headers: ENC (A, B, GND) from the encoder board and PUSH
(PUSH, GND) from the push board. The PULL pair sits on the section board.

## Firmware notes

* A framebuffer per OLED (264 KB RAM). The Mega had to share one 1 KB
  buffer among all seven displays.
* OLED brightness follows `A_FCU_LIGHTING_TEXT`.
* ANN TEST handling.
* One firmware for both EFIS. Left and right are told apart by the
  MobiFlight serial.

## Open items

| Item | Who |
|---|---|
| Does `N_FCU_LIGHTING` exist? Check in sim, aircraft cold & dark then powered | Stefano |
| RP2040-Zero, checked on the real module (2026-11-06): 18 × 23.5, 9 + 9 + 5 contacts, GPIO map right, window widened at the USB end. The 3V3 regulator is unmarked (a clone): bench test, 3V3 pin loaded with 33 Ω (100 mA) for a few minutes, must stay ≥ 3.2 V. The OLED charge pumps run from +3V8 (TLV758P), not from it | Stefano |
| SATA receptacle footprint: done from the Assmann drawing (2026-11-01). Still to measure: SATA plug and cable, KCD1 rockers, for the case pockets | parts in hand |
| Relay: Omron G5V-2-DC12, DigiKey 39-G5V-2DC12-ND, on the DigiKey order. The KiCad footprint follows the datasheet: nothing to measure | DigiKey |
| LED colour and Vf on the bench, then the string resistors | Stefano |
| ~~EFIS_Back J1 to −14, once the 15 cm SATA cables are in hand and measured~~ done 2026-11-13 (J1 at −14 on the board, re-placed and re-routed). Position in the case corrected 2026-11-14: both cables are 181 mm head to head, so on both joints the plug pockets' ends (the plug stops) are 181.8 mm apart; the FCU's end 84.4 (left) and 88.4 mm (right) from their flanks, so J1 is 94 mm from the FCU-side flank on the Captain's unit (X −17.5) and 90 mm on the F/O's (X +13.5) | cables |
| FCU case: hub mounting, back-wall openings, rocker, SATA floor channels, joints to the EFIS | together |
| EFIS cases drawn (2026-11-13, `case_efis.py`), printed 2026-11-14: SATA cables fit, but the BARO stack hit the rocker (L) and the back board (R). Redrawn 2026-11-14 with one back board per unit (see *EFIS back boards L and R*), whole unit checked with `efis_clearance.py`: printed again 2026-11-16, both cases came out well | done |
| EFIS: section boards placed and routed (2026-11-03); OLED carriers routed (2026-11-05); still to do: panel pockets for the lever and rotary bodies, measure the ADR rotary | together |

## Hub_Power — schematic 0.1 (2026-10-17)

`Hub_Power/Hub_Power.kicad_sch`, ERC clean. Each block reuses a V1 circuit
that has been proven in service, or follows the hub chip's datasheet.

| Block | Parts | Origin |
|---|---|---|
| 12 V input | J1 barrel jack (PJ-102A footprint, the jacks in hand from V1, RMP and OVHD), D1 SB560 (reverse protection), F1 0.7 A LED 5 V / F2 2 A sections 12 V / F3 0.5 A logic | V1 PSU, 1N5822 → SB560 for 5 A |
| LED 5 V | U1 RECOM R-78E5.0-1.0, 100 µF + 10 µF in, 10 µF + 47 µF out | RECOM datasheet (max 220 µF on the output) |
| Logic 5 V | U2 RECOM R-78E5.0-1.0 → U3 TPS2115A (IN1 external, IN2 PC VBUS, ILIM 0.8 A) | V1 mainboard selector; R-78E replaces the P78A05, no longer available |
| Upstream USB | J2 USB-B, U4 USBLC6-2SC6, VBUSM divider | V1 mainboard connector |
| Hub | U5 **CY7C65632-48AXC** (Infineon HX2VL, TQFP-48 0.5 mm, 2026-10-28; was FE1.1s, which only AliExpress/LCSC sell). Internal 5→3.3 V regulator: VCC from +5V, VREG feeds all VCC_A/VCC_D, 10 µF + 3 × 100 nF. 12 MHz crystal (SEL48 = SEL27 = 1), RREF 649R 1 %, RESET# from PC VBUS via 4.7k/10k + 1 µF, SELFPWR = 1, PORTNUM1 = 1 so 3 ports are reported, GANG 560k down. No EEPROM; USB pull-ups/downs and series R are internal. Symbol from `tools/schgen/mk_cy7c65632.py` | Infineon datasheet 001-67568 Rev. *O |
| Downstream (revised 2026-10-22) | P1: J3 USB-A to the FCU Zero, 0.5 A polyfuse + 10 µF. P2/P3: J4/J5 SATA to EFIS L/R (D+/D−, +12V_SEC through F5/F6 MF-RHT070), USBLC6 ESD on each. P4 unused | — |
| Section power (revised 2026-10-22) | J7 JST VH 4-pin to the FCU only: +12V_SEC, GND, +5V_LED, GND | — |
| Master switch (2026-10-22) | Rocker KCD1 (15 × 21 mm snap-in, 3 A) DPDT ON-ON, 6-pin, using the common and the ON contact of each pole, in the back wall, wired to J8 (JST VH 4-pin: 1 +12V_RAW, 2 +12V, 3 OFF_X, 4 GND; AWG 20 wires, see `assembly.md`). Pole 1 (T1–T2) switches the 12 V input directly. Pole 2 (T3–T4) holds OFF_X at GND while ON. In OFF, R14 pulls it up: TPS2115A D0 = 1 and, through D2, D1 = 1, so its output goes Hi-Z and the hub cannot run on PC VBUS either (TI datasheet, Table 1). OFF means everything off, including both EFIS units in FCU mode | TPS2115A datasheet |
| Indicator LEDs (2026-12-03) | 1206, on the hub (LED1 12V, LED2 5V LED, LED3 5V LOGIC) and on each EFIS back board (LED1 12V, LED2 5V LED). The 5 V ones are green with 220R (about 13 mA); the 12 V one has 1k (about 10 mA, 0.1 W in the resistor). The first boards had 680R and 2k2: the green LEDs were barely lit | user, bench |

* **External USB connector: USB-B** (through hole, as V1) until a
  hand-solderable USB-C receptacle turns up. The footprint is the only
  change needed.
* The LED rail is limited to 1 A by the R-78E; it feeds only the annunciators.
* Values go on the silkscreen, outside each part's outline, so they stay
  readable with the board populated.

## EFIS back board — schematic 0.1 (2026-10-22)

`EFIS_Back/EFIS_Back.kicad_sch`, A3, ERC clean, from
`tools/schgen/efis_back_circuit.py`. One design serves both EFIS units: the
board lies on the case floor, and only its position along the back wall
differs.

| Block | Parts |
|---|---|
| Link in | J1 SATA 7-pin, straight, on the underside (Assmann A-SATA/7-M-BO footprint), USBLC6-2SC6 ESD |
| Local inputs | J4 USB-B with USBLC6 ESD, J5 12 V jack (PJ-102A footprint, as the hub) with an MF-RHT070 polyfuse and D2 SS34 reverse protection. The EFIS works alone, without the FCU |
| Source switch | Rocker KCD1 (15 × 21 mm snap-in, 3 A) DPDT ON-OFF-ON, 6-pin, in the back wall, **LOCAL · OFF · FCU**, wired to J6 (JST VH 5-pin: 1 12V_LOC, 2 12V_FCU, 3 +12V_SEC, 4 RLY, 5 12V_LOC; colours in `assembly.md`). Pole 1 picks the 12 V: local or SATA, nothing in the centre. Pole 2 feeds the coil of K1 (G5V-2 class DPDT signal relay, 12 V coil, 1N4148 flyback) in LOCAL only. K1 moves the Zero's D+/D− from the SATA (at rest) to the local USB-B |
| Zero 5 V | R-78E5.0-1.0, MF-RHT050 polyfuse, J2 USB-A to the Zero (short A→C cable) |
| LED 5 V | R-78E5.0-1.0 for the 7 annunciators, 10 + 47 µF (the section board adds 22 + 100: under the 220 µF limit), 5 V LED |
| Section power | J3 JST VH 4-pin, the old hub pinout (+12V_SEC, GND, +5V_LED, GND), so the EFIS section board keeps its connector |
| Mechanics | 4 × M2.5 holes |

### EFIS back boards L and R (2026-11-14)

**Two boards: `EFIS_Back_L` and `EFIS_Back_R`.** The single board below, shifted between
the two cases, put the relay, jack, USB-B, regulators and J3 under the F/O BARO push/pull
stack (it hangs from Y −27.7, 1.3 mm over the board top, at X +32.4 … +64.4) and J6 with
its plug against the Captain's (X −64.4 … −32.4), while the Captain's rocker cut into
BARO_Pillar2. With J1 fixed by the SATA cables (X −17.5 / +13.5), one board would have to
fit every tall part in a 31.8 mm strip round J1: it cannot.
* Same schematic (`EFIS_Back_R.kicad_sch` is a copy of `EFIS_Back_L.kicad_sch`), same
  parts; each board placed by `efis_back_pcb.py <net> <pcb> L|R` from
  `tools/pcbgen/efis_back_layout.py`, **in case coordinates** (drill origin = case X 0,
  Z 0): each STEP drops into its case with −90° about X and Y −30.6, no X shift.
* EFIS L: board X −31 … 58 (89 × 46), J1 −17.5, J2 −13, rocker −8, USB-B +12, jack +31.
  EFIS R: board X −62 … 31 (93 × 46), J1 +13.5, J2 +12, rocker +8, USB-B −12, jack −31.
  Each board stops 1.4 mm short of its own stack. Z as before (−19.5 … −65.5), holes
  3.5 mm in from the corners.
* J2 moved off J1 so that a straight USB-A plug (taken as 17 × 9, 30 mm above the
  receptacle) clears the section board's tall parts by 1.42 (L) / 1.35 mm (R).
* THT leads of a part on one side keep 1.5 mm off the bodies on the other side.
* Routed with `route_board.sh` (KEEP=U), values by `silk_values.py`: DRC 0 errors,
  0 unconnected, parity clean; 2 silkscreen-over-edge warnings (the USB-B outline,
  whose body overhangs the edge, as on the old board).
* **Bent fuse models:** the STEP model of a bent MF-RHT fuse placed underneath leans the
  wrong way in plane (2.6 mm off its silkscreen and courtyard, which are right).
  `efis_clearance.py` draws those bodies from the pads instead. Under the hub (FCU) this
  gives F3 and F4 2.19 mm off the case, and F2 (the round 15 mm one) 0.77 mm off the
  floor, as noted on 2026-11-02.

**Whole-unit check (`tools/freecad/efis_clearance.py`).** It covers every link of
`EFIS_L/R.FCStd`, the case and the board STEP split into its parts. It adds M2.5 pan
heads, the KCD1 body plus 10 mm of wires, the J6 plug and its wires to the rocker, the J3
plug plus a wire bend, the USB-A plug and the SATA plug. Every pair is measured solid by
solid, and each distance is checked: OCC sometimes returns 0 with a point 40 mm off.
Result on both units, on the written case files: **0 pairs to fix.**

| Pair | mm |
|---|---|
| BARO stack ↔ any part, screw, rocker or plug | ≥ 3.0 |
| BARO stack ↔ back board PCB | 1.97 |
| USB-A plug ↔ section board | 1.42 / 1.35 |
| back board ↔ section board | 1.23 |
| screw heads ↔ case | 1.50 |
| J1 ↔ SATA rib (the fixed, printed SATA geometry) | 0.92 |

Contacts by design: the board on its bosses, mated plugs, jack 0.50 and USB-B 0.62 in
their openings, rocker 0.15 in its cut, SATA plug 0.40 in its pocket, section board 0.30
in the lip.

**PCB (2026-11-02, replaced by the two boards above):** `EFIS_Back/EFIS_Back.kicad_pcb`, **80 × 46 mm**, placed by
`tools/pcbgen/efis_back_pcb.py` and routed like the hub (DRC 0 errors, 0
unconnected, parity clean, 27 values on the silkscreen).
* Same mounting as the hub: flat on four Ø6 bosses, M2.5 screws threading into a
  Ø2.2 × 8 pilot (no inserts, see *Hub features on the FCU case*), holes
  3.5 mm in from each corner; underside 14.9 mm above the outer floor face,
  back edge 0.5 mm off the back wall's inner face (wall Z −66 … −69, as the FCU).
* Back edge, seen from behind: DC jack (board X +22), USB-B (X 0), then the
  source rocker in the wall above J6 (about X −24). Front edge: J2 USB-A to the
  Zero, J3 power to the section board.
* Underneath: J1 SATA at X −14, Z −52 (moved from −26 on 2026-11-13, so that the board fits both cases), turned like the hub's; C1, C8, F2 and F1
  (bent over 50°). A strip across the whole underside at Z −52 ± 9.7 stays free
  for the floor rib over the cable channel, which runs to +X on EFIS L and to
  −X on EFIS R: the same board serves both.
* Tallest: USB-A 14.3 mm above the board top, relay 11.5, regulators 10.5;
  deepest underneath 10.9 (F2), 1.5 mm off the floor.

* **Rocker switches, not slides** (the user's call: the small slide switches
  look too fragile). The rockers switch the 12 V directly. The USB data never
  leaves the board: a relay moves it. Without the 12 V adapter the EFIS does
  not run, so there is no USB-only mode.
* **SATA pinout** on both ends: S1 GND, S2 D+, S3 D−, S4 GND, S5 and S6
  +12 V, S7 GND.
* **Board connector: male**, the L-shaped tongue found on motherboards and
  drives. It is **straight (180°)** THT with 7 pins, mounted on the
  underside of the board (see *What changes on the boards*).
  Standard SATA data cables have female ends on both sides. Search for
  "SATA 7P male 180° DIP". Buy 2 for the hub and 1 per EFIS, plus spares.
  **Prefer the shrouded male**: the tongue sits inside a closed housing,
  and the two windows on top catch the metal latch of latching cables. The
  user's second listing is this type.

## Shared library — `Libraries/`

Projects reference it as `${KIPRJMOD}/../Libraries`, nickname **GSV2**.

| Part | Source |
|---|---|
| `RP2040-Zero` symbol + footprint | Drawn from the Waveshare STEP model and schematic: 18 × 23.5 mm, 23 contacts on 2.54 mm, rows 15.24 mm apart. The bare castellated module is **soldered flat, SMD** (user's choice, 2026-10-20): the pads run 1.6 mm past the module edge for the iron. Its underside carries the RP2040, flash and crystal (up to 1.0 mm), so the footprint has an **11 × 20.0 mm board window** under them (2026-10-22). On the real module the part nearest the USB end is 1.0 mm from the module edge (2026-11-06), so the window runs to 0.66 mm from that edge (was 1.26): 0.34 mm to spare, and the tracks past it keep their 0.3 mm edge clearance. No vias or bare copper under the rest of the module, which has solder points on its underside. Pin 1 = GP0 at the corner by the USB-C, the 5 holes on the far short side are GP9–GP13, 21 = 3V3, 22 = GND, 23 = 5V. **5V is VBUS itself** (no diode): output only. Pin names on silk outside the module |
| `Rotary_1x8`, `Toggle_SPDT` + footprints | Copied from OVHD v2 (`OverHead_Panel/Libraries`): EFIS MODE / RANGE rotaries, ADF-OFF-VOR levers (E-Switch 100, ON-OFF-ON) |
| 3D models | `RP2040-Zero.stpZ` (Waveshare STEP, gzipped), E-Switch 100, USB-B UJ2-BH, MF-RHT200 |

Korry, as on V1: small ones on an **APEM MJTP1243** (6 × 3.5 mm,
`Button_Switch_THT:SW_PUSH_1P1T_6x3.5mm_H4.3_APEM_MJTP1243`). AP1, AP2 and
A/THR on a **TE 1825910-6** 6 × 6 mm (`Button_Switch_THT:SW_PUSH_6mm_H5mm`). Each
has a 1206 green annunciator LED and a 1206 warm white legend LED (in the
backlight strings, see *Korry legends join the strings*). The
G-Switch of the OVHD does not fit the small Korry.

## EFIS — schematic 0.1 (2026-10-17)

`EFIS_Left/EFIS_Left.kicad_sch`, A2, ERC clean. EFIS_Right gets the same
schematic. Its PCB is the mirror image of the left one, made after the left
layout.

| Block | Parts |
|---|---|
| MCU | RP2040-Zero, fed by its USB-C from the EFIS back board. 3V3 feeds the OLED, the 74HC165s and the TLC5927 |
| OLED | Bare 1.3" SH1106 glass on `OLED_Carrier_1`, as the FCU strips (2026-10-28; the 4-pin module header was a leftover and is gone). J1 1×6 to the carrier: +3V8, GND, SCL, SDA, OLED_RST, +3V3. 4.7k I2C pull-ups, U8 TLV758P 3.8 V from +5V_LED for the charge pump, RC reset R11/C16 |
| BARO stack | 3-pin 2.54 header to the encoder board (A, B, GND), 2-pin to the push board (PUSH, GND); PULL = two G-Switch on this board, in parallel. 10k pull-ups on A/B |
| hPa/inHg | DRV5033FA Hall switch, SOT-23 on the panel side, under the magnet of the BARO ring rotor (same as the FCU ALT) |
| Inputs | 4 × 74HC165 (27 used, 5 spare), 4 × 10k SIP-9 bussed networks |
| Switches | 7 Korry on APEM MJTP1243, MODE and RANGE on the 1P8T, 2 × E-Switch 100 ON-OFF-ON |
| Annunciators | TLC5927, VDD 3.3 V, R-EXT 1k (no capacitor), 7 green 1206 LEDs. Anode rail dimmed by AO3401A + AO3400A as OVHD v2 (BS170 → AO3400A for 3.3 V gate drive) |
| Integral | Korry legend and panel LEDs: warm white 1206 strings on +12V_SEC (sheet `backlight`), low side AO3400A on GP10 |
| Flood, pots | Dropped 2026-10-22 and removed from the schematic: GP12 and GP26/27 are spare |
| Power | J6 4-pin JST VH from the EFIS back board (EFIS_Back J3), 22 µF on +5V_LED, 100 µF on +12V_SEC |

Because the TLC5927 runs from the Zero's own 3V3, it powers up and down
with the MCU. The OVHD hot-plug lock-up, where the TLC sat on a rail that
outlived the MCU, cannot happen here.

## FCU — schematic 0.1 (2026-10-17)

`FCU/FCU.kicad_sch`, A2, ERC clean.

| Block | Parts |
|---|---|
| MCU | RP2040-Zero, GPIO map as above, GP28 = TCA9548A reset |
| OLEDs | **six** 1.3" SH1106 in two butted strips of three (L1–L3, R1–R3) either side of the centre bar; TCA9548A at 0x70, channels 0–5. 4.7k pull-ups on the main bus and on every channel, as V1. Each strip's glasses sit on an `OLED_Carrier`, linked by two 1×6 headers (see *OLED carriers*) |
| Push/pull stacks | per knob: 3-pin 2.54 header to the encoder board, 2-pin to the push board, PULL pair (two G-Switch in parallel) on this board. 10k pull-ups on A/B |
| ALT 100/1000 | DRV5033FA Hall switch, SOT-23 on the panel side, under the magnet of the ALT ring rotor |
| Inputs | 3 × 74HC165 (18 used, 6 spare). V1's LVL_OFF was the V/S push, now VS_PUSH |
| Switches | LOC, EXPED, APPR on APEM MJTP1243; AP1, AP2, A/THR on TE 1825910-6 (`SW_PUSH_6mm_H5mm`); SPD/MACH, HDG/TRK, METRIC ALT on the same 6 × 6 mm tactile (`SW_PUSH_6mm_H5mm`), not V1's 12 mm (see *Panel stack-up*) |
| Annunciators | TLC5927 + 6 green 1206 LEDs, anode rail dimmer as the EFIS |
| Integral | Korry legend and panel LEDs: warm white 1206 strings on +12V_SEC (sheet `backlight`), low side AO3400A on GP26 |
| Power | J10 4-pin JST VH from the hub J7: +12V_SEC, GND, +5V_LED, GND |


## Panel backlight (2026-10-17, warm white since 2026-10-28)

**The decision:** warm white LEDs on the 1206 hand-solder pads, **ordered as
Broadcom ASMD-CWG7-NX7J2** (DigiKey 516-ASMD-CWG7-NX7J2CT-ND, 3014, 2700 K,
2026-11-17). Its terminals wrap up the package sides, so it hand-solders like a
1206. A Chinese 1206 warm white (e.g. XINGLIGHT XL-3216WWC, LCSC C965830,
2800–3400 K) fits the same pads if the user buys those later. In **strings of 3 with 510 Ω on
+12V_SEC**, about 6 mA per string. On each board they sit in a hierarchical
sheet, `backlight.kicad_sch`, that connects to the main sheet only through
`+12V_SEC` and `BL_RET`. Brightness is set by the PWM on the integral
MOSFET, only downwards from there.

* **Why 6 mA:** the LED gives 500–1000 mcd at 20 mA, far more than a
  legend needs. Lower current also lowers Vf: about 2.85 V at 6 mA against
  2.7–3.4 V at 20 mA.
* **Why 3:** 3 × 2.85 = 8.55 V leaves about 3 V across 510 Ω from 11.6 V
  (12 V less the hub Schottky). LEDs from one reel share a 0.1 V Vf bin,
  so strings side by side differ by about 5 % in current. Four would leave
  almost nothing for the resistor.
* **Why strings and not one LED per resistor:** a third of the resistors
  and a third of the current. The 5 V LED rail feeds only the annunciators.
* **Count:** the user estimates 38–40 LEDs per EFIS and 42–44 on the FCU,
  for the legends and the rings around the encoders, Korry excluded. The
  sheets use **13 strings (39 LEDs) per EFIS and 14 (42) on the FCU**, plus
  the Korry strings: 46 LEDs and 16 strings per EFIS, 48 LEDs and 16
  strings on the FCU, about 0.1 A per board. Trim `NSTR` once the legends
  are drawn.
* **Harness wire:** AWG 20 PVC, insulation Ø1.7 mm or more, for the VH crimp terminals (AWG 22–18, insulation Ø1.7–3.0): see `assembly.md`, parts.
* **Harness pin 1** is `+12V_SEC` on the FCU and on both EFIS harnesses (hub J7, EFIS back board J3), fused at 2 A on the hub (F2) and 0.7 A per EFIS (F5/F6).

### Korry legends join the strings

The Korry legend LEDs are the same warm white, one per Korry, in strings on
+12V_SEC in the same backlight sheet:

| Board | Strings | Resistor |
|---|---|---|
| EFIS | FD-LS-CSTR, WPT-VORD, NDB-ARPT | 510R, 1k, 1k |
| FCU | LOC-AP1-AP2 and ATHR-EXPED-APPR | 510R and 510R |

Two-LED strings take 1 kΩ for the same 6 mA. Every backlight LED on a
board, Korry or panel, returns through BL_RET to the one integral MOSFET.

### FCU board, re-placed for the strings of 3 (2026-10-28)

`tools/pcbgen/fcu_backlight.py` put the 42 panel LEDs back under the
legends and re-packed the 16 string resistors on the back. Every other part
kept its place. Clearances checked against `3D Files/FCU.FCStd`:
* LED top at Z −12.2 against the diffuser at −8, so 4.2 mm of air;
* only the Korry cases, the six fixing bosses and the 16 push/pull pillars
  come down into the gap, and the LEDs keep 3.5 mm from case walls and
  3 mm from bosses and pillars;
* no LED under the ALT ring rotor (R 14.3, Z −8 … −10.5). It would clear
  it by 1.7 mm, but it would light nothing there.

Then re-routed from scratch with the procedure in `tools/pcbgen/README.md`.
Freerouting left U5 pin 24 and R8 (+3V3), and `astar_route.py` closed both.
177 fence vias, GND pours, **DRC 0 violations, 0 unconnected, parity
clean**. Every value is now on the silkscreen, outside its part
(`tools/pcbgen/silk_values.py`); until then the FCU had them only on Fab,
against the user's rule. LEDs show their colour code: G green, WW warm
white.

### What colour the real panel is

There is no wavelength to copy, because the real panels are lit by
filament lamps, not LEDs. A sim-panel builder reports **MS24367-715
(5 V, 0.12 A, 0.6 W)** printed under original A320 panels. He also finds
them bright enough at 2.5–3 V, which pushes a filament well towards
orange. This is one source, not an Airbus document
([sim-on-a320.com, "Panel burns!"](https://sim-on-a320.com/blog/2018/02/20/panel-burns/)).

A filament gives a continuous spectrum that shifts from warm yellow to
orange and red as it is dimmed. That fits photos of the same panel
looking yellow in some shots and deep orange in others
([pilotsofamerica thread](https://www.pilotsofamerica.com/community/threads/question-about-the-cockpit-illumination-colour-of-the-airbus-320.142360/)).
No LED follows that shift. The choice:

* **Orange/amber: ruled out (2026-10-28).** The RMP V5 LEDs are 592 nm
  (0805, from DigiKey) and look too orange on the panel.
* **Chosen: warm white, 2800–3400 K** (2026-10-28), the user's call without
  a bench test. 1206 at 2200 K is not stocked at LCSC.

## Ring selectors: hPa/inHg and ALT 100/1000 (2026-10-17)

The rings sit in front of the panel, around the shaft. Their sensor
therefore belongs on the **section board**, by the shaft hole, not on the
push/pull stack behind it. An earlier draft carried a RING pin on every
stack header. That was wrong, and it is gone: the stack wiring is described
in *Push/pull stacks* below.

**Sensor: DRV5033FA** (first drafted in TO-92, now SOT-23: see below), an omnipolar Hall switch (2.5–38 V,
open-drain). A 3 mm magnet is embedded in the printed ring, and the output
goes straight into a 74HC165 input, whose 10k pull-up it shares. The
input reads low when the magnet faces the sensor.

* **Why Hall:** no contact, no force on the ring, and it tolerates the play
  of printed parts. The detent feel is free to be designed into the ring.
* **What V1 used:** an ON-ON lever switch moved by the ring.
* **Other options considered:** a lever microswitch, which needs a cam and
  takes actuation force, and a slotted opto, which needs a flag and an LED
  current. Both work, and both are more sensitive to print tolerances.
* **To confirm in the 3D design:** magnet size and the air gap, so the field
  at the sensor clears the DRV5033FA threshold in one position and drops
  below release in the other.

### FCU ALT 100/1000: ring, hub and rotor (2026-10-20)

On the FCU the ring is in front of the panel face, more than 13 mm from the
PCB, which is too far for a Hall switch. **So the magnet comes back to the
board instead of the sensor going forward.** The ring has three printed
parts, all on the ALT axis:

1. **The ring:** the only visible part. Its lever runs from "100" to
   "1000", about 60–90°.
2. **A tubular hub** through the panel. It is the pivot and holds the ring
   axially, and the knob shaft runs inside it. The panel hole grows from
   Ø12 to about Ø14 for it.
3. **A rotor** in the 5 mm gap behind the diffuser, from Z −8 to about
   −10.5. It is keyed and clipped to the hub from behind, before the PCB
   goes on. It carries the magnet about 2 mm above the sensor, and clears
   the LEDs, which stop at −11.9.

* **Detent:** ball and spring in the back of the diffuser, against two
  notches in the rotor. The detent alone must stop the rotor on the two
  positions, because the sensor gives no feel.
* **Sensor:** U7 is now a **DRV5033FA in SOT-23 (DBZ)** on the panel side of
  the PCB. In that package it reads the field perpendicular to its top face.
  * Pins: 1 VCC, 2 OUT, 3 GND. The TO-92 order is different.
  * FA thresholds: BOP 1.8 / 3.5 / 6.8 mT (min/typ/max), BRP down to
    0.5 mT. The Hall element is 0.7 mm above the package base.
* **Magnet, small:** about **Ø2 × 1 mm N52**. The ideal-cylinder estimate
  is about 40 mT at 2 mm and about 0.4 mT at 11–12 mm. A Ø3 × 2 mm magnet
  would still give 1–2 mT at 11 mm, which may never release the sensor.
  * Rotor travel: **10–12 mm at the magnet**, for example a 10 mm radius
    over 70°.
  * Confirm on the bench.
* **Pointer and magnet (2026-10-20):** the legends are measured from the
  ALT axis, with 0° to the right and angles counter-clockwise:
  * "100" is centred at 117° and "1000" at 58°, so the ring travels 59°;
  * the text starts at r 14.7, so the pointer tip ends at r 14–14.5, past
    the white ring (r 13), with its underside 0.3–0.5 mm above the face;
  * the magnet rides at **r 12, at the pointer's angle**, which gives
    11.8 mm of travel;
  * **U7 sits at r 12, 117°**, under the magnet when the ring points at
    "100". In panel coordinates that is (41.64, 3.19).

The EFIS BARO ring (hPa/inHg) has the same problem and takes the same
design: U7 on the EFIS board is the same SOT-23 DRV5033 on the panel side
(2026-10-28).

* **U7 moved (2026-11-09), before the boards were ordered.** `efis_pcb.py` had
  put it under the panel's `HallChannel`, which is the detent **ball pocket**
  (r 13.8, straight below the shaft, as Pocket019 on the FCU), where the magnet
  never passes. `tools/pcbgen/efis_move_u7.py` moved it on both routed boards.
* **Pointer:** "hPa" at 46.6° and "inHg" at 133.4°, the inner ends of the two
  legends, so the ring travels 86.8°.
* **U7 at r 12, 100°.** At 46.6° the board under the rotor is crossed by front
  tracks (BL_RET, BARO_ENC_B, KORRY_LS), and at ±25° and ±155° there are the halo
  LEDs. 100° is free on both boards. So the magnet is **not under the pointer**:
  the rotor carries it 53.4° counter-clockwise of it.
  * Ring on "hPa": the magnet is over U7 and BARO_UNIT reads **low**.
  * Ring on "inHg": the magnet is at 186.8°, 16.5 mm from U7, and it never
    comes near the ball at 270°.
* C8, U7's 100 nF on the back, moved behind it, outside the disc zone and the
  pillar spacers. Both boards: DRC clean, no unconnected items, no parity issues.
* **Parts (2026-11-09), `3D Files/BARO_KNOB.FCStd`, by `tools/freecad/baro_knob.py`:**
  * ring: a link to the ALT ring, which is the same part (the user's choice);
  * rotor: a copy of the ALT rotor with the detent seats at ring angles 313.4° and
    226.6° (r 13.8, where the ball meets them on hPa and inHg) and the magnet
    at r 12, 143.4° (pointer on +Y). Its binder of the ring is detached;
  * knob: the ALT lower piece (it sits inside the ring) with the SPD cap 5 mm
    higher (19 … 26), without the white ring groove, and "PULL" over "STD" in
    OpenBus 3.2 mm, engraved 0.4 mm, for white in Bambu Studio;
  * link them as the FCU ALT parts: ring and rotor at Z −5 turned by the pointer
    angle less 90° (−43.4° on hPa), the knob turned 90°.

* **DRV5033AJ** (marking +QLAJ / 1J72) also fits: BOP up to 12 mT, BRP
  down to 1 mT (TI datasheet). The ring field is about 40 mT over the
  sensor and 0.2 mT (Ø2 × 1) or 0.43 mT (Ø3 × 1) away, so it switches
  with margin either way.
* **Ordered (2026-11-17): DRV5033AJQDBZRQ1**, the AEC-Q100 version of the AJ
  in the same SOT-23 (DBZ), pins 1 VCC, 2 OUT, 3 GND. The FA was out of stock
  at DigiKey until February 2027. Its 2.7 V minimum supply is met: U7 runs from
  +3V3 on the FCU and on both EFIS. The schematics keep the value DRV5033FA.

## Push/pull stacks (2026-10-17)

The stacks are mechanically the user's prototype. Each knob has four
G-Switch PS-7054DVB-6PN, two per direction, so the disc presses level:

| Where | What | Connection |
|---|---|---|
| Section board, back | **PULL** pair, either side of the shaft | in parallel on the knob's PULL input |
| `PushPull_Buttons` | **PUSH** pair, either side of the shaft | 2-pin 2.54 header: 1 PUSH, 2 GND |
| `PushPull_Encoder` | EC11, half-D 25 mm shaft, no push switch | 3-pin 2.54 header: 1 A, 2 B, 3 GND |

* Each small board has its own Dupont cable to the section board. The
  headers have different pin counts, so the two cables cannot be swapped.
* The same two small boards serve all six knobs: BARO × 2, SPD, HDG,
  ALT and V/S.
* Outlines, shaft holes and standoff positions come from FreeCAD.

## Checks before layout (2026-10-17)

* **Footprints:** all 306 assigned footprints exist, in the KiCad 10
  library or in GSV2. Every symbol's pin numbers match its footprint's pads
  on all six boards, so *Update PCB from Schematic* has nothing missing.
* **Current budget.** Typical datasheet values, placeholder LED counts and a
  ~0.5 A guess for the flood strip (dropped on 2026-10-22, so F2 now has
  more margin). None of it is measured yet.

| Rail | Load | Estimate | Limit |
|---|---|---|---|
| Zero 3V3, EFIS | RP2040, 1 OLED (logic only), TLC5927, Hall, pull-ups | ~60 mA | unmarked LDO (clone, 2026-11-06): bench test at 100 mA |
| Zero 3V3, FCU | RP2040, 6 OLEDs (logic only), TCA9548A, TLC5927, Hall, pull-ups | ~140 mA, padded (about 50 mA by datasheet) | unmarked LDO (clone, 2026-11-06): bench test at 100 mA |
| Logic 5 V | hub + 3 Zeros | ~300 mA | R-78E 1 A, TPS2115A 0.8 A; PC USB fallback 500 mA |
| 12 V → R-78E logic (F3) | logic | ~140 mA | 0.5 A |
| 5V_LED | 20 annunciators at 19 mA, all on in ANN TEST | ~380 mA | R-78E 1 A |
| 12 V → R-78E LED (F1) | annunciators | ~200 mA | 0.7 A |
| +12V_SEC (F2) | 37 strings at 16 mA (flood dropped) | ~0.6 A | 2 A |
| Adapter | everything | **~1.45 A** | use a **12 V 3 A** adapter; 2 A would run at ~75 % |

**Regulators:** both 5 V rails come from a **RECOM R-78E5.0-1.0**. It has
an 8–28 V input, gives 1 A, and fits the same SIP3 footprint as the 0.5 A
version. The LM2596 (now oversized) and the P78A05 (no longer available)
are gone.

The R-78E accepts **at most 220 µF on its output**, so the capacitors were
cut:
* LED rail: 10 µF + 47 µF on the hub, 22 µF per section board, ~125 µF in all;
* logic rail: 10 µF at the converter, 100 µF after the TPS2115A, 4 × 10 µF
  on the ports, ~170 µF in all.

Each input has 100 µF + 10 µF, following the datasheet.

## FCU displays: two strips of three (2026-10-17)

V1 put five OLEDs behind a black mask. Only SPD and HDG touched, because
butting all five would have left the windows too small for the push/pull
knobs under them. V2 uses **six 1.3" SH1106 in two strips of three**,
butted glass to glass, either side of the centre support bar.

* **Firmware:** each strip is one **384 × 64 canvas**, split across three
  displays. SPD, HDG, HDG-V/S/TRK-FPA, ALT and V/S are drawn above their
  knobs, wherever that falls. The only rule is never to put a digit across
  a seam.
* **Seams:** each glass is 34.5 mm wide with 2.54 mm of black border per
  side, so ~5 mm separates neighbouring active areas. That is the same
  gap V1 already shows between SPD and HDG.
* **Size:** 2 × 103.5 mm plus the bar, inside a ~256–260 mm FCU. The bar
  falls where the real FCU has AP1, AP2 and A/THR.

**Bare glass, to save height.** Sold without the breakout PCB, the same
display is 34.5 × 23.0 mm, against roughly 33 mm of height as a module
([Waveshare/Allvision drawing](https://www.waveshare.com/w/upload/e/e3/1.3inch-SH1106-OLED.pdf)):
* active area 29.42 × 14.7 mm;
* 30-pin FPC on the long bottom edge: 12 mm wide at the glass, fanning out
  to a 22 mm end with contacts at P0.70 (W0.40, 2 mm long). The tail is
  12 mm past the glass edge;
* internal charge pump, so the module's few passives move onto the
  section board.
* **Colour: white, always.** The orange acrylic in front of the glasses
  makes the digits orange; it filters white light, and would only dim or
  block a coloured OLED (the user's rule, 2026-10-22).
* **Part ordered (2026-10-22):** AliExpress "EC Buying" 1.3" OLED bare
  screen, white, 30P welded type, SH1106, SPI/I2C, logic 1.65–3.3 V.
  The glass is marked L2864KSWX. 10 pieces: 6 FCU, 2 EFIS, 2 spare. On
  the first sample, check that the pitch is 0.7 mm (the first to the last
  contact should be about 20.3 mm), where pin 1 lands once the FPC is
  folded, and the BS0–BS2 strapping for I2C.

The FCU now uses the bare glass on two carrier boards; see *OLED carriers*
below. A 2.08" 256×64 panel was rejected: its wider
glass and side FPC would leave gaps between displays.

## Panel stack-up and Korry cases (2026-10-19)

Read from `3D Files/FCU.FCStd` (the user's model). Z = 0 is the panel face;
the back is negative.

| Layer | Z (mm) | What |
|---|---|---|
| Navy face | 0 … about −2 | Opaque, 100 % infill. Legends and lines are holes filled with clear PLA, capped by two 0.12 mm white layers at the face |
| Clear diffuser | to −8 | Spreads the panel backlight to the legends |
| Gap | −8 … −13 | 5 mm of air for the parts on the panel side of the PCB |
| PCB | **−13** | Rests on the Korry cases and six Ø6 bosses, all printed in the panel |

* **Korry cases are printed into the panel**, black, from −3 to −13, with
  0.9 mm walls (2026-10-21, were 1.5). The PCB is their floor, and nothing
  else closes them.
  * The cavity is 0.6 per side wider than the face opening, which stays
    16 × 12 or 16.5 × 16.5 with corner radius 1. That 0.6 step at −3 is
    the stop for the cap.
  * The face opening has a 1 mm chamfer.
* **Korry caps** are in `3D Files/Korry.FCStd`. Every dimension is in its
  `KorryParams` sheet, with one column for small (FCU small and all EFIS)
  and one for large (AP1, AP2, A/THR).
  * The **head**, 0 … −3, goes through the face opening and sits flush at
    rest.
  * The **body**, −3 … −12.5, is 0.6 per side wider and stops against
    the step at −3.
  * Both run `clr` = 0.3 per side inside the opening and the cavity
    (2026-10-28, was 0.2: the first caps stuck even after sanding). The
    body still overlaps the step by 0.3 per side.
  * The shell is 0.8 thick, with a clear lens 1.2 thick on top.
  * A divider at y = 0 splits the green (top) and legend (bottom) LEDs.
    The block around the switch presses the actuator, at −8.68 (small)
    and −8.05 (large). Over the switch pocket it keeps a solid ceiling
    `blk_top` (1 mm) thick, so the pocket stays closed to both halves.
    From the pocket edges a 45° roof rises to the divider, so the cap
    still prints face down without support. Run up to the lens, the
    full block shaded the inner half of the legend and the bars (seen
    on the first print, 2026-10-24).
  * Three annunciator bars, not four, as on the real panel.
  * The actuator tops come from bench heights of 4.32 and 4.95 mm. The
    travel is 0.23–0.25.
  * Light from a cavity crosses about 1.7 mm of black: the 0.8 cap shell
    plus the 0.9 case wall.
* **PCB fixing:** M2.5 through the board into heat-set inserts in the six
  bosses (Ø2.7 holes) at (±122.5, −38), (±122.5, 31) and (±20, −38).
* **Korry outlines on the PCB:**
  * LOC, EXPED, APPR are 19 × 15 outside and 17.2 × 13.2 inside, centred at
    (−45.5, −35.5), (46, −35.5) and (99, −35.5).
  * AP1, AP2 and A/THR are one T-shaped case with three 17.7 × 17.7
    cavities, centred at (−11.55, −13.25), (11.55, −13.25) and
    (0, −33.25).
* **Under each case wall:** copper on both layers and a row of vias, so no
  light crosses the FR4 between a cavity and the gap. No pads there.
* **Panel side of the PCB, inside the 5 mm gap:** backlight LEDs only,
  plus the stubs of THT leads. Everything else goes on the back:
  * the Zero, the ICs, the SIP-9 networks, the electrolytics, the
    headers, the JST connector and the PULL G-Switches.
* **SPD/MACH, HDG/TRK and METRIC ALT** use the 6 × 6 mm tactile. A 12 × 12
  body has a 17 mm diagonal, and its corners would sit under the
  diffuser, beside the Ø13.5 hole. A 6 × 6 body fits inside the hole. The
  printed cap needs a guide long enough that it cannot tilt.
* **KiCad:** with the parts facing the panel, the KiCad top view is the
  front view. X is the same; Y is inverted.
* **The Hall sensors are not solved by this.** The ring magnet sits in
  front of the face, more than 13 mm from the PCB. That is too far for a
  DRV5033 and a 3 mm magnet. Either a channel brings the sensor up to the
  ring, or a pin in the ring brings the magnet down. This is decided with
  the ring design.

## OLED carriers (2026-10-19)

The FPC tail is 12 mm long, but the PCB is about 8.6 mm behind the glass,
so the FPC cannot reach the section board and still leave room to solder
it. Each strip of three glasses therefore sits on its own **carrier**:
`OLED_Carrier/`, one design for both strips.

* **Size:** 103.5 × 23 mm, the size of the strip, so it adds no height. It
  lies right behind the glasses, inside the diffuser pocket. The user
  extends the pocket down to y 14.8 for the FPC bend.
* **Sides:** each FPC folds round the bottom edge and is soldered to pads on
  the back. All the parts are on the back (KiCad top). The front touches the
  glasses and has nothing on it.
* **Parts per display,** from datasheet section 3.3.5.2: 1 µF flying caps
  on C1P/C1N and C2P/C2N, 4.7 µF on VCC, 2.2 µF on VCOMH, 1 µF on VDD and on
  VBAT, and 560k on IREF.
  * The datasheet text lists C3 2.2 µF and C4 4.7 µF/16 V without saying
    which pin each one goes on. 4.7 µF is put on VCC, the pump output. All
    of them are 25 V parts.
* **I2C setup:**
  * BS0/BS1/BS2 = 0/1/0 selects I2C;
  * D/C# (SA0) to GND sets address 0x3C;
  * D1 and D2 tied together are SDA, D0 is SCL;
  * unused interface pins go to GND;
  * pins 7 and 29 are labelled NC/VSS in one table and VSS/VLSS in
    another. Both go to GND, which is right either way.
* **Two 1×6 links to the section board,** on the glass seams, in the gaps
  between the FPC ends, 17.25 mm either side of the strip centre:
  * J1: +3V8, GND, SCL/SDA of displays A and B;
  * J2: +3V3, GND, OLED_RST, SCL/SDA of display C.
  * On the FCU they land at x −72.25, −37.75, 37.75 and 72.25, y 27.85.
* **Header, decided 2026-10-20:** a standard THT 2.54 header sits on the
  section board, body on the panel side, from Z −13 to −10.5. Its long pins
  enter plated holes in the carrier (no header body there).
  * **Corrected 2026-12-05.** The pins were meant to be trimmed to stop
    0.5 mm short of the carrier front. But a standard 2.54 header has only
    **5.5 mm of pin over its 2.5 mm body** (the user's parts; I had assumed
    about 6), so even untrimmed they stopped 0.5 mm inside the holes, the
    joints made from the front did not hold, and four of the six glasses
    were dead or intermittent. The spacer is now 5.9 mm (carrier back −7.1,
    front −5.5): the pins come 0.5 mm out of the front, untrimmed, and the
    joint fills the hole. The glasses lie straight on the carrier front:
    the FPC is only just long enough to wrap round the carrier, so the 1.2 mm
    foam planned here on 2026-12-05 (to keep the glass at −4.3) does not fit,
    and neither did the earlier 0.2 mm tape (bench, 2026-12-05).
  * They are **soldered from the carrier front**, before the glasses are
    folded onto it. Once stacked, the carrier back is buried in the 5.9 mm
    gap and cannot be reached. Sequence in `assembly.md`, step 4.
  * A standard SMD header was too short: about 6 mm of pin past the body,
    against the roughly 7 mm needed to cross a 6.9 mm gap and a 1.6 mm
    board.
* **3D placement in FreeCAD:** `3D Files/OLED_Carrier.step` is exported
  with `--drill-origin`, so it is centred on the strip. Each strip takes
  one link:
  * rotate it 180° about Y;
  * move it to (∓55, 27.85, −5.5).

  The carrier front then sits at Z −5.5, with the glass resting on it, and
  its back at −7.1 (−4.5 / −6.1 until 2026-12-05; the links in `FCU.FCStd`,
  `EFIS_L.FCStd` and `EFIS_R.FCStd` moved on 2026-12-05). The glass model on
  each FPC footprint is offset 1 mm further out (z −2.7, was −1.7), as are the
  glass solids in `OLED_Carrier.FCStd` / `OLED_Carrier_1.FCStd`, so the glasses
  stay at Z −4.40 … −2.94, where they were checked. **That offset is now wrong:**
  with no foam the glasses really sit at about −5.5 … −4.04, 1.1 mm further back
  (bench, 2026-12-05); the models have not been moved yet.
* **Measured on the samples (2026-11-01):** glass 34.3 × 22.9 mm; the lit
  area, by eye, 34.1 × 18.7 mm; the FPC contacts span about 22 mm in all.
  Photos of the FPC (pin 1, BS0–BS2) still to come.
* **Pin 1, from the user's sample (2026-11-05):** seen from the front with
  the FPC down, pin 1 is the first contact on the left and pin 30 the last
  on the right. The 30 contacts are bare on **both** faces of the FPC, each
  with two plated holes. Folding round the bottom edge keeps pin 1 under
  the left edge of the glass seen from the front.
  `GSV2:FPC_SH1106_1.3in_30P_P0.70mm_Solder` is drawn that way (pads 0.45 ×
  3.0 at 0.7). The silkscreen marks only pads **1** and **30**: the user's
  call, since a left/right note depends on how the board is held.
* **Placed and routed (2026-11-05),** `carrier_pcb.py`, then `edge_keepout.py`
  and `route_board.sh`. DRC clean, parity 0.
  * Each display's parts are in two rows above its pads, next to the pins
    they serve: the flying caps by pins 2–5, VDD/VBAT by 6–11, IREF, VCOMH
    and VCC by 26–28.
  * Below the pads the FPC lies folded, so there are no parts there, only
    the GND pour, which joins the GND pins at the lower end of their pads.
  * **The fold is tight.** With the FPC taut its contacts cover the pads exactly, so
    it bends sharply round the board edge. On EFIS L two reused glasses, already
    desoldered and resoldered, ended with cracked FPC tracks: the diode test from J1 read
    0.5-0.8 V flat and OL folded, with the joints good (2026-12-23). New glasses work.
    A next revision should put J3 about 1 mm nearer the bottom edge.
  * Silkscreen: one line above each part, its reference and the value in
    short form (C12 4u7). `silk_values.py` is not run on the carriers: with
    rows 4.5 mm apart it put some values next to the neighbouring part.
* **Checked on the sample (2026-11-06):** folded round a 1.6 mm board, the bare
  contacts land 6.5 … 9.5 mm from the bottom edge, on the pads. Diode test, no
  power: pins 10–25 all show the input signature (≈ 0.5–0.8 V from pin 8 and to
  pin 9, OL reversed), so 8 = VSS, 9 = VDD and the standard SH1106 30-pin map holds.

**VDDB, the charge pump supply, must be 3.5–4.2 V.** The 3.3 V rail is
below that. A TI **TLV758P** in SOT-23-5 on the section board makes
3.80 V from +5V_LED, with 59k/10k on FB (VFB 0.55 V) and EN tied to IN.
* It is rated 500 mA.
* At 0.15 A it dissipates 0.18 W. With RθJA 177 °C/W that is a rise of
  about 32 °C.

**Display reset:** an RC on the section board (10k, 1 µF). GP29 stays
spare.

### OLED spacers (2026-11-05)

The carriers floated on the long header pins: nothing set their height. A printed
**spacer** under each carrier does, the user's choice over a socket pair.
* `3D Files/OLED_Spacers.FCStd`, from `tools/freecad/oled_spacers.py` (keepouts from
  `tools/pcbgen/carrier_keepouts.py`). Four Parts, each one PartDesign Body: FCU strip
  L and R, EFIS L and R.
* Each stands on the section board front (Z −13) and holds the carrier back at −7.1, so
  **5.9 mm tall** (6.9 until 2026-12-05, see the header note above). It touches the carrier only where the back is free:
  * a block round each header, with a pocket for the header body (2.84 × 15.54 × 2.7)
    and a Ø1.5 hole per pin (1.2 printed too tight in PETG), so it slides over the pins;
  * a rail along the top edge, 1.6 mm wide, above the top row of parts;
  * rails down the short sides: both ends on the FCU strip, the side away from the
    header on the EFIS, which has a single header.
  * Courtyards + 0.3 and the folded FPC (bottom edge up to the pads) stay clear, and so
    do the panel bosses (r 3.5). It stays 0.75 mm inside the glass pocket walls.
* It stays in. Once the panel is screwed on, section board, spacer and carrier are
  clamped together, so a carrier held by one header (EFIS) cannot tilt. This
  replaces a dummy header, which would have needed new holes and re-routing.
* The two EFIS spacers are the **same shape**, not mirror images. Both EFIS use the
  same carrier, header 15 right of the glass centre seen from the front.
* Linked into `FCU.FCStd` (`OLEDSpacerL/R`), `EFIS_L.FCStd` and `EFIS_R.FCStd`
  (`OLEDSpacer`) by `link_spacers.py`, no placement. No interference with the panel
  bodies or the linked PCBs. `efis_panel.py` now carries every link of the old file over
  when it rebuilds an EFIS file (`keep_gui.take_links` / `put_links`).

### One-glass carrier for the EFIS (2026-10-28)

The EFIS board sits at the same depth as the FCU board, so its QNH glass
has the same problem and gets the same answer: `OLED_Carrier_1/`, one
design for both EFIS.

* The circuit of one display of `OLED_Carrier` (display A), generated by
  `carrier_circuit.py ... single`, so the two cannot drift apart.
* **One 1×6 link** to the EFIS board, the same THT header and trimmed pins
  as the FCU: 1 +3V8, 2 GND, 3 SCL, 4 SDA, 5 OLED_RST, 6 +3V3.
* The EFIS board carries what the FCU board carries for its strips: the
  TLV758P at 3.8 V, the 4.7k pull-ups and the RC reset.
* **Board (2026-11-05):** `carrier_pcb.py ... single`. It is 34.5 × 23,
  the glass. The header holes are 15.0 right of the glass centre seen from
  the front, so on the left seen from the back, with pin 1 up. That matches
  J1 on the EFIS boards (glass centre + 15.0, GY + 0.5). The FPC pads, parts
  and labels are as on the strip. DRC clean, parity 0.
  `3D Files/OLED_Carrier_1.step` is centred on the glass.

## First board drafts (2026-10-19)

`tools/pcbgen/` writes `FCU/FCU.kicad_pcb` and
`OLED_Carrier/OLED_Carrier.kicad_pcb` from the netlists and from the
FreeCAD panel. Schematic parity is 0 on both. The remaining DRC items are
unrouted nets and silkscreen overlaps.

**Placed on the FCU, because the panel fixes them:**
* the outline, which is the diffuser outline, with Ø12 cut-outs for the
  four shafts;
* H1–H6 on the panel bosses and H7–H22 on the stack pillars;
* each Korry switch at its cavity centre, with the green annunciator LED
  above it and the warm white legend LED below, as on the real glareshield;
* the three 6 × 6 tactiles;
* the PULL G-Switch pair 10 mm above and below each shaft, on the back;
* the stack headers 18.5 mm above each shaft, on the back;
* the four carrier headers.

**Panel LEDs (2026-10-20):** the 44 panel LEDs are placed from the white
legends in the FreeCAD model.
* `fc_export.py` samples the legend faces. `fcu_pcb.py` runs a
  weighted k-means, one cluster per LED, with k-means++ seeding and the
  best of 6 runs.
* Each LED then moves to the nearest free spot, at most 15 mm away.
  A free spot keeps:
  * 3.5 mm from THT pads, Korry walls and the board edge;
  * clear of the shaft cut-outs (radius + 2.5 mm), the button holes
    (radius + 1.5 mm) and the bosses (radius + 3 mm);
  * out of the OLED zone;
  * at least 5.5 mm from the other LEDs.
* Strings of 4 are made left to right, so each string is local.
* Count within 16 mm: knobs SPD 4, HDG 5, ALT 6, V/S 6; buttons SPD/MACH 3,
  HDG/TRK 5, METRIC ALT 6. The SPD/MACH corner is tight, against the board
  edge.

**Back side (2026-10-20):** the logic is placed by a packer in
`pcbkit.Kit.pack`. Each part goes to the free spot nearest its target, with
courtyards 1.5 mm apart for hand soldering.
* **Fixed targets:**
  * the Zero at the top centre, turned so its USB-C points left. Pointing
    up, the plug would hit the unit cover. A 16 × 14 mm zone past the
    USB-C (Eco2.User) stays empty for the head of a **90° USB-C cable**,
    which leaves straight back to the hub. **Since 2026-11-15 the zone is a slot
    through the board** (board x 126.5…136.7, y 76.5…89.5; case X −23.5…−13.3,
    Y 20.5…33.5), for the same reason as on the EFIS boards: the receptacle centre is
    2.34 mm off the back, so a 90° plug head sits half inside the board. R109 (510 Ω,
    D125 string) was in it and moved 8.75 mm to board (124.25, 87.19). The board was
    rerouted with `tools/pcbgen/fcu_route.sh`; VS_PUSH to U3 pad 6 was left open by
    both routers (the nets that crossed the slot area now go round it, past U3) and
    the user routed it by hand with the interactive router. DRC 0 / 0 / 0 with
    warnings. Between the slot and the Zero window a 1.62 mm corridor carries one
    track (SCL), centred by `slot_corridor.py`;
  * J10 (power from the hub, JST VH on the back) stays where it was: its four lead
    tails are under the right OLED spacer, which has a 2 mm recess over them
    (`oled_spacers.py`, from `tail_pads.py`). Moving it instead (tried 2026-11-15)
    put its body against the case under screw 4;
  * J10 at the top right;
  * the LDO between the left-strip headers;
  * the TCA next to the Zero;
  * the TLC behind the Korry row.
* **Other targets:** decoupling caps sit by their IC. Everything else goes
  to the centre of the pads it shares a signal net with.
* **Kept free:**
  * a 32 × 32 mm square behind each shaft, left to the push/pull stack;
  * the screw heads and pillars.
* **THT pins** must also clear the SMD pads on the panel side by 1 mm, and
  the Korry cases.
* **Result:** DRC shows no clearance or courtyard errors. What remains is
  silkscreen overlaps and unrouted nets.
* **U7, the Hall sensor,** is now on the panel side. See *FCU ALT 100/1000*
  above.

On the real glareshield the green annunciator bar is the upper half of each
Korry and the legend the lower half (confirmed by the user, 2026-10-19).

## Push/pull stack boards (2026-10-21)

`tools/pcbgen/pp_pcb.py` writes `PushPull_Buttons` and `PushPull_Encoder`.
One design of each serves every knob.

* **Both boards:**
  * 32 × 32 mm, the square the section board keeps free behind each
    shaft;
  * M2.5 holes for the pillars at the corners of a 25 × 25 square;
  * KiCad top faces the panel. The drill/STEP origin is the knob axis.
* **PUSH board:**
  * a Ø12 hole for the knob stem;
  * the two PUSH G-Switches on the front, 10 mm above and below the axis,
    facing the PULL pair on the section board. The Ø26 disc runs between
    the two pairs.
* **Encoder board:** the EC11 on the front, with its shaft on the axis.
* **Headers:** a right-angle header on the back of each board, along the
  top edge, pointing up toward the stack headers on the section board:
  * ENC at x −5;
  * PUSH at x +6.5, clear of the G-Switch pins.
* **3D placement:** `3D Files/PushPull_*.step` need no rotation. Each one
  moves by (shaft X, shaft Y, Z), where Z is the board front minus 1.6.
  The Z values come from the stack heights:
  * PULL G-Switch height, disc and travel, PUSH G-Switch height, for the
    PUSH board;
  * the EC11 body, for the encoder board.
  * These are measured on the user's prototype.
* **Stack heights (2026-10-21):**
  * the G-Switch PS-7054 stands 12.6 mm off its board, plunger released.
    Its 2 mm travel *is* the push and pull stroke: no click, a real-feeling
    2 mm push or pull, as on the aircraft. That is why the tall switches
    stay;
  * the disc is 2 mm thick and touches both plungers at rest, so the two
    spring pairs centre it.

  | Item | Z |
  |---|---|
  | Section board back | −14.6 |
  | Disc | about −27.2 … −29.2 |
  | PUSH board front / back | −41.8 / −43.4 |
  | Encoder board front / back (moved 6 mm back on 2026-10-21) | −56.4 / −58.0 |
  | Bottom of the stack, with right-angle header and cable | about −61 |

  * Pillars: 27.2 mm from the section board to the PUSH board (for
    example 15 + 12), and 13 mm from the PUSH board to the encoder board.
  * STEP link Z: −43.4 for the PUSH board, −58.0 for the encoder board.
  * The case cavity must reach about −66, which is 12 mm of panel plus
    about 54 mm of case: 4 mm more than the first estimate, by the user's
    choice, so that the shaft does not run right up to the section
    board.
  * **Encoder: Bourns PEC11R-4230F-N0024** (the user's part, DigiKey):
    * vertical, rear-facing PC pins;
    * 24 detents, no switch;
    * **30 mm shaft**, flatted over the last 12 mm (4.5 across the flat);
    * M7 bushing 7 mm long, body 12.5 × 13.4, 6.5 mm to the mounting
      surface.
    * Its pinout is not the Alps EC11E one: the lugs are 13.2 mm apart,
      not 11.2. The footprint `GSV2:RotaryEncoder_Bourns_PEC11R-4xxxF-Nxxxx`
      and a simple 3D model `Libraries/3dmodels/PEC11R-4230F-N.step` are
      drawn from the datasheet, with the origin on the shaft.
  * With the encoder board front at −56.4:
    * the body top is at −49.9, 6.5 mm under the PUSH board;
    * the bushing ends at −42.9, just inside the PUSH board's Ø12 hole;
    * **the shaft tip reaches −19.9**, with the flat from −31.9 to −19.9.
    * The knob stem slides over that flat, carrying the disc at −27.2 …
      −29.2, with 2 mm of travel each way.

## Knob stems (2026-10-21)

One stem serves all four knobs, linked four times. It is the user's file,
built as a revolution plus two D features. Z = 0 is the panel face, and
positions are at rest.

| Part | Size |
|---|---|
| Pin for the knob cap | Ø7, from +1 to +6, flat at 2.5 mm from the axis |
| Shoulder (the cap sits on it, which carries the push) | +1 |
| Tube | **Ø11.6**, guided in the Ø12 panel hole (0.2 mm a side) and, on the ALT, in the ring's Ø12 bore |
| Disc, part of the stem | Ø26, 2 mm, from −27.2 to −29.2, between the PULL and PUSH G-Switch pairs |
| Tube bottom | −35 |
| Bore | **Ø6.4** (was 6.2: too tight on the first print, 2026-10-23), from the bottom up to −17.4 |
| D in the bore | flat at **1.7 mm** from the axis (was 1.6), from −29.5 to −22 (0.3 mm chamfers). **Bench-tested 2026-10-23 with Ø6.4:** the encoder slides in freely, the push/pull stroke is unhindered and the D still drives the rotation with no play |

* **Stem 1 mm longer on the knob side (2026-12-08):** on the bench the section board sits
  about 1 mm further back than drawn, on 1 mm PTFE washers between the panel bosses and the
  board (without them the screws pressed the round buttons against the Korry cases). The
  stem keeps everything from the bottom to the disc and the bore as drawn above; only the
  knob side grew: tube up to **+2**, shoulder at +2, pin and its D from +2 to **+7**
  (`Shaft.FCStd`, sketch constraints 6 → 7 and 1 → 2). In the model the board is still at
  −13, so there the knob shows 1 mm proud; on the bench, with the board 1 mm back, it sits
  where it was. Clearances with the board group 1 mm back, from the 2026-11-16 record:
  section board part over hub J8 1.26 → **0.26**, J7 / J8 plugs 1.65 → 0.65, J8 wires
  1.72 → 0.72, hub board 2.06 → 1.06; every other moving/fixed pair was ≥ 2.5, so ≥ 1.5 now.
* **Why Ø11.6:** at Ø10 only the encoder shaft located the stem, and the knob
  wobbled. Now it is guided at the panel and at the encoder. Check the fit
  with a test print, and go to 11.5 or 11.7 as needed.
* **Assembly:** the disc cannot pass the Ø12 holes, so the stem goes in
  **from behind**, before the PUSH board closes the stack. The knob cap
  goes on from the front:
  * the D pin carries rotation, and the shoulder carries the push;
  * an **M3 grub screw** in an insert in the cap skirt holds the pull. Glue
    would also do.
* **Knob caps:** drawn (see `assembly.md`, *Knobs*).
  * ALT: Ø ≤ 20.4, underside at Z ≥ −0.5.
  * SPD, HDG, V/S: Ø ≤ 24, underside at Z ≥ −2.5.
* **Interference check on the saved model:** no overlap with the panel, the
  ring, the section board, the G-Switches or the PUSH board. In the model
  each stem link is turned 180° about Z, so that its D matches the flat of
  the encoder model. On the bench, the D finds the flat by itself.

## Bosses, inserts and hardware (2026-10-21)

* **Bosses:** all 22 are Ø6, from Z −8 to −13, with holes Ø3.35 × 6 for
  M2.5 heat-set inserts (Ø3.5 × 3.0, 3.05 mm pilot).
  * In `FCU.FCStd` they are `BossSketch`/`BossPad` and
    `InsertHoleSketch`/`InsertHole`, on XY_Plane. The old face-attached
    Sketch013/Pad009 were corrupt and have been replaced.
  * The ALT ring rotor shrank to Ø28.6 to clear the Ø6 pillar bosses.
* **Printed hole sizes (2026-10-27):** on the P1S, small holes come out
  about 0.15–0.20 mm under the model, so the model is drawn oversize:
  * insert holes Ø3.35 (Ø3.2 printed 3.05–3.10; the insert needs 3.15);
  * ALT ball pocket `Pocket019` Ø2.35 × 4.5 (Ø2.1 printed 1.91);
    the detent springs arrived 2026-11-11 and fit the printed pocket
    exactly, neither tight nor loose: keep Ø2.35;
  * rotor magnet pocket `Pocket002` Ø2.55 × 1 (drawn Ø2.35 it printed about 1.92 and the Ø2
    magnet would not go in; Ø2.55 prints about 2.12; set by `rotor_stops.py`, 2026-11-20); the ball notches were a `Hole` Ø2.0 × 0.5
    (the test rotor measured 2.08), replaced by asymmetric seats (see *Detent seats*).
* **Detent seats (2026-11-19).** On the first assembly the ring locked after one click
  and then the ball jumped out of the panel. Cause: the notch `Hole` had an angled 90°
  drill point, so the Ø2 ball sank **1.09 mm**, not 0.5, with its equator 0.09 under
  the notch rim. The rim held it from above, and forcing the ring tipped the rotor
  back; in the notch the ball was only 0.41 mm inside the panel pocket, so it got out.
  * Geometry: the rotor face is at Z −8.5, 0.5 behind the pocket mouth (−8); the pocket
    runs to −3.5 (4.5 deep, the same on the FCU and both EFIS panels).
  * First fix: **radial V grooves, 90° included, 0.8 deep**, sink 0.39. They clicked
    both ways, but on the bench the ring ran past its end as easily as it left for the
    other position.
  * Now each seat is **asymmetric**, from r 12.3 out through the rotor rim, centred on the
    ball track (r 13.8): `tools/freecad/rotor_grooves.py` (features `SeatSketch1/2`,
    `Seat1/2`; it rewrites the ALT rotor, and `baro_knob.py` uses it for the BARO rotor).
    * Towards the other seat, a **45° ramp**, as the V had: a light but felt resistance
      before the ring leaves.
    * On the far side, a **75° wall**. The ball only touches its top edge, so the hold
      comes from how deep the ball sits, not from the wall angle: at a sink S the edge acts
      as a ramp of acos(1 − S). A vertical wall would do no more.
    * Sink **0.47 mm** (checked by dropping a Ø2 sphere on the solid; 0.4 mm along the track
      it is 0.13 on the ramp side and 0.11 on the wall side). The edge acts as a 58° ramp:
      with friction about 0.25, pushing past the end takes about **1.8 times** the force
      of leaving towards the other position (1.4 at 0.39).
    * Why not deeper: the ball centre stays 0.03 inside the pocket (the rotor face is 0.5 behind
      the mouth). Past 0.5 the pocket rim would wedge the ball against the wall and lock the
      ring. The ball cannot get out: the rotor is glued and only 0.5 from the panel.
    * Flat floor at 0.7, which the ball never reaches.
  * Spring (5 free, 0.29 N/mm): 3.0 mm on the face (about 0.6 N), 3.47 in a seat
    (about 0.44 N), inside its 2.25 mm limit.
  * On the bench the asymmetric seat clicked a bit more but still did not hold the ring
    at its ends. A spring change was ruled out (nothing more to order).
* **ALT end stops (2026-11-19).** Two lobes on the ALT rotor rim stop against the panel's
  lower pillar bosses (Ø6 at r 17.68, 225° and 315° round the ALT axis, Z −8 … −13,
  0.39 outside the rotor rim, in the rotor's Z range): `tools/freecad/rotor_stops.py`
  (features `StopLobeL/R`).
  * Each lobe: 3 mm wide with a round end, out to r 17, the full 2 mm of the rotor. In
    rotor coordinates (pointer on +Y) the left one is at 185.2°, the right one at 359.8°.
  * Turning past "100" the left lobe meets the 225° boss; past "1000" the right lobe meets the
    315° boss. Each meets it **0.84° (0.20 mm at the ball track) before the seat centre**,
    so the seat's 45° ramp holds the rotor against the stop. If a printed stop comes
    early, file the lobe's flank.
  * **Bench, 2026-11-19:** printed and fitted, it works exactly as wanted: a firm stop at
    each end on top of the click.
  * At the far end each lobe clears the other boss (135° / 45°) by 1.16 mm. Over the
    whole travel, checked in `FCU.FCStd`, nothing else is near: no board part reaches the
    lobes' zone (r 14.3 … 17, Z −10.5 … −8.5).
  * **Not on the EFIS BARO rotors:** the EFIS bosses are at the same angles, and the 86.8°
    travel is longer than any free arc between two of them (about 64° for these lobes,
    75° at most even with a lobe 0.5 mm into a boss). Nothing at the front stops the BARO ring
    either. `baro_knob.py` removes the lobes from its copy of the ALT rotor.
  * **BARO end stop: a pin in the panel back (2026-11-19)**, `tools/freecad/baro_pin.py`.
    * **Printed since 2026-11-20:** `efis_panel.py` pads the pin on the Transparent body
      (feature `BaroPin_Pad`), Ø2.58 drawn (a printed peg comes out ~0.08 under, so about
      2.5) × 1.5, Z −8 … −9.5, same place as the drilled one below. The drilled pin and the
      jig remain for the panels printed before. The user's own EFIS have a piece of Ø1.75
      PLA filament glued in the drilled hole, about 1.1 out: it works, the ring turns about
      2° further at each end and the seat still holds it.
    * The panel back is at Z −8 round both BARO axes and solid only to Z −5 inside r 12.5
      (the BARO ring's flange sits on it above). At r 10.5 that 3 mm is solid at every angle
      for a hole with 0.8 mm wall; at r 9.5 the wall breaks into the Ø16 floor hole.
    * Pin: an **M2.5 × 3 grub screw**, socket outwards, in a Ø2.0 hole, 2.4 mm deep to the
      drill tip (about 1.8 at full diameter), at r 10.5, panel angle 43° round the BARO axis
      (same on EFIS L and R). Set 1.5 mm out (Z −8 … −9.5), not bottomed: 1.5 mm in the panel.
      An × 4 would not do: bottomed it stands 2.2 out, past the slot floor (1.9). The hole stops 0.6 mm under the ring's seat, hidden by the ring.
    * Slot in the BARO rotor face (feature `PinSlot`): r 9.1 … 11.9, 1.4 deep (0.6 floor),
      round ends at rotor angles 1.25° and 84.75°. 58° (8.5 mm of wall) from the magnet
      pocket, clear of both seats. Pin tip to slot floor 0.40, pin 1.0 mm in the slot.
    * Past hPa or inHg the slot end meets the pin **0.84° (0.20 mm at the ball track) before
      the seat centre**, as the ALT lobes; between the stops the smallest pin gap is 0.15 mm.
    * Drill jig `3D Files/BARO_PIN_JIG.FCStd`: a Ø26.6 × 6 disc on the panel back, a Ø15.7
      spigot in the floor hole, a Ø2.0 peg in the ball pocket (r 13.8, 270°) and a guide
      drawn Ø2.45. First print (2026-11-20): a Ø2.2 peg came out 2.12 and was tight in the
      pocket, a Ø2.2 hole came out 1.79 and a 1.97 drill would not go in; now about 1.92 and 2.04. On the bare panel back it clears the pillars by 1.5, the Korry case by 0.5,
      the Korry switches by 1.7, and does not enter the panel.
    * Clearances in EFIS_L/R (checked by the script): pin to ring 1.5, to shaft 3.45, to the
      board 3.46, to the OLED carrier 6.1; hole to ring 0.6.
  * The user's panels are not reprinted: only the three rotors (ALT, 2 × BARO), the jig, and
    a hole drilled in each EFIS panel back. The rotors only lost material. Panels printed
    from 2026-11-20 on carry the pin.
* **`3D Files/Hardware.FCStd`:** two Std Parts on their own axes, with Z = 0
  on the panel face.
  * **Pillar:** insert, M2.5 rod 51 mm (−10.5 … −61.5), spacers 27.2 and
    13.0 mm (Ø6 / Ø2.8), washer and nut. Linked 16 times at
    (axis ± 12.5, −7.5 ± 12.5, 0).
  * **BoardScrew:** insert and M2.5 × 5 pan-head screw. Linked 6 times at
    (±122.5, −38), (±122.5, 31), (±20, −38).

## Modular units and the SATA link (2026-10-22)

The user's decision. V1 and its revamp were one monolithic unit. V2 is
**three separate units, EFIS L, FCU and EFIS R**, as on commercial sets
such as MOZA or WinCtrl. They are designed to butt together flush, so that
once joined they look like the single unit of the real aircraft.

Why:
* Each section already has its own Zero, board and supply, so only the hub
  → EFIS links leave the case.
* A one-piece case about 700 mm long would have to be printed in 3–4 parts
  anyway and kept straight. An EFIS case (153 mm wide) prints in one piece.
* Each unit can be built, tested and serviced alone.
* The units can sit apart, around a monitor.

### Link: a SATA data cable

One SATA data cable from the FCU to each EFIS:

| SATA pin | Use |
|---|---|
| A+ / A− (pair) | USB D+ / D− (full speed, 12 Mbit/s) |
| B+ / B− (pair) | +12 V, both conductors in parallel |
| 3 × GND | ground and return |

* The pairs are shielded and 100 Ω. USB full speed does not mind the
  difference from 90 Ω over a metre.
* **Current:** an EFIS draws about 0.4–0.5 A at 12 V (backlight strings,
  plus Zero, OLED and annunciators through a local regulator). That is
  about 0.25 A per 12 V conductor. **Check the contact rating of the chosen
  board connector**: SATA data contacts are not specified as power
  contacts.
* **Board connector:** vertical, on the back boards (see below).
* **These ports carry 12 V on two data pins:** not for a PC or a drive. No
  marking on the case: the user is the only user (2026-11-02).
* **Buy the cables before drawing the case.** Right-angle plugs exit in one
  of four directions, and the listing the user found sells 10, 15, 20, 30
  and 50 cm. Measure the real plug (size, exit, how far it stands out), as
  the user did for the switches.

### SATA receptacle (2026-11-01)

The user's receptacles are clones of the **Assmann A-SATA/7-M-BO-A-01-03-R**
(SATA 7-pin male, straight 180°, THT). The footprint
`GSV2:SATA_7P_Male_Vertical_THT_Assmann_A-SATA7-M-BO` comes from its
recommended PCB layout (`tools/pcbgen/mk_sata_fp.py`):
* 7 pins at 1.27 mm, Ø0.74 holes (0.75 drilled, Ø1.05 pads), in two rows 1.5 mm apart.
  The grounds S1, S4, S7 are in the row away from the fixing holes.
* Two harpoon tabs in Ø1.35 holes (1.4 drilled), 12.83 mm apart, **both on the line of
  the signal pin row** (S2, S3, S5, S6), 1.5 mm from the ground row. Fixed 2026-12-03:
  the drawing's "Recommended PCB layout" puts the left hole (S1 side) 1.00 mm further out
  than the right one, and the footprint copied it; on the user's parts both pegs are in
  line with the signal row. The first boards (Hub_Power J4/J5, EFIS_Back_L/R J1, ordered
  before the fix) have the S1-side hole 1 mm out: **cut the S1-side peg off flush**, check
  that the 7 pins drop in, solder them and put a drop of epoxy between body and board.
  Do not drill the hole wider: tracks pass 1.2–1.8 mm from the hole centres.
  `tools/pcbgen/fix_sata_pegs.py` moved the hole in the three boards (pads and routing
  unchanged, zones refilled, DRC 0 errors).
* Body 16.10 × 6.45 mm, 8.40 mm proud of the board, mouth away from it.
* **Mated, receptacle plus plug: 14.6 mm** from the board surface to the far
  side of the plug (measured 14.60–14.63, 2026-11-01). The plug adds about
  6.2 mm to the receptacle's 8.4.
* **Cable: about 5.1 × 1.5 mm**, two shielded pairs side by side, pressed
  flat (2026-11-01).
* **Board height in the case:** the plug's far face sits **0.3 mm inside**
  the outer floor face, so the underside of the hub and EFIS back boards is
  **14.9 mm** above the outer floor face (14.6 + 0.3).
* **Cable exit:** about 2 mm in from the plug's far face (measured
  2026-11-01). Taking it to the cable's edge, the cable spans 2 to 3.5 mm.
  The channel is therefore **6 mm wide and 4 mm deep** from the outer floor
  face, open on that face, from the plug pocket to the flank towards the
  other unit. The floor is thicker than 4 mm only along the channel and
  round the plug pockets.
* **Cable length: about 23 cm plug to plug** (2026-11-01). The cable is stiff
  and never coiled, so the channel from the hub socket to the EFIS back board
  socket must be about that long. With
  the FCU flank at X −130, about 7.8 cm run inside the FCU (the hub's EFIS L
  socket is at X −49), which puts the EFIS back board socket about 14–15 cm
  in from the EFIS flank facing the FCU.
* **Plug head:** the part that goes into the receptacle is 1.3 mm in from the
  head's outline on each side, so the head is larger than its nose. Only the
  floor pocket is sized on the head (head size still to measure): the head
  sits 8.4–14.6 mm below the board, far below the SMD parts on its underside.
* **Hub board (2026-11-01):** **122 × 46 mm**, X −62 … +60, Z −65.5 … −19.5,
  underside at Y −30.6 (`tools/pcbgen/hub_pcb.py`). 63 × 46 between the stacks
  was too small for the THT parts at hand-soldering spacing, so the board runs
  under the HDG and ALT stacks too:
  * **centre** (X −33 … +30): every THT part, the tall ones;
  * **wings** under the stacks: the stacks end at Y −23.5, so only parts up to
    4.5 mm (SMD, LEDs, crystal, the hub IC) go there, plus the fixing holes;
  * underneath, where the floor is 12.4 mm away: the two SATA sockets at the
    back of the wings (Z −52; J4 EFIS L at X −49, J5 EFIS R at X +45, both turned 90° the same
    way, long side front to back, so the UP-DOWN plugs send the cable to the
    flanks), the six PTC fuses and the four electrolytics (11 mm tall, so
    about 1.4 mm off the floor). Everything else on top, 2 mm apart;
  * the MF-RHT070s stand 10.9 mm, but upright the MF-RHT050s stand 14.1 and the
    user's MF-RHT200 (a round clone, 15 mm disc) 16: F2, F3 and F4 are soldered
    upright and **bent over 50°** towards the outline printed on the bottom
    silkscreen (deepest point 11.7 mm, 0.7 mm off the floor; 2026-11-02). A floor
    pocket was ruled out: the floor is only 2.5 mm;
  * routed and poured, **DRC 0 errors, 0 unconnected, parity clean** (2026-11-02,
    re-placed for the bent fuses);
  * back edge: DC jack and USB-B, mouths flush with the wall's outer face.
    Seen from behind: jack, USB-B, then the KCD1 master rocker in the wall,
    wired to J8, a vertical JST VH on the front edge;
  * U5, the hub IC, at the front of the left wing (X −46, Z −31), 4 mm clear;
  * front edge: J7 power to the section board and J8 to the rocker;
  * J3, the USB-A to the FCU Zero, at X −21, Z −35, in front of the rocker (2026-11-02):
    a straight USB-A plug is 30–35 mm to the cable. On the front edge it hit the
    FCU board's resistor array 16 mm above; right under the rocker it hit the
    rocker body (17.5 mm into the case). Here it rises clear to the case top;
  * four M2.5 holes in the wing corners, on bosses rising 12.4 mm from the floor.
* **All four receptacles face the same way** (the user's cables, 2026-11-01):
  seen as a normal "L", one plug sends the cable to the right, the other
  end to the left. The hub takes the left-exit end on its EFIS L output and
  the right-exit end on its EFIS R output; EFIS L takes the right-exit end,
  EFIS R the left-exit end. So the "L" has the same orientation on the hub
  (both outputs) and on both EFIS back boards, and the EFIS back board is
  only ever translated, never turned 180°, between the two units. Its SATA
  sits near the flank facing the FCU, which is a different flank on each
  unit: decided when its PCB is drawn (a central position, or two
  alternative footprints).
* Pin 1 is not marked on the clones. It does not matter for safety: the
  cable is straight and both ends use the same footprint, so any
  renumbering is the same at both ends and 12 V stays on S5/S6.

### KCD1 rocker (2026-11-01)

Measured on the user's ON-ON part; the ON-OFF-ON for the EFIS is identical:
* body under the bezel 18.76 × 12.89 mm: **cut-out 19.1 × 13.2 mm** in the
  back wall (0.15–0.2 mm per side, plus what the P1S takes off printed holes);
* bezel 21.3 × 15.2 mm, 2 mm proud of the wall: keep a flat face of at least
  22 × 16 mm round the cut-out, no chamfers or lettering;
* snap tabs reach 3 mm behind the bezel: the wall is **2.5 mm** thick round
  the cut-out, thinned from the inside if the wall is thicker there;
* 20 mm deep behind the wall's outer face, terminals included, so 17.5 mm
  inside a 2.5 mm wall, plus room for the wires on the terminals.

### What changes on the boards

The user's layout (2026-10-22, revised the same day). The SATA link runs
**under** the units, as on Thrustmaster's TCA Airbus modules: the cables lie
in channels recessed into the case floors.

* **FCU: the hub board lies flat**, raised above the floor, in the free
  space between the HDG and ALT stacks (about 65 mm wide).
  * USB-B and the DC jack are right-angle parts on its rear edge. They
    open through the back wall.
  * The two SATA outputs are **straight (180°) male receptacles mounted on
    the underside of the board**. They point down into pockets in the
    floor, one towards the left and one towards the right.
  * Inside the case the hub feeds the FCU section board: the Zero's USB
    cable and the power harness (today J10).
* **EFIS back board:** the same idea. A straight male SATA on the underside,
  near the flank that faces the FCU. Inside, it feeds the EFIS section
  board:
  * a short USB cable to the Zero's USB-C (the Zero footprint has no USB
    pads);
  * the power harness. A **local 5 V regulator** (R-78E5.0-1.0) sits on
    this board for the annunciator rail.

  The 12 V backlight strings on the section board stay as they are.
* **Cable:** right-angle **UP-DOWN** plugs. The receptacles are turned 90°
  on the footprint, so that the plug bends the cable sideways and the flat
  cable lies **flat** in a channel in the floor (6 × 4 mm, see *SATA receptacle*). The pocket around
  each plug and the height of the board are taken from the real parts.
  * The LEFT/RIGHT plugs were rejected: with them the flat cable would run
    edge-on, about 9 mm deep.
* **Hub schematic:** two of its downstream ports become the SATA outputs
  (D+/D− plus +12V_SEC). The EFIS no longer take 5 V from the hub, so its
  5 V load drops. Hub_Power must be revised, and it gets a PCB outline that
  fits the back wall between the HDG and ALT stacks (about 65 mm free).

* **Flood strip and side pots: dropped** (see *Lighting channels*). The
  EFIS schematic no longer has them (removed 2026-10-22).

### EFIS panel layout (2026-11-02)

Measured on `3D Files/Reference/EFIS-Left.jpg` (Captain), scaled to 153 × 91
(0.2263 mm/px across, 0.2292 down; the QNH glass comes out 29.4 × 14.7, the
SH1106 1.3" active area, which checks the scale). The rotary and lever centres
are fitted on the scale arcs printed on the panel, not on the knobs, which the
render shows in perspective. Panel coordinates: X 0 at the middle of the
153 mm, **+X towards the FCU** on the Captain's unit; Y 0 on the FCU's axis
(bottom edge −45.5); Z 0 the face.

| Item | X | Y |
|---|---|---|
| Korry CSTR, WPT, VOR D, NDB, ARPT (19.0 pitch) | −12.7, 6.3, 25.3, 44.3, 63.3 | 24.0 |
| Korry FD, LS | −53.2, −34.3 | −35.3 |
| QNH glass, active area centre | −44.6 | 16.4 |
| BARO shaft (push/pull stack, ring hPa/inHg) | −43.4 | −10.9 |
| ND MODE rotary shaft (scale r 13.9) | 0.9 | −5.9 |
| ND RANGE rotary shaft (scale r 13.9) | 51.6 | −5.8 |
| ADF/VOR 1, 2 levers (ring r 6.0) | −0.5, 51.3 | −31.8, −32.0 |
| Vertical divider line, 1.5 wide | −25.6 | 14.6 … −41.6 |

* **Drawn shifted (2026-11-03):** FD, LS, QNH glass, BARO and the divider 3.5
  outboard (FD −56.7, LS −37.8, QNH −48.1, divider −27.5, 1.5 of
  navy past the LS opening so its chamfer does not reach the line); MODE and
  lever 1 1.5 towards the FCU (2.4 and 1.0). On the F/O panel MODE is not
  mirrored, so PLAN ran into the divider; now 2.2 of navy is left. RANGE and
  lever 2 stay: the 160 legend already ends 2.6 from the panel edge.
  BARO went to (−48.4, −11.7), 1.5 further out and 0.8 lower, so that inHg
  and hPa (inner end 10.7 from the shaft, top at 1.0 under the glass pocket
  at 1.2) clear the ring by 1 mm. The stack bosses stay 0.6 over the LS case,
  and inHg 1.0 from the divider on the F/O panel.
* Everything as on the FCU: the small Korry (cap, case, cut-out), the BARO
  stack, shaft and mounting of the FCU stacks, the bare glass on
  `OLED_Carrier_1`, and the same multicolour stack-up (navy face, clear
  diffuser, black Korry cases), with thicknesses taken from `FCU.FCStd`.
* The F/O's unit puts each block at its mirrored X, unmirrored (labels
  read normally, ADF/VOR 1 stays left of 2), as `EFIS-Right-rebuilt.jpg`.
* The render's top edge stays flat only to about X +3 and ends near 82.7
  high; the outline in *Cases* (from the real aircraft) wins.

**Drawn (2026-11-03):** `3D Files/EFIS_L.FCStd` and `EFIS_R.FCStd`, written by
`tools/freecad/efis_panel.py` (it rewrites both files: change the script, or
stop running it once the panels are edited by hand). Same five bodies and depths
as the FCU "Panel" group, all PartDesign from sketches and ShapeStrings:
* **Top** (navy) 0 … −3, skirt 1.5 to −12 with solid corners round the four M3
  case screws (4.5 in from the side and the top or bottom edge, Ø3.4 with Ø6 × 3.1
  counterbore), legends pocketed, 1 mm chamfer on the Korry openings, R0.8 outer
  corners, 0.5 chamfer on the FCU-side face edge (the FCU has it on its left edge);
* **Transparent** −3 … −8 in two layers, slot and legend fills to −0.24, BARO halo
  (r 12.25 … 13) and Hall channel as the FCU ALT, glass pocket 38 × 25.2, Ø6 bosses
  −8 … −13 with Ø3.35 × 6 inserts: the BARO stack square (25) and five PCB bosses
  at (±70, 15 / 10), (±70, −28), (25, −38), provisional until the EFIS board is placed;
  the glass pocket reaches 1.65 under the glass (FPC bend), under the two upper BARO
  bosses: there it is filled −3 … −8 up to 0.3 under the glass, so the bosses stand on
  material with a 1.25 mm overhang left (2026-11-15; 0.30 to the carrier and spacer,
  3.2 to the 12 mm FPC);
* **White** 0.24 caps, **KorryCase** −3 … −13, **OLED Mask** −1 … −3 (30.7 × 18).
* The Korry cases of a row are **one block with shared walls** (1.8 in the top
  row, 1.7 between FD and LS): at 19.0 and 18.9 pitch two 0.9 walls do not fit.
* QNH window 30.7 × 16 (the active area plus 0.65 a side, as the FCU's 16 high).
* Scales: 0.6 lit lines, 2 mm ticks; MODE and RANGE r 13.4 (MODE 0 … 180°,
  RANGE −45 … 180°), ROSE bracket r 22.6 (100 … 115° and 146 … 172°), inHg – hPa
  r 15.5 from 55 to 125°, a ring r 6 round each lever. Legends OpenBus 3.5,
  inHg and hPa 2.8.
* **Every legend keeps at least 1 mm of navy** round it, to the lit lines, the
  holes, the openings and the other legends (2026-11-03: several touched them,
  and would print merged). The generator measures it on both panels and flags
  any legend under `LEGEND_GAP`; `EFIS_LEGENDS_ONLY=1` runs only that check (about
  20 s). To make room, the MODE and RANGE scales went from r 13.9 (the
  reference) to 13.4, so **their knobs must stay inside r 13.1**, and RANGE moved
  0.35 out (X 51.95); the 160 legend ends 1.5 from the panel edge.
* **To measure:** the MODE/RANGE rotary bushing and the ADF/VOR lever bushing.
  Their holes (10.0 and 6.9 for now) are `rotary_hole_d` and `toggle_hole_d` in
  the `EFISParams` sheet; the sketches read them from there.
* Colours are not set (FreeCADCmd has no view): set them in the GUI as the FCU.

### Cases

* **EFIS unit outline** (the user, 2026-11-02, from the real A320: simpit.de
  a320co030, tape on the Captain's EFIS outer edge):
  * 153 mm wide; 91 mm high at the FCU side (same as the FCU), about 80 mm
    at the outer end;
  * the bottom edge is straight, at the FCU's height, so only the top comes down;
  * top edge, from the FCU side outwards: flat at 91 to just past ARPT (the
    korry nearest the FCU), then a gentle arc to just past CSTR (the farthest),
    tangent to both, then a straight ramp down to 80 at the outer end;
  * the F/O's unit is the mirror image. The X positions of the arc ends
    come from the ARPT and CSTR positions (see *EFIS panel layout*).
* **SATA cable, hidden:** in a channel recessed into the case floor, from
  the FCU outlet to the EFIS inlet, as on the TCA modules. It is stiff, so
  it is never coiled or folded. The floor is thicker only where the
  channel and the plug pockets are.
* **Joining the units:**
  * **Flush plates** in recesses across each joint, screwed with M3 into
    heat-set inserts on both sides. They can be printed or flat steel
    mending plates. They go at the **back** and **bottom**, which are
    hidden, and at the top only if the top cover hides it.
    * Drawn on the FCU case (2026-11-03; they were missing from the first
      print), by `tools/freecad/case_fcu_joints.py` (features `Joint_*`,
      sketch + Pad/Pocket, re-run safe). Each flank has two seats:
      * **Bottom:** recess 15.2 × 12.4 × 3 open to the flank, centred on Z −31.
      * **Back:** the same recess in the back face, centred on Y +20.
      * **Fixing:** one M3 insert (OD 4.2 × 3.0, hole Ø4.0 × 6) per seat, at
        7.5 from the flank. It goes in **from outside**, through the recess,
        which hides it.
      * **Inner bosses:** 10.5 wide, joined to the flank, 1.5 behind the hole.
        The bottom one stands on the SATA rib with a 45° underside towards −Z,
        1 mm under the dowel boss.
    * The plate is `3D Files/Joint_Plate.FCStd` (STL in `STL Files/`):
      30 × 12 × 3, R2 corners, two Ø3.4 holes 15 apart, countersunk Ø6.5 × 90°
      for DIN 7991 M3 × 8, flush with the case faces. Two per joint, four in all.
    * **The EFIS cases have the same seats on their FCU-side flank,** at the
      same Z −31 and Y +20 (drawn 2026-11-13, see *EFIS cases*).
      Fixed 2026-12-16: since the slide of 2026-12-12 the F/O case's left rail filled the last
      3.0 mm of its bottom seat. The seats are now cut after the slide and `case_efis.py` stops
      if anything stands in them. **The printed EFIS R still has it**: there a plate may reach
      only 12 mm past the joint.
  * **Two Ø4 locating pins** in the touching flanks, with matching holes.
    They keep the front panels exactly flush, which the screw clearance
    alone would not.
    * Drawn on the FCU case (2026-10-22): holes Ø4.1 × 6 at Y ±30, Z −25
      on both flanks, ending in inner bosses Ø8 × 4 (x ±123.5…±127.5).
      The bosses are teardrops pointing to −Z, so they print without
      support with the back on the bed.
    * Loose steel dowels Ø4 × 10 bridge the joint. The EFIS gets the same
      holes on its FCU-side flank, so neither unit has pins sticking out
      when used alone. **The EFIS case must be 91 high, with its X axis at
      the same height as the FCU's.**
  * The user also considered a dovetail sliding in from above. It was not
    chosen: it needs tight tolerances over the full height, room above to
    lift a unit off, and if loose it lets the faces step.
* **The FCU case prints in one piece.** The panel is 260 × 91 mm, not
  308: that was V1's size. Turned 45° on the P1S bed, a 260 × 91 footprint
  needs 248 × 248 mm, inside the 256 × 256 bed.
* **The panel is printed in one piece too (the user's choice, 2026-10-22),**
  turned 45°, so there is no seam across the face.
  * Put it on the diagonal from the front-right corner to the back-left
    corner. That keeps its end off the purge line at the front left.
  * There is only about 4 mm around it, so use a brim or mouse ears only
    where they fit.
  * Print the case first, in the same position, as a test of the fit.
  * The section board (6 board screws, 16 stack pillars) stiffens it. The
    4 M3 screws only hold the panel to the case.
* **Panel to case:** 4 M3 × 16 cylinder-head screws (head about Ø5.5 × 3, in the Ø6 × 3.1 counterbore) from the face,
  into bosses that rise to the panel back (−12) through the board notches.
  * Top corners: boss Ø6, which is the most the notch allows (3.3 mm around
    the screw). Insert M3 OD 4.2 × 3.0, hole Ø4.0 × 5 (was Ø3.8: on the first print
    the insert would not go in, 2026-11-02; drilled out to 4.0 there).
    In the PCB lip (Z −12 … −15.5) the walls step out to 128.85 / 44.35, so the
    Ø6 cylinder stood free there, with 1 mm of wall round the insert: on the
    first print one split in its first 3 mm and pulled the insert out when the
    panel was screwed on (2026-11-03). Now `TopBossWall` (sketch + Pad right
    after `Pad001`, by `tools/freecad/case_fcu_top_bosses.py`) fills each top
    corner from the boss to the side and top walls, full depth. Only the corner
    towards the board is rounded (R1.5). The faces towards the board stay on the
    old Ø6, so the board notch clearance does not change: 0.33 (left) and 0.68
    (right) to the notch side at x ±122, 1.0 to its bottom at y 37.
  * Bottom: boss Ø8. Insert M3 OD 4.6 × 5.7, hole Ø4.2 × 7.
  * Printed holes come out about 0.15 mm small (Ø3.35 prints about 3.2), so OD − 0.4
    was too tight on the small boss. Top: OD − 0.2. Bottom: OD − 0.4, still to try
    on the print. Use the seller's pilot size if there is one.
  * The face holes (`Hole`) are a Ø6 counterbore 3.1 deep: the screws on
    hand have a 3 mm head, and the old 2.4 left them 1 mm proud.
* The FCU case cavity must reach about Z −66 (see *Push/pull stack boards*).
* **Hub features on the FCU case** (2026-11-02), drawn by
  `tools/freecad/case_fcu_hub.py` (every feature labelled `Hub_…`, redrawn on each run):
  * (replaced on 2026-12-12 by the slide: see *Back board slide*) four Ø6 bosses from the floor to Y −30.6 under the hub's M2.5 holes, with a
    **Ø2.2 × 8 pilot and no insert** (2026-11-03, the user's choice for the
    reprint): an M2.5 × 8 screw cuts its own thread in the PLA (6.4 mm of it).
    It goes in once, so wear does not matter; a 2.5 mm thread-forming screw for
    plastics (PT / Delta PT, WN 1412) holds better in the same hole. The inserts
    were dropped because an upright iron cannot reach these bosses, and the
    driver can: there are about 72 mm above the board. The EFIS cases do the
    same. Pins plus a slot instead of screws were rejected: the SATA plugs go
    in from below and would lift the board's front off its pins;
  * back-wall openings for the DC jack (X 16.9 … 27.4) and the USB-B
    (X −12.5 … 0.5), from the board top to about Y −17.5: the body plus 0.5 mm;
  * KCD1 master rocker cut-out 19.1 × 13.2 at X −21, Y 0, above the hub's J3 USB-A
    (11 mm in front of the rocker body), with the wall thinned to 2.5 mm for 3 mm round it;
  * **SATA plug pockets** through the floor under J4/J5, for the user's plug
    (measured 2026-11-02): head 6 (X) × 14.3 (Z) × 6 tall, as wide as the
    receptacle; strain relief 6.5 long towards the flank, 10.7 wide (centred),
    4.5 thick, flush with the far face. Pocket = head + relief + 0.4 all round;
  * **cable channels** 6 wide, 4 deep from the outer floor face, open below,
    straight from each pocket out through its flank (Z −52); a rib on the inner
    face (top Y −40, 1.6 walls) covers the channel and frames the pocket.
    Checked: hub, plugs and cables clear the case;
  * printed with the back wall on the bed, so nothing overhangs towards −Z
    beyond 45°: the hub bosses are teardrops pointing to −Z (like the dowel
    bosses), the SATA ribs have a 45° fillet on their −Z side, and the cable
    channels a 45° roof opening towards the outer floor face (the cable stays in
    the narrow inner part). The plug pockets' roofs are short bridges (6.5–6.8 mm);
  * **checked on the print** (2026-11-02, the user): the SATA pockets and
    channels take the plug and cable well; the rocker, DC jack and USB-B openings
    fit as drawn. The four M3 panel inserts are in: the top ones once the user
    opened the holes up, using an M4 screw as a reamer. The M3 screws from the face
    line up with them. Reuse the same sizes on the EFIS cases;
  * **lesson: insert access.** The case is about 90 mm tall and open only at the
    front, so the hub's inserts went in with the iron tilted (the back pair is
    about 40° off vertical). They went in straight, threaded on a long M2.5 screw
    that guided them, with the heat taken through the screw. The user is happy with
    that method for bosses an upright iron cannot reach. No inserts fed from outside:
    they leave a hole in the outer face;
  * the joint seats to the EFIS are drawn on both sides (2026-11-13).
* **EFIS cases** (2026-11-13): `3D Files/Case_EFIS_L.FCStd` and `Case_EFIS_R.FCStd`,
  drawn by `tools/freecad/case_efis.py` (FreeCADCmd, both files from scratch, an App::Part
  with one PartDesign Body, sketch + Pad/Pocket only, colours kept by `keep_gui`).
  The outline is read from `efis_panel.py`, so it follows the panel. Everything else
  copies the FCU case:
  * the same sections: Z −12 to −69, lip inset 1.15 to −15.5, walls and floor 2.5,
    back wall −66 … −69;
  * **panel screws:** the four corners where the board is notched 7 × 7 are columns from
    the walls to 0.3 inside the notch, full depth, with a 1.5 chamfer towards the board.
    All four take the FCU's bottom insert (OD 4.6 × 5.7, hole Ø4.2 × 7). On the outer top
    corner the wall between the insert hole and the column face towards the board is
    only about 1.2 mm, because the top comes down there; the column is joined to two walls;
  * **FCU-side flank:** dowel holes Ø4.1 × 6 at Y ±30, Z −25 with teardrop bosses, and the
    two joint-plate seats (bottom at Z −31, back at Y +20) with their inserts and bosses,
    as on the FCU case. **The cases touch** and are held by the Ø4 dowels and the plates;
  * **back board:** (replaced on 2026-12-12 by the slide: see *Back board slide*) four Ø6 teardrop bosses from the floor to Y −30.6, Ø2.2 × 8 pilots for
    M2.5 thread-forming screws (no inserts), at the holes of `EFIS_Back_L` / `EFIS_Back_R`
    (`efis_back_layout.py`, 2026-11-14);
  * **back wall:** DC jack and USB-B openings (body + 0.5, from the board top to about
    Y −17.5) and the KCD1 rocker cut-out 19.1 × 13.2 (centre X −8 Captain, +8 F/O), wall thinned
    to 2.5 for 3 mm round it;
  * **SATA:** plug pocket under J1 (Captain X −17.5, F/O X +13.5, Z −52) and the cable
    channel from it out through the FCU-side flank, with the rib over it, as on the FCU case. The channel meets
    the FCU's at the same Z −52;
  * prints with the back wall on the bed, nothing towards −Z beyond 45°;
  * checked (FreeCADCmd): one valid solid each, about 110 cm³; no overlap with the EFIS
    section board or the back board STEP; every pocket, hole and boss probed;
  * printed 2026-11-14: the SATA cables fit on both sides, but the BARO stacks hit the rocker
    (L) and the back board (R). Redrawn the same day for the two back boards: only the bosses,
    the jack/USB-B openings and the rocker cut moved; the SATA pocket, channel and rib are
    unchanged (difference 0 mm³). Whole unit checked, see *EFIS back boards L and R*. Linked into
    `EFIS_L.FCStd` / `EFIS_R.FCStd` (2026-11-15);
  * printed again 2026-11-16: both cases came out well.

## EFIS section boards (2026-11-03)

`EFIS_Left/EFIS_Left.kicad_pcb` and `EFIS_Right/EFIS_Right.kicad_pcb`, placed by
`tools/pcbgen/efis_pcb.py` from each panel's geometry (`efis_export.py`), procedure in
`tools/pcbgen/README.md`. Same stack-up as the FCU: board front at Z −13, parts facing
the panel only where the panel fixes them, everything else on the back.

* **EFIS_Right is its own project** with a copy of the EFIS_Left schematic (same
  circuit, same references). Its board puts each block at the F/O panel's mirrored X,
  unmirrored, so the two boards differ in layout but not in parts.
* **Schematic changes:** H5–H9 added (H1–H5 the panel bosses, H6–H9 the BARO stack
  pillars, as H7–H22 on the FCU); the V1 "9V" net class replaced by the FCU's
  classes and rules.
* **Outline:** the diffuser's second layer, with the four corner notches round the
  case screws; Ø12 cut-out for the BARO stem.
* **Panel side:**
  * Korry switches at the cavity centres, green bar 3.9 above, legend LED 3.9 below;
  * MODE and RANGE (ADR rotary) on their holes, not turned. Seen from the front
    (the user, on the part, 2026-11-03): the locating tab (2 × 1, 2 high, lying
    horizontal) is left of the shaft, 2.6 from the Ø8.7 thread, so centred 7.95 from
    the axis; pin 1 is just above it and the positions run clockwise. Position 1,
    against the stop, is pin 1 at 157.5°: the printed knob, held by an M3
    grub screw (*MODE / RANGE knob* below), is fitted with its pointer on LS / 10 there;
  * **tab pocket in the diffuser:** 1.6 wide × 2.6 tall × 2.5 deep (Z −8 … −5.5) left of each
    rotary, `RotaryTab` in `EFIS_L/R.FCStd` (`efis_panel.py`);
  * **body pocket (2026-11-15):** the rotary body is Ø16 × 10 on the board (drawing of the
    original, Adafruit 2925, which the user's clones copy; the earlier "meets the diffuser
    at −8" was an assumption), so it reaches Z −3.09 and its tab 2 more. `RotaryBody_Pocket`
    (Ø16.8, board to Z −2.8) and `RotaryTabTop_Pocket` (the tab, to Z −0.8) in the
    Transparent and Top bodies, the way the lever bodies are pocketed: through the
    diffuser, 0.2 / 2.2 into the navy, 0.8 of navy left over the tab. Checked in the
    whole unit with the body, tab, M9 bushing (Ø8.7 measured, 6.5) and Ø6 shaft (15):
    0.29 to the navy, 0.30 to the diffuser, nothing else within 3 mm. Panel cut-out on the
    drawing: Ø9.3 (the print has Ø10);
  * ADF/VOR levers turned 180°: a toggle connects the terminal opposite its lever,
    so pin 1 (ADF, lever left) is on the right. Check on the bench; the firmware can
    also swap it;
  * Hall U7 under the panel's channel, 13.8 below the BARO shaft;
  * the carrier header J1 at 15.0 right of the glass centre (seen from the front),
    clear of the FPC end: `OLED_Carrier_1` must put its plated holes there;
  * 39 backlight LEDs under the legends, strings of 3, by the FCU method.
* **Back side:**
  * the **BARO PULL pair is left and right of the shaft**, not above and below as on
    the FCU: under the shaft the lower switch's pins hit the Hall channel. The disc is
    round, so it is held level the same way;
  * the Zero between MODE and RANGE, below the Korry row, USB-C down, with a
    16 × 14 zone for a 90° plug. **The zone is now a slot through the board**
    (2026-11-15): the Zero is soldered flat on the back and its USB-C centre is
    only 2.34 mm off the board, so a 90° plug head (6.5–7.8 mm thick) would sit half
    inside the board. The slot is 13 mm wide, from 12.75 to 22.95 mm past the module
    centre (`usb_slot.py`; L: case X 20.5…33.5, Y −10.8…−21.0; R mirrored). In front
    of it there are 5.1 mm free up to the Transparent Body. Two warm-white backlight
    LEDs were in the way and moved to the nearest spot that keeps the light rules:
    **D134 (L) 9.1 mm**, to case X 17.3, Y −10.2; **D122 (R) 6.75 mm**, to case
    X −16.9, Y −12.1. Both boards were then rerouted whole (Freerouting), DRC 0 / 0 / 0,
    and the whole unit checked with the plug envelope;
  * **lead tails on the panel side (2026-11-15).** A part mounted on the back has its
    leads and solder joints on the front, under whatever rests there:
    * the OLED spacers have a 2 mm recess (pad radius + 0.5) over every such pad under
      them: EFIS R J6 (4) and RN3 (9), EFIS L RN2 (1), FCU J10 (4), RN3 (4), C10 (2);
    * **the PULL G-Switch leads (SW12/SW13 on both EFIS, the ALT pair on the FCU) must
      be cut to 1.5 mm at most, joint included**: the BARO / ALT ring and rotor are
      2.59 mm off the board front over them, so 1.09 mm stays free. Uncut (3.2 mm in
      the model) they touch. On the FCU only the ALT pair has a rotor over it: over the
      SPD, HDG and VS PULL leads there is nothing within 5 mm, so their length does not
      matter. On all four stacks the joint of the lead nearest the shaft is 0.50 mm (joint
      taken as r 1.2) beside the Ø11.6 part of the shaft that passes the board: no big
      blob of solder there;
  * the VH plug in J6 runs back along the case's top wall: 1.37 mm from it (EFIS L),
    the FCU J10 plug 1.20 mm. The VHR housing sits on the header's pins, no wider than
    its body;
  * **parts over 4.5 mm stay above Y −10** (electrolytics, J6, the SIP-9 networks) and
    out of the back board's USB-A plug: the back board's front edge is 4.9 mm behind
    this board. Its X comes from the real 15 cm SATA cables (measured 2026-11-13: 95 mm
    from the FCU case to the far end of the plug head, head 6 mm centred on the socket),
    and J1 sits at −14 on the back board.
    **Corrected 2026-11-14:** both SATA cables measure **181 mm** head to head, outside to
    outside. On each joint the two plug pockets' ends (the stops) are therefore
    181 + 2 × 0.4 = **181.8 mm** apart, measured on the files:
    | Joint | FCU pocket end from flank | EFIS pocket end from flank | End to end | EFIS J1 |
    |---|---|---|---|---|
    | FCU + EFIS L | 84.4 | 97.4 | 181.8 | 94 mm, X −17.5, board centre −3.5 |
    | FCU + EFIS R | 88.4 | 93.4 | 181.8 | 90 mm, X +13.5, board centre +27.5 |
    The FCU's pockets are not symmetric (J4 at X −49, J5 at X +45). The first EFIS L print had
    J1 at 92 on both sides: 179.8 on the left (cable slack) and 183.8 on the right (short).
    The routed section boards keep their placement (J6 2 mm off the back board's J3, on a
    cable); checked, the back board still clears the section boards by 1.23 mm.
    **Checked on the print (2026-11-14, the user):** both EFIS cases printed, both SATA cables
    sit perfectly on the left and on the right.
    The back board's USB-A plug zone moved 2 mm with it: only SMD parts are under it
    on both section boards, so they were not changed.
* **Routed (2026-11-03)** with `route_board.sh` + `finish_board.py`, both boards:
  0 copper violations, schematic parity clean, values on the silkscreen.
  * **GND closed (2026-11-05)** by `gnd_islands.py` (w=0.15 via=0.5, the board
    minimums): left SW8 pad 9 (5.1 mm + 1 via) and two B.Cu pour islands, one with
    Q3/C2 (1.4 mm + 2 vias, 3.7 mm + 1 via); right the B.Cu island with C5 pad 2
    (4.3 mm + 1 via). Both boards: DRC 0 unconnected, 0 copper violations.
  * Rules changed from the FCU's: Power clearance 0.2 (the router does not see the
    GND pads, so it keeps 0.2 from them), minimum track 0.125 (Freerouting necks to
    that between pads), copper to edge 0.3 (as EFIS_Back).
  * Freerouting runs without its optimizer: on these boards 2.5.0 finished the
    routing, then hung in the optimizer without writing the session.
* **Bodies in the diffuser:** the ADF/VOR levers are **E-Switch 100AWSP3T1B4M2RE**
  (2026-11-10: ON-OFF-ON, sealed, gold contacts, plain B4 bushing, no nut, held by the
  board; in stock at DigiKey, where the 100SP3T1B4M2QE first chosen is sold only
  ON-ON). Measured on E-Switch's STEP: straight pins (no kink), 4.7 pitch, 0.76 × 1.27,
  so the footprint is unchanged and the body (12.7 × 6.6) sits on its epoxy feet and
  reaches Z −2.6; then a Ø6.4 collar 1 mm tall (to −1.6) and the Ø6.05 bushing, which
  shows **3.5 mm** over the face; the lever tip is at +16.2. The user's photo of the part
  confirms the straight pins. **Panel hole 6.9** (`toggle_hole_d`) for the collar, as
  printed holes come out about 0.2 small. **Pockets** in Top and Transparent
  (`LeverPocket`, `efis_panel.py`), drawn for the 6.86 body first chosen: 13.6 × 7.76,
  R0.5, from the board up to Z −2.2, so 0.4 over the body and 2.2 of navy left. The lit
  ring (r 5.7 … 6.3) crosses the pocket at the body's two ends, where the body is under
  it: those two short arcs may come out dimmer. Model
  `Libraries/3dmodels/100AWSP3T1B4M2RE.step` (E-Switch), offset 4.7, 0, −0.05 in the
  footprint, which keeps its old name `Toggle_Switch_100SP1T1B4M2QE`. DigiKey EG2437-ND.
  **Measured on the part (the user, 2026-11-26):** body 12.53 × 6.57 × 10.4 tall, bushing
  Ø6 standing 5.82 over the body (the STEP: 6.1), lever about 12.75. The body and pockets
  agree with the STEP; the bushing shows about 3.2 over the face instead of 3.5, which the
  user prefers. Nothing redrawn.

### EFIS assemblies (2026-11-10)

`EFIS_L.FCStd` and `EFIS_R.FCStd` now link every part but the case, as `FCU.FCStd` does,
for a first look at the finished units. Placed by `tools/freecad/efis_assembly.py` from
the `efis_panel.py` constants (the F/O unit at mirrored X), in four groups:

| Group | Links | Where |
|---|---|---|
| PCB | `EFIS_L_PCB` / `EFIS_R_PCB.FCStd`; `OLED_Carrier_1.FCStd` | Z −14.6; carrier turned over as the FCU strips, glass centre 15.0 left of J1 and 0.5 under its pin centre, Z −4.5 |
| Korry | FD, LS, CSTR, WPT, VOR D, NDB, ARPT from `Korry.FCStd` | on their openings, Z 0 |
| BARO | ring, rotor (Z −5, turned −43.4°, "hPa"), knob (turned 90°), FCU shaft (180°), push and encoder boards (−43.4, −58.0) | on the BARO axis |
| Hardware | four stack pillars on the 25 mm square, `BoardScrew` on the five panel bosses | |

* `EFIS_L_PCB.FCStd`, `EFIS_R_PCB.FCStd` and `OLED_Carrier_1.FCStd` are STEP imports
  made by `tools/freecad/import_steps.py`, which runs in the FreeCAD GUI because only
  `ImportGui` keeps the STEP colours. It skips files that exist: `REIMPORT=1` replaces
  them after a STEP is re-exported. `EFIS_L_PCB` was re-imported on 2026-11-10, with U7
  and C8 in their new places.
* FreeCADCmd writes no view providers, and the GUI opens such links hidden; a link to
  an App::Part also shows only the children shown in their own file.
  `tools/freecad/show_links.py`, run in the GUI after `efis_assembly.py`, shows the
  links and the bodies of `BARO_KNOB.FCStd` and `OLED_Spacers.FCStd` (Tip only),
  saves, and writes views to `Renders/` (not committed).
* `efis_panel.py` carries the links over when it rebuilds a panel, but not their
  groups: run `efis_assembly.py` and `show_links.py` again after it.
* The case and the back board are linked by `tools/freecad/efis_link_case.py`, the MODE/RANGE
  knobs (`MODE_Knob`, `RANGE_Knob`, pointer on LS / 10) by `tools/freecad/efis_link_knobs.py`.

### MODE / RANGE knob (2026-12-16)

`3D Files/MODE_RANGE_KNOB.FCStd` is the Overhead V3 ADIRS knob as it is, imported by
`tools/freecad/mode_range_knob.py` from that project's `Knobs.FCStd`. The user printed it for
EFIS R and it fits: same 1P8T rotary, same board depth. One design for MODE and RANGE of both EFIS.

* Skirt Ø24 × 2.5, bar 13.4 wide from +12 (pointer) to −15.4 (tail), 20 high. Black-white-black
  index insert 2.4 × 1.5 glued in a 2.5 slot. M3 × 3 grub screw in the side, threaded in the PLA.
* The base sits 0.5 in front of the face. The Ø9.7 recess hides the rotary thread.
* Checked on both complete units by `tools/freecad/mode_range_knob_clearance.py`, whole turn and
  way in: face 0.5, rotary shaft 0.25, rotary thread 0.5, ADF/VOR levers 7.4, Korry caps 8.3,
  MODE to RANGE 17.9. No overlap.
* The skirt stays inside r 13.1, so the scale shows; only the tail goes past it, opposite the
  pointer. No position legend is ever covered. With the pointer straight up (NAV / 40) the tail
  covers the top 0.5 mm of the lever number below (1 / 2), seen straight from the front.

## Routing (2026-10-22)

Routed with Freerouting 2.4.1 (the KiCad plugin's jar) from the command line,
on 2 layers. **From now on each `.kicad_pcb` is the source:** rerunning
`tools/pcbgen` would wipe the routing.

* **Net classes:** Default 0.25 mm, clearance 0.2, via 0.6/0.3. Power
  (+12V_SEC, BL_RET, +5V_LED, ANN_RAIL, +3V3, +3V8, GND) 0.5 mm, clearance
  0.25, via 0.8/0.4. A few tracks neck down to 0.187 mm between SOIC pads,
  so the minimum track rule is 0.15 mm.
* **FCU keepouts given to the router:**
  * no front-copper tracks under the Korry case walls (0.9 mm ring round
    each cavity), drawn as four rectangles per case: Freerouting fills a
    keepout polygon's hole, which first locked the Korry LEDs in;
  * no copper within 0.7 mm of the four Ø12 shaft holes. The router
    ignores the board-edge clearance on inner cut-outs.
* **Light barrier:** after routing, GND vias at 1.5 mm pitch along each
  case wall (155 placed; skipped where a back-side track crosses), and GND
  pours on both layers. Under the walls the front copper is solid GND.
* **Result:** Freerouting routed everything except **U5 pin 24 (+3V3)**,
  boxed in by the I2C lines on both layers. The user routed it with the
  interactive router and cleaned up the silkscreen. The RP2040-Zero
  footprint's silk outline crossed its castellated pads, so it now keeps
  only the USB edge. **FCU DRC: 0 violations, 0 unconnected, schematic
  parity clean.**
* **RP2040-Zero window (2026-10-22):** the Zero has the RP2040, the flash
  and the crystal on its underside, up to 1.0 mm proud, so it cannot sit
  flat on a solid board. The footprint now carries an 11 × 19.4 mm
  Edge.Cuts window between the contact rows, with a 0.7 mm keepout round it
  for the router. The FCU was re-routed from scratch around it. The user
  routed the last two connections (U5 pin 24 +3V3, ALT_PULL) by hand.
  **DRC 0 / 0.**
* **STEPs re-exported:** `FCU/FCU.step` with the default origin (the FCU
  link moves it by −150, 110, −14.6), and the stack boards with
  `--drill-origin`, copied to `3D Files/`.
* **Push and encoder boards:** routed and poured, no errors. The push board
  has a 0.6 mm keepout ring round its Ø12 shaft hole for the same reason.
* Lesson: never feed Freerouting a DSN exported from a partly routed board.
  It loses the existing connectivity and gets worse each pass. Always route
  from the unrouted board.

## Component review before ordering (2026-11-10)

Every part of the nine boards checked against its netlist, ERC/DRC with parity and the
datasheets (CY7C65632 001-67568, TPS2115A, R-78E, AO3400A/3401A, TLV758P, DRV5033,
MF-RHT, G5V-2, TLC5927, the LEDs). Header pin 1 lines up between every carrier and its
section board, and the JST and SATA harnesses have the same pinout at both ends.
Three faults found and fixed:
* **Hub: U5's support parts were 1–8 cm from its pins.** `hub_pcb.py` aimed parts at the
  pads they share a signal with and skipped power nets, so the decoupling went wherever
  there was room (VREG's 10 µF 64 mm away, three 100 nF 23–68 mm, the 5 V pair 20–78 mm),
  with the crystal at 16 mm and RREF at 19 mm. It now packs them first, each aimed 3.5 mm
  out from its pin, 0.6 mm apart, with 1 mm (was 2) kept round U5 for the fan-out: VREG
  10 µF 4 mm, 100 nF 4–11 mm, 5 V 7–8 mm, crystal 7 mm (caps 4–6), RREF 13 mm; the
  TPS2115A's input caps 6 and 12 mm (were 36 and 16). Re-placed and re-routed with
  `route_board.sh`, one GND island joined by `gnd_islands.py`: 0 errors, 0 unconnected,
  parity clean. The references of C14, C17, C18 and R10 are hidden (no room left round the
  chip); their values stay on the silkscreen.
* **EFIS L/R: the saved copper pours were stale** after U7 moved (2026-11-09): plotted as
  saved, GND touched +3V3 and BARO_UNIT. Refilled and saved; always plot after a refill.
* **EFIS L/R: the TLV758P had no input cap nearby** (the 22 µF electrolytic was 26–40 mm
  away; the datasheet asks for 1 µF on IN). C17 10 µF added, 4 mm from U8 on EFIS_R and
  15 mm on EFIS_L, where the tracks round U8 leave no closer spot.

## Whole-unit FCU check and hub fixes (2026-11-16)

`fcu_usb_check.py` had loaded the hub as one item, tagged "on its bosses" against the case,
and had no master rocker, no rocker wires and no J7/J8/SATA plugs: the FCU unit had never
been checked the way the EFIS units are. It now splits the hub by footprint (`HUB_FP`) and
adds the KCD1 rocker (X -21, 20 deep, 10 mm of wires), the J8 plug with its four wires to the
rocker (a 6 mm bundle down behind the rocker, then forward above J8, on the +X side of the
USB-A plug), the J7 plug with a 10 mm wire bend, the SATA plugs under J4/J5 and the M2.5 heads.
It found three faults on the hub, all fixed on `Hub_Power.kicad_pcb`:
* **J3's USB-A plug touched the rocker wires** (-0.09 mm): J3 had been placed to clear the
  rocker body only. J3 moved 1.24 mm towards the front edge (`hub_pcb.py` Y 33.76): the plug
  now sits centred between the rocker wires (1.15 mm) and the J8 plug (1.11 mm).
* **C1's leads came up under U1's body** (0.25 mm; the silk showed C1's pads inside U1's
  outline): C1 moved X +2.6, Y +1.7, its joints 1.78 mm off U1 and clear of J2.
* **F2's leads were under U2's body** (U2 body X 7.46...16.04, F2 pads at X 15.4 / 16.6):
  F2 moved X +3.6; LED2 (+3.5), C7 (+3.1), LED3 and R6 (+3.0) moved right to make room.
Routed again from the unrouted board (`route_board.sh`, `finish_board.py`, `gnd_islands.py
U5.8 U5.2 w=0.15 via=0.5`), values by `silk_values.py`: DRC 0 errors, 0 unconnected, parity
clean, the 6 silk-over-edge warnings of the USB-B overhang as before. STEP re-exported.

Whole FCU unit after the fix, pairs under 1 mm that are not contacts by design:
| Pair | mm | |
|---|---|---|
| ALT ring / rotor - ALT PULL leads | 0 | leads cut to 1.5 mm, see *lead tails* |
| J8 wires - USB-A plug | 0.50 | the wire route as drawn; the wires move |
| case floor - F2 bent body | 0.77 | as on 2026-11-02, set by the bend |
| F2 - R2, F2 - "board?" | 0.90 / 0 | STEP artefacts: the bent body box enters the board, the model's own leads |

**USB pairs** (Freerouting has no differential pairs; the hub routed on 2026-11-10 was not
matched either). D+/D- length difference after the re-placement: P1 18.6 mm, P2 9.7, P3 10.6,
UP 30.8 mm.

*Upstream pair matched (2026-11-16).* UP is the only pair that runs at 480 Mbit/s (PC to the
CY7C65632). Its D+ went the long way round over the top of the board and reached U4 (USBLC6)
through a 13 mm stub, so the ESD clamp hung off the line instead of sitting in it. D+ was
ripped and routed again beside D- with `tools/pcbgen/pair_route.py`, in two legs, J2.3 -> U4.4
and U4.3 -> U5.4, so the pair now passes through U4 like D-. D+ crosses under D- on J2's
through-hole pad, so the whole pair has one extra via on D+. D- then got trombone meanders
(`meander.py`, 0.9 mm high, on the side away from D+): +11.5 mm on the J2 -> U4 leg and +1.0 mm
on the U4 -> U5 leg (the 2.1 mm more that leg needed does not fit there, next to R12 and the
GND vias). Each via counts 1.6 mm (board thickness):

| UP pair | track | vias | electrical |
|---|---|---|---|
| D- | 71.25 mm | 2 | 74.45 mm |
| D+ | 69.66 mm | 3 | 74.46 mm |

*P1-P3 left as they are, on purpose.* The downstream ports only carry the three RP2040-Zero,
which are full-speed devices (12 Mbit/s); the hub serves them through its transaction
translator, so no 480 Mbit/s traffic ever runs on those tracks. At full speed a bit lasts 83 ns
and the edges take 4-20 ns; 18.6 mm of difference is about 0.12 ns. P2 could not be matched
anyway without routing it again, and every new route at U5's left row (pins 3-10, four pairs on
0.5 mm pitch) blocks the next one: trying P1 first pushed the upstream D+ to four vias under the
chip, so the upstream route was kept and P1 left alone.
Only copper changed: the 63 footprints and the outline are the same, so the whole-unit FCU
check above still holds. DRC: 0 errors, 0 unconnected, parity clean, the 6 silk warnings.

## Back board slide and SATA pull relief (2026-12-12)

**Why.** Screwing the hub and the EFIS back boards onto their bosses was a pain, and the two back
screws could not be started at all. A SATA plug in its floor pocket could not be pulled out:
there was no room to get pliers or a lever on it.

**Slide** (the user's design; `case_fcu_hub.py`, `case_efis.py`). No screws. The four bosses
are gone. The board's holes stay but are unused.
* **Rails:** one on each side, from the back wall to Z −19.2. Each carries 2.5 mm under the
  board edge (top Y −30.6). Its outer wall rises to Y −29.2, 0.3 mm off the board edge.
* **Corner lips:** at the back end of each rail, 2.0 mm over the board, 0.2 mm above it
  (underside Y −28.8, Z −66 … −64). The back edge goes 1.5 mm under them, so the board
  cannot lift.
* **Teeth:** in front of the front edge, 0.3 mm off it (Z −19.2), standing 1.2 mm above the
  rail top (Y −29.4). Pushing in the power and USB cables drives the board against them.
  * On the FCU and on EFIS R, the teeth sit on the front corners, over the rail wall too, so
    the two merge (edge to edge they made the exported mesh non-manifold).
  * On EFIS L the FCU-side corner has a Korry body 0.8 mm in front of the edge, and F1 / C8
    under the board. That tooth therefore stands alone at X 26.0 … 27.6, 1.8 mm deep,
    between U2's and J5's leads. Nothing passes over that strip on the way in. A rib under
    the board, 0.2 mm below it, runs back to Z −24 to stiffen it.
* **Fitting:** the board goes in slightly tilted, lifted over the teeth. Its back corners go
  under the lips and its connectors into the wall openings. Then its front drops behind the
  teeth.

**SATA pull relief** (same day).
* The plug pocket in the rib is opened 3 mm beyond each end of the plug head, and on the side
  away from the cable: 2.5 mm on EFIS, 1.5 mm on the FCU, where a hub part hangs down to
  Y −41.5.
* A 0.8 mm × 45° chamfer runs round the opening on the outer floor face.
* The opening in the rib grows from 15.1 to 21.9 mm along Z.
* The nearest board part is 1.44 mm away (EFIS) and 1.50 mm away (FCU). The plug is 0.40 mm
  from the case.

**Checks, case as drawn:**
* **Whole unit** (`efis_clearance.py` L / R, `fcu_usb_check.py`; the pan heads were dropped,
  board × case is now "on its slide rails"). EFIS L and R: 0 pairs to fix. FCU: 6 pairs, the
  same ones accepted on 2026-11-16 (table above), none involving the slide. Nearest
  non-design gaps to the case:
  * EFIS L: BoardScrew5 1.10 mm (in front of the X 26 tooth);
  * EFIS L and R: BARO PCBs 1.50 mm;
  * FCU: F2's bent body over the floor 0.77 mm, as before.
* **Insertion** (scratch script: the board STEP with every part as one block). Tilted 2.5°
  about its back lower edge, it slides from 46.5 mm forward to home in 1.5 mm steps, then
  drops flat. A steeper approach (25° … 5°) was checked too.
  * The parts' overlap with the case is 0 in every pose, on all three boards.
  * The nearest gap is 0.36 mm. That is taken with the board resting on the rails: in
    reality it rides 1.2 mm higher over the teeth.
  * The bare board itself has to be lifted over the 1.2 mm teeth.

## Desk stand (2026-12-16)

`3D Files/Desk_Stand.FCStd`, drawn by `tools/freecad/desk_stand.py`. It holds the joined units
with their floor **120 mm above the desk** (the user's height). Approved by the user from a 3D
page before any solid was drawn.

* **Fixing:** the two bottom joint-plate seats. Each head's tongue (24 x 12 x 2.8) takes the
  place of the bottom `Joint_Plate`; two M3 x 16 per head go up into the cases' own inserts. The
  two back plates stay. The tongue reaches 12 mm past the joint on each side, to fit the EFIS R
  already printed (its seat is free for 12.2).
* **Loads:** the case rests on the head over its depth, and an 8 mm lip behind the back wall
  takes the push of the buttons, so the two screws only hold the unit down.
* **Parts:** 2 heads (identical, 80 x 59 x 40), frames L and R (mirrored, 220 x 108 x 20),
  high beam 245 x 40 x 12, low beam 245 x 30 x 12. All fit the 256 mm bed, no supports.
* **Hardware:** 20 M3 x 16 cylinder-head screws (4 to the unit, 8 heads to frames, 8 beams),
  16 M3 inserts OD 4.6 x 5.7 in holes 4.2 drawn (8 in the frames, 8 in the beam ends). Screw holes
  drawn 3.7, head counterbores 6.5.
* **Assembly:** inserts; beams between the frames; heads onto the unit; frames up into the
  heads and the eight side screws. The frames cover the unit screws.
* **Stability, calculated, not tested:** with 1.4 kg for the units (estimate) and about 0.43 kg
  for the stand it tips at about 13 N pushing the highest controls and about 8.5 N pulling a
  knob. The feet reach 30 mm in front of the panel and 190 mm behind it. Rubber feet needed.
* **Clearances** (`tools/freecad/desk_stand_clearance.py`, the three complete units, cables, back
  plugs and the EFIS R as printed): no overlap; contact only where the case rests on the heads.
  SATA cables 2.0 above the heads, unit screws to frame 1.0, head to front panels 2.0. Assembly
  path 0 overlap. A screwdriver up to Ø5 clears the cheeks by 0.2.
* **Shoes (2026-12-17), drawn, not printed yet:** on the printed stand a pull on a knob lifts the
  rear, and a push or pull on BARO (115 mm outboard of the foot) turns the unit. Two mirrored
  shoes, `Shoe_L` and `Shoe_R` (260 x 26.6 x 19, sole 10 thick), are glued under the whole feet:
  the case floor goes to **130 mm** above the desk plus the rubber feet, and the front support to
  70 mm in front of the panel. Walls 4 high, 0.3 clear of the foot each side; the inner wall starts
  in front of the low beam (2.5 clear). No overlap with the stand, its screws or the units.
  Calculated with estimated weights: the pull that lifts the rear goes from about 7.3 to 11.4 N with
  FCU + EFIS R, from 9.0 to 13.9 N with all three. The turning is the feet sliding: rubber feet
  and weight low at the back help most, wider feet only about 15 %.
* **Print files:** `tools/freecad/desk_stand_stl.py`, each part in its print position.
