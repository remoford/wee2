"""Start the KiCad board from the source: kicad/wee2.kicad_pcb with every part
of sim/verilog/wee2_top.sv, its pads on their nets, placed where rev A had it
(atopile's layout), inside rev A's outline; no tracks. After this the board is
KiCad's: change the source, then Tools > Update PCB from Netlist
(build/kicad/wee2.net, make kicad-netlist) keeps placement and routing.

    make kicad-run CMD="/usr/bin/python3 scripts/kicad_board.py"   (KiCad's python)

Refuses to overwrite kicad/wee2.kicad_pcb (--force to). Checks every pad's
position against rev A's.
"""
import math
import sys
from pathlib import Path

import pcbnew

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "tools" / "review"))
import svboard  # noqa: E402
import kicad_netlist  # noqa: E402
from board import Board, _ref  # noqa: E402  (atopile's layout)

ROOT = svboard.ROOT
KDIR = ROOT / "kicad"
PCB = KDIR / "wee2.kicad_pcb"
ORIGIN = (100.0, 100.0)   # rev A's (0, 0), on the page
SYSLIB = Path("/usr/share/kicad/footprints")


def at(x, y):
    """rev A (y up, mm) -> KiCad (y down, nm)."""
    return pcbnew.VECTOR2I_MM(ORIGIN[0] + x, ORIGIN[1] - y)


def load(fpid: str):
    lib, name = fpid.split(":", 1)
    path = KDIR / "wee2.pretty" if lib == "wee2" else SYSLIB / f"{lib}.pretty"
    fp = pcbnew.FootprintLoad(str(path), name)
    if fp is None:
        sys.exit(f"no footprint {fpid} in {path}")
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    return fp


def pad_error(fp, revA, ref) -> float:
    """The furthest any pad of fp is from rev A's, in mm."""
    worst = 0.0
    for pad in fp.Pads():
        want = revA.pad_pos(f"{ref}.{pad.GetNumber()}")
        if want is None:
            continue
        got, w = pad.GetPosition(), at(*want)
        worst = max(worst, math.hypot(got.x - w.x, got.y - w.y) / 1e6)
    return worst


def rules(board):
    """The design rules src/main.ato gave rev A (inside JLCPCB's)."""
    mm = pcbnew.FromMM
    ds = board.GetDesignSettings()
    ds.m_MinClearance = mm(0.127)
    ds.m_TrackMinWidth = mm(0.127)
    ds.m_MinConn = mm(0.12)
    ds.m_CopperEdgeClearance = mm(0.3)
    ds.m_MinThroughDrill = mm(0.3)
    ds.m_ViasMinSize = mm(0.6)
    ds.m_ViasMinAnnularWidth = mm(0.15)
    ds.m_HoleClearance = mm(0.25)
    ds.m_HoleToHoleMin = mm(0.5)
    ds.m_SilkClearance = mm(0.15)
    nc = ds.m_NetSettings.GetDefaultNetclass()
    nc.SetClearance(mm(0.127))
    nc.SetTrackWidth(mm(0.2))
    nc.SetViaDiameter(mm(0.6))
    nc.SetViaDrill(mm(0.3))


def outline(board, revA):
    o = next(v for v in revA.proj.values() if v.get("__type__", "").endswith("BoardOutline"))
    m = revA.man[_ref(o["manufacturing_operations"][0])]
    s = revA.shp[_ref(m["shape"])]
    if not s["__type__"].endswith("Rectangle") or s["rotation_deg"]:
        sys.exit(f"rev A's outline is a {s['__type__']}: only an upright rectangle is handled")
    cx, cy = s["center"]["x_pm"] / 1e9, s["center"]["y_pm"] / 1e9
    w, h = s["width_pm"] / 1e9, s["height_pm"] / 1e9
    corners = [(cx - w / 2, cy - h / 2), (cx + w / 2, cy - h / 2), (cx + w / 2, cy + h / 2), (cx - w / 2, cy + h / 2)]
    for (x0, y0), (x1, y1) in zip(corners, corners[1:] + corners[:1]):
        seg = pcbnew.PCB_SHAPE(board)
        seg.SetShape(pcbnew.SHAPE_T_SEGMENT)
        seg.SetStart(at(x0, y0))
        seg.SetEnd(at(x1, y1))
        seg.SetLayer(pcbnew.Edge_Cuts)
        seg.SetWidth(pcbnew.FromMM(0.15))
        board.Add(seg)
    return w, h


def main():
    if PCB.exists() and "--force" not in sys.argv[1:]:
        sys.exit(f"{PCB.relative_to(ROOT)} exists: it is KiCad's now (--force to start it again)")
    sv = svboard.read()
    errs = svboard.check(sv)
    if errs:
        sys.exit("wee2_top.sv: " + "; ".join(errs[:5]))
    revA = Board()

    KDIR.mkdir(exist_ok=True)
    (KDIR / "fp-lib-table").write_text(
        '(fp_lib_table\n  (version 7)\n'
        '  (lib (name "wee2")(type "KiCad")(uri "${KIPRJMOD}/wee2.pretty")(options "")(descr "wee2\'s parts, from LCSC (scripts/footprints.py)"))\n)\n')
    board = pcbnew.NewBoard(str(PCB))
    board.SetCopperLayerCount(4)        # rev A's stackup: four copper layers
    rules(board)

    nets = {}
    for p in sv.parts.values():
        for _, _, n in p.pins:
            if n and n not in nets:
                ni = pcbnew.NETINFO_ITEM(board, n)
                board.Add(ni)
                nets[n] = ni

    worst, turned = (0.0, ""), []
    for ref in sorted(sv.parts, key=lambda r: (r.rstrip("0123456789"), int(r[len(r.rstrip("0123456789")):] or 0))):
        p = sv.parts[ref]
        fp = load(kicad_netlist.footprint(p))
        fp.SetReference(ref)
        fp.SetValue(kicad_netlist.value(p))
        fp.SetPath(pcbnew.KIID_PATH("/" + str(kicad_netlist.uuid.uuid5(kicad_netlist.NS, ref))))
        for key, attr in (("MPN", "mpn"), ("Manufacturer", "manufacturer"), ("LCSC", "lcsc"),
                          ("Address", "address"), ("Description", "value")):
            if p.attrs.get(attr):
                fp.SetField(key, p.attrs[attr])
                fld = fp.GetFieldByName(key)
                if fld:
                    fld.SetVisible(False)
        x, y, rot = revA.placement(ref)
        fp.SetPosition(at(x, y))
        # rev A's rotation; a footprint drawn turned from atopile's gets the
        # quarter turn that puts its pads where rev A's were
        best = None
        for extra in (0, 90, 180, 270):
            fp.SetOrientationDegrees(-rot + extra)
            err = pad_error(fp, revA, ref)
            if best is None or err < best[0] - 1e-6:
                best = (err, extra)
            if extra == 0 and err < 0.5:
                break
        fp.SetOrientationDegrees(-rot + best[1])
        if best[1]:
            turned.append(f"{ref} +{best[1]}°")
        pads = p.pads()
        for pad in fp.Pads():
            n = pads.get(pad.GetNumber())
            if n:
                pad.SetNet(nets[n])
        board.Add(fp)
        if best[0] > worst[0]:
            worst = (best[0], ref)

    w, h = outline(board, revA)
    pcbnew.SaveBoard(str(PCB), board)
    print(f"{len(sv.parts)} parts, {len(nets)} nets, {w:g} x {h:g} mm -> {PCB.relative_to(ROOT)}")
    print(f"pads against rev A: worst {worst[0]:.3f} mm ({worst[1]}); "
          f"turned from rev A's rotation: {', '.join(turned) or 'none'}")


if __name__ == "__main__":
    main()
