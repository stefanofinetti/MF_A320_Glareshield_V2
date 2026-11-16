# pcbgen — first-draft boards from the netlist and the FreeCAD panel

These scripts run with **KiCad's own Python**, which has `pcbnew`:
`"C:/Program Files/KiCad/10.0/bin/python.exe"`.

| Script | Does |
|---|---|
| `fc_export.py` | Run with `freecadcmd`, env `FCSTD` (the `.FCStd`, or a copy) and `FCJSON` (output). Writes the panel geometry the board needs: diffuser outline, knob and button holes, bosses and pillars, Korry walls, white legends, OLED pocket |
| `pcbkit.py` | Shared helpers: reads the netlist, loads footprints with their nets and their link to the schematic symbols, places parts in panel coordinates |
| `fcu_pcb.py` | `FCU/FCU.kicad_pcb` |
| `carrier_pcb.py` | `OLED_Carrier/OLED_Carrier.kicad_pcb`, and with `single` `OLED_Carrier_1/OLED_Carrier_1.kicad_pcb`. Writes its own silkscreen labels: do not run `silk_values.py` on the carriers |

```
kicad-cli sch export netlist --format kicadsexpr -o fcu.net FCU/FCU.kicad_sch
FCSTD=FCU.FCStd FCJSON=fcu_geo.json freecadcmd tools/pcbgen/fc_export.py
python.exe tools/pcbgen/fcu_pcb.py fcu.net fcu_geo.json FCU/FCU.kicad_pcb
python.exe tools/pcbgen/carrier_pcb.py carrier.net OLED_Carrier/OLED_Carrier.kicad_pcb
python.exe tools/pcbgen/carrier_pcb.py carrier1.net OLED_Carrier_1/OLED_Carrier_1.kicad_pcb single
# then, for each carrier: edge_keepout.py <pcb> 0.6, route_board.sh <pcb>, STEP below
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

## Hub board (Hub_Power), 2026-11-01

```
kicad-cli sch export netlist --format kicadsexpr -o hub.net Hub_Power/Hub_Power.kicad_sch
cd tools/pcbgen && KPY hub_pcb.py hub.net ../../Hub_Power/Hub_Power.kicad_pcb && cd ../..
KEEP=U sh tools/pcbgen/route_board.sh Hub_Power/Hub_Power.kicad_pcb
KPY tools/pcbgen/silk_values.py Hub_Power/Hub_Power.kicad_pcb
KCLI pcb export step --force --drill-origin -o Hub_Power/Hub_Power.step Hub_Power/Hub_Power.kicad_pcb
```

Before placing, `mk_envelopes.py` (FreeCADCmd) and `mk_bent_fuse_fp.py` must have run: F2, F3 and F4 use the bent fuse footprints, so the packer keeps their lying bodies clear of the other parts (deepest part 11.7 mm below the board, floor at 12.4).
The aux (drill) origin sits at case X 0, Z 0, so the STEP drops into
`Case_FCU.FCStd` with a rotation of −90° about X and a move of Y −30.6.
`hub_pcb.py` ties U5's GND pins to a via under the chip before routing; that is
why `KEEP=U`: the router also ties the GND pins of every IC, which the pours
cannot reach once the USB lines box them in (U6, 2026-11-01).

## EFIS back boards (EFIS_Back_L, EFIS_Back_R), 2026-11-14

One board per unit, the same schematic (`EFIS_Back_R` is a copy of `EFIS_Back_L`). The
place of each part in its case is in `efis_back_layout.py`, which `case_efis.py` reads too.
For EFIS_Back_L (the same with `_R` and `R`):

```
kicad-cli sch export netlist --format kicadsexpr -o efis_back.net EFIS_Back_L/EFIS_Back_L.kicad_sch
cd tools/pcbgen && KPY efis_back_pcb.py efis_back.net ../../EFIS_Back_L/EFIS_Back_L.kicad_pcb L && cd ../..
KEEP=U sh tools/pcbgen/route_board.sh EFIS_Back_L/EFIS_Back_L.kicad_pcb
KPY tools/pcbgen/silk_values.py EFIS_Back_L/EFIS_Back_L.kicad_pcb
KCLI pcb export step --force --drill-origin -o EFIS_Back_L/EFIS_Back_L.step EFIS_Back_L/EFIS_Back_L.kicad_pcb
KPY tools/pcbgen/footprint_rects.py EFIS_Back_L/EFIS_Back_L.kicad_pcb fp_L.json
```

The drill origin is case X 0, Z 0: the STEP drops into its case with −90° about X and
Y −30.6. Then check the whole unit with `tools/freecad/efis_clearance.py` (FreeCADCmd,
env SIDE, CASE, BACK, FP, OUT); it must end with `RESULT: 0 pair(s) to fix`.

## EFIS section boards (EFIS_Left, EFIS_Right), 2026-11-03

One script for both: the side follows from the panel geometry. EFIS_Right is a copy of
the EFIS_Left schematic (the same circuit); keep the two in step by copying, not by
editing both.

```
kicad-cli sch export netlist --format kicadsexpr -o efis_l.net EFIS_Left/EFIS_Left.kicad_sch
cp "3D Files/EFIS_L.FCStd" copy_l.FCStd        # never open the user's file
FCSTD=copy_l.FCStd FCJSON=efis_l_geo.json freecadcmd tools/pcbgen/efis_export.py
cd tools/pcbgen && KPY efis_pcb.py efis_l.net efis_l_geo.json ../../EFIS_Left/EFIS_Left.kicad_pcb && cd ../..
KPY tools/pcbgen/keepouts.py EFIS_Left/EFIS_Left.kicad_pcb efis_l_geo.json
KEEP=U FENCE=efis_l_geo.json sh tools/pcbgen/route_board.sh EFIS_Left/EFIS_Left.kicad_pcb work
KPY tools/pcbgen/finish_board.py EFIS_Left/EFIS_Left.kicad_pcb work/drc.json
KPY tools/pcbgen/silk_values.py EFIS_Left/EFIS_Left.kicad_pcb
KCLI pcb drc --format json --schematic-parity --refill-zones --save-board -o drc.json EFIS_Left/EFIS_Left.kicad_pcb
KCLI pcb export step --force --drill-origin -o EFIS_Left/EFIS_Left.step EFIS_Left/EFIS_Left.kicad_pcb
```
The same with `EFIS_Right`, `EFIS_R.FCStd` and `efis_r_geo.json`. Freerouting does
not give the same result twice, so a rerun means a new check; once a board is
edited by hand, the `.kicad_pcb` is the source. The drill origin is
the panel origin: the STEP links at (0, 0, −14.6) in `EFIS_L/R.FCStd`, no rotation.

| Script | Does |
|---|---|
| `efis_export.py` | FreeCADCmd: the board outline (Diffuser2), Korry cavities, glass pocket, legends, bosses, BARO, Hall channel, rotary and lever holes of one EFIS panel |
| `finish_board.py` | After `route_board.sh`: removes dangling vias and stubs, and gives each GND SMD pad left in a cut-off pour fragment a short track (`astar_route.py`). Pads it cannot reach, and THT pads, are listed for the interactive router |
| `gnd_islands.py` | Joins what is still cut off from GND (pour islands, and `REF.PAD` named on the command line, THT too) with tracks and vias found over both layers; every step keeps the board rules. `w=0.15 via=0.5` for tight spots |
| `pair_route.py` | One leg of a USB pair routed beside its mate: `board FROM.PAD TO.PAD MATE_NET [w clr]`. Grid search over both layers (0.6/0.3 vias), cheaper at pair spacing from the mate, so the leg runs beside it. The grid is aligned on the TO pad, so put the 0.5 mm pitch QFP pin last. Env `VIA_COST` (3; 8 kept the hub's upstream D+ to one via), `HUG_K` (4). Rip the old leg first. Hub upstream pair, 2026-11-16 |
| `meander.py` | Length on one straight segment: `board NET X1,Y1 X2,Y2 EXTRA [side ±1] [amp] [pitch]`, rectangular trombone bumps, every track checked against the other nets at clearance + 0.005 before saving. `MAXFIT=1` only prints how much each side can take. Count 1.6 mm per via when matching |
| `efis_silk.py` | EFIS section boards, after routing: turns the RP2040-Zero pin names on the back so they grow away from their pads, and moves every reference or value DRC finds on a pad, on other silk or near the edge to the first free place round its part (a KORRY switch: above its value). Rerunnable; run it twice if a value only frees up once another has moved |
| `efis_move_u7.py` | Moves the hPa/inHg Hall switch U7 (and its C8) of a routed EFIS board to r 12, 100° from the BARO shaft, under the ring magnet: cuts the old tracks, routes +3V3 and BARO_UNIT again with `astar_route.py`, and joins the router's ends onto real anchors. Then `efis_silk.py` and the DRC (2026-11-09) |
| `print_1to1.py OUT_DIR` | 1:1 PDFs of every board, front and back (mirrored), on A4 with a 50 mm bar to check the printer scale: lay the real parts on the paper before ordering. The boards are not touched |
| `efis_pcb.py` | Places a whole EFIS board: the panel-fixed parts, the Zero, the backlight under the legends (strings of 3), then the logic on the back. Tall back parts stay above Y −10 and out of the back board's USB-A plug |

## USB-C plug slot in the section boards, 2026-11-15

The Zero is soldered flat on the back of the section board, its USB-C centre 2.34 mm
off the board. A 90-degree plug head is 6.5-7.8 mm thick, so half of it sits where the
board is: every section board (EFIS_Left, EFIS_Right, FCU) has a 13 mm wide slot past
the receptacle mouth (module centre + 12.75 to + 22.95 along the USB axis, R1 corners)
that the plug head goes through. The receptacle overhangs into it by 0.6 mm, as designed.

```
KPY tools/pcbgen/usb_slot.py BOARD --dry                 # what is in the way, nothing written
KPY tools/pcbgen/usb_slot.py BOARD [LED ...]              # slot + USB_SLOT rule area; moves panel LEDs in the way
KPY tools/pcbgen/strip_routing.py BOARD                   # all tracks, vias and pours off (rule areas stay)
KPY tools/pcbgen/clear_part.py BOARD REF ...              # any other part in the way (FCU: R109)
KEEP=U FENCE=geo.json|fcu sh tools/pcbgen/route_board.sh BOARD work
KPY tools/pcbgen/rule_area_vias.py BOARD
KCLI pcb drc ... ; KPY tools/pcbgen/finish_board.py BOARD work/drc.json
KPY tools/pcbgen/efis_silk.py BOARD                       # EFIS; FCU: silk_values.py
KPY tools/pcbgen/slot_silk.py BOARD [REF:TEXT ...]
```

| Script | Does |
|---|---|
| `usb_slot.py` | Draws the slot on Edge.Cuts beyond U1's USB-C (direction from its "USB-C" Fab text) and a no-track, no-via rule area 0.3 mm round it. A panel LED in the way moves to the nearest spot that keeps the `efis_pcb.py` light rules; tracks cut by the slot and the dangling ends left behind go. `--dry` only lists the courtyards in the way |
| `strip_routing.py` | Removes every track, via and copper pour, keeping rule areas, before a full reroute |
| `clear_part.py` | Moves any part (either side) to the nearest spot within 15 mm: courtyard 1 mm from the others of its side, 0.5 mm from holes, 1 mm from Edge.Cuts. For an unrouted board |
| `rule_area_vias.py` | Removes GND vias inside no-via rule areas: `stitch.py` and `fence.py` do not look at rule areas |
| `slot_silk.py` | Moves silkscreen text that is in or near the slot (KiCad's DRC does not report text wholly inside a cut-out) to the nearest free place by its own part |
| `join_islands.py` | A grid router between the islands the DRC lists as unconnected. Tried for a local repair after the slot; the tracks were long and ugly, so the boards were rerouted whole instead. Kept for small repairs |

| `clear_part.py` | (see above) also `--radius MM` and `--avoid sec.json`: lead tails kept out of a printed part's footprint. It does not look at the case: check the moved part in 3D |
| `tail_pads.py` | Plated pads of every back-mounted part on the three section boards, panel coordinates, JSON: `oled_spacers.py` recesses the spacers over them, the clearance checks find the power header J6 / J10 with it |
| `edge_strips.py` | Rule-area strips along every board outline line for Freerouting (it ignores the copper-to-edge rule); `--remove` after the import |
| `slot_corridor.py` | FCU: centres the track in the 1.62 mm corridor between the slot and the Zero window |
| `fcu_route.sh` | The FCU route after the slot: `sh tools/pcbgen/fcu_route.sh unrouted.kicad_pcb out.kicad_pcb workdir` (edge strips, GND kept on U and J pins, DSN clearance 0.25, Freerouting, grid route of what it leaves open, fence, pours, corridor, neck-downs widened to 0.15, GND pads and islands, silk, DRC) |

Fixed on 2026-11-15: `finish_board.py` and `gnd_islands.py` routed GND at 0.2 clearance (GND is in
the power class, 0.25); `astar_route.py` takes an optional via size (`... W CLR VIA DRILL`) and
`ASTAR_WIN` (search half-size, default 25 mm; the other end may be farther); `join_islands.py`
takes `EDGE_CLR` (FCU 0.5). A DSN exported from a routed board and given back to Freerouting
comes back far worse (114 open after 37 min): reroute from the unrouted board instead.

### 3D clearance checks: record, dry run, mesh (2026-11-15)

`tools/freecad/efis_clearance.py` (EFIS) and `tools/freecad/fcu_usb_check.py` (FCU) share
`tools/freecad/clearance_lib.py`:
* **dry run first:** `DRY=1` loads everything, lists every item (source, solids, bounding
  box), flags two items with the same bounding box (a part loaded twice: the hub was, once)
  and the number of pairs, then stops in about a minute. Read it before the long run;
* **record:** every pair of solids measured is written to
  `tools/freecad/clearance_cache/<unit>.json` with a fingerprint of both solids; a later run
  takes unchanged pairs from it and measures only what moved. Committed, so it outlives the
  session. First full run about 10–15 min per unit, then a few minutes;
* **mesh distance** for large engraved bodies (panel, case): exact distToShape on them took
  hours per pair; the mesh (0.02 mm) is within about 0.01 mm, overlaps still exact;
* both need `TAILS=<tail_pads.py json>` (the power header plug) and, for the FCU,
  `SECTION=FCU/FCU.step` and `HUB_FP=<footprint_rects.py json of Hub_Power.kicad_pcb>`
  (the hub is split by footprint, with the master rocker, J7/J8 and SATA plugs added). Export the STEP from the project folder, never from a copy
  elsewhere: the 3D models are found by relative paths and are silently left out;
* `import_steps.py` (GUI) puts the STEPs into `EFIS_L_PCB`, `EFIS_R_PCB`, `FCU_PCB.FCStd`:
  `REIMPORT=1 ONLY=FCU_PCB`, keeping the user's colours (keep_gui).

`dsn_drop_net.py` takes several KEEP prefixes, comma separated (`KEEP=U,C2-`: the
Zero's GND pins and C2's GND pad stay in the DSN for the router).
The whole unit is checked after: `efis_clearance.py` with `SECTION=` the new STEP (it
carries the plug envelope) and, for the FCU, `tools/freecad/fcu_usb_check.py`.

## Full FCU board procedure

This is how `FCU/FCU.kicad_pcb` was made (2026-10-22) and re-made
(2026-10-28). `KPY` is `"C:/Program Files/KiCad/10.0/bin/python.exe"`,
`KCLI` is `kicad-cli.exe` next to it, and `FR` is the Freerouting jar of the
KiCad plugin:
`C:/Users/sfine/Documents/KiCad/10.0/3rdparty/plugins/app_freerouting_kicad-plugin/jar/freerouting-*.jar` (the plugin updates it: 2.4.1 in Oct 2026, 2.5.0 in Nov)
(Java is installed).

| Script | Does |
|---|---|
| `fcu_backlight.py` | Re-places only the panel backlight on the existing board (after a string change in the schematic). Strips routing and pours, keeps every other part and its silkscreen |
| `keepouts.py` | Rule areas for the router: front copper off the Korry walls, 0.7 mm round shaft holes and the Zero window. A second argument (an EFIS geo.json) takes the Korry cavities from it |
| `ses_import.py` | Imports a Freerouting `.ses` into the board |
| `astar_route.py` | Routes one leftover pad by a clearance-aware grid search: `board ref pad width clearance` |
| `fence.py` | GND vias every 1.5 mm along the Korry case walls (light barrier), after routing. Takes a geo.json as `keepouts.py` |
| `pour.py` | GND pours on both layers, after the fence |
| `hub_pcb.py` | Places the hub board (Hub_Power) in the FCU case: tall THT in the centre between the HDG and ALT stacks, low parts and the SATA sockets in the wings under the stacks. Route it with the same steps (no keepouts, no fence) |
| `route_board.sh` | Routes a placed board in one go: DSN, GND thinned out (`dsn_drop_net.py`), Freerouting, SES import, stitching vias, GND pours, short tracks for boxed-in GND pads, DRC. `KEEP=U5 sh tools/pcbgen/route_board.sh Hub_Power/Hub_Power.kicad_pcb` |
| `dsn_drop_net.py` | Removes GND from the DSN except the pins of the parts given (default U): Freerouting 2.5.0 cannot finish a board with GND on dozens of pads |
| `stitch.py` | GND stitching vias on a grid, plus one via in every GND island that has no via or THT pad |
| `edge_keepout.py` | Rule areas along the board edge for the router (not needed with `route_board.sh`) |
| `mk_sata_fp.py` | Writes the SATA 7-pin male straight footprint into GSV2 from the Assmann A-SATA/7-M-BO drawing |
| `mk_envelopes.py` | FreeCAD (`FreeCADCmd`): envelope STEPs (real outer size, no detail) for parts with no published model: JST VH vertical, Molex 105057 USB-A, 7050 crystal, MF-RHT070, SATA |
| `gsv2_fp_models.py` | Copies KiCad footprints into GSV2 with a model that exists (fitted STEPs or the envelopes above) |
| `efis_back_pcb.py` | Places an EFIS back board (`L` or `R`, from `efis_back_layout.py`): same mounting as the hub, rear connectors flush with the wall, SATA underneath, nothing under the unit's BARO stack, a free strip under the board for the cable rib |
| `footprint_rects.py` | Courtyard, Fab box, pads and side of every footprint, as JSON: `efis_clearance.py` names the board STEP's solids with it |
| `mk_bent_fuse_fp.py` | GSV2 footprints for PTC fuses soldered upright and bent over 50° (MF-RHT050, the round MF-RHT200): the bent body's area in courtyard, Fab and silkscreen (the outline shows which way to bend), bent envelope model. Used under the hub, where the floor is 12.4 mm away |
| `relink_gsv2.py` | Points a placed board's footprints at their GSV2 copies and their models, without touching pads or routing |
| `silk_values.py` | Every value on the silkscreen of its side, outside the body, clear of pads, holes and other silk; LEDs show their colour (G, WW). Run after placement, before the DRC |

1. **Netlist:** `KCLI sch export netlist --format kicadsexpr -o fcu.net FCU/FCU.kicad_sch`.
2. **Geometry:** copy `3D Files/FCU.FCStd`, then
   `FCSTD=copy.FCStd FCJSON=fcu_geo.json freecadcmd tools/pcbgen/fc_export.py`.
3. **Placement,** run from `tools/pcbgen`:
   * new board: `KPY fcu_pcb.py fcu.net fcu_geo.json ../../FCU/FCU.kicad_pcb`, then `KPY keepouts.py ../../FCU/FCU.kicad_pcb`;
   * backlight only: `KPY fcu_backlight.py fcu.net fcu_geo.json ../../FCU/FCU.kicad_pcb`. The rule areas are already on the board.
4. **DSN:** `KPY -c "import pcbnew; b=pcbnew.LoadBoard('FCU/FCU.kicad_pcb'); print(pcbnew.ExportSpecctraDSN(b, 'FCU.dsn'))"`.
   Always export from an **unrouted** board. A DSN from a partly routed
   board loses the existing connectivity, and Freerouting gets worse each
   pass.
5. **Route:** `java -jar FR --gui.enabled=false -de FCU.dsn -do FCU.ses -mp 30 > fr.log`.
   It takes about 9 minutes. List what it left with
   `grep "unrouted connection" fr.log`.
6. **Import:** `KPY ses_import.py FCU/FCU.kicad_pcb FCU.ses`.
7. **Leftovers:** one or two pads usually stay boxed in (U5 pin 24 was one). `gnd_islands.py` joins GND
   islands and named GND pads (`REF.PAD`) to the main pour with a grid search over both layers;
   `w=0.15 via=0.5` squeezes it between tracks.
   Try `astar_route.py`. If it finds no path, the user routes them in KiCad
   with the interactive router (shove).
8. **Light barrier and pours:** `KPY fence.py FCU/FCU.kicad_pcb`, then `KPY pour.py FCU/FCU.kicad_pcb`.
9. **Values on the silkscreen:** `KPY silk_values.py FCU/FCU.kicad_pcb`. The user solders from the silkscreen.
10. **Check:** `KCLI pcb drc --format json --schematic-parity --refill-zones --save-board -o drc.json FCU/FCU.kicad_pcb`.
   The target is 0 violations, 0 unconnected and 0 parity issues;
   silkscreen warnings are cleaned up by hand.
11. **STEP:** `KCLI pcb export step --force -o FCU/FCU.step FCU/FCU.kicad_pcb`.
    The small boards use the drill origin, and a copy goes to `3D Files/` for the
    FreeCAD assembly:
    `KCLI pcb export step --force --drill-origin -o PushPull_Encoder/PushPull_Encoder.step PushPull_Encoder/PushPull_Encoder.kicad_pcb`
    (the same for PushPull_Buttons), and
    `KCLI pcb export step --drill-origin --subst-models -f -o "3D Files/OLED_Carrier.step" OLED_Carrier/OLED_Carrier.kicad_pcb`
    (the same for `OLED_Carrier_1`).

Net classes and rules are in `FCU/FCU.kicad_pro`:
* Default track 0.25, clearance 0.2, via 0.6/0.3.
* Power class (+12V_SEC, BL_RET, +5V_LED, ANN_RAIL, +3V3, +3V8, GND): track 0.5, clearance 0.25, via 0.8/0.4.
* Minimum track 0.15.
