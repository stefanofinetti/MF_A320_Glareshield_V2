"""Route one leg of a USB pair so that it follows its mate (a coupled-pair grid search).

    python.exe pair_route.py BOARD FROM_REF.PAD TO_REF.PAD MATE_NET [W CLR]

Routes the net of FROM_REF.PAD from that pad to TO_REF.PAD only, over both copper
layers, with the same clearance-aware 0.1 mm grid as astar_route.py. A step costs
1 when the cell lies at pair spacing from the mate's tracks on the same layer
(edge gap between CLR and CLR + 0.15 mm), and HUG_K times more
anywhere else, so the route runs beside the mate wherever the board lets it and
leaves it only to get round an obstacle or to cross it.
Other copper of the routed net (the rest of the pair leg) is an obstacle, so the
route cannot short-cut to it. Board edge and keepout areas are not modelled:
run the DRC after it.
Env: HUG_K (default 4), VIA_COST mm (default 3), MARGIN mm round the two pads (8).
"""
import pcbnew, math, heapq, sys, os

f = sys.argv[1]
fr_ref, fr_pad = sys.argv[2].split('.')
to_ref, to_pad = sys.argv[3].split('.')
mate_name = sys.argv[4]
W = float(sys.argv[5]) if len(sys.argv) > 5 else 0.25
CLR = float(sys.argv[6]) if len(sys.argv) > 6 else 0.2
VIA, VDR = 0.6, 0.3
HUG_K = float(os.environ.get("HUG_K", "4"))
VIA_COST = float(os.environ.get("VIA_COST", "3"))
MARGIN = float(os.environ.get("MARGIN", "8"))
G = 0.1
mm = pcbnew.ToMM

b = pcbnew.LoadBoard(f)
def getpad(r, n):
    fp = [x for x in b.GetFootprints() if x.GetReference() == r][0]
    return [p for p in fp.Pads() if p.GetNumber() == n][0]
pa, pb = getpad(fr_ref, fr_pad), getpad(to_ref, to_pad)
net = pa.GetNetCode()
assert pb.GetNetCode() == net, "the two pads are not on one net"
mate = b.FindNet(mate_name).GetNetCode()
ax_, ay_ = mm(pa.GetPosition().x), mm(pa.GetPosition().y)
bx_, by_ = mm(pb.GetPosition().x), mm(pb.GetPosition().y)
# grid aligned on the target pad centre: on a 0.5 mm pitch QFP the free lane in front of
# a pin is only ~0.05 mm wide, and a grid that misses it finds no way in
X0 = bx_ - G * math.ceil((bx_ - min(ax_, bx_) + MARGIN) / G); X1 = max(ax_, bx_) + MARGIN
Y0 = by_ - G * math.ceil((by_ - min(ay_, by_) + MARGIN) / G); Y1 = max(ay_, by_) + MARGIN
NX, NY = int((X1 - X0) / G) + 1, int((Y1 - Y0) / G) + 1
LAY = [pcbnew.F_Cu, pcbnew.B_Cu]
blocked = [[bytearray(NY) for _ in range(NX)] for _ in LAY]
goal = [[bytearray(NY) for _ in range(NX)] for _ in LAY]
hug = [[bytearray(NY) for _ in range(NX)] for _ in LAY]

def mark(arr, li, fn, bbox, lo, hi=None):
    x0, y0, x1, y1 = bbox
    m = hi if hi is not None else lo
    i0 = max(0, int((x0 - m - X0) / G)); i1 = min(NX - 1, int((x1 + m - X0) / G) + 1)
    j0 = max(0, int((y0 - m - Y0) / G)); j1 = min(NY - 1, int((y1 + m - Y0) / G) + 1)
    for i in range(i0, i1 + 1):
        x = X0 + i * G
        for j in range(j0, j1 + 1):
            d = fn(x, Y0 + j * G)
            if (hi is None and d <= lo) or (hi is not None and lo < d <= hi): arr[li][i][j] = 1

def segdist(ax, ay, bx, by, x, y):
    dx, dy = bx - ax, by - ay; L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / L))
    return math.hypot(x - (ax + t * dx), y - (ay + t * dy))

def boxdist(cx, cy, hw, hh, x, y):
    return math.hypot(max(abs(x - cx) - hw, 0), max(abs(y - cy) - hh, 0))

KEEP = CLR + W / 2
for t in b.GetTracks():
    if t.GetClass() == "PCB_TRACK":
        if t.GetLayer() not in LAY: continue
        ax, ay, bx, by = [mm(v) for v in (t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y)]
        hw = mm(t.GetWidth()) / 2; li = LAY.index(t.GetLayer())
        fn = lambda x, y, ax=ax, ay=ay, bx=bx, by=by, hw=hw: segdist(ax, ay, bx, by, x, y) - hw
        bb = (min(ax, bx) - hw, min(ay, by) - hw, max(ax, bx) + hw, max(ay, by) + hw)
        mark(blocked, li, fn, bb, KEEP)
        if t.GetNetCode() == mate: mark(hug, li, fn, bb, KEEP, KEEP + 0.15)
    else:
        vx, vy = mm(t.GetPosition().x), mm(t.GetPosition().y); r = mm(t.GetWidth(pcbnew.F_Cu)) / 2
        fn = lambda x, y, vx=vx, vy=vy, r=r: math.hypot(x - vx, y - vy) - r
        for li in (0, 1): mark(blocked, li, fn, (vx - r, vy - r, vx + r, vy + r), KEEP)
for fp in b.GetFootprints():
    for p in fp.Pads():
        bb = p.GetBoundingBox(); hw, hh = mm(bb.GetWidth()) / 2, mm(bb.GetHeight()) / 2
        cx, cy = mm(bb.GetCenter().x), mm(bb.GetCenter().y)
        if not (X0 - 3 < cx < X1 + 3 and Y0 - 3 < cy < Y1 + 3): continue
        th = p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH)
        lays = [0, 1] if th else [li for li, l in enumerate(LAY) if p.IsOnLayer(l)]
        fn = lambda x, y, cx=cx, cy=cy, hw=hw, hh=hh: boxdist(cx, cy, hw, hh, x, y)
        is_from = fp.GetReference() == fr_ref and p.GetNumber() == fr_pad
        is_to = fp.GetReference() == to_ref and p.GetNumber() == to_pad
        for li in lays:
            if is_from: continue
            if is_to: mark(goal, li, fn, (cx - hw, cy - hh, cx + hw, cy + hh), 0)
            else: mark(blocked, li, fn, (cx - hw, cy - hh, cx + hw, cy + hh), KEEP)

sx, sy = int(round((ax_ - X0) / G)), int(round((ay_ - Y0) / G))
th_a = pa.GetAttribute() == pcbnew.PAD_ATTRIB_PTH
starts = [(sx, sy, l) for l in ((0, 1) if th_a else ([1] if pa.IsOnLayer(pcbnew.B_Cu) else [0]))]
fhw, fhh = mm(pa.GetBoundingBox().GetWidth()) / 2, mm(pa.GetBoundingBox().GetHeight()) / 2

def in_from(i, j):
    return abs(X0 + i * G - ax_) <= fhw and abs(Y0 + j * G - ay_) <= fhh

def via_ok(i, j):
    # obstacles are already inflated by CLR + W/2 round a track centre, so the via
    # (radius VIA/2) is clear when no blocked cell lies within VIA/2 - W/2 (+ half a cell)
    rr = VIA / 2 - W / 2 + G / 2
    k = int(rr / G) + 1
    for di in range(-k, k + 1):
        for dj in range(-k, k + 1):
            if math.hypot(di * G, dj * G) <= rr:
                ii, jj = i + di, j + dj
                if not (0 <= ii < NX and 0 <= jj < NY): return False
                if blocked[0][ii][jj] or blocked[1][ii][jj]: return False
    return True

D = {s: 0 for s in starts}; prev = {}; pq = [(0, s) for s in starts]
found = None
while pq:
    d, (i, j, l) = heapq.heappop(pq)
    if d > D.get((i, j, l), 1e9): continue
    if goal[l][i][j]: found = (i, j, l); break
    for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
        ii, jj = i + di, j + dj
        if not (0 <= ii < NX and 0 <= jj < NY): continue
        if blocked[l][ii][jj] and not goal[l][ii][jj] and not in_from(ii, jj): continue
        nd = d + math.hypot(di, dj) * G * (1 if hug[l][ii][jj] else HUG_K)
        if nd < D.get((ii, jj, l), 1e9): D[(ii, jj, l)] = nd; prev[(ii, jj, l)] = (i, j, l); heapq.heappush(pq, (nd, (ii, jj, l)))
    ol = 1 - l
    if not in_from(i, j) and not blocked[ol][i][j] and via_ok(i, j):
        nd = d + VIA_COST
        if nd < D.get((i, j, ol), 1e9): D[(i, j, ol)] = nd; prev[(i, j, ol)] = (i, j, l); heapq.heappush(pq, (nd, (i, j, ol)))
if not found:
    print("NO PATH, explored", len(D))
    gx, gy = int(round((bx_ - X0) / G)), int(round((by_ - Y0) / G))
    for l in (0, 1):   # map round the target pad: # blocked, g goal, o reached, + hug band
        print("layer", l)
        for jj in range(gy - 25, gy + 26):
            print("".join("G" if (ii, jj) == (gx, gy) else "#" if blocked[l][ii][jj] and not goal[l][ii][jj] else "g" if goal[l][ii][jj]
                          else "o" if (ii, jj, l) in D else "+" if hug[l][ii][jj] else "." for ii in range(gx - 45, gx + 30)))
    sys.exit(1)
path = [found]
while path[-1] not in starts: path.append(prev[path[-1]])
path.reverse()
# drop the cells still inside the start pad: the track starts at the pad centre
while len(path) > 1 and in_from(path[1][0], path[1][1]) and path[1][2] == path[0][2]: path.pop(0)
pts = [path[0]]
for k in range(1, len(path) - 1):
    a, q, c = path[k - 1], path[k], path[k + 1]
    if a[2] != c[2] or (q[0] - a[0], q[1] - a[1]) != (c[0] - q[0], c[1] - q[1]): pts.append(q)
pts.append(path[-1])
toV = lambda i, j: pcbnew.VECTOR2I(pcbnew.FromMM(X0 + i * G), pcbnew.FromMM(Y0 + j * G))
nobj = b.FindNet(pa.GetNetname())
prevp, prevl = pa.GetPosition(), pts[0][2]
length = 0.0; vias = 0
def add_track(p, q, l):
    global length
    t = pcbnew.PCB_TRACK(b); t.SetStart(p); t.SetEnd(q); t.SetWidth(pcbnew.FromMM(W)); t.SetLayer(LAY[l]); t.SetNet(nobj); b.Add(t)
    length += mm(int(math.hypot(q.x - p.x, q.y - p.y)))
for (i, j, l) in pts[1:]:
    q = toV(i, j)
    if l != prevl:
        v = pcbnew.PCB_VIA(b); v.SetPosition(prevp); v.SetWidth(pcbnew.FromMM(VIA)); v.SetDrill(pcbnew.FromMM(VDR)); v.SetNet(nobj); b.Add(v)
        prevl = l; vias += 1
        if q == prevp: continue
    if q != prevp: add_track(prevp, q, l)
    prevp = q
# last point to the goal pad centre when that is a straight hop on the same layer
ec = pb.GetPosition()
if pb.IsOnLayer(LAY[prevl]) and prevp != ec: add_track(prevp, ec, prevl)
b.Save(f)
print("routed %s %s -> %s: %.2f mm, %d vias, %d corners" % (pa.GetNetname(), sys.argv[2], sys.argv[3], length, vias, len(pts)))
