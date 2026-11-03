"""GND vias every 1.5 mm along the Korry case walls (light barrier), after routing.
    python.exe tools/pcbgen/fence.py FCU/FCU.kicad_pcb [geo.json]   (geo.json: another board's cavities)
"""
import pcbnew, math, sys
f=sys.argv[1]
b=pcbnew.LoadBoard(f)
gnd=b.FindNet('GND')
VIA,DR,CLR=0.6,0.3,0.25
def P(x,y): return (x+150,110-y)
K=[("LOC",-45.5,-35.5,17.2,13.2),("EXPED",46,-35.5,17.2,13.2),("APPR",99,-35.5,17.2,13.2),
   ("AP1",-11.55,-13.25,17.7,17.7),("AP2",11.55,-13.25,17.7,17.7),("ATHR",0,-33.25,17.7,17.7)]
if len(sys.argv) > 2:          # another board: its Korry cavities from the efis_export.py geo.json
    import json
    K = []
    for p in json.load(open(sys.argv[2]))["korry"]:
        xs, ys = [q[0] for q in p], [q[1] for q in p]
        w, h = max(xs) - min(xs), max(ys) - min(ys)
        if w < 18.5:           # a cavity; the outline of a whole row is wider
            K.append((f"K{len(K)}", (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2, w, h))
obst=[]
for t in b.GetTracks():
    if t.GetNetCode()==gnd.GetNetCode(): continue
    if t.GetClass()=="PCB_TRACK":
        obst.append(("seg",[pcbnew.ToMM(v) for v in (t.GetStart().x,t.GetStart().y,t.GetEnd().x,t.GetEnd().y)],pcbnew.ToMM(t.GetWidth())/2))
    else:
        obst.append(("pt",[pcbnew.ToMM(t.GetPosition().x),pcbnew.ToMM(t.GetPosition().y)],pcbnew.ToMM(t.GetWidth(pcbnew.F_Cu))/2))
for fp in b.GetFootprints():
    for p in fp.Pads():
        bb=p.GetBoundingBox()
        if p.GetNetCode()==gnd.GetNetCode() and p.GetNetCode()!=0: continue
        obst.append(("box",[pcbnew.ToMM(bb.GetLeft()),pcbnew.ToMM(bb.GetTop()),pcbnew.ToMM(bb.GetRight()),pcbnew.ToMM(bb.GetBottom())],0))
def dist(o,x,y):
    k,g,r=o
    if k=="seg":
        ax,ay,bx,by=g; dx,dy=bx-ax,by-ay; L=dx*dx+dy*dy
        t=0 if L==0 else max(0,min(1,((x-ax)*dx+(y-ay)*dy)/L))
        return math.hypot(x-(ax+t*dx),y-(ay+t*dy))-r
    if k=="pt": return math.hypot(x-g[0],y-g[1])-r
    x0,y0,x1,y1=g; return math.hypot(max(x0-x,0,x-x1),max(y0-y,0,y-y1))
placed=0; skipped=0; pts=[]
for n,cx,cy,w,h in K:
    hw,hh=w/2+0.45,h/2+0.45   # wall centreline
    per=[]
    for (x0,y0,x1,y1) in [(-hw,-hh,hw,-hh),(hw,-hh,hw,hh),(hw,hh,-hw,hh),(-hw,hh,-hw,-hh)]:
        L=math.hypot(x1-x0,y1-y0); k=int(L/1.5)
        for i in range(k):
            per.append((cx+x0+(x1-x0)*i/k, cy+y0+(y1-y0)*i/k))
    for (x,y) in per:
        bx,by=P(x,y)
        if any(math.hypot(bx-qx,by-qy)<VIA+0.25 for qx,qy in pts): continue
        if min(dist(o,bx,by) for o in obst) < VIA/2+CLR: skipped+=1; continue
        v=pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(bx),pcbnew.FromMM(by)))
        v.SetWidth(pcbnew.FromMM(VIA)); v.SetDrill(pcbnew.FromMM(DR)); v.SetNet(gnd); b.Add(v)
        pts.append((bx,by)); placed+=1
b.Save(f); print("fence vias",placed,"skipped",skipped)
