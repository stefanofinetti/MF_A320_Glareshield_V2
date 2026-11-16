"""Place the FCU hub board (Hub_Power) in the FCU case.

    python.exe tools/pcbgen/hub_pcb.py hub.net Hub_Power/Hub_Power.kicad_pcb

Case coordinates (Case_FCU.FCStd): X to the right seen from the front, Z
towards the back (negative), Y up. The board lies flat, top side up, its
underside at Y -30.6 (14.9 mm above the outer floor face: the mated SATA is
14.6 mm and its plug sits 0.3 mm inside the floor). Its centre fills the gap between the HDG and
ALT push/pull stacks (X -33 ... +30), where the tall THT parts go. Its wings
run under the two stacks (X -62 ... -33 and +30 ... +60): the stacks end at
Y -23.5, so only parts up to 4.5 mm (SMD, LEDs, crystal, the hub IC) go on
top there. Underneath, the floor is 12.4 mm away: the PTC fuses and the
electrolytics go there, so the centre is not packed (the user hand-solders).
Z from -65.5 (0.5 mm off the back wall's inner face) to -19.5.
KiCad top view = seen from above, the back wall at the top:
    KiCad x = 100 + X,  KiCad y = 166 + Z      (Kit coordinates: X, -Z)
On top: connectors, regulators, diodes, SMD. Underneath: the two SATA sockets,
the PTC fuses and the electrolytics (all THT, soldered from the top).
Back edge: DC jack and USB-B, mouths flush with the wall's outer face (Z -69).
Seen from behind: jack, USB-B, then the KCD1 rocker in the wall (not on the
board, wired to J8). Front edge: J7 power to the section board and J8 for the
rocker wires. J3, the USB-A to the FCU Zero, stands in from the back wall at the
rocker's X: its straight plug and cable rise 30-35 mm, which only clears there,
in front of the rocker body (Z -69 ... -49) and behind the FCU board's back parts.
"""
import sys
import pcbnew
from pcbkit import Kit, refkey, EDGE

NET, OUT = sys.argv[1:3]
X0, X1, Y0, Y1 = -62.0, 60.0, 19.5, 65.5            # Kit coordinates (Y = -Z)
C0, C1 = -33.0, 30.0                                 # centre: free height above the board
WALL_OUT = 69.0                                      # outer face of the back wall
k = Kit(NET, OUT, x0=100.0, y0=166.0)
k.rect(X0, Y0, X1, Y1, EDGE, 0.1)


def rect_kit(fp, layer):
    return k.rect_of(fp, layer)


def to_back_wall(ref, X, rot):
    """Put a rear connector with its mouth flush with the wall's outer face."""
    fp = k.put(ref, X, 50.0, rot=rot)
    x1, y1, x2, y2 = rect_kit(fp, pcbnew.F_CrtYd)
    k.put(ref, X, 50.0 + WALL_OUT - y2, rot=rot)
    return k.placed[ref]


# ---- fixed parts ---------------------------------------------------------------
to_back_wall("J1", 20.0, 0)          # DC jack, PJ-102A: mouth to the back at 0 deg
to_back_wall("J2", -6.0, 90)         # USB-B: mouth to the back at 90 deg
k.put("J3", -21.0, 33.76, rot=0)     # USB-A vertical to the FCU Zero, under the rocker: plug centred between the rocker wires and the J8 plug (2026-11-16)
k.put("J8", -14.0, 23.5, rot=0)      # JST VH to the master rocker, front edge (its wires run back up)
k.put("J7", 8.0, 23.5, rot=0)        # JST VH power to the section board, front edge
# SATA: underside, in the wings, both turned the same way. The plugs are UP-DOWN: the cable
# leaves across the plug's short side, so the long side runs front to back (90 deg) and the
# flat cable heads for the flank, lying flat in the floor channel.
for ref, X in (("J4", -49.0), ("J5", 45.0)):
    k.put(ref, X, 52.0, rot=90, back=True)             # towards the back of the wings
k.put("U5", -46.0, 31.0, rot=0)                       # hub IC: front of the left wing, near J4
holes = [(-58.5, 23.0), (56.5, 23.0), (-58.5, 62.0), (56.5, 62.0)]
for i, (X, Y) in enumerate(holes):
    k.put(f"H{i + 1}", X, Y)

# ---- packing ---------------------------------------------------------------------
GX, GY, GS = X0, Y0, 0.5


def inside(x1, y1, x2, y2):
    return x1 >= X0 + 1.0 and x2 <= X1 - 1.0 and y1 >= Y0 + 1.0 and y2 <= Y1 - 0.5


def inside_centre(x1, y1, x2, y2):
    return x1 >= C0 + 0.5 and x2 <= C1 - 0.5 and inside(x1, y1, x2, y2)


def ththoles(fp):
    out = []
    for p in fp.Pads():
        if p.HasHole():
            bb = p.GetBoundingBox()
            out.append((bb.GetX() / 1e6 - k.X0 - 0.4, k.Y0 - (bb.GetY() + bb.GetHeight()) / 1e6 - 0.4,
                        (bb.GetX() + bb.GetWidth()) / 1e6 - k.X0 + 0.4, k.Y0 - bb.GetY() / 1e6 + 0.4))
    return out


def occupied(back):
    occ = []
    for ref, fp in k.placed.items():
        if fp.IsFlipped() == back:
            occ.append(rect_kit(fp, pcbnew.B_CrtYd if back else pcbnew.F_CrtYd))
        occ += ththoles(fp)                       # pins come through to both sides
    for X, Y in holes:
        occ.append((X - 3.2, Y - 3.2, X + 3.2, Y + 3.2))     # screw heads and floor bosses
    return occ + keep_clear.get(back, [])


keep_clear = {False: [], True: []}                    # extra room, per side
x1, y1, x2, y2 = k.rect_of(k.placed["U5"], pcbnew.F_CrtYd)
keep_clear[False].append((x1 - 1.0, y1 - 1.0, x2 + 1.0, y2 + 1.0))   # 1 mm round the hub IC courtyard for its fan-out (was 2: its decoupling ended up 1-7 cm away)
for ref in ("J4", "J5"):                              # SATA plug heads are 1.3 mm larger per side
    x1, y1, x2, y2 = k.rect_of(k.placed[ref], pcbnew.B_CrtYd)
    keep_clear[True].append((x1 - 2.5, y1 - 2.5, x2 + 2.5, y2 + 2.5))


POWER = {"GND", "/+5V", "/+12V_SEC", "/+12V", "/3V3_HUB", "/+5V_LED"}


def target(ref):
    xs = []
    for pad in (k.placed.get(ref) or raw(ref)).Pads():
        n = k.pinnet.get((ref, pad.GetNumber()), "")
        if not n or n in POWER:
            continue
        for r, fp in k.placed.items():
            if r != ref:
                xs += [(q.GetPosition().x / 1e6 - k.X0, k.Y0 - q.GetPosition().y / 1e6) for q in fp.Pads() if q.GetNetname() == n]
    if not xs:
        return ((X0 + X1) / 2, (Y0 + Y1) / 2)
    return sum(x for x, _ in xs) / len(xs), sum(y for _, y in xs) / len(xs)


_raw = {}


def raw(ref):
    """The library footprint, loaded without adding it to the board."""
    if ref not in _raw:
        import os
        from pcbkit import LIBS, KFP
        lib, name = k.comps[ref]["fp"].split(":")
        _raw[ref] = pcbnew.FootprintLoad(LIBS.get(lib, os.path.join(KFP, lib + ".pretty")), name)
    return _raw[ref]


def is_smd(ref):
    return not any(p.HasHole() for p in raw(ref).Pads())


# every THT part first, biggest first, into the centre; then the SMD parts nearest their nets
def area(ref):
    cy = raw(ref).GetCourtyard(pcbnew.F_CrtYd)
    b = cy.BBox() if cy.OutlineCount() else raw(ref).GetBoundingBox(False)
    return b.GetWidth() * b.GetHeight()


todo = [r for r in k.comps if r not in k.placed]
def under(ref):
    """THT parts that go underneath: PTC fuses and electrolytics (up to 11 mm tall)."""
    return k.comps[ref]["fp"].split(":")[-1].startswith(("CP_Radial", "Fuse_Bourns_MF-RHT", "Fuse_MF-RHT"))


# Parts that serve one pin of an IC go next to that pin (2026-11-10): target() skips the power
# nets, so the decoupling caps used to land wherever the packer found room, 2-8 cm from the
# hub IC (its VREG cap was 70 mm away), and the crystal, RREF and straps 12-30 mm away.
# They are packed first, 0.6 mm apart instead of 2, each aimed 3.5 mm out from its pin.
SUPPORT = {  # ref: (IC, pin), in packing order: VREG and VCC caps, the clock, the other caps, then the DC straps
    "C14": ("U5", "48"), "C19": ("U5", "47"), "Y1": ("U5", "14"), "C11": ("U5", "14"),
    "C12": ("U5", "15"), "R9": ("U5", "11"), "C15": ("U5", "7"), "C17": ("U5", "16"),
    "C16": ("U5", "38"), "C18": ("U5", "47"), "C13": ("U5", "26"), "R8": ("U5", "26"),
    "R7": ("U5", "26"), "R10": ("U5", "37"), "R11": ("U5", "24"), "R12": ("U5", "39"),
    "C8": ("U3", "8"), "C9": ("U3", "6"),          # TPS2115A IN1 and IN2
}


def pin_target(ic, pin, out=3.5):
    fp = k.placed[ic]
    c = fp.GetPosition()
    p = [q for q in fp.Pads() if q.GetNumber() == pin][0].GetPosition()
    dx, dy = p.x - c.x, p.y - c.y
    nx, ny = (1 if dx > 0 else -1, 0) if abs(dx) > abs(dy) else (0, 1 if dy > 0 else -1)
    return p.x / 1e6 + nx * out - k.X0, k.Y0 - (p.y / 1e6 + ny * out)


order = sorted((r for r in todo if not is_smd(r)), key=lambda r: (under(r), -area(r)))
first = [r for r in SUPPORT if SUPPORT[r][0] == "U5"]
ics = sorted((r for r in todo if is_smd(r) and r.startswith("U") and r not in first), key=refkey)
rest = first + ics + sorted((r for r in todo if is_smd(r) and r not in first and r not in ics),
                            key=lambda r: (r not in SUPPORT, refkey(r)))
for ref in order + rest:
    smd = is_smd(ref)
    back = under(ref)
    tx, ty = pin_target(*SUPPORT[ref]) if ref in SUPPORT else target(ref)
    try:
        k.pack(ref, tx, ty, occupied(back), inside if (smd or back) else inside_centre,
               rots=(0, 90, 180, 270), back=back, margin=0.6 if ref in SUPPORT else 2.0, reach=130.0)
    except SystemExit:
        for r, f in k.placed.items():
            side = pcbnew.B_CrtYd if f.IsFlipped() else pcbnew.F_CrtYd
            print("  placed", r, "B" if f.IsFlipped() else "T", [round(v, 1) for v in k.rect_of(f, side)])
        raise
print(f"{len(k.placed)} parts placed")

# Hub IC (TQFP-48, 0.5 mm): its GND pins end up boxed in by their neighbours' tracks,
# where neither the router nor the pours get in. So they are tied before routing: a
# straight stub from each GND pad inwards, under the body, to one GND via at the centre,
# which drops to the bottom pour. route_board.sh then keeps only U5's GND pins in the
# DSN (KEEP=U5): already joined, so the router just steers round them.
u = k.placed["U5"]
c = u.GetPosition()
gnd = k.nets["GND"]
W = pcbnew.FromMM(0.25)
for pad in u.Pads():
    if pad.GetNetname() != "GND":
        continue
    p = pad.GetPosition()
    dx, dy = p.x - c.x, p.y - c.y
    if abs(dx) > abs(dy):                    # left/right row: go in along x
        inner = pcbnew.VECTOR2I(c.x + (pcbnew.FromMM(2.6) if dx > 0 else -pcbnew.FromMM(2.6)), p.y)
    else:                                    # top/bottom row: go in along y
        inner = pcbnew.VECTOR2I(p.x, c.y + (pcbnew.FromMM(2.6) if dy > 0 else -pcbnew.FromMM(2.6)))
    for a, b in ((p, inner), (inner, c)):
        t = pcbnew.PCB_TRACK(k.board); t.SetStart(a); t.SetEnd(b); t.SetWidth(W)
        t.SetLayer(pcbnew.F_Cu); t.SetNet(gnd); k.board.Add(t)
v = pcbnew.PCB_VIA(k.board); v.SetPosition(c); v.SetWidth(pcbnew.FromMM(0.6)); v.SetDrill(pcbnew.FromMM(0.3))
v.SetNet(gnd); k.board.Add(v)
# drill origin on case X 0, Z 0: the STEP drops into Case_FCU with -90 deg about X, Y -30.6
k.board.GetDesignSettings().SetAuxOrigin(pcbnew.VECTOR2I(pcbnew.FromMM(k.X0), pcbnew.FromMM(k.Y0)))
k.save()
