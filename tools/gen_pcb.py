"""Erzeugt movcol.kicad_pcb aus der Netzliste des Schaltbilds.

Aufruf (mit dem Python aus dem KiCad-Paket):
  gen_pcb.py place  <netzliste.net> <out.kicad_pcb> <out.dsn>   -> Bauteile platzieren, DSN fuer den Autorouter
  gen_pcb.py finish <in.kicad_pcb> <in.ses> <out.kicad_pcb>     -> Leiterbahnen uebernehmen, Masseflaechen fuellen
"""
import os
import re
import sys

import pcbnew

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sexp import parse, find, findall  # noqa: E402

KICAD_APP = os.environ.get("KICAD_APP") or next(
    (p for p in (os.path.expanduser("~/Applications/KiCad/KiCad.app"), "/Applications/KiCad/KiCad.app") if os.path.isdir(p)),
    "/Applications/KiCad/KiCad.app")
FPDIR = KICAD_APP + "/Contents/SharedSupport/footprints/"
OX, OY = 40.0, 40.0          # Lage der Platine auf dem Blatt
W, H = 130.0, 80.0           # Platinengroesse in mm
SH = 45.0 - H / 2           # Platzierungstabellen sind auf Mittelachse y=45 gezeichnet
MM = pcbnew.FromMM

# Platzierung linker Kanal (obere Haelfte): ref -> (x, y, Drehung); Position = Pad 1
LEFT = {
    "C1": (17, 36, 90), "R1": (21.5, 36, 90), "C2": (27, 36, 0), "R2": (36, 36, 90),
    "Tr1": (41, 36, 0), "Tr2": (48, 36, 0), "Tr3": (55, 36, 0),
    "R16": (43, 12.34, 270), "R17": (50, 12.34, 270), "R18": (57, 12.34, 270),   # Emitterwiderstaende, Pad 2 (unten) = Emitter
    "C3": (40, 30, 0), "R3": (47.5, 30, 0), "R7": (40, 26, 0), "R4": (61, 29, 270),
    "R8": (66, 22, 90), "R9": (71, 11.84, 270), "R10": (76, 22, 90), "R11": (81, 11.84, 270), "R12": (86, 22, 90),
    "JP1": (66, 27, 0), "JP2": (71, 27, 0), "JP3": (76, 27, 0), "JP4": (81, 27, 0), "JP5": (86, 27, 0),
    "R6": (87, 34.8, 0), "C4": (89, 31.7, 0), "R13": (100, 34.8, 0), "C6": (105, 30.1, 0),
    "C5": (92, 20, 0), "R14": (101.5, 20, 90), "R15": (105, 20, 0),
}
# gemeinsame bzw. nicht gespiegelte Bauteile
FIXED = {
    "J1": (6.5, 36.84, 270), "J101": (6.5, 48.16, 270),
    "J2": (124.5, 22, 90), "J102": (124.5, 73.08, 90), "J3": (124.5, 50.08, 90),
    "IC1": (94, 41.19, 270), "IC2": (109, 41.19, 270),
    "D1": (116, 61.5, 0), "D2": (126.16, 28.5, 180),
    "C9": (94.5, 52.0, 0), "C10": (82.9, 47.5, 90), "C11": (112.4, 47.5, 90), "C12": (106.5, 38.0, 180),
    "C7": (59.75, 45, 0), "R5": (66, 45, 0), "C8": (113.5, 56.4, 0),
}
HOLES = [(4, 4), (W - 4, 4), (4, H - 4), (W - 4, H - 4)]


def placement(ref):
    if ref in FIXED:
        x, y, r = FIXED[ref]
        return (x, y - SH, r)

    if ref in LEFT:
        x, y, r = LEFT[ref]
        return (x, y - SH, r)
    m = re.match(r"([A-Za-z]+)(\d+)$", ref)
    x, y, r = placement("%s%d" % (m.group(1), int(m.group(2)) - 100))
    if ref.startswith("JP"):
        return (x, H - y, (180 - r) % 360)
    return (x, H - y, (-r) % 360)        # rechter Kanal: an der Mittelachse gespiegelt


def pt(x, y):
    return pcbnew.VECTOR2I(MM(OX + x), MM(OY + y))


def text(board, s, x, y, size=1.0, layer=pcbnew.F_SilkS, rot=0):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s)
    t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size)))
    t.SetTextThickness(MM(size * 0.15))
    t.SetPosition(pt(x, y - SH))        # Tabellenkoordinaten (Mittelachse y=45)
    if rot:
        t.SetTextAngleDegrees(rot)
    board.Add(t)


def place(netfile, out_pcb, out_dsn):
    net = parse(open(netfile, encoding="utf-8").read())
    board = pcbnew.NewBoard(out_pcb)

    nc = board.GetDesignSettings().m_NetSettings.GetDefaultNetclass()
    nc.SetClearance(MM(0.2))
    nc.SetTrackWidth(MM(0.5))
    nc.SetViaDiameter(MM(0.8))
    nc.SetViaDrill(MM(0.4))

    # Netze
    pinnet = {}
    nets = {}
    for n in findall(find(net, "nets"), "net"):
        name = str(find(n, "name")[1])
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        nets[name] = ni
        for node in findall(n, "node"):
            pinnet[(str(find(node, "ref")[1]), str(find(node, "pin")[1]))] = ni

    # Bauteile
    for c in findall(find(net, "components"), "comp"):
        ref = str(find(c, "ref")[1])
        value = str(find(c, "value")[1])
        lib, name = str(find(c, "footprint")[1]).split(":")
        fp = pcbnew.FootprintLoad(FPDIR + lib + ".pretty", name)
        fp.SetFPID(pcbnew.LIB_ID(lib, name))
        fp.SetReference(ref)
        fp.SetValue(value)
        ts = str(find(c, "tstamps")[1]).split()[0]
        fp.SetPath(pcbnew.KIID_PATH("/" + ts))
        x, y, rot = placement(ref)
        fp.SetPosition(pt(x, y))
        fp.SetOrientationDegrees(rot)
        board.Add(fp)
        for pad in fp.Pads():
            ni = pinnet.get((ref, pad.GetNumber()))
            if ni is not None:
                pad.SetNet(ni)
        # Bezeichner bei den Widerstaenden/Kondensatoren in das Bauteil setzen (Platz sparen)
        r = fp.Reference()
        r.SetTextSize(pcbnew.VECTOR2I(MM(0.8), MM(0.8)))
        r.SetTextThickness(MM(0.12))
        if (ref[0] in "RC" and not name.startswith("CP_")) or ref.startswith("IC"):
            r.SetPosition(fp.GetBoundingBox(False).Centre())
            r.SetTextAngleDegrees(rot % 180 if ref[0] == "R" or "C_Disc" in name else 0)
        if re.match(r"J\d", ref):
            r.SetVisible(False)             # Klemmen sind im Klartext beschriftet

    for i, (x, y) in enumerate(HOLES):
        fp = pcbnew.FootprintLoad(FPDIR + "MountingHole.pretty", "MountingHole_3.2mm_M3")
        fp.SetFPID(pcbnew.LIB_ID("MountingHole", "MountingHole_3.2mm_M3"))
        fp.SetReference("H%d" % (i + 1))
        fp.SetValue("M3")
        fp.SetPosition(pt(x, y))
        fp.SetAttributes(pcbnew.FP_BOARD_ONLY | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
        fp.Reference().SetVisible(False)
        board.Add(fp)

    # Platinenumriss
    edge = pcbnew.PCB_SHAPE(board)
    edge.SetShape(pcbnew.SHAPE_T_RECT)
    edge.SetStart(pt(0, 0))
    edge.SetEnd(pt(W, H))
    edge.SetLayer(pcbnew.Edge_Cuts)
    edge.SetWidth(MM(0.1))
    board.Add(edge)

    # Beschriftung
    text(board, "MC Head Amp  -  Stereo", 38, 9, 2.0)
    text(board, "LEFT", 30, 16, 2.0)
    text(board, "RIGHT", 30, 90 - 16, 2.0)
    text(board, "kranzlab", 21, 78.6, 1.6)
    text(board, "Circuit: Douglas Self", 21, 81.6, 1.0)
    for lbl, y in (("L", 36.84), ("GND", 41.92), ("R", 48.16), ("GND", 53.24)):
        text(board, lbl, 13.8, y, 1.0, rot=90)
    text(board, "IN", 6.5, 30, 1.5)
    for lbl, y in (("GND", 16.92), ("OUT L", 22), ("GND", 68), ("OUT R", 73.08),
                   ("-15V", 39.92), ("GND", 45), ("+15V", 50.08)):
        text(board, lbl, 117.7, y, 0.9, rot=90)
    for k, g in enumerate(("x10", "x20", "x50", "x100", "x200")):
        text(board, g, 66 + 5 * k, 33.2 if k < 5 else 0, 0.8, rot=0)
        text(board, g, 66 + 5 * k, 90 - 33.2, 0.8)
    text(board, "GAIN", 61, 24.5, 0.9)
    text(board, "GAIN", 61, 90 - 24.5, 0.9)

    pcbnew.SaveBoard(out_pcb, board)
    ok = pcbnew.ExportSpecctraDSN(board, out_dsn)
    print("platziert:", len(board.GetFootprints()), "Footprints | DSN:", ok)


def finish(in_pcb, ses, out_pcb):
    board = pcbnew.LoadBoard(in_pcb)
    ok = pcbnew.ImportSpecctraSES(board, ses)
    print("SES importiert:", ok, "| Leiterbahnsegmente:", len(board.GetTracks()))
    # Der Autorouter laesst in der OUT1-Sammelschiene der Steckbruecken je ein gerades Stueck offen -> von Hand schliessen
    for a, b in (("JP2", "JP3"), ("JP102", "JP103")):
        pa = board.FindFootprintByReference(a).FindPadByNumber("2")
        pb = board.FindFootprintByReference(b).FindPadByNumber("2")
        assert pa.GetNetname() == pb.GetNetname()
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(pa.GetPosition())
        t.SetEnd(pb.GetPosition())
        t.SetLayer(pcbnew.B_Cu)
        t.SetWidth(MM(0.5))
        t.SetNet(pa.GetNet())
        board.Add(t)
    gnd = board.FindNet("GND")
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        z = pcbnew.ZONE(board)
        z.SetLayer(layer)
        z.SetNet(gnd)
        z.SetZoneName("GND_" + board.GetLayerName(layer))
        o = z.Outline()
        o.NewOutline()
        for x, y in ((0, 0), (W, 0), (W, H), (0, H)):
            o.Append(MM(OX + x), MM(OY + y))
        z.SetLocalClearance(MM(0.3))
        z.SetMinThickness(MM(0.25))
        z.SetThermalReliefGap(MM(0.4))
        z.SetThermalReliefSpokeWidth(MM(0.6))
        board.Add(z)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(out_pcb, board)
    print("gespeichert:", out_pcb)


if __name__ == "__main__":
    if sys.argv[1] == "place":
        place(*sys.argv[2:5])
    else:
        finish(*sys.argv[2:5])
