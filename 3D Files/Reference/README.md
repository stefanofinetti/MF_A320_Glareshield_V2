# Reference images

Front views of the glareshield, for use as scaled guides in FreeCAD.

## A320 renders (FlyByWire)

| File | Content |
|---|---|
| `EFIS-Left.jpg` | Captain EFIS control panel, A320 labels |
| `FCU.jpg` | FCU, A320 labels; the display is two windows split at the centre, as V2's two OLED strips |
| `EFIS-Right-rebuilt.jpg` | First officer EFIS rebuilt from `EFIS-Left.jpg`: every block (buttons, selectors, levers, QNH, baro, LS/FD) copied **unmirrored** to its mirrored position. The ADF/VOR levers keep 1 on the left and 2 on the right. Checked against the A340 photo: ARPT…CSTR, RANGE left of MODE, QNH and baro on the right, LS then FD. Faint seams around the pasted blocks are an artefact, not panel detail |

Source: the FlyByWire A32NX documentation
([EFIS control](https://docs.flybywiresim.com/pilots-corner/a32nx/a32nx-briefing/flight-deck/glareshield/efis_control/),
[FCU](https://docs.flybywiresim.com/pilots-corner/a32nx/a32nx-briefing/flight-deck/glareshield/fcu/)).
These are renders of the A32NX, which FlyByWire publishes under
[GPL-3.0](https://github.com/flybywiresim/aircraft), the same licence as
this project. The `flybywiresim/docs` repository does not state a licence
of its own.

They are orthographic and use A320 labels, but are low resolution:
676 and 1120 px wide.

## A340 photo (Wikimedia Commons)

| File | Content |
|---|---|
| `A340_EFIS_Left.jpg` | Captain EFIS control panel |
| `A340_FCU.jpg` | Flight control unit |
| `A340_EFIS_Right.jpg` | First officer EFIS control panel, the mirror image of the left one |

## Source and licence

Cropped from [*A340 FCU*](https://commons.wikimedia.org/wiki/File:A340_FCU.jpg)
by **Kiko Alario Salom** (Wikimedia Commons, 2013), licensed
[CC BY 2.0](https://creativecommons.org/licenses/by/2.0/).

Changes: the original 5616 × 3744 photo was cut into the three panels.
Nothing else was edited: no perspective correction, no colour changes.

## Using them in FreeCAD

* The photo is almost head-on but not perfectly so. The outer panels are
  slightly foreshortened compared with the FCU, so scale **each image on
  its own**, using two points on the same panel: its left and right
  edges, or two screws.
* It is an **A340**, not an A320. The geometry and the A320 controls match,
  except for the labels:
  * the FCU has an **ALT** push button where the A320 has **EXPED**;
  * the EFIS mode selector includes an **ENG** position.

  Take positions and proportions from the photo, and labels from the
  A320.
* The FCU display is one continuous LCD strip on the real unit. V2 replaces
  it with two strips of three OLEDs either side of the centre bar (see
  `docs/architecture.md`).
