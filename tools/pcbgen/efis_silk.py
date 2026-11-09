"""Silkscreen clean-up of the EFIS section boards (2026-11-06). Rerunnable.

    "C:/Program Files/KiCad/10.0/bin/python.exe" efis_silk.py EFIS_Left/EFIS_Left.kicad_pcb

* RP2040-Zero pin names: the module is on the back, so the mirrored names grew
  back over their pads. Their justification is turned round: they start at the
  pad end and grow outwards, as on the FCU board.
* Every reference or value DRC finds on a pad, on another silk item or too near the
  board edge is moved to the first free place round its part:
  - a KORRY switch: stacked above its value, left of the switch;
  - anything else: left, right, above or below its body.
  The other texts stay where they are.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import pcbnew

CLI = os.path.join(os.path.dirname(sys.executable), "kicad-cli.exe")

mm = pcbnew.FromMM
CLR = mm(0.15)          # silk to silk / pad
EDGE = mm(0.5)          # silk to board edge (and holes cut in it)
GAP = mm(0.3)           # text to its own body
b = pcbnew.LoadBoard(sys.argv[1])
fps = list(b.GetFootprints())


def grow(bb, d):
    bb = pcbnew.BOX2I(bb.GetOrigin(), bb.GetSize())
    bb.Inflate(d)
    return bb


def thin(bb):
    x0, y0, x1, y1 = bb.GetX(), bb.GetY(), bb.GetRight(), bb.GetBottom()
    return [pcbnew.BOX2I(pcbnew.VECTOR2I(a[0], a[1]), pcbnew.VECTOR2L(a[2] - a[0], a[3] - a[1]))
            for a in ((x0, y0, x1, y0), (x0, y1, x1, y1), (x0, y0, x0, y1), (x1, y0, x1, y1))]


def outline(g):
    """Boxes along a shape's outline, not its whole area."""
    if g.GetShape() == pcbnew.SHAPE_T_SEGMENT:
        return [g.GetBoundingBox()]
    if g.GetShape() == pcbnew.SHAPE_T_POLY:
        out = []
        ch = g.GetPolyShape().Outline(0)
        for i in range(ch.SegmentCount()):
            sg = ch.CSegment(i)
            out.append(pcbnew.BOX2I(pcbnew.VECTOR2I(min(sg.A.x, sg.B.x), min(sg.A.y, sg.B.y)),
                                    pcbnew.VECTOR2L(abs(sg.A.x - sg.B.x), abs(sg.A.y - sg.B.y))))
        return out
    return thin(g.GetBoundingBox())


def body(f):
    bb = None
    for g in f.GraphicalItems():
        if g.GetClass() == "PCB_TEXT" or g.GetLayerName() not in ("F.Fab", "B.Fab", "F.Silkscreen", "B.Silkscreen"):
            continue
        if bb is None:
            bb = g.GetBoundingBox()
        else:
            bb.Merge(g.GetBoundingBox())
    return bb or f.GetBoundingBox(False)


def obstacles(layer, me):
    """Boxes a text on `layer` must keep clear of: pads, other parts' silk, the edge."""
    cu = pcbnew.F_Cu if layer == pcbnew.F_SilkS else pcbnew.B_Cu
    own = me.GetParentFootprint().GetReference()     # SWIG wrappers: compare by name, not identity
    out = []
    for f in fps:
        for p in f.Pads():
            if p.IsOnLayer(cu):
                out.append(grow(p.GetBoundingBox(), CLR))
        mine = f.GetReference() == own
        texts = [f.Reference(), f.Value()]
        if mine:                         # never the text being moved itself
            texts = [f.Value()] if me.IsReference() else [f.Reference()]
        for g in texts + list(f.GraphicalItems()):
            if g.GetLayer() != layer or (mine and g.GetClass() == "PCB_SHAPE"):
                continue                 # its own outline is fine, its own texts are not
            if g.GetClass() in ("PCB_TEXT", "PCB_FIELD"):
                if g.IsVisible():
                    out.append(grow(g.GetBoundingBox(), CLR))
            elif g.GetClass() == "PCB_SHAPE":
                out += [grow(q, CLR) for q in outline(g)]
    for d in b.GetDrawings():
        if d.GetLayer() == pcbnew.Edge_Cuts:
            out += [grow(q, EDGE) for q in outline(d)]
        elif d.GetLayer() == layer and d.GetClass() == "PCB_TEXT":
            out.append(grow(d.GetBoundingBox(), CLR))
        elif d.GetLayer() == layer and d.GetClass() == "PCB_SHAPE":
            out += [grow(q, CLR) for q in outline(d)]
    return out


def free(t):
    tb = t.GetBoundingBox()
    if not b.GetBoardEdgesBoundingBox().Contains(grow(tb, EDGE)):
        return False
    return not any(o.Intersects(tb) for o in obstacles(t.GetLayer(), t))


# 1. RP2040-Zero pin names on the back
turned = 0
for f in fps:
    if "RP2040-Zero" not in f.GetFPIDAsString() or not f.IsFlipped():
        continue
    for g in f.GraphicalItems():
        if g.GetClass() != "PCB_TEXT" or g.GetLayerName() != "B.Silkscreen":
            continue
        j = g.GetHorizJustify()
        if j == pcbnew.GR_TEXT_H_ALIGN_CENTER:
            continue
        if any(g.GetBoundingBox().Intersects(p.GetBoundingBox()) for p in f.Pads()):
            g.SetHorizJustify(-j)
            turned += 1

# 2. references in the way, as DRC sees them once the pin names are turned
b.Save(sys.argv[1])
rep = os.path.join(tempfile.gettempdir(), "efis_silk_drc.json")
subprocess.run([CLI, "pcb", "drc", "--format", "json", "-o", rep, sys.argv[1]], capture_output=True)
bad = set()
for v in json.load(open(rep))["violations"]:
    if v["type"].startswith("silk"):
        bad |= {(m.group(1), m.group(2)) for i in v["items"]
                for m in [re.match(r"(Reference|Value) field of (\S+)", i["description"])] if m}
L, R, C = pcbnew.GR_TEXT_H_ALIGN_LEFT, pcbnew.GR_TEXT_H_ALIGN_RIGHT, pcbnew.GR_TEXT_H_ALIGN_CENTER
T, B, M = pcbnew.GR_TEXT_V_ALIGN_TOP, pcbnew.GR_TEXT_V_ALIGN_BOTTOM, pcbnew.GR_TEXT_V_ALIGN_CENTER
V = pcbnew.VECTOR2I
moved, stuck = [], []
for kind, ref in sorted(bad):
    f = next(f for f in fps if f.GetReference() == ref)
    t = f.Reference() if kind == "Reference" else f.Value()
    bb = body(f)
    cx, cy = (bb.GetX() + bb.GetRight()) // 2, (bb.GetY() + bb.GetBottom()) // 2
    mirrored = f.IsFlipped()
    cands = []
    for g in (GAP, 2 * GAP, 4 * GAP):            # closest first
        if kind == "Reference" and "KORRY" in f.GetValue():
            vb = f.Value().GetBoundingBox()
            cands.append((V(vb.GetRight(), vb.GetY() - g), R, B))
            cands.append((V(vb.GetRight(), vb.GetBottom() + g), R, T))
        cands += [(V(bb.GetX() - g, cy), R, M), (V(bb.GetRight() + g, cy), L, M),
                  (V(cx, bb.GetY() - g), C, B), (V(cx, bb.GetBottom() + g), C, T)]
    old = (t.GetPosition(), t.GetTextAngleDegrees(), t.GetHorizJustify(), t.GetVertJustify())
    for pos, hj, vj in cands:
        t.SetTextAngleDegrees(0)
        t.SetHorizJustify(-hj if mirrored and hj != C else hj)   # mirrored text: justification reads backwards
        t.SetVertJustify(vj)
        t.SetPosition(pos)
        if free(t):
            moved.append(ref if kind == "Reference" else ref + " value")
            break
    else:
        t.SetPosition(old[0]); t.SetTextAngleDegrees(old[1]); t.SetHorizJustify(old[2]); t.SetVertJustify(old[3])
        stuck.append(ref if kind == "Reference" else ref + " value")

b.Save(sys.argv[1])
print(sys.argv[1], "pin names turned", turned, "| moved", moved, "| no free place", stuck)
