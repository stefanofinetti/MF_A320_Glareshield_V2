# Reference photos

Front views of a real glareshield, for use as scaled guides in FreeCAD.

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
