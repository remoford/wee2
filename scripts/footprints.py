"""The project's footprint library, kicad/wee2.pretty: one footprint per part
type in the board's source that isn't a passive, fetched from LCSC's EasyEDA
library by the part's lcsc attribute (the library atopile took its footprints
from), named after the part's module, so kicad_netlist.py's wee2:<module> finds it.

    python3 scripts/footprints.py          fetch the missing ones (needs easyeda2kicad:
                                           make kicad-run CMD="python3 scripts/footprints.py")
    python3 scripts/footprints.py --check  only check: every part's pads are in its footprint

A footprint already in kicad/wee2.pretty is kept: edit it there, or delete it
to fetch it again. Footprints are committed, so a board builds without the network.
"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import svboard  # noqa: E402
import kicad_netlist  # noqa: E402

LIB = svboard.ROOT / "kicad" / "wee2.pretty"


def pads_of(mod_file: Path) -> set[str]:
    return set(re.findall(r'\(pad\s+"?([^"\s)]*)"?\s', mod_file.read_text())) - {""}


def strip_models(text: str) -> str:
    """Drop (model ...): easyeda2kicad points them at its temporary folder."""
    out, i = "", 0
    while (j := text.find("(model ", i)) >= 0:
        k, depth = j, 0
        while True:
            depth += text[k] == "("
            depth -= text[k] == ")"
            k += 1
            if depth == 0:
                break
        out += text[i:j].rstrip(" \t")
        i = k
        while i < len(text) and text[i] in " \t":
            i += 1
        if i < len(text) and text[i] == "\n" and out.endswith("\n"):
            i += 1
    return out + text[i:]


def fetch(lcsc: str, name: str) -> Path:
    with tempfile.TemporaryDirectory() as d:
        r = subprocess.run(["easyeda2kicad", "--footprint", "--lcsc_id", lcsc, "--output", f"{d}/lib"],
                           capture_output=True, text=True)
        got = list(Path(d).glob("lib.pretty/*.kicad_mod"))
        if r.returncode or len(got) != 1:
            sys.exit(f"{name} ({lcsc}): easyeda2kicad failed:\n{r.stdout}{r.stderr}")
        text = got[0].read_text()
        old = got[0].stem
        text = re.sub(r'^\((footprint|module)\s+"?[^"\s]+"?', rf'(\1 "{name}"', text, count=1)
        text = text.replace(f'"{old}"', f'"{name}"', 1) if f'"{old}"' in text else text
        out = LIB / f"{name}.kicad_mod"
        out.write_text(strip_models(text))
        print(f"  {name}: {lcsc} ({old})")
        return out


def main():
    check_only = "--check" in sys.argv[1:]
    b = svboard.read()
    types = {}
    for p in b.parts.values():
        fp = kicad_netlist.footprint(p)
        if fp.startswith("wee2:"):
            types.setdefault(fp[5:], []).append(p)
    LIB.mkdir(parents=True, exist_ok=True)
    errs = []
    for name, parts in sorted(types.items()):
        f = LIB / f"{name}.kicad_mod"
        if not f.exists():
            lcsc = parts[0].attrs.get("lcsc")
            if check_only or not lcsc:
                errs.append(f"{name}: no footprint" + ("" if lcsc else " and no lcsc attribute"))
                continue
            fetch(lcsc, name)
        have = pads_of(f)
        for p in parts:
            missing = sorted({pad for _, pad, _ in p.pins} - have, key=lambda x: (len(x), x))
            if missing:
                errs.append(f"{p.ref} ({name}): pads {', '.join(missing)} not in the footprint")
    print(f"{len(types)} footprints in {LIB.relative_to(svboard.ROOT)}")
    for e in errs:
        print(" ", e)
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
