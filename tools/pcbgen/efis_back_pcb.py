"""Place the EFIS back board (EFIS_Back), the same board for both EFIS units.

    python.exe tools/pcbgen/efis_back_pcb.py efis_back.net EFIS_Back/EFIS_Back.kicad_pcb

Like the hub: the board lies flat on bosses, top side up, its underside 14.9 mm
above the outer floor face (the mated SATA is 14.6, its plug 0.3 mm inside the
floor), its back edge 0.5 mm off the back wall's inner face. Coordinates are
the case's with the board centred on X 0: X to the right seen from the front,
Z towards the back (negative), the back wall from Z -66 to -69 as on the FCU.
Each EFIS case puts the board where its SATA cable needs it (about 14-15 cm
from the flank facing the FCU), so only X shifts.
KiCad top view = seen from above, the back wall at the top:
    KiCad x = 100 + X,  KiCad y = 166 + Z      (Kit coordinates: X, -Z)
On top: connectors, regulators, relay, SMD. Underneath: the SATA socket J1
(turned 90 deg like the hub's, so the UP-DOWN plug sends the cable sideways),
the electrolytics and the PTC fuses (F1 bent over, see mk_bent_fuse_fp.py).
The floor channel runs from J1 to the flank facing the FCU, which is +X on
EFIS L and -X on EFIS R: so a strip across the whole underside at J1's Z is
kept free of parts, for the rib that covers the channel (9.4 mm below the board).
Back edge: DC jack and USB-B, mouths flush with the wall's outer face; seen
from behind: jack, USB-B, then the source rocker in the wall, wired to J6.
Front edge: J2 USB-A to the Zero and J3 power to the section board.
"""
import os, sys
import pcbnew
from pcbkit import Kit, refkey, EDGE, LIBS, KFP

NET, OUT = sys.argv[1:3]
X0, X1, Y0, Y1 = -40.0, 40.0, 19.5, 65.5            # Kit coordinates (Y = -Z)
WALL_OUT = 69.0                                      # outer face of the back wall
SATA_Y = 52.0                                        # J1 centre, as on the hub
RIB = (SATA_Y - 9.15 - 0.5, SATA_Y + 9.15 + 0.5)     # floor rib under the cable (18.3 wide) + 0.5
k = Kit(NET, OUT, x0=100.0, y0=166.0)
k.rect(X0, Y0, X1, Y1, EDGE, 0.1)


def to_back_wall(ref, X, rot):
    """Put a rear connector with its mouth flush with the wall's outer face."""
    fp = k.put(ref, X, 50.0, rot=rot)
    x1, y1, x2, y2 = k.rect_of(fp, pcbnew.F_CrtYd)
    k.put(ref, X, 50.0 + WALL_OUT - y2, rot=rot)
    return k.placed[ref]


def to_front_edge(ref, X, rot):
    """Put a front connector with its courtyard just inside the board's front edge."""
    fp = k.put(ref, X, 30.0, rot=rot)
    x1, y1, x2, y2 = k.rect_of(fp, pcbnew.F_CrtYd)
    k.put(ref, X, 30.0 + (Y0 + 0.3) - y1, rot=rot)
    return k.placed[ref]


# ---- fixed parts ---------------------------------------------------------------
to_back_wall("J5", 22.0, 0)          # DC jack, PJ-102A: mouth to the back at 0 deg
to_back_wall("J4", 0.0, 90)          # USB-B: mouth to the back at 90 deg
to_front_edge("J2", -14.0, 0)        # USB-A vertical to the Zero, front edge
to_front_edge("J3", 10.0, 0)         # JST VH power to the section board, front edge
k.put("J1", -14.0, SATA_Y, rot=90, back=True)        # SATA, underneath, turned like the hub's; at -14 the board fits both cases (2026-11-13)
holes = [(X0 + 3.5, 23.0), (X1 - 3.5, 23.0), (X0 + 3.5, 62.0), (X1 - 3.5, 62.0)]
for i, (X, Y) in enumerate(holes):
    k.put(f"H{i + 1}", X, Y)

# ---- packing ---------------------------------------------------------------------
def inside(x1, y1, x2, y2):
    return x1 >= X0 + 1.0 and x2 <= X1 - 1.0 and y1 >= Y0 + 1.0 and y2 <= Y1 - 0.5


def ththoles(fp):
    out = []
    for p in fp.Pads():
        if p.HasHole():
            bb = p.GetBoundingBox()
            out.append((bb.GetX() / 1e6 - k.X0 - 0.4, k.Y0 - (bb.GetY() + bb.GetHeight()) / 1e6 - 0.4,
                        (bb.GetX() + bb.GetWidth()) / 1e6 - k.X0 + 0.4, k.Y0 - bb.GetY() / 1e6 + 0.4))
    return out


keep_clear = {False: [], True: [(X0, RIB[0], X1, RIB[1])]}    # underneath: the channel rib strip


def occupied(back):
    occ = []
    for ref, fp in k.placed.items():
        if fp.IsFlipped() == back:
            occ.append(k.rect_of(fp, pcbnew.B_CrtYd if back else pcbnew.F_CrtYd))
        occ += ththoles(fp)                       # pins come through to both sides
    for X, Y in holes:
        occ.append((X - 3.2, Y - 3.2, X + 3.2, Y + 3.2))     # screw heads and floor bosses
    return occ + keep_clear[back]


POWER = {"GND", "/+12V_SEC", "/+5V_LED", "/5V_LOGIC", "/VBUS_ZERO", "/12V_LOC", "/12V_FCU", "/12V_JACK", "/12V_JACKF"}
_raw = {}


def raw(ref):
    """The library footprint, loaded without adding it to the board."""
    if ref not in _raw:
        lib, name = k.comps[ref]["fp"].split(":")
        _raw[ref] = pcbnew.FootprintLoad(LIBS.get(lib, os.path.join(KFP, lib + ".pretty")), name)
    return _raw[ref]


def target(ref):
    xs = []
    for pad in raw(ref).Pads():
        n = k.pinnet.get((ref, pad.GetNumber()), "")
        if not n or n in POWER:
            continue
        for r, fp in k.placed.items():
            if r != ref:
                xs += [(q.GetPosition().x / 1e6 - k.X0, k.Y0 - q.GetPosition().y / 1e6) for q in fp.Pads() if q.GetNetname() == n]
    if not xs:
        return ((X0 + X1) / 2, (Y0 + Y1) / 2)
    return sum(x for x, _ in xs) / len(xs), sum(y for _, y in xs) / len(xs)


def is_smd(ref):
    return not any(p.HasHole() for p in raw(ref).Pads())


def area(ref):
    cy = raw(ref).GetCourtyard(pcbnew.F_CrtYd)
    b = cy.BBox() if cy.OutlineCount() else raw(ref).GetBoundingBox(False)
    return b.GetWidth() * b.GetHeight()


def under(ref):
    """THT parts that go underneath: PTC fuses and electrolytics."""
    return k.comps[ref]["fp"].split(":")[-1].startswith(("CP_Radial", "Fuse_Bourns_MF-RHT", "Fuse_MF-RHT"))


todo = [r for r in k.comps if r not in k.placed]
order = sorted((r for r in todo if not is_smd(r)), key=lambda r: (under(r), r != "J6", -area(r)))
rest = sorted((r for r in todo if is_smd(r)), key=refkey)
for ref in order + rest:
    back = under(ref)
    tx, ty = target(ref)
    if ref == "J6":
        tx, ty = -24.0, 58.0                        # rocker wires, near the back, rocker side
    try:
        k.pack(ref, tx, ty, occupied(back), inside, rots=(0, 90, 180, 270), back=back, margin=2.0, reach=130.0)
    except SystemExit:
        for r, f in k.placed.items():
            side = pcbnew.B_CrtYd if f.IsFlipped() else pcbnew.F_CrtYd
            print("  placed", r, "B" if f.IsFlipped() else "T", [round(v, 1) for v in k.rect_of(f, side)])
        raise
print(f"{len(k.placed)} parts placed")
k.board.GetDesignSettings().SetAuxOrigin(pcbnew.VECTOR2I(pcbnew.FromMM(k.X0), pcbnew.FromMM(k.Y0)))
k.save()
