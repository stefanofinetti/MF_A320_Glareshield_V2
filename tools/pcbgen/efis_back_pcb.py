"""Place an EFIS back board: EFIS_Back_L (Captain) or EFIS_Back_R (F/O).

    python.exe tools/pcbgen/efis_back_pcb.py efis_back.net EFIS_Back_L/EFIS_Back_L.kicad_pcb L

Like the hub: the board lies flat on bosses, top side up, its underside 14.9 mm
above the outer floor face (the mated SATA is 14.6, its plug 0.3 mm inside the
floor), its back edge 0.5 mm off the back wall's inner face (wall Z -66 ... -69).
Coordinates are the CASE's (X 0 = panel centre, X to the right seen from the front,
Z towards the back, negative): the drill origin is case X 0, Z 0, so each STEP drops
into its case with only the -90 deg turn about X and the Y -30.6 move.
    KiCad x = 100 + X,  KiCad y = 166 + Z      (Kit coordinates: X, -Z)

Two boards, one schematic (2026-11-14). The SATA cables fix J1 at X -17.5 (Captain)
and +13.5 (F/O), Z -52 (case_efis.py). Each unit's BARO push/pull stack hangs over
the floor from Y -27.7 at X -64.4 ... -32.4 (Captain) or +32.4 ... +64.4 (F/O), only
1.3 mm above the board top, so no part may sit under it: one board shifted between the
two cases cannot do that (the parts would have to fit a 31.8 mm strip round J1).
Each board stops 1.4 mm short of its own stack and grows towards the other side.
J2 (USB-A to the Zero) sits near J1, its plug clear of the section board's tall parts
(efis_back_layout.py).
On top: connectors, regulators, relay, SMD. Underneath: the SATA socket J1
(turned 90 deg like the hub's, so the UP-DOWN plug sends the cable sideways),
the electrolytics and the PTC fuses (F1 bent over, see mk_bent_fuse_fp.py).
A strip across the whole underside at J1's Z is kept free of parts, for the rib
that covers the floor channel (9.4 mm below the board).
Back edge: DC jack and USB-B, mouths flush with the wall's outer face, and the source
rocker in the wall above the board (case_efis.py), wired to J6 just in front of it.
Front edge: J2 USB-A to the Zero and J3 power to the section board.
"""
import os, sys
import pcbnew
from pcbkit import Kit, refkey, EDGE, LIBS, KFP

NET, OUT, SIDE = sys.argv[1:4]
from efis_back_layout import UNIT as _U, holes as _holes, FRONT_Z, BACK_Z
UNIT = _U[SIDE]
X0, X1, Y0, Y1 = UNIT["x0"], UNIT["x1"], -FRONT_Z, -BACK_Z     # Kit coordinates (Y = -Z)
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
to_back_wall("J5", UNIT["jack"], 0)      # DC jack, PJ-102A: mouth to the back at 0 deg
to_back_wall("J4", UNIT["usb_b"], 90)    # USB-B: mouth to the back at 90 deg
to_front_edge("J2", UNIT["j2"], 0)       # USB-A vertical to the Zero, front edge (efis_back_layout.py)
to_front_edge("J3", UNIT["j3"], 0)       # JST VH power to the section board, front edge
k.put("J1", UNIT["j1"], SATA_Y, rot=90, back=True)   # SATA, underneath, turned like the hub's
holes = [(X, -Z) for X, Z in _holes(SIDE)]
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
        tx, ty = UNIT["rocker"], 38.0               # rocker wires: just in front of the rocker body (Z -49)
    # its leads come out on the other side: keep them 1.5 mm off the bodies there
    other = [(x1 - 1.5, y1 - 1.5, x2 + 1.5, y2 + 1.5) for x1, y1, x2, y2 in
             (k.rect_of(f, pcbnew.F_CrtYd if back else pcbnew.B_CrtYd) for f in k.placed.values() if f.IsFlipped() != back)]
    try:
        k.pack(ref, tx, ty, occupied(back), inside, rots=(0, 90, 180, 270), back=back, margin=2.0, reach=130.0,
               tht_extra=other)
    except SystemExit:
        for r, f in k.placed.items():
            side = pcbnew.B_CrtYd if f.IsFlipped() else pcbnew.F_CrtYd
            print("  placed", r, "B" if f.IsFlipped() else "T", [round(v, 1) for v in k.rect_of(f, side)])
        raise
print(f"{len(k.placed)} parts placed")
k.board.GetDesignSettings().SetAuxOrigin(pcbnew.VECTOR2I(pcbnew.FromMM(k.X0), pcbnew.FromMM(k.Y0)))
k.save()
