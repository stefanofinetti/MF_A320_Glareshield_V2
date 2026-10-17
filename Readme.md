# A320 Glareshield V2 — FCU + EFIS

The second generation of the [MF_A320_Glareshield](https://github.com/stefanofinetti/MF_A320_Glareshield)
unit: the FCU in the centre and the two EFIS panels either side, driven by
[MobiFlight](https://www.mobiflight.com/). It is a redesign from scratch,
not a revision.

**Work in progress.** Nothing here has been built yet. The design is in
[docs/architecture.md](docs/architecture.md).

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
| `EFIS_Left/` | KiCad: left EFIS section board |
| `EFIS_Right/` | KiCad: right EFIS, mirror image of the left |
| `FCU/` | KiCad: FCU section board |
| `PushPull_Encoder/` | KiCad: encoder board of the push/pull stack |
| `PushPull_Buttons/` | KiCad: push-button board of the push/pull stack |
| `Firmware/` | MobiFlight custom firmware for the section boards (`SF_GSV2`), see its [README](Firmware/README.md) |
| `Libraries/` | Shared KiCad parts (GSV2) and 3D models |
| `tools/schgen/` | Generator of the first-draft schematics |
| `3D Files/` | FreeCAD sources |
| `STL Files/` | STL / 3MF for printing |
| `docs/` | design notes |

## License

GPLv3, as V1. See [LICENSE](LICENSE).
