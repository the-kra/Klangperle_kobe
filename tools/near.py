"""Listet Leiterbahnen/Pads in einem Rechteck (Blattkoordinaten mm): near.py pcb x0 y0 x1 y1"""
import sys
import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
x0, y0, x1, y1 = map(float, sys.argv[2:6])
mm = pcbnew.ToMM
for t in b.GetTracks():
    s, e = t.GetStart(), t.GetEnd()
    xs, ys = sorted((mm(s.x), mm(e.x))), sorted((mm(s.y), mm(e.y)))
    if xs[1] >= x0 and xs[0] <= x1 and ys[1] >= y0 and ys[0] <= y1:
        print(t.GetClass(), b.GetLayerName(t.GetLayer()), t.GetNetname(),
              "(%.2f,%.2f)-(%.2f,%.2f)" % (mm(s.x), mm(s.y), mm(e.x), mm(e.y)), "w=%.2f" % mm(t.GetWidth()))
for fp in b.GetFootprints():
    for p in fp.Pads():
        c = p.GetPosition()
        if x0 <= mm(c.x) <= x1 and y0 <= mm(c.y) <= y1:
            print("PAD", fp.GetReference(), p.GetNumber(), p.GetNetname(), "(%.2f,%.2f)" % (mm(c.x), mm(c.y)))
