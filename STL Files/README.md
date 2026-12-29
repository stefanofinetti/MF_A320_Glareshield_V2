# Print files

Checked against the FreeCAD models on 2026-12-29: every STL here has the volume, area and
shape of its body in `3D Files/`, and every mesh is closed. Printing notes (nozzles, plate, orientation,
supports) are in [docs/assembly.md](../docs/assembly.md), *Printing*.

Many files are in **assembly coordinates**: lay each part on the bed in the slicer. A part made of several
colours has **one STL per colour**: load them together as one object with several parts, so
they keep their relative position.

| Files | Copies | Part |
|---|---|---|
| `FCU-FCU Top Ral 7031 Body`, `… White Parts`, `… Transparent Body`, `… KorryCase` | 1 | FCU front panel, four colours in one piece |
| `EFIS_L-…` and `EFIS_R-…`: `Top Ral 7031 Body`, `White Parts`, `Transparent Body`, `KorryCase` | 1 each | EFIS front panels, as the FCU |
| `EFIS_L-…` and `EFIS_R-… OLED Mask` | 1 each | not printed: the outline of the orange acrylic in front of the display |
| `FCU-Case`, `EFIS_L-Case`, `EFIS_R-Case` | 1 each | cases |
| `FCU-FCU OLED Spacer L` / `R`, `EFIS_L-…` and `EFIS_R-… OLED Spacer` | 1 each | spacers under the OLED carriers |
| `Joint_Plate` | 4 | plates that join the three units; the desk stand replaces the two bottom ones |
| `Shaft-MainShaftBody` | 6 | push/pull shafts: SPD, HDG, ALT, V/S and the two BARO |
| `Hardware-SPD_Pillar4Spacer_27_2`, `…_13_0` | 24 each | pillar spacers of the six push/pull stacks |
| `SPD_KNOB-…`, `VS_KNOB-…` (`KnobMainBody` + `KnobHead`), `HDG_KNOB-…` | 1 each | FCU knobs |
| `ALT_KNOB_EXT-ALT_KnobMainBody`, `…-ALT_KnobCap`, `…-Rotor` | 1 each | ALT knob and the rotor of its ring |
| `ALT_KNOB_EXT-Ring` | 3 | ring of ALT and of the two BARO |
| `BARO_KNOB-MainBody`, `…-Head`, `…-Rotor` | 2 each | BARO knobs, one per EFIS |
| `BARO_PIN_JIG` | 0 | drill jig, only for EFIS panels printed before 2026-11-20 |
| `MODE_RANGE_KNOB-ADIRS_Knob_grey` and the three `…ADIRS_Index…` | 4 | MODE and RANGE knobs, two per EFIS; the three index files are one insert |
| `Button-Button_Base`, `…-Button_Top` | 3 | round buttons SPD/MACH, HDG/TRK, METRIC ALT |
| `Korries/` LOC, EXPED, APPR, AP1, AP2, A-THR | 1 each | FCU Korry caps, four files per cap |
| `Korries/` FD, LS, CSTR, WPT, VOR D, NDB, ARPT | 2 each | EFIS Korry caps, one per EFIS |
| `Desk_Stand-Head` | 2 | desk stand (optional) |
| `Desk_Stand-Frame_L`, `…_R`, `…-Beam_High`, `…-Beam_Low`, `…-Shoe_L`, `…_R` | 1 each | desk stand; the shoes are glued under the feet |

`FCU-FrontPanel.3mf` is an early Bambu Studio project, not kept up to date: use the STL files.
