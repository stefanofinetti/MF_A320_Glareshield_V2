# A320 Glareshield V2 — FCU + EFIS

The second generation of the [MF_A320_Glareshield](https://github.com/stefanofinetti/MF_A320_Glareshield)
unit: the FCU in the centre and the two EFIS panels either side, driven by
[MobiFlight](https://www.mobiflight.com/). It is a redesign from scratch,
not a revision.

**Status, 2026-12-29:** all three units (FCU, EFIS L, EFIS R) are built and
working. The design is in [docs/architecture.md](docs/architecture.md), the build
steps in [docs/assembly.md](docs/assembly.md), the MobiFlight side in
[docs/mobiflight_config.md](docs/mobiflight_config.md).

## What changes from V1

* **Electronics per section.** Each section (EFIS L, FCU, EFIS R) has its
  own vertical PCB behind its printed panel, with an RP2040-Zero, buttons,
  Korry and backlighting on board. V1 had one ATmega2560 mainboard and ribbon
  cables.
* **One cable in.** An internal hub board takes one USB and one 12 V supply
  at the back of the unit and gives each section its USB and LED power.
* **Lights follow the aircraft.** Integral, flood and annunciator
  brightness follow the Fenix A320 variables. Two side pots drive the
  aircraft knobs, so the unit and the virtual cockpit always agree.
* **Push/pull rotaries on their own small boards**, stacked behind the
  section PCB.
* **KiCad 10 and FreeCAD 1.1**; SketchUp is gone.

## Layout

| Folder | Content |
|---|---|
| `Hub_Power/` | KiCad: USB hub, power input and distribution |
| `EFIS_Back_L/`, `EFIS_Back_R/` | KiCad: back boards of the two EFIS units (SATA link, own USB-B and 12 V) |
| `EFIS_Left/` | KiCad: left EFIS section board |
| `EFIS_Right/` | KiCad: right EFIS, mirror image of the left |
| `FCU/` | KiCad: FCU section board |
| `PushPull_Encoder/` | KiCad: encoder board of the push/pull stack |
| `PushPull_Buttons/` | KiCad: push-button board of the push/pull stack |
| `OLED_Carrier/`, `OLED_Carrier_1/` | KiCad: carriers of the bare OLED glasses, three for each FCU strip, one for an EFIS |
| `Firmware/` | MobiFlight custom firmware for the section boards (`SF_GSV2`), see its [README](Firmware/README.md) |
| `Libraries/` | Shared KiCad parts (GSV2) and 3D models |
| `tools/schgen/` | Generator of the first-draft schematics |
| `3D Files/` | FreeCAD sources |
| `STL Files/` | some STL / 3MF exports. The set is not complete and may be older than the design: export from `3D Files/` before printing |
| `docs/` | design notes |

## License

GPLv3, as V1. See [LICENSE](LICENSE).
