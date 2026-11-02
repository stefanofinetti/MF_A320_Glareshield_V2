"""GSV2 footprints for radial PTC fuses that are bent over after soldering.

    python tools/pcbgen/mk_bent_fuse_fp.py

Under the hub there are 12.4 mm to the case floor: an upright MF-RHT050 stands
14.1 and the user's round MF-RHT200 16. They are soldered upright and bent over
by TILT degrees towards the footprint's -y side (up in the footprint editor).
These footprints keep the pads of the GSV2 originals and carry the area the bent
body covers: courtyard (so placement and DRC keep it free), F.Fab, and a
silkscreen outline that shows which way to bend. The 3D models are drawn by
mk_envelopes.py with their origin on the lead midpoint, leaning towards +Y.
"""
import math, os, re

TILT = math.radians(50.0)                 # same as mk_envelopes.TILT
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
LIB = os.path.join(REPO, "Libraries", "GSV2.pretty")
MODELS = "${KIPRJMOD}/../Libraries/3dmodels/"
PAD_R = 0.86                              # pad radius, both fuses
FUSES = [   # (base footprint, new footprint, model, width, thickness, body from ... to upright, what)
    ("Fuse_Bourns_MF-RHT050", "Fuse_Bourns_MF-RHT050_Bent50", "Fuse_MF-RHT050_tilt50.step",
     7.4, 3.0, 1.4, 14.1, "Bourns size, A 7.4, C 3.0, 14.1 mm proud upright"),
    ("Fuse_Bourns_MF-RHT200", "Fuse_MF-RHT200_Round15_Bent50", "Fuse_MF-RHT200_round15_tilt50.step",
     15.0, 3.5, 1.0, 16.0, "the user's round clone, 15 mm disc, 16 mm proud upright"),
]


def children(s):
    """Top-level child s-expressions of the footprint, as (start, end) spans."""
    out, depth, start = [], 0, None
    for i, c in enumerate(s):
        if c == "(":
            depth += 1
            if depth == 2:
                start = i
        elif c == ")":
            if depth == 2:
                out.append((start, i + 1))
            depth -= 1
    return out


def poly(pts, layer, width):
    xy = " ".join(f"(xy {x:.3f} {y:.3f})" for x, y in pts)
    return (f'\t(fp_poly\n\t\t(pts {xy})\n\t\t(stroke\n\t\t\t(width {width})\n\t\t\t(type solid)\n\t\t)\n'
            f'\t\t(fill no)\n\t\t(layer "{layer}")\n\t)\n')


for base, name, model, w, t, h0, h1, what in FUSES:
    s = open(os.path.join(LIB, base + ".kicad_mod"), encoding="utf-8").read()
    pads = [tuple(map(float, m.groups())) for m in re.finditer(r'\(pad "[12]" thru_hole \w+\s*\(at ([-\d.]+) ([-\d.]+)', s)]
    (x1, y1), (x2, y2) = pads[:2]
    L = math.hypot(x2 - x1, y2 - y1)
    ux, uy = (x2 - x1) / L, (y2 - y1) / L
    nx, ny = uy, -ux                                    # the side it bends to: -y, up in the editor
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    nmin = h0 * math.sin(TILT) - t / 2 * math.cos(TILT)
    nmax = h1 * math.sin(TILT) + t / 2 * math.cos(TILT)

    def rect(a0, a1, n0, n1):
        return [(mx + ux * a + nx * n, my + uy * a + ny * n) for a, n in ((a0, n0), (a1, n0), (a1, n1), (a0, n1))]

    half = max(w / 2, L / 2 + PAD_R)
    keep = []
    for a, b in children(s):
        item = s[a:b]
        if re.match(r"\((fp_line|fp_rect|fp_circle|fp_arc|fp_poly)", item) and \
                re.search(r'\(layer "F\.(SilkS|Fab|CrtYd)"\)', item):
            continue                                    # the upright outlines go
        if item.startswith("(model"):
            continue
        keep.append(item)
    head = s[:children(s)[0][0]]
    body = "".join("\t" + k + "\n" for k in keep)
    body += poly(rect(-half - 0.25, half + 0.25, -PAD_R - 0.25, nmax + 0.25), "F.CrtYd", 0.05)
    body += poly(rect(-w / 2, w / 2, max(nmin, 0), nmax), "F.Fab", 0.1)
    body += poly(rect(-w / 2, w / 2, PAD_R + 0.75, nmax), "F.SilkS", 0.12)
    rot = math.degrees(math.atan2(-uy, ux))
    body += (f'\t(model "{MODELS}{model}"\n\t\t(offset\n\t\t\t(xyz {mx:.3f} {-my:.3f} 0)\n\t\t)\n'
             f'\t\t(scale\n\t\t\t(xyz 1 1 1)\n\t\t)\n\t\t(rotate\n\t\t\t(xyz 0 0 {rot:.2f})\n\t\t)\n\t)\n')
    head = head.replace(f'(footprint "{base}"', f'(footprint "{name}"', 1)
    out = head + body + ")\n"
    out = re.sub(r'\(descr "[^"]*"', f'(descr "Radial PTC fuse soldered upright and bent over {math.degrees(TILT):.0f} deg '
                 f'towards the outline ({what}). Pads of GSV2:{base}"', out, count=1)
    out = re.sub(r'(\(property "Value" ")[^"]*"', rf'\g<1>{name}"', out, count=1)
    open(os.path.join(LIB, name + ".kicad_mod"), "w", encoding="utf-8", newline="\n").write(out)
    print("wrote GSV2:" + name)
