import os
import sys
import pcbnew

KICAD_APP = os.environ.get("KICAD_APP") or next(
    (p for p in (os.path.expanduser("~/Applications/KiCad/KiCad.app"), "/Applications/KiCad/KiCad.app") if os.path.isdir(p)),
    "/Applications/KiCad/KiCad.app")
FPDIR = KICAD_APP + "/Contents/SharedSupport/footprints/"
for full in sys.argv[1:]:
    lib, name = full.split(":")
    fp = pcbnew.FootprintLoad(FPDIR + lib + ".pretty", name)
    cy = fp.GetCourtyard(pcbnew.F_CrtYd).BBox()
    mm = pcbnew.ToMM
    print(name)
    print("  courtyard x %.2f..%.2f y %.2f..%.2f" % (mm(cy.GetLeft()), mm(cy.GetRight()), mm(cy.GetTop()), mm(cy.GetBottom())))
    for p in fp.Pads():
        print("  pad", p.GetNumber(), "%.2f %.2f" % (mm(p.GetPosition().x), mm(p.GetPosition().y)),
              "size %.2f x %.2f drill %.2f" % (mm(p.GetSize().x), mm(p.GetSize().y), mm(p.GetDrillSize().x)))
