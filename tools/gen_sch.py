"""Erzeugt movcol.kicad_sch (Stereo) aus original/movcol.kicad_sch (Mono).

- linker Kanal = Originalschaltung, rechter Kanal = identische Kopie (Bauteilnummern +100)
- IC1/IC2 (Doppel-OPVs): Haelfte A = links, Haelfte B = rechts
- R5/C7 (Siebung der negativen Schiene) und C8 gemeinsam
- Simulations-Stromquelle I1 ("other channel") entfaellt, V1..V3 nur Simulation (nicht auf der Platine)
- Versorgungsklemme J3, Footprints fuer alle Bauteile
"""
import copy
import os
import re
import uuid

from sexp import Q, parse, dump_top, find, findall

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, "original", "movcol.kicad_sch")
DST = os.path.join(ROOT, "movcol.kicad_sch")
DY = 180.0

EMITTER_X = (102.62, 127.62, 152.62)      # Emitteranschluesse von Tr1..Tr3 im Originalblatt
EMITTER_R = "10"                          # Ohm; gleicht die Stromaufteilung der drei Transistoren aus
CH_LABELS = {"IN", "B", "E", "COLL", "OUT1", "OUT", "SERVO"}
RAIL = "VNEG_FILT"
SHARED_REFS = {"R5", "C7", "I1", "C8", "V1", "V2", "V3"}
SHARED_PWR_POS = {
    (125, 172.62), (85, 172.62), (102.62, 172.62), (40, 166.19), (40, 173.81),
    (20, 186.19), (20, 193.81), (35, 186.19), (35, 193.81), (12, 120.81),
    (187.46, 142.38), (187.46, 157.62), (187.46, 182.38), (187.46, 197.62),
}
SHARED_WIRES = {
    ((85, 165), (102.62, 165)), ((102.62, 165), (115, 165)), ((115, 165), (125, 165)),
}
SHARED_TEXT = ("other channel", "Power to op-amps", "Simulation", "MC head amplifier")

FP_R = "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal"
FP_CDISC = "Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P5.00mm"
FP_CFILM = "Capacitor_THT:C_Rect_L7.2mm_W5.5mm_P5.00mm_FKS2_FKP2_MKS2_MKP2"
FP_BY_VALUE = {
    "470p": FP_CDISC, "100p": FP_CDISC, "15p": FP_CDISC,
    "100n": FP_CFILM, "1u": FP_CFILM, "2u2": FP_CFILM,
    "220u": "Capacitor_THT:CP_Radial_D8.0mm_P3.50mm",
    "47u": "Capacitor_THT:CP_Radial_D6.3mm_P2.50mm",
}
FP_TERM2 = "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal"
FP_TERM3 = "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal"


_N = [0]


def uid():
    """Reproduzierbare UUIDs, damit Schaltbild und Platine bei jedem Lauf zusammenpassen."""
    _N[0] += 1
    return uuid.uuid5(uuid.NAMESPACE_URL, "movcol-stereo-%d" % _N[0])


def num(s):
    return round(float(s), 4)


def fmt(v):
    s = ("%.4f" % v).rstrip("0").rstrip(".")
    return s if s not in ("-0", "") else "0"


def prop(sym, name):
    for p in findall(sym, "property"):
        if p[1] == name:
            return p
    return None


def ref_of(sym):
    return str(prop(sym, "Reference")[2])


def pos_of(item):
    a = find(item, "at")
    return (num(a[1]), num(a[2]))


def wire_key(w):
    pts = findall(find(w, "pts"), "xy")
    return tuple((num(p[1]), num(p[2])) for p in pts)


def shift(node, dx, dy):
    if isinstance(node, list):
        if node and node[0] in ("at", "xy") and len(node) >= 3:
            node[1] = fmt(float(node[1]) + dx)
            node[2] = fmt(float(node[2]) + dy)
        for x in node:
            shift(x, dx, dy)


def new_uuids(node):
    if isinstance(node, list):
        if node and node[0] == "uuid":
            node[1] = Q(str(uid()))
        for x in node:
            new_uuids(x)


def set_ref(sym, new):
    prop(sym, "Reference")[2] = Q(new)
    inst = find(find(find(sym, "instances"), "project"), "path")
    find(inst, "reference")[1] = Q(new)


def set_flag(sym, key, val):
    find(sym, key)[1] = val


def set_fp(sym, fp):
    prop(sym, "Footprint")[2] = Q(fp)


def right_ref(ref):
    if ref.startswith("#PWR"):
        return "#PWR1%02d" % int(ref[4:])
    m = re.match(r"([A-Za-z]+)(\d+)$", ref)
    return "%s%d" % (m.group(1), int(m.group(2)) + 100)


def footprint_for(ref, value):
    if ref.startswith("#") or re.match(r"[VI]\d+$", ref):
        return None
    if ref.startswith("Tr"):
        return "Package_TO_SOT_THT:TO-92_Inline"
    if ref.startswith("IC"):
        return "Package_DIP:DIP-8_W7.62mm_Socket"     # gesockelt, damit die OPVs tauschbar sind
    if ref.startswith("JP"):
        return "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical"
    if ref == "J3":
        return FP_TERM3
    if ref.startswith("J"):
        return FP_TERM2
    if ref.startswith("R"):
        return FP_R
    if ref.startswith("D"):
        return "Diode_THT:D_DO-41_SOD81_P10.16mm_Horizontal"
    if ref in ("C9", "C10", "C11", "C12"):
        return FP_CDISC
    if ref.startswith("C"):
        return FP_BY_VALUE[value]
    raise ValueError(ref)


def main():
    tree = parse(open(SRC, encoding="utf-8").read())
    find(tree, "paper")[1] = Q("A2")
    tb = find(tree, "title_block")
    find(tb, "title")[1] = Q("Moving-coil head amplifier - stereo")
    tb.append(parse('(comment 2 "Stereo: left = original channel, right = identical copy (refs +100)")'))

    # ---- Symbolbibliothek -------------------------------------------------
    libs = find(tree, "lib_symbols")
    for s in findall(libs, "symbol"):
        if s[1] == "movcol:Opamp":
            s.append(parse(
                '(symbol "Opamp_2_1" '
                '(pin output line (at 7.62 0 180) (length 2.54) (name "~" (effects (font (size 1.27 1.27)))) (number "7" (effects (font (size 1.27 1.27))))) '
                '(pin input line (at -7.62 2.54 0) (length 2.54) (name "-" (effects (font (size 1.27 1.27)))) (number "6" (effects (font (size 1.27 1.27))))) '
                '(pin input line (at -7.62 -2.54 0) (length 2.54) (name "+" (effects (font (size 1.27 1.27)))) (number "5" (effects (font (size 1.27 1.27))))))'))
    pin = ('(pin passive line (at 0 %s 180) (length 2.54) (name "%s" (effects (font (size 1.27 1.27)))) '
           '(number "%d" (effects (font (size 1.27 1.27)))))')
    circ = '(circle (center -3.81 %s) (radius 1.27) (stroke (width 0.254) (type default)) (fill (type none)))'
    libs.append(parse(
        '(symbol "movcol:Conn_3" (pin_names (offset 1.016) hide) (exclude_from_sim yes) (in_bom yes) (on_board yes) '
        '(property "Reference" "J" (at 0 0 0) (effects (font (size 1.27 1.27)))) '
        '(property "Value" "Conn_3" (at 0 0 0) (effects (font (size 1.27 1.27)))) '
        '(property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide)) '
        '(property "Datasheet" "~" (at 0 0 0) (effects (font (size 1.27 1.27)) hide)) '
        '(symbol "Conn_3_0_1" ' + circ % "0" + circ % "-5.08" + circ % "-10.16" + ') '
        '(symbol "Conn_3_1_1" ' + pin % ("0", "+15V", 1) + pin % ("-5.08", "GND", 2) + pin % ("-10.16", "-15V", 3) + '))'))

    libs.append(parse(
        '(symbol "movcol:D" (pin_names (offset 1.016) hide) (exclude_from_sim yes) (in_bom yes) (on_board yes) '
        '(property "Reference" "D" (at 0 0 0) (effects (font (size 1.27 1.27)))) '
        '(property "Value" "D" (at 0 0 0) (effects (font (size 1.27 1.27)))) '
        '(property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide)) '
        '(property "Datasheet" "~" (at 0 0 0) (effects (font (size 1.27 1.27)) hide)) '
        '(symbol "D_0_1" (polyline (pts (xy -1.27 1.27) (xy -1.27 -1.27) (xy 1.27 0) (xy -1.27 1.27)) (stroke (width 0.254) (type default)) (fill (type none))) '
        '(polyline (pts (xy 1.27 1.27) (xy 1.27 -1.27)) (stroke (width 0.254) (type default)) (fill (type none)))) '
        '(symbol "D_1_1" (pin passive line (at 3.81 0 180) (length 2.54) (name "K" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27))))) '
        '(pin passive line (at -3.81 0 0) (length 2.54) (name "A" (effects (font (size 1.27 1.27)))) (number "2" (effects (font (size 1.27 1.27)))))))'))
    libs.append(parse(
        '(symbol "movcol:PWR_FLAG" (power) (pin_numbers hide) (pin_names (offset 0) hide) (exclude_from_sim yes) (in_bom no) (on_board no) '
        '(property "Reference" "#FLG" (at 0 0 0) (effects (font (size 1.27 1.27)) hide)) '
        '(property "Value" "PWR_FLAG" (at 0 0 0) (effects (font (size 1.27 1.27)) hide)) '
        '(property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide)) '
        '(property "Datasheet" "~" (at 0 0 0) (effects (font (size 1.27 1.27)) hide)) '
        '(symbol "PWR_FLAG_0_1" (polyline (pts (xy 0 0) (xy 0 -1.27) (xy -1.016 -1.905) (xy 0 -2.54) (xy 1.016 -1.905) (xy 0 -1.27)) (stroke (width 0.2) (type default)) (fill (type none)))) '
        '(symbol "PWR_FLAG_1_1" (pin power_out line (at 0 0 90) (length 0) (name "pwr" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27)))))))'))

    # ---- Elemente sortieren ----------------------------------------------
    head, items, tail = [], [], []
    seen_lib = False
    for x in tree:
        if isinstance(x, list) and x[0] == "lib_symbols":
            seen_lib = True
            head.append(x)
        elif not seen_lib or not isinstance(x, list):
            head.append(x)
        elif x[0] == "sheet_instances":
            tail.append(x)
        else:
            items.append(x)

    # ---- Emitterwiderstaende R16..R18: je einer zwischen Emitter und gemeinsamem Emitterknoten ----
    r7 = next(it for it in items if it[0] == "symbol" and ref_of(it) == "R7")
    added = []
    for i, tx in enumerate(EMITTER_X):
        w = next(it for it in items if it[0] == "wire" and set(wire_key(it)) == {(tx, 94.92), (tx, 85.0)})
        for p in findall(find(w, "pts"), "xy"):
            if num(p[2]) == 85.0:
                p[2] = fmt(93.81)                 # Emitter -> unterer Anschluss des Widerstands
        added.append(parse('(wire (pts (xy %s 86.19) (xy %s 85)) (stroke (width 0) (type default)) (uuid "%s"))'
                           % (fmt(tx), fmt(tx), uid())))
        r = copy.deepcopy(r7)
        ox, oy = pos_of(r)
        shift(r, tx - ox, 90.0 - oy)
        new_uuids(r)
        set_ref(r, "R%d" % (16 + i))
        prop(r, "Value")[2] = Q(EMITTER_R)
        sp = prop(r, "Sim.Params")
        if sp is not None:
            sp[2] = Q("r=%s" % EMITTER_R)
        added.append(r)
    items.extend(added)

    left, shared, right = [], [], []
    templates = {}
    for it in items:
        kind = it[0]
        is_shared = False
        if kind == "symbol":
            ref = ref_of(it)
            lib = str(find(it, "lib_id")[1])
            if ref.startswith("#PWR"):
                templates.setdefault(lib, it)
                is_shared = pos_of(it) in SHARED_PWR_POS
                if pos_of(it) == (125, 172.62):
                    continue                      # GND der Sim-Stromquelle I1
            elif ref in SHARED_REFS:
                is_shared = True
                if ref == "I1":
                    continue                      # ersetzt durch den echten rechten Kanal
                if ref in ("V1", "V2", "V3"):     # nur Simulation
                    set_flag(it, "on_board", "no")
                    set_flag(it, "in_bom", "no")
                if ref == "C8":
                    templates["C8"] = it
                if ref == "C7":                   # Elko war verpolt: + gehoert an Masse (Schiene ist negativ)
                    find(it, "at")[3] = "180"
            if ref == "C2":                       # 220u ist ein Elko: + zum Eingang (0 V), - zur Basis (-0,6 V)
                find(it, "lib_id")[1] = Q("movcol:C_Polarized")
        elif kind == "wire":
            k = wire_key(it)
            if k == ((115, 165), (125, 165)):
                continue
            is_shared = k in SHARED_WIRES
        elif kind == "junction":
            is_shared = pos_of(it) == (102.62, 165)
        elif kind == "label":
            name = str(it[1])
            if name == "To_other_channel":
                it[1] = Q(RAIL)
                templates["label"] = it
                is_shared = True
            elif name == "IN" and pos_of(it) == (12, 113.19):
                it[1] = Q("IN_L")
                is_shared = True
        elif kind == "text":
            templates.setdefault("text", it)
            if str(it[1]).startswith("other channel"):
                continue
            is_shared = str(it[1]).startswith(SHARED_TEXT)
        if is_shared:
            shared.append(it)
            continue

        # rechter Kanal = Kopie
        cp = copy.deepcopy(it)
        shift(cp, 0, DY)
        new_uuids(cp)
        if kind == "symbol":
            ref = ref_of(it)
            if ref.startswith("IC"):
                find(cp, "unit")[1] = "2"
                inst = find(find(find(cp, "instances"), "project"), "path")
                find(inst, "unit")[1] = "2"
                pinmap = {"1": "7", "2": "6", "3": "5"}
                for p in findall(cp, "pin"):
                    if str(p[1]) in pinmap:
                        p[1] = Q(pinmap[str(p[1])])
                    else:
                        cp.remove(p)
                sp = prop(cp, "Sim.Pins")
                if sp is not None:
                    sp[2] = Q("5=inp 6=inn 7=out 8=vp 4=vn")
            else:
                set_ref(cp, right_ref(ref))
            if ref in ("J1", "J2"):
                v = prop(cp, "Value")
                v[2] = Q(str(v[2]) + " R")
                v = prop(it, "Value")
                v[2] = Q(str(v[2]) + " L")
        elif kind == "label":
            name = str(it[1])
            assert name in CH_LABELS, name
            cp[1] = Q(name + "_R")
            it[1] = Q(name + "_L")
        left.append(it)
        right.append(cp)

    extra = []

    def from_template(key, x, y, **kw):
        t = copy.deepcopy(templates[key])
        ox, oy = pos_of(t)
        shift(t, x - ox, y - oy)
        new_uuids(t)
        if key in ("label", "text"):
            t[1] = Q(kw["name"])
        else:
            set_ref(t, kw["ref"])
        extra.append(t)
        return t

    def wire(x1, y1, x2, y2):
        extra.append(parse('(wire (pts (xy %s %s) (xy %s %s)) (stroke (width 0) (type default)) (uuid "%s"))'
                           % (fmt(x1), fmt(y1), fmt(x2), fmt(y2), uid())))

    # R4 des rechten Kanals an die gemeinsame gesiebte Schiene
    from_template("label", 102.62, 165 + DY, name=RAIL)

    # Versorgungsklemme J3
    jx, jy = 60.0, 185.0
    root_uuid = str(find(tree, "uuid")[1])
    j3 = parse(
        '(symbol (lib_id "movcol:Conn_3") (at %s %s 0) (unit 1) (exclude_from_sim yes) (in_bom yes) (on_board yes) (dnp no) (uuid "%s") '
        '(property "Reference" "J3" (at 51 181 0) (effects (font (size 1.27 1.27)) (justify left))) '
        '(property "Value" "Supply +15V / GND / -15V" (at 51 178 0) (effects (font (size 1.27 1.27)) (justify left))) '
        '(property "Footprint" "" (at %s %s 0) (effects (font (size 1.27 1.27)) (justify left) hide)) '
        '(property "Datasheet" "~" (at %s %s 0) (effects (font (size 1.27 1.27)) (justify left) hide)) '
        '(pin "1" (uuid "%s")) (pin "2" (uuid "%s")) (pin "3" (uuid "%s")) '
        '(instances (project "movcol" (path "/%s" (reference "J3") (unit 1)))))'
        % (fmt(jx), fmt(jy), uid(), fmt(jx), fmt(jy), fmt(jx), fmt(jy),
           uid(), uid(), uid(), root_uuid))
    extra.append(j3)
    def symbol(lib, x, y, rot, ref, value, npins, hide_ref=False):
        hide = " hide" if hide_ref else ""
        pins = " ".join('(pin "%d" (uuid "%s"))' % (i + 1, uid()) for i in range(npins))
        s = parse(
            '(symbol (lib_id "%s") (at %s %s %d) (unit 1) (exclude_from_sim yes) (in_bom %s) (on_board %s) (dnp no) (uuid "%s") '
            '(property "Reference" "%s" (at %s %s 0) (effects (font (size 1.27 1.27))%s)) '
            '(property "Value" "%s" (at %s %s 0) (effects (font (size 1.27 1.27))%s)) '
            '(property "Footprint" "" (at %s %s 0) (effects (font (size 1.27 1.27)) hide)) '
            '(property "Datasheet" "~" (at %s %s 0) (effects (font (size 1.27 1.27)) hide)) '
            '%s (instances (project "movcol" (path "/%s" (reference "%s") (unit 1)))))'
            % (lib, fmt(x), fmt(y), rot, "no" if hide_ref else "yes", "no" if hide_ref else "yes", uid(),
               ref, fmt(x), fmt(y - 3), hide, value, fmt(x), fmt(y + 3.2), hide,
               fmt(x), fmt(y), fmt(x), fmt(y), pins, root_uuid, ref))
        extra.append(s)
        return s

    # Verpolschutz: je eine Schottky-Diode in Reihe zu +15 V und -15 V
    dx = 67.81
    wire(jx, jy, dx - 3.81, jy)
    symbol("movcol:D", dx, jy, 0, "D1", "1N5819", 2)
    wire(dx + 3.81, jy, 74, jy)
    wire(74, jy, 78, jy)
    symbol("movcol:PWR_FLAG", 74, jy, 0, "#FLG01", "PWR_FLAG", 1, hide_ref=True)
    from_template("movcol:+15V", 78, jy, ref="#PWR201")
    wire(jx, jy + 5.08, 82, jy + 5.08)
    wire(82, jy + 5.08, 88, jy + 5.08)
    symbol("movcol:PWR_FLAG", 82, jy + 5.08, 0, "#FLG02", "PWR_FLAG", 1, hide_ref=True)
    from_template("movcol:GND", 88, jy + 5.08, ref="#PWR202")
    wire(jx, jy + 10.16, dx - 3.81, jy + 10.16)
    symbol("movcol:D", dx, jy + 10.16, 180, "D2", "1N5819", 2)
    wire(dx + 3.81, jy + 10.16, 74, jy + 10.16)
    wire(74, jy + 10.16, 78, jy + 10.16)
    symbol("movcol:PWR_FLAG", 74, jy + 10.16, 0, "#FLG03", "PWR_FLAG", 1, hide_ref=True)
    from_template("movcol:-15V", 78, jy + 10.16, ref="#PWR203")

    # Abblockkondensatoren 100 nF je Schiene nach Masse, direkt an IC1 und IC2
    for i, (cref, top, bot) in enumerate((("C9", "movcol:+15V", "movcol:GND"), ("C10", "movcol:GND", "movcol:-15V"),
                                          ("C11", "movcol:+15V", "movcol:GND"), ("C12", "movcol:GND", "movcol:-15V"))):
        cx, cy = 30 + 12 * i, 148
        c = from_template("C8", cx, cy, ref=cref)
        prop(c, "Value")[2] = Q("100n")
        sp = prop(c, "Sim.Params")
        if sp is not None:
            sp[2] = Q("c=1e-07")
        t = from_template(top, cx, cy - 3.81, ref="#PWR2%02d" % (10 + 2 * i))
        if top.endswith("GND"):
            find(t, "at")[3] = "180"
            prop(t, "Value")[1:] = prop(t, "Value")[1:3] + [parse("(at %s %s 0)" % (fmt(cx + 1.5), fmt(cy - 6)))] + prop(t, "Value")[4:]
        from_template(bot, cx, cy + 3.81, ref="#PWR2%02d" % (11 + 2 * i))
    from_template("text", 26, 138, name="100n supply decoupling: C9/C10 at IC1, C11/C12 at IC2")

    t = from_template("text", 20, 50, name="LEFT CHANNEL  (IC1A / IC2A)")
    t2 = from_template("text", 20, 50 + DY, name="RIGHT CHANNEL  (IC1B / IC2B, identical to left, refs +100)")
    for x in (t, t2):
        find(find(find(x, "effects"), "font"), "size")[1:] = ["2.5", "2.5"]
    from_template("text", 46, 204.5, name="J3 = supply terminal, D1/D2 = reverse polarity protection; R5/C7, C8..C12 shared by both channels")
    for it in shared:
        if it[0] == "text" and str(it[1]).startswith("Simulation"):
            it[1] = Q("Simulation only (not on PCB): V1/V2 = +-15V supplies, V3 = AC input (left)")
            find(it, "at")[2] = "209"

    # ---- Footprints -------------------------------------------------------
    allitems = left + shared + right + extra
    for it in allitems:
        if it[0] == "symbol":
            fp = footprint_for(ref_of(it), str(prop(it, "Value")[2]))
            if fp:
                set_fp(it, fp)

    out = head + allitems + tail
    open(DST, "w", encoding="utf-8").write(dump_top(out))
    print("geschrieben:", DST, "| Elemente:", len(allitems))


if __name__ == "__main__":
    main()
