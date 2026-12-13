"""Check translation folders before they go live.

Usage: python tools/check_tr.py [code ...]   (no codes = every folder in tools/plain_tr)
For each language: all 701 verses present with the English verse numbers, written in the expected script,
no line left in English or copied from the simple Hindi, and no line suspiciously short against the English.
"""
import pathlib, re, sys

TOOLS = pathlib.Path(__file__).resolve().parent
SCRIPT = {"mr": "ऀ-ॿ", "bho": "ऀ-ॿ", "gbm": "ऀ-ॿ", "bn": "ঀ-৿", "pa": "਀-੿",
          "gu": "઀-૿", "or": "଀-୿", "ta": "஀-௿", "te": "ఀ-౿", "kn": "ಀ-೿",
          "ml": "ഀ-ൿ"}

def load(folder):
    out = {}
    for f in sorted(folder.glob("[0-9][0-9].txt")):
        for i, line in enumerate(f.read_text(encoding="utf8").splitlines(), 1):
            if not line.strip():
                continue
            if "|" not in line:
                out[("bad", f.name, i)] = line
                continue
            n, text = line.split("|", 1)
            out[(int(f.stem), int(n))] = text.strip()
    return out

en, hi = load(TOOLS / "plain_en"), load(TOOLS / "plain_hi")
codes = sys.argv[1:] or sorted(p.name for p in (TOOLS / "plain_tr").iterdir() if p.is_dir())
ok_all = True
for code in codes:
    tr = load(TOOLS / "plain_tr" / code)
    bad_lines = [k for k in tr if k[0] == "bad"]
    missing = [k for k in en if k not in tr]
    extra = [k for k in tr if k not in en and k[0] != "bad"]
    empty = [k for k in en if k in tr and not tr[k]]
    quotes = [k for k in en if k in tr and '"' in tr[k]]
    rng = SCRIPT.get(code)
    wrong_script = [k for k in en if k in tr and rng and len(re.findall(f"[{rng}]", tr[k])) < 0.6 * len(re.sub(r"[\s\d.,;:!?'()\-–—]", "", tr[k]) or "x")]
    same_as_hi = [k for k in en if k in tr and tr[k] == hi.get(k)]
    short = [k for k in en if k in tr and len(tr[k]) < 0.35 * len(en[k])]
    problems = {"unparseable lines": bad_lines, "missing": missing, "extra": extra, "empty": empty, "double quotes": quotes,
                "wrong script": wrong_script, "identical to Hindi": same_as_hi, "much shorter than English": short}
    found = {k: v for k, v in problems.items() if v}
    ok = not found
    ok_all &= ok
    print(f"{code}: {len([k for k in en if k in tr])}/701 verses, {'OK' if ok else 'PROBLEMS'}")
    for name, items in found.items():
        print(f"   {name}: {len(items)} (first: {', '.join(str(x) for x in items[:5])})")
sys.exit(0 if ok_all else 1)
