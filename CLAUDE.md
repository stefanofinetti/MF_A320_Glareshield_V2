# MF_A320_Glareshield_V2 — rules that are never skipped

## LANGUAGE: talk to the user in ITALIAN, always

**Every message to the user is written in Italian**: replies, status updates while work runs,
questions (AskUserQuestion included), the wrap-up recap. No exceptions, also after a context
compaction, when the summary and the files are in English. Only what is written to disk is in
English: docs, code, comments, commit messages (2026-11-15: a whole session of replies went
out in English).

## RULE 1: ALWAYS CHECK THE CLEARANCES OF THE WHOLE, COMPLETE UNIT

**Always check the clearances of the complete unit, with EVERYTHING in it: PCBs, case, front
panel, components, hardware, parts. Everything, with nothing left out.** No change to any part,
no printed part, no board placement is finished until the whole assembled unit has been checked
for interference. A part that is not modelled yet gets a box of its real size first. This rule
comes before every other.

## FIXED: the SATA cable stays where it is (the user, 2026-11-14)

Both EFIS cases are printed and the 181 mm SATA cables fit. **Never move them.** EFIS L J1 at
X −17.5, EFIS R J1 at X +13.5, Z −52; the plug pockets and channels in `Case_EFIS_L/R` and
`Case_FCU` stay as they are (stops 181.8 mm apart on both joints). Every fix (back board,
rocker, BARO clearance) works around this. The only exception is a problem found in the FCU itself.

## Before saying any printed part is ready to print

Every case, panel or bracket is checked against the **whole assembly**, never against the
board STEPs alone. A failed print wastes the user's PLA (2026-11-14: both EFIS cases, about
250 g, printed without this check).

1. Load the assembly files: `3D Files/EFIS_L.FCStd`, `3D Files/EFIS_R.FCStd`, `3D Files/FCU.FCStd`.
   Use every link and body in them (BARO stack, push/pull PCBs, pillars, Korries, OLED
   carrier, screws), with `Part.getShape(obj)` for the placed shape.
2. Add what the assembly does not hold yet: the case (`Case_*.FCStd`), the back board or hub
   STEP at its case position, and the panel-mount parts in the walls. The KCD1 rocker body is
   18.76 × 12.89 mm, 20 mm deep from the wall's outer face, plus about 10 mm for the wires.
   Add the DC jack and USB-B bodies and the SATA plugs too.
3. Measure every pair with `distToShape` and list the clearances in mm. For an EFIS unit
   `tools/freecad/efis_clearance.py` does steps 1-3 (see `tools/pcbgen/README.md`); check
   any 0 it reports, OCC can return 0 with a point far off the shape. Any overlap, or less
   than about 1 mm, is fixed before the user is told to print.
4. Cables between units: the distance between the two pocket stops equals the cable length
   plus clearance, the same on every joint, and is given as dimensions on the objects.

Never write "pronto da stampare" without that clearance table, with numbers.

## Standing conventions

* Reply to the user in Italian (see the top of this file); code, commits and docs in English.
* Orders are DigiKey only: `BOM_Glareshield_V2_DigiKey.csv` is the complete order list.
* Ask before writing `.FCStd` files. FreeCAD GUI runs pop a Save As: say "ORA PREMO" and wait.
* Never commit STL/3MF, `.bak`/`.FCBak`, `efis_panel_report.txt`, `Print_1to1/` or the
  `fabrication-toolkit-options.json` files.
