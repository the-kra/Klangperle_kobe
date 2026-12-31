"""Erzeugt die Platine v3 (SMD, ICs im DIP-Sockel, 66 x 44 mm) aus dem Schaltbild.

Aufruf (mit dem Python aus dem KiCad-Paket):
  gen_pcb_v3.py sch    <movcol.kicad_sch> <v3/movcol_v3.kicad_sch>   -> Schaltbild mit SMD-Footprints
  gen_pcb_v3.py place  <netzliste.net> <out.kicad_pcb> <out.dsn>     -> Bauteile platzieren, DSN fuer den Autorouter
  gen_pcb_v3.py finish <in.kicad_pcb> <in.ses> <out.kicad_pcb>       -> Leiterbahnen uebernehmen, Masseflaechen fuellen
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

SWAP = {
    "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal": "Resistor_SMD:R_0805_2012Metric",
    "Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P5.00mm": "Capacitor_SMD:C_0805_2012Metric",
    "Capacitor_THT:C_Rect_L7.2mm_W5.5mm_P5.00mm_FKS2_FKP2_MKS2_MKP2": "Capacitor_SMD:C_1206_3216Metric",
    "Capacitor_THT:CP_Radial_D8.0mm_P3.50mm": "Capacitor_SMD:CP_Elec_6.3x7.7",
    "Capacitor_THT:CP_Radial_D6.3mm_P2.50mm": "Capacitor_SMD:CP_Elec_5x5.4",
    "Diode_THT:D_DO-41_SOD81_P10.16mm_Horizontal": "Diode_SMD:D_SOD-123",
    "Package_TO_SOT_THT:TO-92_Inline": "Package_TO_SOT_SMD:SOT-23",
    "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal":
        "TerminalBlock_Phoenix:TerminalBlock_Phoenix_PT-1,5-2-3.5-H_1x02_P3.50mm_Horizontal",
    "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal":
        "TerminalBlock_Phoenix:TerminalBlock_Phoenix_PT-1,5-3-3.5-H_1x03_P3.50mm_Horizontal",
    '"Value" "2N4403"': '"Value" "MMBT4403"',
    '"Value" "1N5819"': '"Value" "B5819W"',
    '"Sim.Pins" "1=E 2=B 3=C"': '"Sim.Pins" "1=B 2=E 3=C"',
}
OX, OY = 40.0, 40.0
W, H = 66.0, 44.0
XR = W - 5.4                 # Klemmen rechts

# linker Kanal (obere Haelfte): ref -> (x, y, Drehung); Position = Bauteilmitte (Steckbruecken: Pad 1)
TRX = (18.6, 22.4, 26.2)
JPX = [33.5 + 3.7 * k for k in range(5)]
LEFT = {
    "C1": (11.1, 13.5, 90), "R1": (13.3, 13.5, 90), "R2": (15.5, 13.5, 90), "C2": (14.6, 4.1, 0),
    "Tr1": (TRX[0], 13.5, 270), "Tr2": (TRX[1], 13.5, 270), "Tr3": (TRX[2], 13.5, 270),
    "R16": (TRX[0] - 0.95, 9.45, 270), "R17": (TRX[1] - 0.95, 9.45, 270), "R18": (TRX[2] - 0.95, 9.45, 270),
    "R7": (23.6, 6.4, 0), "C3": (23.6, 4.2, 0), "R3": (29.2, 9.4, 90), "R4": (29.2, 13.5, 270),
    "R8": (JPX[0] - 1.85, 6.2, 0), "R9": (JPX[1] - 1.85, 6.2, 0), "R10": (JPX[2] - 1.85, 6.2, 0),
    "R11": (JPX[3] - 1.85, 6.2, 0), "R12": (JPX[4] - 1.85, 6.2, 0),
    "JP1": (JPX[0], 9.2, 0), "JP2": (JPX[1], 9.2, 0), "JP3": (JPX[2], 9.2, 0), "JP4": (JPX[3], 9.2, 0), "JP5": (JPX[4], 9.2, 0),
    "R6": (35, 14.8, 0), "C4": (38.7, 14.8, 0), "R13": (42.5, 14.8, 0), "C6": (47, 14.8, 0),
    "C5": (51.7, 5, 90), "R14": (53.95, 4.3, 270), "R15": (53.95, 8.2, 270),
}
FIXED = {
    "J1": (5.4, 15.9, 270), "J101": (5.4, 24.6, 270),
    "J2": (XR, 11.84, 90), "J3": (XR, 25.5, 90), "J102": (XR, 35.66, 90),
    "IC1": (42.24, 18.19, 270), "IC2": (53.34, 18.19, 270),      # DIP-8 im Sockel, Position = Pad 1
    "D2": (52.52, 12.2, 180), "D1": (52.52, 31.8, 0),
    "C7": (20, 22, 0), "R5": (26, 22, 90), "C8": (28.6, 22, 90),
    "C10": (31.9, 19.7, 270), "C9": (31.9, 24.3, 90), "C12": (51.5, 14.8, 0), "C11": (51.5, 29.2, 180),
}
HOLES = [(3, 3), (W - 3, 3), (3, H - 3), (W - 3, H - 3)]
CLOSE = [(("JP3", "2"), ("JP4", "2"))]     # dieses gerade Stueck laesst der Autorouter offen
HIDE_REF = re.compile(r"(R|C|D|Tr|J|JP)\d")     # Bezeichner stehen im Bestueckungsplan, nicht im Aufdruck


def make_sch(src, dst):
    lines = open(src, encoding="utf-8").read().split("\n")
    q = [i for i, ln in enumerate(lines) if ln.lstrip().startswith('(symbol "movcol:Q_PNP"')]
    assert len(q) == 1
    ln = lines[q[0]]
    # SOT-23: Pad 1 = Basis, Pad 2 = Emitter (TO-92 war 1 = Emitter, 2 = Basis)
    assert ln.count('(number "1"') == 1 and ln.count('(number "2"') == 1
    lines[q[0]] = ln.replace('(number "1"', '(number "#"').replace('(number "2"', '(number "1"').replace('(number "#"', '(number "2"')
    s = "\n".join(lines)
    for old, new in SWAP.items():
        assert old in s, old
        s = s.replace(old, new)
    os.makedirs(os.path.dirname(os.path.abspath(dst)), exist_ok=True)
    open(dst, "w", encoding="utf-8").write(s)
    print("Schaltbild v3:", dst)


def placement(ref):
    if ref in FIXED:
        return FIXED[ref]
    if ref in LEFT:
        return LEFT[ref]
    m = re.match(r"([A-Za-z]+)(\d+)$", ref)
    n = int(m.group(2)) - 100
    x, y, r = placement("%s%d" % (m.group(1), n))
    if ref.startswith("JP"):
        return (x, H - y, (180 - r) % 360)
    if m.group(1) == "R" and n in (16, 17, 18):
        x += 1.9            # gespiegelter SOT-23: der Emitter liegt auf der anderen Seite
    return (x, H - y, (-r) % 360)


def place(netfile, out_pcb, out_dsn):
    import pcbnew
    from sexp import parse, find, findall
    from gen_pcb import FPDIR
    MM = pcbnew.FromMM

    def pt(x, y):
        return pcbnew.VECTOR2I(MM(OX + x), MM(OY + y))

    def text(s, x, y, size=1.0, rot=0, back=False):
        t = pcbnew.PCB_TEXT(board)
        t.SetText(s)
        t.SetLayer(pcbnew.B_SilkS if back else pcbnew.F_SilkS)
        t.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size)))
        t.SetTextThickness(MM(size * 0.15))
        t.SetPosition(pt(x, y))
        if back:
            t.SetMirrored(True)
        if rot:
            t.SetTextAngleDegrees(rot)
        board.Add(t)

    net = parse(open(netfile, encoding="utf-8").read())
    board = pcbnew.NewBoard(out_pcb)
    nc = board.GetDesignSettings().m_NetSettings.GetDefaultNetclass()
    nc.SetClearance(MM(0.2))
    nc.SetTrackWidth(MM(0.3))
    nc.SetViaDiameter(MM(0.7))
    nc.SetViaDrill(MM(0.3))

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
        if HIDE_REF.match(ref):
            r.SetVisible(False)
        elif ref.startswith("IC"):
            r.SetPosition(pt(x - 3.81, y + 3.81))

    for i, (x, y) in enumerate(HOLES):
        fp = pcbnew.FootprintLoad(FPDIR + "MountingHole.pretty", "MountingHole_2.7mm_M2.5")
        fp.SetFPID(pcbnew.LIB_ID("MountingHole", "MountingHole_2.7mm_M2.5"))
        fp.SetReference("H%d" % (i + 1))
        fp.SetValue("M2.5")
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

    text("MC Head Amp v3 - kranzlab", 40.5, 1.4, 0.9)
    text("Circuit: Douglas Self", 40.5, 2.9, 0.8)
    for k, g in enumerate(("x10", "x20", "x50", "x100", "x200")):
        text(g, JPX[k], 4.5, 0.8)
        text(g, JPX[k], H - 4.5, 0.8)
    for lbl, y in (("L", 15.9), ("GND", 19.4), ("R", 24.6), ("GND", 28.1)):
        text(lbl, 9.6, y, 0.8, rot=90)
    for lbl, y in (("GND", 8.34), ("OUT L", 11.84), ("-15V", 18.5), ("GND", 22), ("+15V", 25.5), ("GND", 32.16), ("OUT R", 35.66)):
        text(lbl, 56.0, y, 0.8, rot=90)
    # Rueckseite: dort sitzen keine Bauteile
    text("kranzlab", W / 2, 15, 3.6, back=True)
    text("MC Head Amp  -  Stereo  v3", W / 2, 22, 2.0, back=True)
    text("Circuit: Douglas Self", W / 2, 29.2, 1.6, back=True)
    text("LEFT", W / 2, 5, 1.5, back=True)
    text("RIGHT", W / 2, H - 5, 1.5, back=True)

    pcbnew.SaveBoard(out_pcb, board)
    print("platziert:", len(board.GetFootprints()), "Footprints | DSN:", pcbnew.ExportSpecctraDSN(board, out_dsn))


def finish(in_pcb, ses, out_pcb):
    import pcbnew
    MM = pcbnew.FromMM
    board = pcbnew.LoadBoard(in_pcb)
    print("SES importiert:", pcbnew.ImportSpecctraSES(board, ses), "| Leiterbahnsegmente:", len(board.GetTracks()))
    for a, b in CLOSE:
        pa = board.FindFootprintByReference(a[0]).FindPadByNumber(a[1])
        pb = board.FindFootprintByReference(b[0]).FindPadByNumber(b[1])
        assert pa.GetNetname() == pb.GetNetname()
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(pa.GetPosition())
        t.SetEnd(pb.GetPosition())
        t.SetLayer(pcbnew.F_Cu)
        t.SetWidth(MM(0.3))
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
        z.SetThermalReliefGap(MM(0.3))
        z.SetThermalReliefSpokeWidth(MM(0.4))
        board.Add(z)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(out_pcb, board)
    print("gespeichert:", out_pcb)


if __name__ == "__main__":
    {"sch": make_sch, "place": place, "finish": finish}[sys.argv[1]](*sys.argv[2:])
