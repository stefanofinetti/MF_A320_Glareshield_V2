# MobiFlight Connector configuration — FCU and EFIS (2026-12-06)

What to add to each board in the Connector, pin by pin. Checked against the
schematics' netlists (`FCU.kicad_sch`, `EFIS_Left.kicad_sch`,
`EFIS_Right.kicad_sch`, exported 2026-12-06) and against the MobiFlight core
3.1.4 sources for the input shift register bit order.

The pin names are the ones the board.json files show in the Connector lists
(`GP10 165 LATCH` and so on). "Zero pad" is the castellated contact on the
module: pad 1 = GP0 by the USB-C … pad 16 = GP15, pads 17–20 = GP26–GP29.

All inputs are active low: every switch closes to GND against a 10k pull-up,
so the Connector sees **press** when the contact closes (or the Hall sensor
sees the magnet) and **release** when it opens.

---

## Board configurations ready to load (2026-12-12)

`tools/mfproj/build_mfmc.py` writes `Firmware/mfmc/SF_GSV2_FCU.mfmc`, `SF_GSV2_EFIS_L.mfmc` and
`SF_GSV2_EFIS_R.mfmc`: every device of the tables below, with these names and pins. In the
Connector: Modules, select the board, **Load config from file**, then **Upload config**. The
module name comes from the file (`SF GSV2 FCU`, `SF GSV2 EFIS L`, `SF GSV2 EFIS R`), so the
profiles in `SF_Cockpit_V2.mfproj` find their devices. Encoders are written with type 1, as on
the V1 FCU; the custom device with its I2C address and `SH1106`.

## FCU — board `SF GSV2 FCU Zero`

### Devices to add

| Connector device | Name (exact: `SF_Cockpit_V2.mfproj` uses it) | Pins / settings |
|---|---|---|
| Custom device `SF_GSV2_FCU` | `SF GSV2 FCU` (the default name; renaming it in the Connector panel failed on 11.4.2) | Address **0x70** (the TCA9548A), Config `SH1106` |
| Encoder | `FCU_SPD_ENC` | Left **GP2 SPD A**, Right **GP3 SPD B** |
| Encoder | `FCU_HDG_ENC` | Left **GP4 HDG A**, Right **GP5 HDG B** |
| Encoder | `FCU_ALT_ENC` | Left **GP6 ALT A**, Right **GP7 ALT B** |
| Encoder | `FCU_VSPD_ENC` | Left **GP8 VS A**, Right **GP9 VS B** |
| Input shift register | `InputShifter` | Latch **GP10**, Clock **GP11**, Data **GP12**, **3 modules** |
| Output shift register | `FCU_ANN` | Latch **GP15 TLC LE**, Clock **GP14 TLC CLK**, Data **GP13 TLC SDI**, **2 modules** |
| Output (LED, PWM) | `FCU_INTEG` | **GP26 PWM INTEG** |
| Output (LED, PWM) | `FCU_ANN_DIM` | **GP27 PWM ANN** |

The project's FCU configs are written by `tools/mfproj/build_fcu.py` (Fenix
variables and commands from V1, board serial SN-50552078B0DE549C). A device
named differently on the board leaves its configs without a device.

Every shift register row lists the pins in the Connector's order: latch, clock, data.
On the TLC5927 the latch is the **highest** GPIO (GP15), the data the lowest (GP13).

GP28 (TCA9548A reset) belongs to the firmware: it is not in the pin list. GP29 is spare.

### GPIO map

| GPIO | Zero pad | Function |
|---|---|---|
| GP0 / GP1 | 1 / 2 | I2C SDA / SCL → TCA9548A (custom device) |
| GP2 / GP3 | 3 / 4 | SPD encoder A / B |
| GP4 / GP5 | 5 / 6 | HDG encoder A / B |
| GP6 / GP7 | 7 / 8 | ALT encoder A / B |
| GP8 / GP9 | 9 / 10 | V/S encoder A / B |
| GP10 / GP11 / GP12 | 11 / 12 / 13 | 74HC165 latch / clock / data |
| GP15 / GP14 / GP13 | 16 / 15 / 14 | TLC5927 latch (LE) / clock (CLK) / data (SDI) |
| GP26 | 17 | PWM integral lighting (Korry legends + panel) |
| GP27 | 18 | PWM annunciator rail |
| GP28 | 19 | TCA9548A reset (firmware) |
| GP29 | 20 | spare |

### Input shift register pins (3 modules)

Connector pin *n* = module *n* / 8, bit *n* mod 8. Module 0 is U2, the chip
whose Q7 goes to GP12; bit *k* is input D*k* of that chip.

| Pin | Chip | Input | Notes |
|---|---|---|---|
| 0 | U2 D0 | LOC (Korry) | |
| 1 | U2 D1 | AP1 (Korry) | |
| 2 | U2 D2 | AP2 (Korry) | |
| 3 | U2 D3 | A/THR (Korry) | |
| 4 | U2 D4 | EXPED (Korry) | |
| 5 | U2 D5 | APPR (Korry) | |
| 6 | U2 D6 | SPD/MACH button | |
| 7 | U2 D7 | HDG-V/S / TRK-FPA button | |
| 8 | U3 D0 | METRIC ALT button | |
| 9 | U3 D1 | SPD push | |
| 10 | U3 D2 | SPD pull | |
| 11 | U3 D3 | HDG push | |
| 12 | U3 D4 | HDG pull | |
| 13 | U3 D5 | ALT push | |
| 14 | U3 D6 | ALT pull | |
| 15 | U3 D7 | V/S push | |
| 16 | U4 D0 | V/S pull | |
| 17 | U4 D1 | ALT 100 / 1000 ring | Hall sensor: **press = ring on 100**, release = 1000 |
| 18–23 | U4 D2–D7 | spare (IN_SPARE1–6) | |

### Output shift register pins (TLC5927, 2 modules)

Connector pin *k* = TLC5927 OUT*k*.

| Pin | Annunciator |
|---|---|
| 0 | LOC |
| 1 | AP1 |
| 2 | AP2 |
| 3 | A/THR |
| 4 | EXPED |
| 5 | APPR |
| 6–15 | not connected |

### OLED displays

TCA9548A channels 0–5 = L1, L2, L3, R1, R2, R3, all SH1106 at 0x3C. The
messages of the custom device (ID 0–10, 20 brightness, 21 power, 22 light
test) are in `Firmware/README.md`.

---

## EFIS L and EFIS R — board `SF GSV2 EFIS Zero`

Both EFIS run the same firmware and have the same pin map and device names.
Name the boards **`SF GSV2 EFIS L`** and **`SF GSV2 EFIS R`**: each has its
own profile with that label in `SF_Cockpit_V2.mfproj`, written by
`tools/mfproj/build_efis.py` (Fenix EFIS1 = L, EFIS2 = R; commands from V1).
EFIS R is SN-50552078A8AD471C. EFIS L's serial is not known yet: the script
writes `SN-`, and the Connector binds that profile to the board with the same
name. The serial must never be empty: the Connector matches the `SN-` prefix
together with the name, and an unbound profile drops its outputs silently.

### Devices to add (the same on both boards)

| Connector device | Name (exact: `SF_Cockpit_V2.mfproj` uses it) | Pins / settings |
|---|---|---|
| Custom device `SF_GSV2_EFIS` | `SF GSV2 EFIS` (the default name) | Address **0x3C** (the OLED itself), Config `SH1106` |
| Encoder | `EFIS_BARO_ENC` | Left **GP2 BARO A**, Right **GP3 BARO B** |
| Input shift register | `InputShifter` | Latch **GP4**, Clock **GP5**, Data **GP6**, **4 modules** |
| Output shift register | `EFIS_ANN` | Latch **GP9 TLC LE**, Clock **GP8 TLC CLK**, Data **GP7 TLC SDI**, **2 modules** |
| Output (LED, PWM) | `EFIS_INTEG` | **GP10 PWM INTEG** |
| Output (LED, PWM) | `EFIS_ANN_DIM` | **GP11 PWM ANN** |

GP12–GP15 and GP26–GP29 are spare.

### GPIO map

| GPIO | Zero pad | Function |
|---|---|---|
| GP0 / GP1 | 1 / 2 | I2C SDA / SCL → OLED (custom device) |
| GP2 / GP3 | 3 / 4 | BARO encoder A / B |
| GP4 / GP5 / GP6 | 5 / 6 / 7 | 74HC165 latch / clock / data |
| GP9 / GP8 / GP7 | 10 / 9 / 8 | TLC5927 latch (LE) / clock (CLK) / data (SDI) |
| GP10 | 11 | PWM integral lighting |
| GP11 | 12 | PWM annunciator rail |
| GP12–GP15, GP26–GP29 | 13–20 | spare |

### Input shift register pins (4 modules)

Module 0 is U2 (Q7 to GP6), then U3, U4, U5.

| Pin | Chip | Input | Notes |
|---|---|---|---|
| 0 | U2 D0 | FD (Korry) | |
| 1 | U2 D1 | LS (Korry) | |
| 2 | U2 D2 | CSTR (Korry) | |
| 3 | U2 D3 | WPT (Korry) | |
| 4 | U2 D4 | VOR.D (Korry) | |
| 5 | U2 D5 | NDB (Korry) | |
| 6 | U2 D6 | ARPT (Korry) | |
| 7 | U2 D7 | BARO push | |
| 8 | U3 D0 | BARO pull | |
| 9 | U3 D1 | hPa / inHg ring | Hall sensor: **press = ring on hPa**, release = inHg |
| 10 | U3 D2 | ADF/VOR lever 1 on ADF | lever on OFF: pins 10 and 11 both released |
| 11 | U3 D3 | ADF/VOR lever 1 on VOR | |
| 12 | U3 D4 | ADF/VOR lever 2 on ADF | lever on OFF: pins 12 and 13 both released |
| 13 | U3 D5 | ADF/VOR lever 2 on VOR | |
| 14–15 | U3 D6–D7 | spare (IN_SPARE1–2) | |
| 16 | U4 D0 | MODE position 1 = LS | rotary position 1 is against the stop, clockwise from there |
| 17 | U4 D1 | MODE position 2 = VOR | |
| 18 | U4 D2 | MODE position 3 = NAV | |
| 19 | U4 D3 | MODE position 4 = ARC | |
| 20 | U4 D4 | MODE position 5 = PLAN | |
| 21–22 | U4 D5–D6 | MODE positions 6–7 | wired, past PLAN: not used by the panel |
| 23 | U4 D7 | spare (IN_SPARE3) | |
| 24 | U5 D0 | RANGE position 1 = 10 | |
| 25 | U5 D1 | RANGE position 2 = 20 | |
| 26 | U5 D2 | RANGE position 3 = 40 | |
| 27 | U5 D3 | RANGE position 4 = 80 | |
| 28 | U5 D4 | RANGE position 5 = 160 | |
| 29 | U5 D5 | RANGE position 6 = 320 | |
| 30–31 | U5 D6–D7 | spare (IN_SPARE4–5) | |

The MODE and RANGE positions follow the panel legends, clockwise from the
stop (`docs/architecture.md`, ADR rotary). Turn each knob once in the
Connector to confirm, since only position 1 was checked on the part.

The ADF/VOR pin names are the schematic's (`ADF1_ADF` on lever pin 1,
`ADF1_VOR` on pin 3). A toggle closes the throw opposite to where the lever
points, so check once in the Connector which pin fires with the lever on ADF;
if it is the other one, swap the two assignments.

### Output shift register pins (TLC5927, 2 modules)

| Pin | Annunciator |
|---|---|
| 0 | FD |
| 1 | LS |
| 2 | CSTR |
| 3 | WPT |
| 4 | VOR.D |
| 5 | NDB |
| 6 | ARPT |
| 7–15 | not connected |

---

## Encoder type

All six encoders are Bourns **PEC11R-4230F-N0024**: 24 pulses and 24 detents
per turn, so **one detent per full quadrature cycle**. In the Connector pick
a "1 detent per cycle" type. The core has two (detent at `[11]` or at `[00]`):
start with `[11]`, since the contacts are open at rest and the pull-ups hold
both lines high. If one click gives no step or an irregular count, switch to
`[00]`.

## Annunciators and ANN LT TEST

The Connector's test mode cannot light an annunciator, on any of the three
boards: it turns on one config at a time and turns the previous one off, and an
annunciator needs its dimmer (`EFIS_ANN_DIM`, `FCU_ANN_DIM`) on at the same
time. Check them in Run, with the sim's ANN LT switch on TEST. The displays and
the integral lighting do react in test mode.

The TLC5927 outputs are ordinary MobiFlight outputs; the light test goes in
each annunciator's RPN, e.g. `(L:I_FCU_AP1) (L:S_OH_IN_LT_ANN_LT) 2 == or`.
See `Firmware/README.md`, *ANN LT TEST* and *Lighting channels*.
