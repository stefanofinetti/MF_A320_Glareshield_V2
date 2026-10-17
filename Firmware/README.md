# SF GSV2 — firmware

MobiFlight custom firmware for the section boards of the second-generation
glareshield: one Waveshare RP2040-Zero each on EFIS L, FCU and EFIS R.

**Status, 2026-10-17: builds for both boards. Not yet run on hardware.**

The custom devices drive only the OLEDs. Everything else on the boards is
stock MobiFlight, configured in the Connector: the 74HC165 inputs, the
encoders, the TLC5927 annunciators, the PWM lighting channels and the pots.

## What this tracks

As V1 (`SF_FCU`), the reference is MobiFlight's own scaffolding: the layout,
`platformio.ini`, the build scripts and `MFCustomDevice.*` follow
[MobiFlight/CommunityTemplate](https://github.com/MobiFlight/CommunityTemplate),
and the PlatformIO environment is the template's Raspberry Pico one.
`custom_core_firmware_version` is **3.1.4**. `src/` is not in the
repository; `get_CoreFiles.py` clones the core on the first build.

The drawing code is V1's (`FCU_EFIS.cpp`), which came from Gagagu's
[A320 EFIS/FCU display](https://github.com/gagagu/Mobiflight-A320-Efis-Fcu-Display-with-ESP32)
by way of [elral/MF_FCU_EFIS_OLEDs](https://github.com/elral/MF_FCU_EFIS_OLEDs).
The DSEG7 fonts are [keshikan/DSEG](https://github.com/keshikan/DSEG) (OFL).

## Building

```
pio run
```

builds both environments. Each one writes its `.uf2` to
`_build/SF_GSV2/Community/firmware/` and the Connector package to
`_dist/SF_GSV2_<version>.zip`. Set `VERSION` in the environment for a
numbered release; without it the version is 0.0.1.

| Environment | Board | MobiFlight type | Custom device |
|---|---|---|---|
| `SF_GSV2_EFIS_zero` | EFIS L and EFIS R | `SF GSV2 EFIS Zero` | `SF_GSV2_EFIS` |
| `SF_GSV2_FCU_zero` | FCU | `SF GSV2 FCU Zero` | `SF_GSV2_FCU` |

Both EFIS boards run the same image. The Connector tells them apart by
their serial numbers.

### Differences from the template

| | |
|---|---|
| `board` | `waveshare_rp2040_zero`, not `pico`: the Zero's boot2 for its W25Q16 flash, and its USB PID **0x0003**, which the board.json files match |
| I2C | GP0 SDA / GP1 SCL (`Wire.setSDA/setSCL`), not the arduino-pico default GP4/GP5 |
| `MF_MAX_DEVICEMEM` | 4000, not 1000. The OLED framebuffers are on the heap, not in this arena |
| Unflagged | segments, LCD, steppers, servos. None is on the boards, and the LCD would start Wire on its own pins |
| Pins in the board.json | only the 20 edge GPIOs, each named after its function on the board |

## Pin map

The board.json files carry the same map, so the Connector shows
`GP4 165 LATCH` and so on in its pin lists.

### EFIS (L and R)

| GPIO | Function | MobiFlight device |
|---|---|---|
| GP0 / GP1 | I2C SDA / SCL, the OLED | custom device `SF_GSV2_EFIS` |
| GP2 / GP3 | BARO encoder A / B | Encoder |
| GP4 / GP5 / GP6 | 74HC165 latch / clock / data | Input shift register, 4 modules |
| GP7 / GP8 / GP9 | TLC5927 SDI / CLK / LE | Output shift register, see below |
| GP10 | Integral lighting (panel + Korry legends) | Output, PWM |
| GP11 | Annunciator rail dimmer | Output, PWM |
| GP12 | Flood (fitted on one EFIS) | Output, PWM |
| GP26 / GP27 | Pots integral / flood (fitted on one EFIS) | Analog input |
| GP13–15, GP28, GP29 | spare | — |

### FCU

| GPIO | Function | MobiFlight device |
|---|---|---|
| GP0 / GP1 | I2C SDA / SCL, the TCA9548A | custom device `SF_GSV2_FCU` |
| GP2 / GP3 | SPD encoder A / B | Encoder |
| GP4 / GP5 | HDG encoder A / B | Encoder |
| GP6 / GP7 | ALT encoder A / B | Encoder |
| GP8 / GP9 | V/S encoder A / B | Encoder |
| GP10 / GP11 / GP12 | 74HC165 latch / clock / data | Input shift register, 3 modules |
| GP13 / GP14 / GP15 | TLC5927 SDI / CLK / LE | Output shift register, see below |
| GP26 | Integral lighting | Output, PWM |
| GP27 | Annunciator rail dimmer | Output, PWM |
| GP28 | TCA9548A reset | owned by the firmware, not in the board.json |
| GP29 | spare | — |

TCA9548A channels: 0 SPD, 1 HDG, 2 HDG-V/S / TRK-FPA, 3 ALT, 4 V/S. They
are defined in `GSV2_FCU.h`.

### TLC5927 as a MobiFlight output shift register

The TLC5927 behaves like a 74HC595 with 16 outputs: in the Connector add an
**Output shift register** with Latch = LE, Clock = CLK, Data = SDI and
**2 modules** (MobiFlight counts 8 bits per module). Connector pin *k* is
TLC5927 OUT*k*. OE is tied to GND on the board, so nothing else is needed.

| OUT | EFIS | FCU |
|---|---|---|
| 0 | FD | LOC |
| 1 | LS | AP1 |
| 2 | CSTR | AP2 |
| 3 | WPT | A/THR |
| 4 | VOR.D | EXPED |
| 5 | NDB | APPR |
| 6 | ARPT | — |

MobiFlight leaves LE high after each update. The TLC5927 is then
transparent, but nothing is being shifted, so the outputs hold. The next
update pulls LE low before it shifts. The OVHD v2 boards drive their
TLC5927 the same way.

## The custom devices

In the Connector, add the custom device to the board and set:

* **Address**: the OLED's address on the EFIS (0x3C), the TCA9548A's on the
  FCU (0x70 on the board).
* **Config**: the OLED controller, `SH1106` (the default, as V1) or
  `SSD1306`. On the FCU one word sets all five displays; a list separated by
  `|` sets them in channel order, e.g. `SH1106|SH1106|SSD1306|SH1106|SH1106`.
  `.` and `,` cannot be used.

V1 told the controllers apart by the parity of the multiplexer address. The
EFIS has no multiplexer, and the FCU board fixes the TCA9548A at 0x70, so
V2 uses the config string instead.

### Messages

| ID | EFIS | FCU |
|---|---|---|
| 0 | Baro Select (inHg = 0, hPa = 1) | Speed Value |
| 1 | Baro Value hPa | Speed Managed |
| 2 | Baro Value inHg, without the dot | Speed/Mach Mode |
| 3 | Baro Mode (0 QFE, 1 QNH, 2 STD) | Hdg Value |
| 4 | | Hdg Managed |
| 5 | | Trk Mode (0 HDG-V/S, 1 TRK-FPA) |
| 6 | | Alt Value |
| 7 | | Alt Managed |
| 8 | | VS Value |
| 9 | | FPA Value |
| 10 | | VS Managed |
| **20** | **OLED Brightness** | **OLED Brightness** |
| **21** | **Display Power** | **Display Power** |
| **22** | **Light Test** | **Light Test** |

The FCU IDs no longer leave room for the EFIS ones, as V1's did: each board
has its own device.

* **20 OLED Brightness** ← `L:A_FCU_LIGHTING_TEXT` as it is, 0..1. The
  firmware sends it as contrast (command 0x81), 0..255. A value above 1 is
  taken as raw contrast, which is handy on the bench. Until the first value
  arrives the displays keep the driver's default.
* **21 Display Power** ← `L:B_FCU_POWER`. 0 puts the controllers to sleep
  (command 0xAE): fully dark, nothing redrawn. 1 wakes them and repaints
  with whatever arrived meanwhile. The displays start on, so a bench test
  shows something without the sim.
* **22 Light Test** ← `L:S_OH_IN_LT_ANN_LT` as it is. 2 (TEST) draws every
  segment, 0 (DIM) and 1 (BRT) draw normally.

The displays also go dark when the Connector closes (message −1) and in
power saving (−2), and come back with the next value.

### Periodic redraw

As V1, `MF_CUSTOMDEVICE_HAS_UPDATE` is on and one display is repainted
every 500 ms, so the FCU's five are all repainted every 2.5 s. That heals a
frame that was lost on the I2C bus. It does not heal a value that never
reached the board.

The 500 ms is `GSV2_REFRESH_MS` in `GSV2_Panel.h`, not
`MF_CUSTOMDEVICE_POLL_MS`. Core 3.1.4 passes the poll interval to
`timedUpdate()` as a `uint8_t`, so anything above 255 wraps: V1's 500
actually runs every 244 ms. Here the poll stays at 250 and the panel keeps
its own clock.

A frame is 1 KB at 400 kHz, about 25 ms during which the loop does not
read the encoders. V1 also waited 5 ms after every multiplexer switch; V2
does not, because the TCA9548A switches on the STOP of the write.

## ANN LT TEST

TEST must light every annunciator. Nothing in the firmware does it: each
annunciator is an ordinary MobiFlight output, so the test goes in the
project, in the RPN of each annunciator's variable:

```
(L:I_FCU_AP1) (L:S_OH_IN_LT_ANN_LT) 2 == or
```

(The `I_` name is an example; use the annunciator's own variable.) The OLEDs
get the same switch through message 22.

If the sim check in `docs/architecture.md` shows that Fenix raises the
`I_` variables itself during the test, the `or` is redundant but harmless.

## Lighting channels

The PWM outputs take 0..255. Fenix squares the lit level before it shows
it, so use the same curve in the output's transform to match the virtual
cockpit, e.g. for the integral lighting

```
Round($*$*255, 0)
```

on the `N_` variable. Which variables exist and move is still an open item
in `docs/architecture.md`.

## Bench test with a bare Zero

No PCB is needed.

1. **Flash.** Hold BOOT on the Zero while plugging in USB; it appears as the
   `RPI-RP2` drive. Copy `SF_GSV2_EFIS_zero_0_0_1.uf2` onto it, or let the
   Connector flash it once the package is installed.
2. **Install the package.** Extract `_dist/SF_GSV2_<version>.zip` into the
   Connector's `Community` folder and restart the Connector. The Zero shows
   up as *SF GSV2 EFIS*.
3. **Wire one OLED**: VCC to 3V3, GND to GND, SDA to GP0, SCL to GP1. The
   modules carry their own pull-ups.
4. **Configure.** Add the custom device `SF GSV2 EFIS`, address `0x3C`,
   config `SH1106` or `SSD1306` to match the module, and upload. The display
   shows `QNH` and `1013`.
5. **Exercise it** from an output config with the *Test* button, or with the
   sim running:
   * Baro Mode 2 → `5td`; Baro Select 0 → `29.92`;
   * OLED Brightness `10`, then `255` → visibly dimmer, then full;
   * Display Power `0` → dark, `1` → back;
   * Light Test `2` → `8888` with both labels.

   A wrong controller in the config shows as garbage or a shifted image
   (SH1106 driven as SSD1306 leaves a two-column stripe).

**FCU on the bench** needs a TCA9548A breakout: SDA/SCL to GP0/GP1, A0–A2
to GND (0x70), RESET to GP28 or left on the breakout's pull-up, and the
OLED on any channel 0–4. Flash `SF_GSV2_FCU_zero`, add `SF GSV2 FCU` with
address `0x70`. The OLED shows the window of the channel it is on.
Without a multiplexer all five windows are drawn into the one OLED and
only the last survives, so that is no test.

## Not done yet

* Run on hardware; measure the frame time and check the encoders.
* `USE_2ND_CORE` would move the drawing to the RP2040's second core and keep
  the encoders free during a frame. The core supports it for custom
  devices; it is not enabled until the single-core version works.
* A display that loses power and comes back is not re-initialised. Only a
  config upload or a reset does that.
