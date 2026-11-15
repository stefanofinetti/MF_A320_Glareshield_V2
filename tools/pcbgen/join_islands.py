"""Join what a DRC reports as unconnected, on a routed board, by a grid search over both layers.

    python.exe tools/pcbgen/join_islands.py board.kicad_pcb drc.json

For each unconnected pair the copper of the first item's island is the start and every other
copper of that net is the goal. 0.1 mm grid, 8 directions, small turn cost, a via costs
like 2 mm of track. Width, clearance and via from the net class (power: 0.5 / 0.25 / 0.8-0.4,
the rest 0.25 / 0.2 / 0.6-0.3). Kept clear: copper of other nets (pads by their real shape),
holes, the board edge and every Edge.Cuts cut by 0.3 mm, rule areas (no tracks / no vias per
layer), and no via under the RP2040-Zero (U1: its underside has solder points).
GND is left to the pours. Run the DRC after it; it can be run again on the new report.
"""
import heapq, json, math, os, re, sys
import pcbnew

PCB, DRC = sys.argv[1], sys.argv[2]
b = pcbnew.LoadBoard(PCB)
M, T = pcbnew.FromMM, pcbnew.ToMM
V = lambda x, y: pcbnew.VECTOR2I(M(x), M(y))
POWER = {"GND", "/+3V3", "/+5V_LED", "/+12V_SEC", "/+3V8", "/BL_RET"}
G = 0.1
LAY = [pcbnew.F_Cu, pcbnew.B_Cu]
EDGE_CLR = float(os.environ.get("EDGE_CLR", "0.3"))     # FCU: 0.5

d = json.load(open(DRC))
pairs = []
for v in d["unconnected_items"]:
    m = re.search(r"\[([^\]]+)\]", v["items"][0]["description"])
    net = m.group(1) if m else None
    if net and net != "GND":
        pairs.append((net, [(i["pos"]["x"], i["pos"]["y"]) for i in v["items"]]))
print("%d pairs to join" % len(pairs))

outline = pcbnew.SHAPE_POLY_SET()
b.GetBoardPolygonOutlines(outline, False)
edges = []
for dr in list(b.GetDrawings()) + [g for f in b.GetFootprints() for g in f.GraphicalItems()]:
    if dr.GetLayer() != pcbnew.Edge_Cuts:
        continue
    poly = pcbnew.SHAPE_POLY_SET()
    dr.TransformShapeToPolygon(poly, pcbnew.Edge_Cuts, 0, M(0.005), pcbnew.ERROR_INSIDE)
    for k in range(poly.OutlineCount()):
        ol = poly.Outline(k)
        pts = [(T(ol.CPoint(i).x), T(ol.CPoint(i).y)) for i in range(ol.PointCount())]
        edges += [(p[0], p[1], q[0], q[1]) for p, q in zip(pts, pts[1:] + pts[:1])]
u1 = b.FindFootprintByReference("U1")
ux, uy = T(u1.GetPosition().x), T(u1.GetPosition().y)
NOVIA_BOX = (ux - 9.0 - 0.5, uy - 11.75 - 0.5, ux + 9.0 + 0.5, uy + 11.75 + 0.5)


def segd(ax, ay, bx, by, x, y):
    dx, dy = bx - ax, by - ay
    L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / L))
    return math.hypot(x - ax - t * dx, y - ay - t * dy)


def route(netname, p0, p1):
    b = pcbnew.LoadBoard(PCB)
    net = b.GetNetInfo().GetNetItem(netname).GetNetCode()
    pw = netname in POWER
    W, CLR, VD = (0.5, 0.25, 0.8) if pw else (0.25, 0.2, 0.6)
    VDR = (0.4 if pw else 0.3) / 2                # via hole radius
    x0 = min(p0[0], p1[0]) - 14; x1 = max(p0[0], p1[0]) + 14
    y0 = min(p0[1], p1[1]) - 14; y1 = max(p0[1], p1[1]) + 14
    NX, NY = int((x1 - x0) / G) + 1, int((y1 - y0) / G) + 1
    cx = lambda i: x0 + i * G
    cy = lambda j: y0 + j * G
    blk = [bytearray(NX * NY) for _ in LAY]        # a track centre may not be here
    vblk = bytearray(NX * NY)                      # a via centre may not be here
    mine = [bytearray(NX * NY) for _ in LAY]       # same-net copper (inside it)

    def paint(arr, x_0, y_0, x_1, y_1, fn, lim):
        i0 = max(0, int((x_0 - lim - x0) / G)); i1 = min(NX - 1, int((x_1 + lim - x0) / G) + 1)
        j0 = max(0, int((y_0 - lim - y0) / G)); j1 = min(NY - 1, int((y_1 + lim - y0) / G) + 1)
        for i in range(i0, i1 + 1):
            x = cx(i)
            for j in range(j0, j1 + 1):
                if fn(x, cy(j)) <= lim:
                    arr[i * NY + j] = 1

    tracks = list(b.GetTracks())
    items = []                                     # (kind, obj) of this net, for islands
    for t in tracks:
        oc = 0.25 if (pw or t.GetNetname() in POWER) else CLR
        if t.GetClass() == "PCB_VIA":
            vx, vy = T(t.GetPosition().x), T(t.GetPosition().y)
            r = T(t.GetWidth(pcbnew.F_Cu)) / 2
            fn = lambda x, y, vx=vx, vy=vy, r=r: math.hypot(x - vx, y - vy) - r
            if t.GetNetCode() == net:
                items.append(t)
                for li in (0, 1):
                    paint(mine[li], vx - r, vy - r, vx + r, vy + r, fn, -0.01)
            else:
                for li in (0, 1):
                    paint(blk[li], vx - r, vy - r, vx + r, vy + r, fn, oc + W / 2 + 0.02)
                paint(vblk, vx - r, vy - r, vx + r, vy + r, fn, max(oc + VD / 2, 0.25 + VDR + T(t.GetDrillValue()) / 2 - r) + 0.02)
        else:
            if t.GetLayer() not in LAY:
                continue
            li = LAY.index(t.GetLayer())
            ax, ay, bx, by = T(t.GetStart().x), T(t.GetStart().y), T(t.GetEnd().x), T(t.GetEnd().y)
            hw = T(t.GetWidth()) / 2
            fn = lambda x, y, ax=ax, ay=ay, bx=bx, by=by, hw=hw: segd(ax, ay, bx, by, x, y) - hw
            bb = (min(ax, bx) - hw, min(ay, by) - hw, max(ax, bx) + hw, max(ay, by) + hw)
            if t.GetNetCode() == net:
                items.append(t)
                paint(mine[li], *bb, fn, -0.01)
            else:
                paint(blk[li], *bb, fn, oc + W / 2 + 0.02)
                paint(vblk, *bb, fn, oc + VD / 2 + 0.02)
    for f in b.GetFootprints():
        for p in f.Pads():
            px, py = T(p.GetPosition().x), T(p.GetPosition().y)
            if px < x0 - 5 or px > x1 + 5 or py < y0 - 5 or py > y1 + 5:
                continue
            bb = p.GetBoundingBox()
            box = (T(bb.GetLeft()), T(bb.GetTop()), T(bb.GetRight()), T(bb.GetBottom()))
            for li, L in enumerate(LAY):
                if not p.IsOnLayer(L):
                    continue
                sh = p.GetEffectivePolygon(L, pcbnew.ERROR_INSIDE)
                fn = lambda x, y, sh=sh: (0.0 if sh.Contains(V(x, y)) else T(int(math.sqrt(sh.SquaredDistance(V(x, y))))))
                if p.GetNetCode() == net and net != 0:
                    items.append(p)
                    fin = lambda x, y, sh=sh: -1.0 if sh.Contains(V(x, y)) else 1.0
                    paint(mine[li], *box, fin, 0.0)
                else:
                    oc = 0.25 if (pw or p.GetNetname() in POWER) else CLR
                    paint(blk[li], *box, fn, oc + W / 2 + 0.02)
                    paint(vblk, *box, fn, oc + VD / 2 + 0.02)
            if p.HasHole():
                hr = T(max(p.GetDrillSize().x, p.GetDrillSize().y)) / 2
                fn = lambda x, y, px=px, py=py, hr=hr: math.hypot(x - px, y - py) - hr
                paint(vblk, px - hr, py - hr, px + hr, py + hr, fn, 0.25 + VDR + 0.02)
                if p.GetNetCode() != net or net == 0:
                    for li in (0, 1):
                        paint(blk[li], px - hr, py - hr, px + hr, py + hr, fn, 0.25 + W / 2)
    # edges and the outside of the board
    for ax, ay, bx, by in edges:
        if max(ax, bx) < x0 - 2 or min(ax, bx) > x1 + 2 or max(ay, by) < y0 - 2 or min(ay, by) > y1 + 2:
            continue
        fn = lambda x, y, ax=ax, ay=ay, bx=bx, by=by: segd(ax, ay, bx, by, x, y)
        bb = (min(ax, bx), min(ay, by), max(ax, bx), max(ay, by))
        for li in (0, 1):
            paint(blk[li], *bb, fn, EDGE_CLR + W / 2 + 0.02)
        paint(vblk, *bb, fn, EDGE_CLR + VD / 2 + 0.02)
    for i in range(NX):
        for j in range(NY):
            if not outline.Contains(V(cx(i), cy(j))):
                k = i * NY + j
                blk[0][k] = blk[1][k] = vblk[k] = 1
    # rule areas
    for z in b.Zones():
        if not z.GetIsRuleArea():
            continue
        ol = z.Outline()
        zb = z.GetBoundingBox()
        box = (T(zb.GetLeft()), T(zb.GetTop()), T(zb.GetRight()), T(zb.GetBottom()))
        fn = lambda x, y, ol=ol: 0.0 if ol.Contains(V(x, y)) else T(int(math.sqrt(ol.SquaredDistance(V(x, y)))))
        for li, L in enumerate(LAY):
            if z.IsOnLayer(L) and z.GetDoNotAllowTracks():
                paint(blk[li], *box, fn, W / 2 + 0.02)
        if z.GetDoNotAllowVias():
            paint(vblk, *box, fn, VD / 2 + 0.02)
    paint(vblk, *NOVIA_BOX, lambda x, y: 0.0, 0.0)

    # islands of this net: union of touching items
    par = list(range(len(items)))

    def find(a):
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a

    def touch(a, c):
        for o, q in ((a, c), (c, a)):
            if o.GetClass() == "PCB_TRACK":
                for e in (o.GetStart(), o.GetEnd()):
                    if q.GetClass() == "PCB_VIA":
                        if q.HitTest(e, 0):
                            return True
                    elif q.GetClass() == "PCB_TRACK":
                        if q.GetLayer() == o.GetLayer() and q.HitTest(e, 0):
                            return True
                    elif q.IsOnLayer(o.GetLayer()) and q.HitTest(e, 0):
                        return True
            if o.GetClass() == "PCB_VIA" and q.GetClass() == "PAD" and q.HitTest(o.GetPosition(), 0):
                return True
        return False

    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            if find(i) != find(j) and touch(items[i], items[j]):
                par[find(i)] = find(j)
    # the island of the first reported item
    def nearest(pt):
        def dd(it):
            if it.GetClass() == "PCB_TRACK":
                return segd(T(it.GetStart().x), T(it.GetStart().y), T(it.GetEnd().x), T(it.GetEnd().y), *pt)
            return math.hypot(T(it.GetPosition().x) - pt[0], T(it.GetPosition().y) - pt[1])
        return min(range(len(items)), key=lambda k: dd(items[k]))
    a_root = find(nearest(p0))
    if all(find(k) == a_root for k in range(len(items))):
        return "joined"
    start = [bytearray(NX * NY) for _ in LAY]
    for k, it in enumerate(items):
        if find(k) != a_root:
            continue
        if it.GetClass() == "PCB_VIA":
            vx, vy = T(it.GetPosition().x), T(it.GetPosition().y); r = T(it.GetWidth(pcbnew.F_Cu)) / 2
            for li in (0, 1):
                paint(start[li], vx - r, vy - r, vx + r, vy + r, lambda x, y: math.hypot(x - vx, y - vy) - r, -0.01)
        elif it.GetClass() == "PCB_TRACK":
            li = LAY.index(it.GetLayer())
            ax, ay, bx, by = T(it.GetStart().x), T(it.GetStart().y), T(it.GetEnd().x), T(it.GetEnd().y); hw = T(it.GetWidth()) / 2
            paint(start[li], min(ax, bx) - hw, min(ay, by) - hw, max(ax, bx) + hw, max(ay, by) + hw,
                  lambda x, y: segd(ax, ay, bx, by, x, y) - hw, -0.01)
        else:
            bb = it.GetBoundingBox()
            for li, L in enumerate(LAY):
                if it.IsOnLayer(L):
                    sh = it.GetEffectivePolygon(L, pcbnew.ERROR_INSIDE)
                    paint(start[li], T(bb.GetLeft()), T(bb.GetTop()), T(bb.GetRight()), T(bb.GetBottom()),
                          lambda x, y: -1.0 if sh.Contains(V(x, y)) else 1.0, 0.0)
    # A*: state (i, j, layer, dir)
    D8 = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)]
    gx, gy = p1
    h = lambda i, j: math.hypot(cx(i) - gx, cy(j) - gy)
    openh, best, prev = [], {}, {}
    for li in (0, 1):
        for k in range(NX * NY):
            if start[li][k] and not blk[li][k]:
                i, j = divmod(k, NY)
                s = (i, j, li, -1)
                best[s] = 0.0
                heapq.heappush(openh, (h(i, j), 0.0, s))
    end = None
    while openh:
        f, g, s = heapq.heappop(openh)
        if g > best.get(s, 1e9):
            continue
        i, j, li, dr = s
        k = i * NY + j
        if mine[li][k] and not start[li][k]:
            end = s
            break
        for nd, (di, dj) in enumerate(D8):
            ni, nj = i + di, j + dj
            if not (0 <= ni < NX and 0 <= nj < NY):
                continue
            nk = ni * NY + nj
            if blk[li][nk]:
                continue
            ng = g + (G * 1.4142 if di and dj else G) + (0.15 if dr not in (-1, nd) else 0.0)
            ns = (ni, nj, li, nd)
            if ng < best.get(ns, 1e9):
                best[ns] = ng; prev[ns] = s
                heapq.heappush(openh, (ng + h(ni, nj), ng, ns))
        if not vblk[k] and not blk[1 - li][k]:
            ns = (i, j, 1 - li, -1)
            ng = g + 2.0
            if ng < best.get(ns, 1e9):
                best[ns] = ng; prev[ns] = s
                heapq.heappush(openh, (ng + h(i, j), ng, ns))
    if end is None:
        return None
    path = [end]
    while path[-1] in prev:
        path.append(prev[path[-1]])
    path.reverse()
    # to tracks and vias
    segs, vias = [], []
    run = [path[0]]
    for s in path[1:]:
        if s[2] != run[-1][2]:
            if len(run) > 1:
                segs.append((run[0], run[-1]))
            vias.append(s)
            run = [s]
            continue
        if len(run) > 1 and (s[0] - run[-1][0], s[1] - run[-1][1]) != (run[-1][0] - run[-2][0], run[-1][1] - run[-2][1]):
            segs.append((run[0], run[-1]))
            run = [run[-1]]
        run.append(s)
    if len(run) > 1:
        segs.append((run[0], run[-1]))
    for a, c in segs:
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(V(cx(a[0]), cy(a[1]))); t.SetEnd(V(cx(c[0]), cy(c[1])))
        t.SetWidth(M(W)); t.SetLayer(LAY[a[2]]); t.SetNetCode(net)
        b.Add(t)
    for s in vias:
        v = pcbnew.PCB_VIA(b)
        v.SetPosition(V(cx(s[0]), cy(s[1]))); v.SetWidth(M(VD)); v.SetDrill(M(VDR * 2))
        v.SetNetCode(net)
        b.Add(v)
    b.Save(PCB)
    return len(segs), len(vias), sum(math.hypot(cx(c[0]) - cx(a[0]), cy(c[1]) - cy(a[1])) for a, c in segs)


done = set()
for netname, (p0, p1) in pairs:
    r = route(netname, p0, p1)
    print("%-16s %s" % (netname, "NOT ROUTED" if r is None else r if isinstance(r, str) else "%d tracks, %d vias, %.1f mm" % r), flush=True)
