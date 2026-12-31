"""Prueft: rechter Kanal == linker Kanal (Netzliste), gemeinsame Bauteile korrekt."""
import re
import sys

txt = open(sys.argv[1], encoding="utf-8").read()
comps = {}
for m in re.finditer(r"\(\s*/\S+\s+(\S+)\s+(\S+)\s+(\S+)\s*\n((?:\s*\(\s*\S+\s+\S+\s*\)\s*\n)+)", txt):
    fp, ref, val, body = m.groups()
    pins = dict(re.findall(r"\(\s*(\S+)\s+(\S+)\s*\)", body))
    comps[ref] = (val, fp, pins)

print(len(comps), "Bauteile:", " ".join(sorted(comps)))


def norm(net, side):
    net = re.sub(r"_%s$" % side, "_X", net)
    # automatisch benannte Netze: Net-(JP104-Pad1) -> Net-(JP4-Pad1)
    def r(m):
        n = int(m.group(2))
        return "%s%d" % (m.group(1), n - 100 if side == "R" and n > 100 else n)
    return re.sub(r"(JP|IC|C|R)(\d+)", r, net)


ok = True
for ref, (val, fp, pins) in sorted(comps.items()):
    m = re.match(r"([A-Za-z]+)(\d+)$", ref)
    n = int(m.group(2))
    if n > 100:
        lref = "%s%d" % (m.group(1), n - 100)
        lval, lfp, lpins = comps[lref]
        a = {p: norm(x, "L") for p, x in lpins.items()}
        b = {p: norm(x, "R") for p, x in pins.items()}
        same = a == b and lfp == fp and lval.rstrip("_LR") == val.rstrip("_LR")
        if not same:
            ok = False
            print("ABWEICHUNG", lref, a, ref, b, lval, val)
for ref in ("IC1", "IC2", "R5", "C7", "C8", "J3", "C2", "C102", "J1", "J101"):
    print(ref, comps[ref])
missing = [r for r, c in comps.items() if c[1] == "$noname"]
print("ohne Footprint:", missing)
print("Kanaele identisch:", ok)
