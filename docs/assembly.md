# FCU assembly

A living document. Steps are added while the parts are designed, and each one
is checked when the unit is actually built. Unchecked steps are the plan,
not experience. Coordinates are panel coordinates: origin at the panel
centre, Y up, Z = 0 on the panel face, the back towards −Z (see
`architecture.md`, *Panel stack-up*).

## Parts that are not printed or on the BOMs

| Part | For | Notes |
|---|---|---|
| Steel ball Ø2 mm | ring detents: ALT 100/1000 and the BARO hPa/inHg of each EFIS, 3 in all | bearing ball |
| Compression spring, 0.2 mm wire, Ø2 OD, 5 mm free length | the 3 ring detents | works compressed to 3.0 mm on the rotor face and 3.5 mm in a seat. Chosen: Amazon GUNGY 0.2 × 2 × 5, ZH-UF2-5 (0.66 N at its 2.25 mm limit); the stiffer ZH-UL2-5 would reach its 2 mm limit in the pocket |
| Neodymium disc magnet Ø2 × 1 mm, N52 | the ALT and the 2 BARO ring rotors, 3 in all | polarity does not matter: the DRV5033 is omnipolar |
| 2.54 mm single-row pin header, 4 × 6 pins | section board ↔ OLED carriers | long pins left untrimmed, see step 4 |
| USB-C cable with a 90° plug | Zero ↔ hub | the plug zone on the back is 16 × 14 mm |
| Cyanoacrylate glue, a little grease | rotor, ball | |
| Wire AWG 20, PVC, insulation Ø1.7 mm or more | every JST VH harness (hub J7 ↔ FCU J10, EFIS back J3 ↔ section J6) and the rocker wires (hub J8, EFIS back J6) | the VH crimp terminal (SVH-21T-P1.1) takes AWG 22–18 and an insulation Ø1.7–3.0 mm: the insulation grip does not hold a thin AWG 22. The user's AWG 20 measures Ø1.79–1.80 (2026-12-07). Strip about 2.5 mm; pull-test every crimp before it goes in the housing |

## Screws, inserts and hardware (all three units)

Counts for the whole glareshield: FCU, EFIS L and EFIS R. Sources in
`architecture.md`: *Bosses, inserts and hardware*, *Panel to case*, *Joining
the units*, *EFIS cases*.

**Screws**

| Screw | Where | FCU | EFIS L | EFIS R | Total |
|---|---|---|---|---|---|
| M2.5 × 5 pan head | section board to the panel bosses, into inserts | 6 (H1–H6) | 5 | 5 | **16** |
| M2.5 × 8 pan head, or better 2.5 × 8 thread-forming for plastics (PT / Delta PT, WN 1412) | hub / EFIS back board to the case; Ø2.2 × 8 pilot, no insert | 4 | 4 | 4 | **12** |
| M3 × 16 cylinder head (head about Ø5.5 × 3) | panel to case, from the face, in the Ø6 × 3.1 counterbore | 4 | 4 ¹ | 4 ¹ | **12** |
| M3 × 8 countersunk, DIN 7991 | joint plates, 2 per plate | 8 for the 4 plates of both joints | | | **8** |
| M3 grub screw, × 8 ² | SPD, HDG, V/S knobs, on the D flat | 3 | — | — | **3** |
| M3 × 3 grub screw | MODE and RANGE knobs, on the rotary shaft; cuts its own thread in the PLA, no insert | — | 2 | 2 | **4** |

**Heat-set inserts**

| Insert | Where | FCU | EFIS L | EFIS R | Total |
|---|---|---|---|---|---|
| M2.5, Ø3.5 × 3.0 (hole Ø3.35 × 6) | section board bosses + stack pillar bosses | 6 + 16 = 22 | 5 + 4 = 9 | 5 + 4 = 9 | **40** |
| M3, OD 4.2 × 3.0 (hole Ø4.0 × 5) | FCU panel, top corners | 2 | — | — | **2** |
| M3, OD 4.6 × 5.7 (hole Ø4.2 × 7) | FCU panel, bottom corners; all four EFIS panel corners | 2 | 4 | 4 | **10** |
| M3, OD 4.2 × 3.0 (hole Ø4.0 × 6) | joint plate seats, put in from outside through the recess | 4 | 2 | 2 | **8** |

**Pillars and joints**

| Part | Where | Total |
|---|---|---|
| M2.5 threaded rod, cut to 50–52 mm (51 in the model) | 4 per stack: 4 FCU stacks + the BARO of each EFIS = 6 stacks | **24** |
| M2.5 nut + washer | at the back of each pillar | **24 + 24** |
| M2.5 × 3 grub screw (set screw) | BARO end-stop pin, only on EFIS panels printed before 2026-11-20 (step 5b): later panels have it printed | 0–2 |
| Printed spacers Ø6, bore Ø2.8, 27.2 and 13.0 mm | one of each per pillar | 24 + 24 |
| Steel dowel Ø4 × 10 | 2 per FCU–EFIS joint | **4** |
| Joint plate (`Joint_Plate.FCStd`, printed or steel mending plate) | back and bottom of each joint | **4** |

1. Not stated in `architecture.md`: taken from the FCU, since the EFIS panels have
   the same skirt and Ø6 × 3.1 counterbore and take the FCU's bottom insert (Ø4.2 × 7). Try
   one in the first corner before buying.
2. Length not drawn: from the base surface (r 11.5) to the D flat (2.6 from the
   axis) is 8.9 mm, so an M3 × 8 sits about 0.9 mm below the surface. The ALT and
   BARO knobs have no grub screw: they are glued.

## 1. Printing

**Nozzles:** 0.2 for the panels (FCU and both EFIS) and the Korry caps,
which carry the legends; 0.4 for everything else.

- [ ] **Panel:** one piece, face down on the bed, turned 45° on the
  front-right to back-left diagonal. It needs 248 × 248 of the 256 × 256 bed.
  Multicolour: navy face, white legend caps, clear diffuser, black Korry
  cases. **0.2 nozzle**, for the legends. It takes about two days.
  - Plate: Biqu CryoGrip Glacier, no glue, no brim. **Run the bed
    levelling first:** without it the corner by the door glass sat low,
    and the small legend outlines and the brim there did not stick
    (2026-10-26).
  - **Bottom shell thickness 2 mm**, so the navy face is solid. A 2 mm
    solid navy test piece let no light through from a green LED pressed
    against it.
  - First layer line width 0.25 (the profile default), not 0.22.
  - Print the FCU case first, in the same position, to check the fit.
  - Edges: R0.8 on the four vertical corners, then a 0.5 mm 45° chamfer
    round the face. The chamfer is on the bed side, and a fillet there
    would sag on the first layers. The FCU case has the same R0.8 corners,
    so panel and case stay flush; its back edge stays sharp.
- [ ] **ALT ring:** upside down, with the top of the knurls on the bed. A
  small support goes under the pointer only. That face looks at the panel,
  so it is never seen.
- [ ] **ALT rotor:** clear PLA, flat on the bed. Clear, so it does not
  shadow the white ring around the ALT knob. Reprint it if its seats are round notches
  or symmetric V grooves: since 2026-11-19 each seat has a 45° ramp towards the
  other position and a steep wall on the far side (see `architecture.md`, *Detent seats*).
- [ ] **Korry caps** (`Korry.FCStd`): black cap plus clear lens, lens down on
  the bed, 0.2 nozzle. Small: 3 for the FCU and 7 for each EFIS. Large: 3, all on the
  FCU.
- [ ] **Round buttons** (`Button.FCStd`, 3 for SPD/MACH, HDG/TRK and METRIC
  ALT): one multicolour piece, the clear base on the bed and the black top
  above it. The Ø9 recess underneath bridges without support.
- [ ] **Knobs:** the lower pieces of SPD, V/S and ALT and the one-piece HDG,
  base down on the bed. 0.4 nozzle.
- [ ] **EFIS BARO** (`BARO_KNOB.FCStd`, two of each, 0.4 nozzle):
  - ring: the ALT ring (`ALT_KNOB_EXT-Ring.stl`), printed as the ALT one;
  - rotor `BARO_KNOB-Rotor.stl`: clear PLA, flat on the bed. Its seats and
    magnet pocket are placed for the BARO ring, so it is not the ALT rotor.
    Reprint the ones with round notches or symmetric V grooves (asymmetric seats since 2026-11-19);
    the rotor with the arc slot for the end-stop pin (2026-11-19) replaces all earlier ones;
    rotors printed before 2026-11-20 (ALT too) have a magnet pocket too small for the Ø2 magnet;
  - drill jig `BARO_PIN_JIG.stl`, only for EFIS panels printed before 2026-11-20 (one, used
    on both EFIS): any PLA, the plate on the bed;
  - knob: lower piece `BARO_KNOB-MainBody.stl` as the ALT one, and cap
    `BARO_KNOB-Head.stl` upside down as the other caps. "PULL" over "STD" is
    engraved 0.4 mm into the top: paint the floor of the letters white in Bambu
    Studio.
- [ ] **EFIS MODE and RANGE knobs** (`MODE_RANGE_KNOB.FCStd`, the Overhead V3 ADIRS knob; one
  design for both, two per EFIS, four in all):
  - [x] EFIS R: two, printed and fitted (2026-12-16);
  - [ ] EFIS L: two;
  - knob `MODE_RANGE_KNOB-ADIRS_Knob_grey.stl`: grey, base down, 0.4 nozzle;
  - index insert, one per knob, in three colour bands: load `MODE_RANGE_KNOB-ADIRS_IndexBlackL_black.stl`,
    `…IndexWhite_white.stl` and `…IndexBlackR_black.stl` together in Bambu Studio as one object
    with three parts. It lies on its side, so the bands are layers (0.6 black, 1.2 white,
    0.6 black: two filament changes). Glue it in the 2.5 slot of the knob.
- [ ] **Knob caps:** upside down, with the top on the bed, so the top comes
  out smooth and the glue hole needs no support. SPD and V/S use the same
  cap (`SPD_KNOB.FCStd`, body *Head*), so print it twice.
- [ ] **Orange acrylics:** two pieces, in the 2 mm step behind the first
  millimetre of navy, in front of the OLEDs.

## 2. Panel preparation

- [ ] Heat-set M2.5 inserts (Ø3.5 × 3) in the six panel bosses: (±122.5, −38),
  (±122.5, 31) and (±20, −38).
- [ ] Heat-set M2.5 inserts in the 16 stack bosses, a 25 × 25 mm square
  around each shaft. Steady each boss while pressing, because it is tall
  and thin.

## 3. Main PCB (FCU section board)

- [ ] SMD parts first. The panel side carries only LEDs, the Hall switch
  U7 and the Korry LEDs. The back carries everything else.
- [ ] **RP2040-Zero:** castellated, soldered flat on the back, with its USB-C
  pointing left (seen from the front). Nothing may sit in the plug zone
  next to it.
- [ ] THT parts after that: Korry and button switches, the PULL G-Switches
  on the back, the headers.
- [ ] **ALT only: trim the pins of the two PULL G-Switches** flush on the
  panel side, no more than 2 mm proud of the board. Untrimmed, they reach
  Z −9.9, and the ALT ring rotor turns just above them, down to −10.5. The
  other three stacks have no rotor over them.
- [ ] **OLED carrier headers J15–J18:** a standard 1×6 header, plastic body
  on the **panel side**, short pins through the board, soldered on the
  back. Do not trim the long pins yet.

## 4. OLED strips (two carriers)

The carrier sits behind the glasses, from Z −5.5 to −7.1, and the glasses rest
straight on its front. The section board is at −13.

- [ ] Solder the carrier parts on its back, the side that faces the
  section board.
- [ ] For each of the three glasses, fold the FPC round the bottom edge of
  the carrier and solder it to its pads on the back: contact 1 on the
  pad marked **1**, contact 30 on the pad marked **30**. For a softer bend, solder
  the contacts about 1 mm nearer the bottom edge than the pads, over a strip of
  Kapton just below the pads (there is ground under the solder mask there).
  Fold each glass **once**, without creasing the FPC: do not reuse a glass whose
  FPC has been folded and resoldered, its tracks crack at the bend.
- [ ] Check each glass before fitting the carrier, no power, diode test on the EFIS
  carrier J1, flat and again folded: red on 2, black on 3, 4 and 5, then red on 3,
  black on 6. All read 0.5-0.8 V; OL is an open track or joint, 0 a short.
- [ ] **Do not trim the long header pins.** A standard 2.54 header has 5.5 mm
  of pin over its 2.5 mm body: with the 5.9 mm spacer and the 1.6 mm carrier
  the pin comes **0.5 mm out of the carrier front**, so the solder wets the
  whole hole and the pin. (Until 2026-12-05 the spacer was 6.9 mm: the pins
  stopped 0.5 mm inside the holes and the joints pulled off by hand.)
- [ ] Slide the printed **OLED spacer** over the header pins, header body in its
  pocket, flat on the section board (`OLED_Spacers.FCStd`, 5.9 mm, it stays in).
- [ ] Fit the carrier over the pins, its back resting on the spacer, and **solder them from the carrier
  front**, the glass side, while the glasses still hang on their FPCs. Once
  the boards are stacked, the carrier back is buried in the 5.9 mm gap and
  cannot be reached. Before folding the glasses, power the board and run
  the OLED bench test (`tools/oled_test`): every glass must go white.
- [ ] Fold the glasses onto the carrier front, three side by side with no
  gaps. **Nothing goes between glass and carrier:** the FPC is just long
  enough to wrap round the carrier and lay the glass flat on it (found on
  the bench 2026-12-05; the 1.2 mm foam written here before did not fit).

## 5. ALT 100/1000 ring

Parts: ring with hub (`ALT_KNOB_EXT.FCStd`, *Ring*), rotor (*Rotor*), ball,
spring, magnet. The full design is in `architecture.md`, *FCU ALT 100/1000*.

- [ ] Glue the **magnet** into its pocket on the underside of the rotor
  (r 12, under the pointer).
- [ ] Panel face down. Put the **spring** in the ball pocket at
  (47.09, −21.3), then the **ball**, with a dab of **grease** so the spring
  does not push it out. The spring (5 mm) is longer than the pocket (4.5):
  the ball stands about 2.5 mm out until the rotor presses it in.
- [ ] Fit the **ring** from the front. Its tube goes through the Ø16 hole in
  the floor of the ALT recess.
- [ ] Turn the ring to **"100"**, then slide the **rotor** onto the flat of
  the tube from behind, with **seat A over the ball**: the seat catches
  the ball and centres it while the rotor pushes it into the pocket. The
  magnet is then over U7. The two **stop lobes** on the rotor rim go
  between the pillar bosses: on "100" one of them sits right against a
  lower boss.
- [ ] Push the rotor **fully home** and hold it there: the spring pushes it
  back, and until it is glued nothing else holds it. A rotor that sits back
  or tips lets the ball out of its pocket. Check it clicks at "100" and at
  "1000", 59° apart, and that a lobe stops it against a boss at each end,
  still holding it. If a stop comes before the click, file that lobe's flank. Then a drop of **cyanoacrylate** on
  the flat, with the rotor home.
- [ ] After the section board is fitted: check that GP input ALT_100_1000
  reads low at "100" and high at "1000".

## 5b. EFIS BARO end-stop pin (each EFIS, before its BARO ring)

The BARO ring has no boss to stop against, so a pin in the panel back runs in an arc slot
in the BARO rotor (`tools/freecad/baro_pin.py`).

**Panels printed from 2026-11-20 on:** the pin is printed on the diffuser back (Ø2.58 drawn,
about 2.5 printed, 1.5 high, at r 10.5 and 43° round the BARO axis).
- [ ] Clean the pin: no stringing or blob at its foot, round top; it must stand
  **1.4–1.6 mm** out of the back (caliper depth rod).
- [ ] Fit ball, spring, ring and rotor as in step 5, with the rotor's slot over the pin.
  Check the clicks at "hPa" and "inHg" and that the pin stops the ring at each end, still
  holding it. If the stop comes before the click, file the slot end.

**Panels printed before 2026-11-20** have no pin: drill one in, with the panel back bare
(board, ring, rotor and knob off).

- [ ] Panel face down. Put the **jig** (`BARO_PIN_JIG.stl`) on the back round the BARO hole:
  the big spigot in the Ø16 floor hole, the small peg in the ball pocket (spring and ball
  out). It sits flat on the back between the four pillar bosses.
- [ ] Tape a flag on a **Ø2.0 drill** 8.4 mm from its tip (6 mm of jig + 2.4 into the panel)
  and drill through the guide down to the flag, by hand or at low speed. Deeper than 3 mm
  breaks into the ring's seat.
- [ ] Jig off, chips out. The pin, either:
  - an **M2.5 × 3 grub screw** (an × 4 is too long: bottomed it stands 2.2 out, into the
    slot floor), hex key 1.25, **socket outwards** (it cuts its own thread), until it stands
    **1.4–1.6 mm** out: check with the caliper's depth rod. It does not reach the bottom.
    Then a drop of **cyanoacrylate** where it enters, only once the height is right;
  - or a piece of **Ø1.75 PLA filament** glued in, standing a little over 1 mm out (the
    user's EFIS, 2026-11-20: works). Thinner than the 2.5 pin, it lets the ring turn about
    2° further at each end (the stop comes about 1.2° past the seat centre): the click
    still holds it.
- [ ] Then the ring and rotor as above.

## 6. Section board into the panel

- [ ] Round buttons into their holes from behind, before the board. The holes
  are Ø13.5 inside the clear ring. The clear flange (Ø15.1) stops against
  the back of the diffuser at −8, so the light still reaches the ring. The
  6 × 6 tactile then holds each button against its stop.
- [ ] Korry caps into their cases first, from behind, head first. The wider
  body stops against the step at −3, and the head comes flush with the
  face. Once the board is on, they cannot be reached. The switch then
  holds each cap against its stop.
- [ ] Bring the board, with the OLED strips on it, onto the back of the
  panel:
  - the glasses go into the diffuser pocket;
  - the board rests on the Korry cases and the six bosses, at Z −13.
- [ ] Six M2.5 screws through H1–H6 into the panel bosses.
- [ ] The stack pillars go through H7–H22 into the stack bosses, which
  also clamps the board.

## 7. Push/pull stacks

The PUSH board front is at Z −41.8 and the encoder board front at −56.4
(`architecture.md`, *Stack heights*). Each stack has four pillars, at the
corners of the 25 × 25 square around the shaft.

Each pillar is an **M2.5 threaded rod**:
- screwed into the heat-set insert in the boss;
- **printed spacers** carry the compression, so the rod only works in
  tension and M2.5 is enough. M3 would need Ø6–7 bosses, and on the ALT
  those hit the ring rotor;
- a nut closes the pack at the back.

- [ ] Cut the rods to about **50–52 mm**: about 4 mm in the insert, up to
  the nut plus a couple of threads. Check the length on the first stack.
- [ ] Print the spacers: bore Ø2.8, **outside Ø6 max** (the G-Switch bodies
  come to 3.5 mm from the axis in x):
  - **27.2 mm**: from the section board back (−14.6) to the PUSH board
    front;
  - **13.0 mm**: from the PUSH board back (−43.4) to the encoder board
    front.
- [ ] **1 mm PTFE washer on every boss** (2026-12-08): the six board-screw bosses
  H1–H6 **and** the 16 pillar bosses, between the boss and the section board. On the
  bench the board needs 1 mm more than drawn, or the screws press the round buttons
  against the Korry cases; a pillar boss without its washer lets the stack's nuts pull
  the board forward again. With the board 1 mm back, cut the rods 1 mm longer (about 52)
  and print the stem 1 mm longer on the knob side (`STL Files/Shaft-MainShaftBody.stl`, Z −35 … +7).
- [ ] Rods into the inserts, through the section board holes H7–H22.
- [ ] The 27.2 mm spacers on, then the **PUSH board**, its G-Switches facing
  the section board.
- [ ] Before closing, put the **knob stem** in place **from behind**: tube
  through the section board and the panel (and on the ALT, through the
  ring's tube), with its disc between the PULL and PUSH pairs. Its D bore
  must line up with the flat of the encoder shaft when the encoder board
  goes on.
- [ ] After the stack is closed, fit the **knob** from the front onto the D
  pin, down to the shoulder.
  - **SPD, HDG, V/S:** lock it with the M3 grub screw in the base, at
    height +4.35. It goes through the D flat, so it presses on the flat
    of the pin.
  - **ALT: glue only.** The pin sits at +1 … +6, inside the 100/1000 ring,
    so a grub screw there could never be reached. This is permanent: the
    ALT knob and stem cannot come out of the panel again without breaking
    the knob. The encoder and PUSH boards can still come off at the back.
  - **Dry-fit and test** the whole ALT stack, push, pull and ring, before
    you glue.
- [ ] Caps of ALT, SPD and V/S: a separate print, glued onto the Ø6.5 spigot
  at the top of the neck (0.1 mm clearance).
- [ ] The 13 mm spacers, then the **encoder board**, washers and nuts. The
  first spacer also clamps the section board onto the bosses.
- [ ] Dupont cables: encoder board ENC header to the section board ENC
  header (x −5), PUSH board header to the PUSH header (x +5).
- [ ] Check the knob: 2 mm push and 2 mm pull, centred at rest by the
  G-Switch springs.

### Knobs

All four knobs are drawn around their own axis. Their links in `FCU.FCStd` sit
at (axis X, −7.5, 0) turned **90° about Z**, which lines up their D bore with
the stem pin. The stem links are turned 180°, so the pin flat faces −Y.

| Knob | Lower piece | Cap |
|---|---|---|
| SPD | base r11.5 from −2.5 to +3, neck r5.5 to +14, M3 grub | r8.5 from +14 to +21, 36 V teeth 0.5 deep, R1.25 edges, ring groove r5.5–6.75 0.75 deep on top |
| V/S | as SPD, neck to +18 | the SPD cap, 4 mm higher: +18 to +25 |
| HDG | one piece: base r11.5, 8 lobes flaring to +15 then straight to +21, rounded rim R1.2, triangle outline 0.4 deep on top, M3 grub | none |
| ALT | inside the ring, r10 from −0.5 to +8, neck r6 to +19, glued | r10 with 8 concave flutes 0.75 deep and R0.5 edges, from +19 to +26 |

The bores are the same on all four:
- **pin bore:** r3.6 from +1 to +6.5, with a D flat at 2.6;
- **cap spigot:** r3.25, length 3.5;
- **cap hole:** r3.35, length 3.6.

Checked in 3D: no knob touches the panel, the ALT ring or its rotor anywhere
over the ±2 mm push/pull travel.

## 8. Wiring

- [ ] J10: power from the hub (+12V_SEC, GND, +5V_LED, GND).
- [x] Master rocker (KCD1 DPDT, only the ON side used) to hub J8, four AWG 20 wires
  (wired and beeper-tested 2026-12-07). Seen from behind, 1 at the bottom: each
  column is a pole, the centre pin is its common, and with 1 pressed the centre
  pin closes to the **top** pin. The bottom row stays free.

  | Wire | J8 | Rocker pin |
  |---|---|---|
  | yellow `+12V_RAW` (jack, after D1) | 1 | left column, centre |
  | red `+12V` (switched, to F1–F3) | 2 | left column, top |
  | blue `OFF_X` | 3 | right column, top |
  | black GND | 4 | right column, centre |

  * The two commons are **never** joined: they carry +12 V and GND.
  * Test: on 1, yellow–red and blue–black beep; on 0, nothing beeps.
  * `OFF_X` is not optional: unwired, R14 holds it high and the TPS2115A keeps
    the hub's 5 V off, even from the PC USB. D2 (BAT43W) forces SEL high in OFF too;
    without it the hub still works on 1, but on 0 it can stay on from the PC USB.
  * Hub check: on 1 with 12 V, LED1 (`+12V`), LED2 (`+5V_LED`) and LED3 (`+5V`) light;
    with the USB-B to the PC a new "Generic USB Hub" appears (CY7C65632, VID 04B4).
    Without 12 V the hub runs from the PC VBUS (LED3 only).
- [ ] USB-C, 90° cable from the Zero straight back to the hub.

### EFIS source rocker (EFIS L and R, same wiring)

KCD1 DPDT ON-OFF-ON, legend **1 = LOCAL · 0 = OFF · 2 = FCU**, to the EFIS back
board J6 (JST VH 5-pin), five AWG 20 wires (both wired and beeper-tested
2026-12-07). Seen from behind, 1 at the bottom: with 1 pressed the centre pins
close to the **top** row, with 2 to the **bottom** row.

| Wire | J6 | Net | Rocker pin |
|---|---|---|---|
| yellow | 1 | `12V_LOC` (EFIS jack, after F and D2) | left column, top |
| green | 2 | `12V_FCU` (from the FCU over the SATA) | left column, bottom |
| red | 3 | `+12V_SEC` (feeds the EFIS) | left column, centre |
| blue | 4 | `RLY` (K1 coil) | right column, top |
| yellow | 5 | `12V_LOC` | right column, centre |
| — | — | free | right column, bottom |

* J6-1 and J6-5 are joined on the board: the two yellows can be swapped.
  No bridge on the rocker.
* LOCAL: 12 V from the EFIS jack and K1 pulled in, so the Zero's USB goes to
  the local USB-B. FCU: 12 V from the SATA, K1 at rest, the Zero's USB goes
  over the SATA to the hub (the FCU must be on).
* Test: on 1, yellow–red and yellow–blue beep; on 0, nothing; on 2, only
  green–red. On 1 with 12 V on the jack the back board's LEDs light.
* K1 check without a Zero: on 1 with 12 V, J2 (USB-A) pins 3/2 beep to J4
  (USB-B) pins 3/2; with K1 at rest they beep to the SATA J1-2 (D+) / J1-3 (D−).

## Open points

- Spring and ball force: tune on the first print.
- Knob fits (pin bore, cap spigot, grub): check them on the first prints.
- The case: not designed yet.
