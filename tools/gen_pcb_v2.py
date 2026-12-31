"""Erzeugt die Platine v2 (100 x 60 mm, Widerstaende stehend) aus der Netzliste des Schaltbilds v2.

Aufruf (mit dem Python aus dem KiCad-Paket):
  gen_pcb_v2.py sch    <movcol.kicad_sch> <v2/movcol_v2.kicad_sch>   -> Schaltbild mit den Footprints der v2
  gen_pcb_v2.py place  <netzliste.net> <out.kicad_pcb> <out.dsn>     -> Bauteile platzieren, DSN fuer den Autorouter
  gen_pcb_v2.py finish <in.kicad_pcb> <in.ses> <out.kicad_pcb>       -> Leiterbahnen uebernehmen, Masseflaechen fuellen
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Footprints, die sich gegenueber der grossen Platine aendern
SWAP = {
    "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal": "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P5.08mm_Vertical",
    "Diode_THT:D_DO-41_SOD81_P10.16mm_Horizontal": "Diode_THT:D_DO-41_SOD81_P7.62mm_Horizontal",
}
OX, OY = 40.0, 40.0          # Lage der Platine auf dem Blatt
W, H = 100.0, 60.0           # Platinengroesse in mm

# Platzierung linker Kanal (obere Haelfte): ref -> (x, y, Drehung); Position = Pad 1
# Drehung 90: Pad 2 liegt ueber Pad 1, Drehung 270: Pad 2 liegt unter Pad 1
LEFT = {
    "C1": (15.4, 21, 90), "R1": (18.8, 21, 90), "C2": (15.5, 9.5, 0), "R2": (22.1, 21, 90),
    "Tr1": (25.5, 19, 0), "Tr2": (31.5, 19, 0), "Tr3": (37.5, 19, 0),
    "R16": (25.5, 9.5, 270), "R17": (31.5, 9.5, 270), "R18": (37.5, 9.5, 270),   # Pad 2 (unten) = Emitter
    "R7": (25.5, 5, 0), "C3": (33.5, 5, 0), "R3": (44, 12.5, 90), "R4": (44, 16.5, 270),
    "R8": (48.2, 9.08, 90), "R9": (52.2, 4, 270), "R10": (56.2, 9.08, 90), "R11": (60.2, 4, 270), "R12": (64.2, 9.08, 90),
    "JP1": (48.2, 13, 0), "JP2": (52.2, 13, 0), "JP3": (56.2, 13, 0), "JP4": (60.2, 13, 0), "JP5": (64.2, 13, 0),
    "R6": (47.6, 19.3, 0), "C4": (55.2, 19.3, 0), "R13": (68, 17.5, 0), "C6": (68.5, 12, 0),
    "C5": (68.5, 5, 0), "R14": (77, 4, 270), "R15": (80.5, 4, 270),
}
# gemeinsame bzw. nicht gespiegelte Bauteile
FIXED = {
    "J1": (6.5, 21.84, 270), "J101": (6.5, 33.16, 270),
    "J2": (94.5, 18.5, 90), "J3": (94.5, 35.08, 90), "J102": (94.5, 46.6, 90),
    "IC1": (56, 26.19, 270), "IC2": (72, 26.19, 270),
    "D2": (87, 22, 180), "D1": (79.38, 38, 0),
    "C10": (45, 32.5, 90), "C9": (60.2, 32.5, 90), "C11": (75.3, 32.5, 90), "C12": (69.5, 22.3, 180),
    "C7": (35, 30, 0), "R5": (41.5, 27.5, 270), "C8": (80, 30, 0),
}
CLOSE = [(("R117", "1"), ("R118", "1")), (("JP103", "2"), ("JP104", "2"))]
SOLID = [("C9", "2"), ("IC2", "5")]
HOLES = [(4, 4), (W - 4, 4), (4, H - 4), (W - 4, H - 4)]


def make_sch(src, dst):
    s = open(src, encoding="utf-8").read()
    for old, new in SWAP.items():
        assert old in s, old
        s = s.replace(old, new)
    os.makedirs(os.path.dirname(os.path.abspath(dst)), exist_ok=True)
    open(dst, "w", encoding="utf-8").write(s)
    print("Schaltbild v2:", dst)


def placement(ref):
    if ref in FIXED:
        return FIXED[ref]
    if ref in LEFT:
        return LEFT[ref]
    m = re.match(r"([A-Za-z]+)(\d+)$", ref)
    x, y, r = placement("%s%d" % (m.group(1), int(m.group(2)) - 100))
    if ref.startswith("JP"):
        return (x, H - y, (180 - r) % 360)
    return (x, H - y, (-r) % 360)        # rechter Kanal: an der Mittelachse gespiegelt


def place(netfile, out_pcb, out_dsn):
    import pcbnew
    from sexp import parse, find, findall
    from gen_pcb import FPDIR
    MM = pcbnew.FromMM

    def pt(x, y):
        return pcbnew.VECTOR2I(MM(OX + x), MM(OY + y))

    def text(s, x, y, size=1.0, rot=0):
        t = pcbnew.PCB_TEXT(board)
        t.SetText(s)
        t.SetLayer(pcbnew.F_SilkS)
        t.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size)))
        t.SetTextThickness(MM(size * 0.15))
        t.SetPosition(pt(x, y))
        if rot:
            t.SetTextAngleDegrees(rot)
        board.Add(t)

    net = parse(open(netfile, encoding="utf-8").read())
    board = pcbnew.NewBoard(out_pcb)
    nc = board.GetDesignSettings().m_NetSettings.GetDefaultNetclass()
    nc.SetClearance(MM(0.2))
    nc.SetTrackWidth(MM(0.4))
    nc.SetViaDiameter(MM(0.8))
    nc.SetViaDrill(MM(0.4))

    pinnet = {}
    for n in findall(find(net, "nets"), "net"):
        ni = pcbnew.NETINFO_ITEM(board, str(find(n, "name")[1]))
        board.Add(ni)
        for node in findall(n, "node"):
            pinnet[(str(find(node, "ref")[1]), str(find(node, "pin")[1]))] = ni

    for c in findall(find(net, "components"), "comp"):
        ref = str(find(c, "ref")[1])
        lib, name = str(find(c, "footprint")[1]).split(":")
        fp = pcbnew.FootprintLoad(FPDIR + lib + ".pretty", name)
        fp.SetFPID(pcbnew.LIB_ID(lib, name))
        fp.SetReference(ref)
        fp.SetValue(str(find(c, "value")[1]))
        fp.SetPath(pcbnew.KIID_PATH("/" + str(find(c, "tstamps")[1]).split()[0]))
        x, y, rot = placement(ref)
        fp.SetPosition(pt(x, y))
        fp.SetOrientationDegrees(rot)
        board.Add(fp)
        for pad in fp.Pads():
            ni = pinnet.get((ref, pad.GetNumber()))
            if ni is not None:
                pad.SetNet(ni)
        r = fp.Reference()
        r.SetTextSize(pcbnew.VECTOR2I(MM(0.8), MM(0.8)))
        r.SetTextThickness(MM(0.12))
        if (ref[0] in "RC" and not name.startswith("CP_")) or ref.startswith("IC"):
            r.SetPosition(fp.GetBoundingBox(False).Centre())
            r.SetTextAngleDegrees(rot % 180 if ref[0] == "R" or "C_Disc" in name else 0)
        if "Vertical" in name and ref[0] == "R":
            # stehender Widerstand: Bezeichner zwischen Koerper und zweitem Anschluss, Anschlusslinie entfaellt
            for g in list(fp.GraphicalItems()):
                if g.GetLayer() == pcbnew.F_SilkS and g.GetShape() == pcbnew.SHAPE_T_SEGMENT:
                    fp.Remove(g)
            p1, p2 = fp.FindPadByNumber("1").GetPosition(), fp.FindPadByNumber("2").GetPosition()
            r.SetPosition(pcbnew.VECTOR2I(int(p1.x + (p2.x - p1.x) * 0.56), int(p1.y + (p2.y - p1.y) * 0.56)))
        if re.match(r"J\d", ref) or ref.startswith("JP"):
            r.SetVisible(False)             # Klemmen und Bruecken sind im Klartext beschriftet

    for i, (x, y) in enumerate(HOLES):
        fp = pcbnew.FootprintLoad(FPDIR + "MountingHole.pretty", "MountingHole_3.2mm_M3")
        fp.SetFPID(pcbnew.LIB_ID("MountingHole", "MountingHole_3.2mm_M3"))
        fp.SetReference("H%d" % (i + 1))
        fp.SetValue("M3")
        fp.SetPosition(pt(x, y))
        fp.SetAttributes(pcbnew.FP_BOARD_ONLY | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
        fp.Reference().SetVisible(False)
        board.Add(fp)

    edge = pcbnew.PCB_SHAPE(board)
    edge.SetShape(pcbnew.SHAPE_T_RECT)
    edge.SetStart(pt(0, 0))
    edge.SetEnd(pt(W, H))
    edge.SetLayer(pcbnew.Edge_Cuts)
    edge.SetWidth(MM(0.1))
    board.Add(edge)

    text("MC Head Amp", 22.9, 25.0, 1.5)
    text("Stereo  v2", 22.9, 27.7, 1.1)
    text("kranzlab", 22.9, 31.6, 1.5)
    text("Circuit: Douglas Self", 22.9, 34.6, 0.9)
    text("LEFT", 11.8, 2.6, 1.5)
    text("RIGHT", 12.4, H - 2.6, 1.5)
    for lbl, y in (("L", 21.84), ("GND", 26.92), ("R", 33.16), ("GND", 38.24)):
        text(lbl, 12.75, y, 0.8, rot=90)
    for lbl, y in (("GND", 13.42), ("OUT L", 17.6), ("-15V", 25.8), ("GND", 30), ("+15V", 34.9), ("GND", 41.6), ("OUT R", 46.6)):
        text(lbl, 87.75, y, 0.8, rot=90)
    for k, g in enumerate(("x10", "x20", "x50", "x100", "x200")):
        text(g, 48.2 + 4 * k, 1.4, 0.8)
        text(g, 48.2 + 4 * k, H - 1.4, 0.8)
    text("GAIN", 43.5, 1.4, 0.8)
    text("GAIN", 43.5, H - 1.4, 0.8)

    pcbnew.SaveBoard(out_pcb, board)
    print("platziert:", len(board.GetFootprints()), "Footprints | DSN:", pcbnew.ExportSpecctraDSN(board, out_dsn))


def finish(in_pcb, ses, out_pcb):
    import pcbnew
    MM = pcbnew.FromMM
    board = pcbnew.LoadBoard(in_pcb)
    print("SES importiert:", pcbnew.ImportSpecctraSES(board, ses), "| Leiterbahnsegmente:", len(board.GetTracks()))
    # Der Autorouter laesst im rechten Kanal zwei kurze gerade Stuecke offen -> von Hand schliessen
    for a, b in (CLOSE):
        pa = board.FindFootprintByReference(a[0]).FindPadByNumber(a[1])
        pb = board.FindFootprintByReference(b[0]).FindPadByNumber(b[1])
        assert pa.GetNetname() == pb.GetNetname()
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(pa.GetPosition())
        t.SetEnd(pb.GetPosition())
        t.SetLayer(pcbnew.B_Cu)
        t.SetWidth(MM(0.4))
        t.SetNet(pa.GetNet())
        board.Add(t)
    # diese Massepads sitzen auf der Unterseite in einer schmalen Kupferinsel -> vollflaechig anbinden
    for ref, num in SOLID:
        board.FindFootprintByReference(ref).FindPadByNumber(num).SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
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
    {"sch": make_sch, "place": place, "finish": finish}[sys.argv[1]](*sys.argv[2:])
