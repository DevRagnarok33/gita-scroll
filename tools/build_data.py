"""Build app/data/gita.json from the public-domain gita/gita dataset.

Usage: python tools/build_data.py <dir with verse.json, translation.json, chapters.json>
Source: https://github.com/gita/gita (Unlicense)
"""
import json, re, sys, pathlib

src = pathlib.Path(sys.argv[1])
load = lambda f: json.load(open(src / f, encoding="utf8"))
verses, trans, chapters = load("verse.json"), load("translation.json"), load("chapters.json")

EN = "Swami Sivananda"
tr = {(t["verse_id"], t["authorName"]): t["description"] for t in trans}

# Plain English and simple Hindi written for this app, one file per chapter (tools/plain_en|plain_hi/NN.txt,
# lines "verse|text"), so new readers can follow them. English is based on the Sivananda translation.
def load_plain(folder):
    out = {}
    for f in sorted((pathlib.Path(__file__).parent / folder).glob("[0-9][0-9].txt")):
        for line in f.read_text(encoding="utf8").splitlines():
            if line.strip():
                n, text = line.split("|", 1)
                out[(int(f.stem), int(n))] = text.replace('"', "").strip()  # one verse per screen: speech quotes would open on one card and close on another
    return out
plain, plain_hi = load_plain("plain_en"), load_plain("plain_hi")

def clean(s):
    s = re.sub(r"।।\s*\d+\.\d+(\s*-+\s*\d+\.\d+)?\s*।{1,2}", "", s)  # verse-number markers, incl. ranges "1.17 -- 1.18"
    s = re.sub(r"\(टिप्पणी[^)]*\)", "", s)               # footnote refs
    s = s.replace("\xa0", " ")
    return re.sub(r"\n\s*\n+", "\n", re.sub(r"[ \t]+", " ", s)).strip()

out = {
    "source": "Sanskrit and word meanings: github.com/gita/gita (Unlicense). English (based on " + EN + ") and Hindi: simple versions written for Gita Scroll",
    "chapters": [
        {"n": c["chapter_number"], "name": c["name"], "tr": c["name_translation"],
         "meaning": c["name_meaning"], "count": c["verses_count"],
         "sum_en": c["chapter_summary"], "sum_hi": c["chapter_summary_hindi"]}
        for c in sorted(chapters, key=lambda c: c["chapter_number"])
    ],
    # [chapter, verse, sanskrit, transliteration, english, hindi, word meanings]
    "verses": [
        [v["chapter_number"], v["verse_number"], re.sub(r"।(?=[^\s।])", "।\n", clean(v["text"])), v["transliteration"].strip(),
         plain[(v["chapter_number"], v["verse_number"])], plain_hi[(v["chapter_number"], v["verse_number"])], v["word_meanings"].strip()]
        for v in sorted(verses, key=lambda v: v["id"])
    ],
}

# The source groups some transliteration lines and word notes under the wrong verse; line them up with the Sanskrit.
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from realign import realign
print(f"realigned transliteration and notes in {realign(out['verses'])} verses")

# The source sometimes types the i-sign (ि) of a conjunct in visual order, before its consonant ("श्िच" for "श्चि"); browsers then draw a broken glyph.
import re
_isign = re.compile("्ि([क-ह])")
fixed = sum(1 for v in out["verses"] if _isign.search(v[2]))
for v in out["verses"]: v[2] = _isign.sub(lambda m: "्" + m.group(1) + "ि", v[2])
print(f"fixed the i-sign order in {fixed} verses")

# self-check: every verse has exactly one plain-English line, every chapter's verse count matches, no empty fields
assert len(plain) == len(plain_hi) == len(out["verses"]), f"{len(plain)} English, {len(plain_hi)} Hindi lines for {len(out['verses'])} verses"
for c in out["chapters"]:
    assert sum(1 for v in out["verses"] if v[0] == c["n"]) == c["count"], c["n"]
assert all(all(x != "" for x in v) for v in out["verses"])

dst = pathlib.Path(__file__).resolve().parent.parent / "app" / "data" / "gita.json"
dst.parent.mkdir(parents=True, exist_ok=True)
dst.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf8")
print(f"wrote {dst} ({len(out['verses'])} verses, {dst.stat().st_size // 1024} KB)")

# --- Translation languages: tools/plain_tr/<code>/NN.txt ("verse|text"), one folder per language.
# Writes app/data/tr/<code>.json (701 lines in verse order) and app/data/tr/index.json (the finished languages).
tr_dir = pathlib.Path(__file__).parent / "plain_tr"
out_dir = dst.parent / "tr"
out_dir.mkdir(exist_ok=True)
ready = ["hi"]
# release.txt lists the languages to put live (one code per line). A finished language left off it stays
# "coming soon" in the app, so languages can be released one at a time.
rel_file = tr_dir / "release.txt"
released = {l.split("#")[0].strip() for l in rel_file.read_text(encoding="utf8").splitlines()} if rel_file.exists() else None
for folder in sorted(p for p in tr_dir.glob("*") if p.is_dir()) if tr_dir.exists() else []:
    lines = load_plain(folder.relative_to(pathlib.Path(__file__).parent))
    missing = [f"{c}.{n}" for c, n, *_ in out["verses"] if (c, n) not in lines]
    if missing:
        print(f"skip {folder.name}: {len(missing)} verses still to write (first: {missing[0]})")
        continue
    if released is not None and folder.name not in released:
        print(f"hold {folder.name}: finished, add it to plain_tr/release.txt to put it live")
        (out_dir / f"{folder.name}.json").unlink(missing_ok=True)
        continue
    tr_out = {"verses": [lines[(c, n)] for c, n, *_ in out["verses"]]}
    # chapters.txt (optional): a short description of each chapter in this language, "chapter|text".
    ch_file = folder / "chapters.txt"
    if ch_file.exists():
        ch = dict(l.split("|", 1) for l in ch_file.read_text(encoding="utf8").splitlines() if l.strip())
        tr_out["chapters"] = [ch.get(str(i), "").replace('"', "").strip() for i in range(1, 19)]
    (out_dir / f"{folder.name}.json").write_text(json.dumps(tr_out,
                                                            ensure_ascii=False, separators=(",", ":")), encoding="utf8")
    ready.append(folder.name)
(out_dir / "index.json").write_text(json.dumps(ready), encoding="utf8")
print("languages ready:", ", ".join(ready))

# --- Real-life meaning by age group: tools/life/hi.txt and en.txt, "chapter.verse|teens|twenties|adults|seniors".
# Writes app/data/life.json; the reader shows the fold only on verses listed there (skip verses where a real-life
# reading makes no sense, such as the lists of warriors). Chapters in FREE are open to all; the rest unlock for Rs 101.
FREE_CHAPTERS = [1, 2]
valid = {f"{c}.{n}" for c, n, *_ in out["verses"]}
def load_life(code):
    f = pathlib.Path(__file__).parent / "life" / f"{code}.txt"
    rows = {}
    for i, line in enumerate(f.read_text(encoding="utf8").splitlines() if f.exists() else [], 1):
        if not line.strip() or line.startswith("#"):
            continue
        parts = [p.strip().replace('"', "") for p in line.split("|")]
        if len(parts) != 5 or parts[0] not in valid or not all(parts[1:]):
            raise SystemExit(f"life/{code}.txt line {i}: need chapter.verse and 4 texts")
        rows[parts[0]] = parts[1:]
    return rows
life_hi, life_en = load_life("hi"), load_life("en")
if life_hi:
    life = {k: {"hi": v, **({"en": life_en[k]} if k in life_en else {})} for k, v in life_hi.items()}
    (dst.parent / "life.json").write_text(json.dumps({"groups": ["teen", "twenties", "adult", "senior"], "free": FREE_CHAPTERS, "v": life},
                                                     ensure_ascii=False, separators=(",", ":")), encoding="utf8")
    print(f"real-life meanings: {len(life)} verses ({sum(1 for k in life if 'en' in life[k])} also in English)")
