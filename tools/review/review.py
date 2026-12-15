"""Pre-order checks for a board of the family (make review). Each writes a
report to build/review/; review.txt lists what needs a person's attention.
What these can't do (read datasheets, check stock) is listed at the end.

    python3 tools/review/review.py
"""
import collections, math, pathlib, re, subprocess, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from board import Board, ref_key, pad_key, report, FAB, ROOT
import config
import gerber

flags = []


def flag(section, text):
    flags.append(f"[{section}] {text}")


def nets(b):
    lines = [f"{n}: {' '.join(ps)}" for n, ps in sorted(b.nets.items())]
    report("nets.txt", lines)
    by_part = collections.defaultdict(list)
    for p, n in b.pad_net.items():
        by_part[p.split(".")[0]].append((p, n))
    lines = []
    for des in sorted(by_part, key=ref_key):
        lines.append(f"== {des} {b.bom.get(des, {}).get('Partnumber', '')}")
        lines += [f"  {p.split('.', 1)[1]:>6} {n}" for p, n in sorted(by_part[des], key=lambda t: pad_key(t[0]))]
    report("pins.txt", lines)
    # pins with no connection: usually intended (unused channels, NC pins);
    # read the list, and put any that must be tied in config.POWER_UP_DRIVES
    report("unconnected.txt", sorted((f"{ps[0]:12s} (net {n})" for n, ps in b.nets.items() if len(ps) == 1),
                                     key=lambda l: pad_key(l.split()[0])))


def passives(b):
    lines = []
    for des in sorted(b.bom, key=ref_key):
        if des[0] in "RCLF" and not des.startswith(("CN",)):
            r = b.bom[des]
            lines.append(f"{des:5s} {(r['Comment'] or r['Partnumber'])[:28]:28s} "
                         f"{b.pad_net.get(des + '.1', '-')} -- {b.pad_net.get(des + '.2', '-')}")
    report("passives.txt", lines)


def rotations(b):
    lines = ["part   CPL  layout  pin 1 at        (multi-pin parts)"]
    for des in sorted(b.footprints, key=ref_key):
        fp = b.footprints[des]
        if des not in b.cpl or "pick_and_place" not in fp:
            continue
        x, y, lay = b.placement(des)
        cpl = float(b.cpl[des]["Rotation"])
        npads = len(fp.get("pads", []))
        p1 = b.pad_pos(f"{des}.1")
        where = ""
        if p1 and npads > 2:
            dx, dy = p1[0] - x, p1[1] - y
            where = ("top" if dy > 0.05 else "bottom" if dy < -0.05 else "middle") + "-" + \
                    ("right" if dx > 0.05 else "left" if dx < -0.05 else "centre")
        diff = (cpl - lay) % 360
        lines.append(f"{des:6s} {cpl:4.0f}  {lay:4.0f}    {where}")
        if diff and npads > 2:
            flag("rotations", f"{des} ({b.bom.get(des, {}).get('Partnumber', '')}): CPL {cpl:.0f} vs layout {lay:.0f}; pin 1 should be {where}")
    report("rotations.txt", lines)


def decoupling(b):
    caps = [p for n in config.SUPPLIES for p in b.nets.get(n, []) if p.startswith("C")]
    lines = []
    for n in config.SUPPLIES:
        ncaps = [c for c in b.nets.get(n, []) if c.startswith("C")]
        for p in b.nets.get(n, []):
            if p[0] in "CRLF" or not b.pad_pos(p):
                continue
            pp = b.pad_pos(p)
            best = min(((math.dist(pp, b.pad_pos(c)), c) for c in ncaps if b.pad_pos(c)), default=(999, "-"))
            lines.append(f"{p:9s} {n:24s} nearest capacitor {best[1]:7s} {best[0]:5.1f} mm")
            if best[0] > config.DECOUPLING_LIMIT_MM:
                flag("decoupling", f"{p} ({n}): nearest capacitor {best[1]} at {best[0]:.1f} mm")
    report("decoupling.txt", sorted(lines, key=lambda l: -float(l.split()[-2])))


def drives(b):
    lines = []
    for des, pins in config.POWER_UP_DRIVES.items():
        for pad, what in sorted(pins.items(), key=lambda t: int(t[0])):
            net = b.pad_net.get(f"{des}.{pad}", "(unconnected)")
            others = [p for p in b.nets.get(net, []) if p != f"{des}.{pad}"]
            lines.append(f"{des}.{pad:>3} {what:48s} net {net}: {' '.join(others)}")
            ics = [p for p in others if re.match(r"(U|OSC|X|J|CN|USBC)", p)]
            if "output" in what and ics:
                flag("drives", f"{des}.{pad} ({what}) shares net {net} with {' '.join(ics)}: check nothing else drives it")
            if net == "(unconnected)" and "PWRSAV" in what:
                flag("drives", f"{des}.{pad} {what}: unconnected")
            if "pull-up" in what and any(p.startswith("R") for p in others):
                flag("drives", f"{des}.{pad} ({what}) on net {net} with {' '.join(p for p in others if p[0] == 'R')}: "
                               "check the level where it meets other pull resistors")
    report("drives.txt", lines)


def coupling(b):
    layers = gerber.load(FAB / "default.gerber.zip")
    pulled = {n for n, ps in b.nets.items() if any(p[0] == "R" for p in ps)}
    victims = [n for n in config.SENSITIVE if n in b.nets]
    lines = [f"{'net':14s} {'length':>7s} {'beside':>7s} {'over/under':>10s}  neighbours"]
    for v in victims:
        tot, same, broad = gerber.coupling(layers, v, config.QUIET)
        lines.append(f"{v:14s} {tot:6.1f}mm {sum(same.values()):6.1f}mm {sum(broad.values()):9.1f}mm  "
                     + ", ".join(f"{k} {x:.1f}" for k, x in (same + broad).most_common(4)))
        for k, x in (same + broad).items():
            if x > 8 and (k in pulled or v in pulled):
                flag("coupling", f"{v} and {k}: {x:.1f} mm coupled, and one of them has a pull resistor (it may be high-impedance)")
    report("coupling.txt", lines)


def netlist(b):
    # this layout against the board's source, sim/verilog/wee2_top.sv
    r = subprocess.run([sys.executable, str(ROOT / "scripts/gen_verilog.py"), "--check"],
                       capture_output=True, text=True)
    if r.returncode:
        flag("netlist", (r.stdout + r.stderr).strip().splitlines()[0] +
             " (the layout is not of the board in the source)")


def main():
    b = Board()
    for check in (nets, passives, rotations, decoupling, drives, coupling, netlist):
        check(b)
    lines = flags + ["", "Not checked by this script (do these by hand):",
                     "- each IC's pinout against its maker's datasheet (pins.txt has the pads and nets)",
                     "- unconnected.txt: pins left open, each one meant to be",
                     "- footprints against the current datasheet revision (connectors especially)",
                     "- part stock at the fab (the BOM step of the quote)",
                     "- interface chips' power-up states beyond config.POWER_UP_DRIVES",
                     "- timing margins against datasheet figures"]
    out = report("review.txt", lines)
    print(f"{len(flags)} items need attention; reports in {out.parent}")
    for f in flags:
        print(" ", f)


if __name__ == "__main__":
    main()
