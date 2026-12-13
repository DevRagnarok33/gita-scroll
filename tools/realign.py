"""Realign transliteration and word notes with the Sanskrit text.

The gita/gita dataset's Sanskrit (verse.json "text") follows the standard verse division, but in about 60 verses its
transliteration and word meanings are grouped differently: a line, or a few words, sit under the verse before or after.
(1.5's transliteration also carries the first line of 1.6, for example.)

Fix, one chapter at a time:
1. Reduce the Sanskrit and the transliteration to the same rough sound skeleton and line them up character by character.
2. Give every transliterated word to the verse whose Sanskrit it lines up with. Line breaks inside a verse are kept.
3. Walk the word notes in order and give each one to the verse where its word appears in the realigned transliteration;
   a note that cannot be found stays with the verse of the note before it, so the order never goes backwards.
"""
import re, unicodedata
from difflib import SequenceMatcher

DV_C = dict(zip("कखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसहळ",
    "k kh g gh ṅ ch chh j jh ñ ṭ ṭh ḍ ḍh ṇ t th d dh n p ph b bh m y r l v śh ṣh s h ḷ".split()))
DV_V = dict(zip("अआइईउऊऋॠएऐओऔ", "a ā i ī u ū ṛi ṝ e ai o au".split()))
DV_M = dict(zip(["ा", "ि", "ी", "ु", "ू", "ृ", "ॄ", "े", "ै", "ो", "ौ"], "ā i ī u ū ṛi ṝ e ai o au".split()))

def roman(dv):
    out, i = [], 0
    while i < len(dv):
        ch = dv[i]; nx = dv[i + 1] if i + 1 < len(dv) else ""
        if ch in DV_C:
            out.append(DV_C[ch])
            if nx == "्": i += 1
            elif nx in DV_M: out.append(DV_M[nx]); i += 1
            else: out.append("a")
        elif ch in DV_V: out.append(DV_V[ch])
        elif ch in "ंँ": out.append("ṁ")
        elif ch == "ः": out.append("ḥ")
        elif ch == "ऽ": out.append("a")
        i += 1
    return "".join(out)

def skel(s):
    """Same rough sound skeleton as the reader's tap-a-word lookup (app.html)."""
    s = unicodedata.normalize("NFD", s)
    s = re.sub(r"[̀-ͯ]", "", s).lower()
    s = re.sub(r"[^a-z]", "", s)
    for a, b in (("h", ""), ("m", "n"), ("w", "v"), ("d", "t"), ("g", "k"), ("b", "p")):
        s = s.replace(a, b)
    return re.sub(r"(.)\1+", r"\1", s)

def notes_of(text):
    parts = re.split(r";\s*(?=[^;—]+—)", text.strip())
    return [p.strip() for p in parts if "—" in p]

def realign(verses):
    """verses: list of [chapter, verse, sanskrit, transliteration, english, hindi, notes]; fixes fields 3 and 6 in place.
    Returns the number of verses whose transliteration or notes changed."""
    changed = patch_source(verses)
    for v in verses:   # a transliteration written in Devanagari is rebuilt from the Sanskrit
        if re.search(r"[ऀ-ॿ]", v[3]):
            lines = [ln for ln in v[2].replace("।", "").split("\n") if ln.strip()]
            v[3] = "\n".join(" ".join(roman(w) for w in ln.split()) for ln in lines)
            changed += 1
    for ch in sorted({v[0] for v in verses}):
        vs = [v for v in verses if v[0] == ch]
        # Sanskrit skeleton, with the verse that owns each character
        S, s_owner = [], []
        for k, v in enumerate(vs):
            for w in v[2].split():
                sk = skel(roman(w)); S.append(sk); s_owner += [k] * len(sk)
        S = "".join(S)
        # transliteration words (keeping where each line ended) and their skeleton spans
        toks, T = [], []
        line_no = 0
        line_from = {}
        for o, v in enumerate(vs):
            for line in v[3].split("\n"):
                line_from[line_no + 1] = o
                words = line.split(); line_no += 1
                for j, w in enumerate(words):
                    sk = skel(w); start = sum(len(t) for t in T)
                    T.append(sk); toks.append({"w": w, "a": start, "b": start + len(sk), "eol": j == len(words) - 1, "line": line_no})
        T = "".join(T)
        # character map T -> S
        t2s = [None] * len(T)
        for a, b, n in SequenceMatcher(None, T, S, autojunk=False).get_matching_blocks():
            for i in range(n): t2s[a + i] = b + i
        # owner of each transliterated word: the verse most of its characters map to; unmapped words follow the word before
        owner, last = [], 0
        for t in toks:
            hits = [s_owner[t2s[i]] for i in range(t["a"], t["b"]) if t2s[i] is not None]
            k = max(set(hits), key=hits.count) if hits else last
            k = max(k, last)  # never backwards
            owner.append(k); last = k
        # a whole line that lines up with no Sanskrit is a second copy (5.9 repeats a line in another spelling): drop it
        mapped = {}
        for t in toks:
            m = mapped.setdefault(t["line"], [0, 0])
            m[0] += sum(1 for i in range(t["a"], t["b"]) if t2s[i] is not None); m[1] += t["b"] - t["a"]
        dup_lines = set()
        # a line moved in from another verse that the verse already has in its own lines (5.8 carried a copy of 5.9's first half)
        line_owner, line_sk = {}, {}
        for t, k in zip(toks, owner):
            line_owner.setdefault(t["line"], []).append(k); line_sk[t["line"]] = line_sk.get(t["line"], "") + skel(t["w"])
        own_text = {}
        for ln, ks in line_owner.items():
            k = max(set(ks), key=ks.count)
            if line_from[ln] == k: own_text[k] = own_text.get(k, "") + line_sk[ln]
        for ln, ks in line_owner.items():
            k = max(set(ks), key=ks.count); here = line_sk[ln]
            if line_from[ln] != k and len(here) >= 12 and k in own_text and \
               sum(b.size for b in SequenceMatcher(None, here, own_text[k], autojunk=False).get_matching_blocks()) >= len(here) * 0.8:
                dup_lines.add(ln)
        # a line that lines up with no Sanskrit, whose text a neighbouring verse already has (2.42 carried 2.43 twice over)
        def overlap(a, b): return sum(x.size for x in SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks())
        for ln, (hit, tot) in mapped.items():
            if ln in dup_lines or tot < 12 or hit / tot >= 0.3: continue
            k = max(set(line_owner[ln]), key=line_owner[ln].count)
            for kk in (k - 1, k, k + 1):
                rest = "".join(line_sk[l] for l, ks in line_owner.items() if l != ln and l not in dup_lines and max(set(ks), key=ks.count) == kk)
                if rest and overlap(line_sk[ln], rest) >= len(line_sk[ln]) * 0.8:
                    dup_lines.add(ln); break
        new_tl = [[] for _ in vs]
        for t, k in zip(toks, owner):
            if t["line"] in dup_lines: continue
            if not new_tl[k] or new_tl[k][-1] == "\n": new_tl[k].append(t["w"])
            else: new_tl[k].append(" " + t["w"])
            if t["eol"]: new_tl[k].append("\n")
        new_tl = ["".join(x).strip() for x in new_tl]
        # notes: find each note's word in the realigned transliteration, in order
        tl_sk = [skel(t) for t in new_tl]
        seq = [(o, n) for o, v in enumerate(vs) for n in notes_of(v[6])]
        def probes(n):
            key = skel(n.split("—", 1)[0])
            return key, (key[:-1] if len(key) > 3 and key[-1] in "aeiou" else key)
        # where a word can be: at the start of a transliterated word or of a compound part; anywhere only if it is long
        starts = [[skel(x) for x in re.split(r"[\s\-]+", t) if skel(x)] + [skel(x) for x in t.split() if skel(x)] for t in new_tl]
        def has(k, key, stem):
            if not 0 <= k < len(vs): return False
            return any(len(p) >= 2 and (any(w.startswith(p) for w in starts[k]) or (len(p) >= 6 and p in tl_sk[k])) for p in (key, stem))
        new_notes, prev_o, prev_k = [[] for _ in vs], -1, 0
        for o, n in seq:
            key, stem = probes(n)
            if len(stem) >= 4:   # a distinctive word: it goes where it appears, preferring its own verse
                if prev_o == o and prev_k != o and has(prev_k, key, stem): k = prev_k   # this group already moved on: keep with it
                elif has(o, key, stem): k = o
                else:
                    near = [kk for kk in (o - 1, o + 1, o - 2, o + 2) if has(kk, key, stem)]
                    k = (prev_k if prev_k in near else near[0]) if near else (prev_k if prev_o == o else o)
            else:                # a short word (cha, tu, eva) stays beside the note before it
                k = prev_k if prev_o == o else o
            new_notes[k].append((o, n)); prev_o, prev_k = o, k
        # notes moved in from another verse that the verse already has (2.42 carried a copy of 2.43's notes): drop them
        for k, lst in enumerate(new_notes):
            own_keys = {probes(n)[1] for o, n in lst if o == k}
            for o in {o for o, _ in lst if o != k}:
                moved = [probes(n)[1] for oo, n in lst if oo == o and len(probes(n)[1]) >= 4]
                if moved and sum(m in own_keys for m in moved) / len(moved) >= 0.7:
                    lst[:] = [(oo, n) for oo, n in lst if oo != o]
            new_notes[k] = [n for _, n in lst]
        # short words left at the end of a verse that are not in its line but open the next one (18.36 ended with "tat; agre")
        for k in range(len(vs) - 1):
            tail = []
            while new_notes[k] and not has(k, *probes(new_notes[k][-1])) and has(k + 1, *probes(new_notes[k][-1])):
                tail.insert(0, new_notes[k].pop())
            head = [probes(n)[1] for n in new_notes[k + 1][:len(tail) + 2]]
            if not all(probes(n)[1] in head for n in tail):   # unless the next verse already opens with them
                new_notes[k + 1][:0] = tail
        if not all(new_tl) or not all(new_notes):  # a verse would be left empty: keep this chapter as the source has it
            print(f"realign: chapter {ch} left as is ({sum(not t for t in new_tl)} empty transliterations, {sum(not n for n in new_notes)} empty notes)")
            continue
        for v, tl, ns in zip(vs, new_tl, new_notes):
            notes = "; ".join(ns)
            if tl != v[3].strip() or notes != "; ".join(notes_of(v[6])):
                v[3], v[6] = tl, notes; changed += 1
    return changed


# 11.19 in the source: the transliteration sits in the word-meanings field and the meanings are missing (written here for Gita Scroll).
NOTES_11_19 = ("anādi-madhya-antam—without beginning, middle or end; ananta-vīryam—with endless power; ananta-bāhum—with countless arms; "
    "śhaśhi-sūrya-netram—the moon and the sun as your eyes; paśhyāmi—I see; tvām—you; dīpta-hutāśha-vaktram—with mouths of blazing fire; "
    "sva-tejasā—by your own radiance; viśhvam—the universe; idam—this; tapantam—heating")

def tidy(s):
    """Collapse the stray runs of spaces and blank lines some source entries carry (2.43, 11.27)."""
    return "\n".join(re.sub(r"[ \t]+", " ", ln).strip() for ln in s.split("\n") if ln.strip())

def patch_source(verses):
    at = {(v[0], v[1]): v for v in verses}
    v = at[(11, 19)]
    if "—" not in v[6] and re.search(r"[a-z]", v[6]):
        v[3], v[6] = v[6], NOTES_11_19
    for v in verses:
        v[3] = tidy(v[3]); v[6] = re.sub(r"\s+", " ", v[6]).strip()
    # 11.26 also carries 11.27 (lines 5-8 and the notes from "te—"), and 11.27 has a second, rougher copy:
    # keep the clean copy from 11.26 for 11.27.
    a, b = at[(11, 26)], at[(11, 27)]
    lines = a[3].split("\n")
    if len(lines) == 8 and lines[4].startswith("vaktrāṇi"):
        notes = notes_of(a[6])
        cut = next(i for i, n in enumerate(notes) if n.startswith(("vaktrāṇi—", "te—")))
        own_v = next((n for n in notes_of(b[6]) if n.startswith("vaktrāṇi")), "vaktrāṇi—mouths")
        if notes[cut].startswith("vaktrāṇi—"): own_v = notes.pop(cut)
        a[3], b[3] = "\n".join(lines[:4]), "\n".join(lines[4:])
        a[6], b[6] = "; ".join(notes[:cut]), "; ".join([own_v] + notes[cut:])
        return 2
    return 0
