# pcbgen — first-draft boards from the netlist and the FreeCAD panel

These scripts run with **KiCad's own Python**, which has `pcbnew`:
`"C:/Program Files/KiCad/10.0/bin/python.exe"`.

| Script | Does |
|---|---|
| `fc_export.py` | Run with `freecadcmd`, env `FCSTD` (the `.FCStd`, or a copy) and `FCJSON` (output). Writes the panel geometry the board needs: diffuser outline, knob and button holes, bosses and pillars, Korry walls, white legends, OLED pocket |
| `pcbkit.py` | Shared helpers: reads the netlist, loads footprints with their nets and their link to the schematic symbols, places parts in panel coordinates |
| `fcu_pcb.py` | `FCU/FCU.kicad_pcb` |
| `carrier_pcb.py` | `OLED_Carrier/OLED_Carrier.kicad_pcb` |

```
kicad-cli sch export netlist --format kicadsexpr -o fcu.net FCU/FCU.kicad_sch
FCSTD=FCU.FCStd FCJSON=fcu_geo.json freecadcmd tools/pcbgen/fc_export.py
python.exe tools/pcbgen/fcu_pcb.py fcu.net fcu_geo.json FCU/FCU.kicad_pcb
python.exe tools/pcbgen/carrier_pcb.py carrier.net OLED_Carrier/OLED_Carrier.kicad_pcb
```

* **Coordinates:** the panel origin is its centre, Y up, as in FreeCAD.
  On the FCU, KiCad x = 150 + X and y = 110 − Y. The KiCad top side faces
  the panel, so the top view is the front view.
* **Only parts whose place the panel fixes are placed:** holes, Korry
  switches and their LEDs, tactiles, PULL G-Switches, stack headers and
  OLED carrier headers. Everything else is parked off the board, on the
  side it belongs to: panel LEDs below, back-side parts to the right.
* **Reference layers:**
  * Dwgs.User: legends and button holes;
  * Cmts.User: Korry walls;
  * Eco1.User: OLED glasses and carriers;
  * Eco2.User: push/pull disc zones.
* **Regenerating overwrites the board.** Once a board has been edited by
  hand, the `.kicad_pcb` is the source and these scripts are history.
* **Checks after every run:** `kicad-cli pcb drc --schematic-parity`. It
  must show no parity issues and no clearance or courtyard errors on the
  placed parts.
