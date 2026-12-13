"""Static, search-engine-readable pages for Gita Scroll.

The reader (/app) draws verses with JavaScript, so search engines see little of it. This writes plain HTML pages
that need no JavaScript, from the same data the app uses:

  /bhagavad-gita/                          home of the text: all 18 chapters, well-known verses
  /bhagavad-gita/chapter-2/                a chapter: summary (English, Hindi) and every verse
  /bhagavad-gita/chapter-2/verse-47/       a verse: Sanskrit, transliteration, English, Hindi, other languages,
                                           word by word, and the free real-life meaning (chapters 1-2 only)
  /sitemap.xml, /robots.txt

Run after tools/build_data.py:  python -I -X utf8 tools/build_seo.py
"""
import html, json, os, re, shutil, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP = os.path.join(ROOT, 'app')
SITE = 'https://gita-scroll-f06.pages.dev'
BASE = '/bhagavad-gita/'
TODAY = datetime.date.today().isoformat()
E = lambda s: html.escape(str(s), quote=True)

gita = json.load(open(os.path.join(APP, 'data', 'gita.json'), encoding='utf8'))
CH = {c['n']: c for c in gita['chapters']}
VERSES = gita['verses']                     # [chapter, verse, sanskrit, translit, english, hindi, words]
life = json.load(open(os.path.join(APP, 'data', 'life.json'), encoding='utf8'))
FREE = set(life['free'])                    # only these chapters' real-life meanings are free; the rest stay in the app
AGES = [('13–19', 'Teens'), ('20–29', 'Twenties'), ('30–59', 'Adults'), ('60+', 'Seniors')]
LANG_NAMES = {'mr': ('मराठी', 'Marathi', 'mr'), 'ta': ('தமிழ்', 'Tamil', 'ta'), 'gbm': ('गढ़वाळी', 'Garhwali', 'hi'),
              'bn': ('বাংলা', 'Bengali', 'bn'), 'te': ('తెలుగు', 'Telugu', 'te'), 'gu': ('ગુજરાતી', 'Gujarati', 'gu'),
              'kn': ('ಕನ್ನಡ', 'Kannada', 'kn'), 'ml': ('മലയാളം', 'Malayalam', 'ml'), 'or': ('ଓଡ଼ିଆ', 'Odia', 'or'),
              'pa': ('ਪੰਜਾਬੀ', 'Punjabi', 'pa'), 'bho': ('भोजपुरी', 'Bhojpuri', 'hi')}
released = [c for c in json.load(open(os.path.join(APP, 'data', 'tr', 'index.json'), encoding='utf8')) if c in LANG_NAMES]
TR = {c: json.load(open(os.path.join(APP, 'data', 'tr', c + '.json'), encoding='utf8'))['verses'] for c in released}
FAMOUS = ['2.47', '2.20', '4.7', '18.66', '2.14', '6.5', '2.62', '3.35', '9.26', '2.22', '6.35', '18.78']

def vurl(c, v): return f'{BASE}chapter-{c}/verse-{v}/'
def curl(c): return f'{BASE}chapter-{c}/'
def first_line(s): return s.split('\n')[0].strip().rstrip('।|').strip()
def clip(s, n):
    s = re.sub(r'\s+', ' ', s).strip().strip('"')
    return s if len(s) <= n else s[:n - 1].rsplit(' ', 1)[0] + '…'

MARK = ('<svg viewBox="0 0 32 32" aria-hidden="true"><path d="M16 9.5C12.2 7 7.6 6.8 4 7.8V20.3c3.6-1 8.2-.8 12 1.7 3.8-2.5 8.4-2.7 12-1.7V7.8'
        'c-3.6-1-8.2-.8-12 1.7zM16 9.5V22"/><path d="M7 11.4c2-.4 3.9-.2 6 .6M7 14.4c2-.4 3.9-.2 6 .6M19 12c2.1-.8 4-1 6-.6M19 15c2.1-.8 4-1 6-.6"/>'
        '<path d="M9.5 23.5 22.5 29.5M22.5 23.5 9.5 29.5"/></svg>')

CSS = """
@import url("/tokens.css");
@import url("/base.css");
:root { --font-display: "Sentient", "Noto Serif Devanagari", Georgia, serif;
  --font-body: "Hanken Grotesk", "Noto Sans Devanagari", "Noto Sans Tamil", "Noto Sans Bengali", "Noto Sans Telugu", "Noto Sans Gujarati", "Noto Sans Kannada", "Noto Sans Malayalam", "Nirmala UI", system-ui, sans-serif; --container: 46rem; }
body { color: var(--color-ink-2); line-height: 1.65; }
a { color: var(--color-ink); }
.nav { display: flex; align-items: center; gap: var(--space-md); min-height: 64px; flex-wrap: wrap; padding-block: var(--space-sm); border-bottom: var(--rule-hair) solid var(--color-rule); }
.mark { display: inline-flex; align-items: center; gap: var(--space-xs); font-family: var(--font-display); font-size: 1.15rem; color: var(--color-ink); text-decoration: none; margin-right: auto; }
.mark svg { width: 30px; height: 30px; fill: none; stroke: var(--color-accent); stroke-width: 1.45; stroke-linecap: round; stroke-linejoin: round; }
.nav a.plain { font-size: var(--text-sm); }
.btn { display: inline-flex; align-items: center; justify-content: center; min-height: 44px; padding: 0 var(--space-lg); border-radius: var(--radius-pill);
  background: var(--color-ink); color: var(--color-paper); text-decoration: none; white-space: nowrap; }
.btn:hover { background: var(--color-ink-2); }
.crumbs { font-size: var(--text-sm); color: var(--color-muted); margin-top: var(--space-lg); }
.crumbs a { color: var(--color-muted); }
main { padding-block: var(--space-lg) var(--space-2xl); }
h1 { max-width: none; font-size: clamp(1.9rem, 6vw, 2.6rem); line-height: 1.12; margin-top: var(--space-sm); }
h2 { max-width: none; font-size: 1.35rem; margin-top: var(--space-2xl); margin-bottom: var(--space-sm); }
h3 { font-size: 1.05rem; margin-top: var(--space-lg); margin-bottom: var(--space-2xs); }
.sub { color: var(--color-muted); margin-top: var(--space-xs); }
.sheet { margin-top: var(--space-xl); padding: var(--space-xl) var(--space-lg); background: var(--color-card); border: var(--rule-hair) solid var(--color-card-edge); text-align: center; }
.sa { font-family: "Noto Serif Devanagari", var(--font-display); font-size: clamp(1.25rem, 4.6vw, 1.6rem); line-height: 1.7; color: var(--color-ink); white-space: pre-line; }
.tl { font-style: italic; color: var(--color-muted); margin-top: var(--space-md); white-space: pre-line; }
.meaning { font-size: 1.12rem; color: var(--color-ink); }
.hi { font-family: "Noto Sans Devanagari", var(--font-body); }
.words { display: grid; grid-template-columns: max-content 1fr; gap: var(--space-2xs) var(--space-md); margin: 0; }
.words dt { font-style: italic; color: var(--color-accent); } .words dd { margin: 0; }
.langs p + p, .life p + p { margin-top: var(--space-sm); }
.langs b, .life b { display: block; font-family: var(--font-display); color: var(--color-ink); }
.cta { margin-top: var(--space-2xl); padding: var(--space-lg); border-top: var(--rule-head) solid var(--color-ink); display: flex; gap: var(--space-md); align-items: center; justify-content: space-between; flex-wrap: wrap; }
.cta p { max-width: 34ch; }
.pager { display: flex; justify-content: space-between; gap: var(--space-md); margin-top: var(--space-xl); font-size: var(--text-sm); }
.list { list-style: none; padding: 0; margin: 0; }
.list li { border-top: var(--rule-hair) solid var(--color-rule); }
.list a { display: grid; grid-template-columns: 3.2rem 1fr; gap: var(--space-sm); padding-block: var(--space-sm); text-decoration: none; }
.list a:hover .t { text-decoration: underline; }
.list .n { font-family: var(--font-display); color: var(--color-accent); }
.chapters a { grid-template-columns: 2.4rem 1fr auto; align-items: baseline; }
.chapters .c { color: var(--color-muted); font-size: var(--text-sm); white-space: nowrap; }
.t b { font-family: var(--font-display); font-weight: 400; color: var(--color-ink); font-size: 1.08rem; }
.t small { display: block; color: var(--color-muted); }
.summary p + p { margin-top: var(--space-sm); }
footer { border-top: var(--rule-hair) solid var(--color-rule); padding-block: var(--space-xl); font-size: var(--text-sm); color: var(--color-muted); }
footer p + p { margin-top: var(--space-xs); }
@media (max-width: 40rem) { .nav a.plain { display: none; } .nav .btn { min-height: 38px; padding: 0 var(--space-md); font-size: var(--text-sm); } }
"""

FONTS = ('<link rel="preload" href="/fonts/Sentient-400-e5b6d8.woff2" as="font" type="font/woff2" crossorigin><link rel="preload" href="/fonts/Sentient-300-e9cae4.woff2" as="font" type="font/woff2" crossorigin><link rel="preload" href="/fonts/HankenGrotesk-latin-b53c9b.woff2" as="font" type="font/woff2" crossorigin>\n'
         '<link rel="stylesheet" href="/fonts/fonts.css">')  # self-hosted, see tools/fetch_fonts.py; preload the Latin faces so text paints once

def crumbs_ld(items):
    return {'@context': 'https://schema.org', '@type': 'BreadcrumbList',
            'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'name': n, 'item': SITE + u} for i, (n, u) in enumerate(items)]}

def page(path, title, desc, body, crumbs, ld=()):
    ld = [crumbs_ld(crumbs), *ld]
    crumb_html = ' › '.join(f'<a href="{u}">{E(n)}</a>' if i < len(crumbs) - 1 else E(n) for i, (n, u) in enumerate(crumbs))
    doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
<link rel="canonical" href="{SITE}{path}">
<meta name="theme-color" content="#f1ece6">
<meta property="og:type" content="article">
<meta property="og:site_name" content="Gita Scroll">
<meta property="og:title" content="{E(title)}">
<meta property="og:description" content="{E(desc)}">
<meta property="og:url" content="{SITE}{path}">
<meta property="og:image" content="{SITE}/og.png?v=2">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/icon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/icon-192.png">
<link rel="manifest" href="/manifest.webmanifest">
{FONTS}
<style>{CSS}</style>
{''.join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in ld)}
</head>
<body>
<div class="container">
<header class="nav">
  <a class="mark" href="/">{MARK}Gita Scroll</a>
  <a class="plain" href="{BASE}">All chapters</a>
  <a class="btn" href="/app">Read in the app</a>
</header>
<nav class="crumbs" aria-label="Breadcrumb">{crumb_html}</nav>
<main>
{body}
<section class="cta">
  <p>Read the Gita one verse at a time: swipe through all 701 verses, save the ones you love, works offline. Free, no sign-up.</p>
  <a class="btn" href="/">Try Gita Scroll</a>
</section>
</main>
<footer>
  <p>Gita Scroll: the Bhagavad Gita, one verse at a time. Every verse is free, with no ads and no sign-up.</p>
  <p>Sanskrit and word meanings from the public-domain gita/gita project; plain English based on Swami Sivananda; simple Hindi and other languages written for Gita Scroll.</p>
</footer>
</div>
</body>
</html>
"""
    out = os.path.join(APP, path.strip('/').replace('/', os.sep), 'index.html')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, 'w', encoding='utf8', newline='\n').write(doc)

def verse_page(i, row):
    c, v, sa, tl, en, hi, words = row
    ch = CH[c]; key = f'{c}.{v}'; line1 = first_line(sa)
    title = f'Bhagavad Gita {key} Meaning in Hindi & English | {clip(line1, 42)}'
    desc = f'Bhagavad Gita Chapter {c}, Verse {v}: {clip(en, 120)} Sanskrit, Hindi meaning and word by word.'
    parts = [f'<h1>Bhagavad Gita {key}</h1>',
             f'<p class="sub">Chapter {c}, Verse {v} · {E(ch["tr"])} (<span lang="hi">{E(ch["name"])}</span>)</p>',
             f'<div class="sheet"><p class="sa" lang="sa">{E(sa)}</p><p class="tl">{E(tl)}</p></div>',
             '<h2>Meaning in English</h2>', f'<p class="meaning">{E(en.strip().strip(chr(34)))}</p>',
             '<h2 lang="hi">हिंदी में अर्थ</h2>', f'<p class="meaning hi" lang="hi">{E(hi)}</p>']
    others = [(code, TR[code][i]) for code in released if TR[code][i]]
    if others:
        parts.append('<h2>In other languages</h2><div class="langs">' + ''.join(
            f'<p lang="{LANG_NAMES[code][2]}"><b>{E(LANG_NAMES[code][0])} · {LANG_NAMES[code][1]}</b>{E(t)}</p>' for code, t in others) + '</div>')
    pairs = [w.split('—', 1) for w in re.split(r';\s*', words or '') if '—' in w]
    if pairs:
        parts.append('<h2>Word by word</h2><dl class="words">' + ''.join(f'<dt>{E(a.strip())}</dt><dd>{E(b.strip())}</dd>' for a, b in pairs) + '</dl>')
    lm = life['v'].get(key)
    if lm and c in FREE:
        parts.append('<h2>What it means in daily life (<span lang="hi">जीवन में</span>)</h2><div class="life">' + ''.join(
            f'<p><b>{label} · {age}</b>{E(lm["en"][k])}</p>' for k, (age, label) in enumerate(AGES)) + '</div>')
        parts.append('<h3 lang="hi">जीवन में (हिंदी)</h3><div class="life hi" lang="hi">' + ''.join(
            f'<p><b>{age}</b>{E(lm["hi"][k])}</p>' for k, (age, label) in enumerate(AGES)) + '</div>')
    elif lm:
        parts.append(f'<p class="sub">This verse also has a real-life meaning written for your age in the <a href="/app#v{c}-{v}">Gita Scroll app</a>.</p>')
    prev_ = VERSES[i - 1] if i > 0 else None; next_ = VERSES[i + 1] if i + 1 < len(VERSES) else None
    parts.append('<nav class="pager">' + (f'<a href="{vurl(prev_[0], prev_[1])}">← {prev_[0]}.{prev_[1]}</a>' if prev_ else '<span></span>')
                 + f'<a href="{curl(c)}">All of chapter {c}</a>' + (f'<a href="{vurl(next_[0], next_[1])}">{next_[0]}.{next_[1]} →</a>' if next_ else '<span></span>') + '</nav>')
    parts.append(f'<p class="sub" style="margin-top:var(--space-lg)"><a href="/app#v{c}-{v}">Open {key} in the Gita Scroll reader</a></p>')
    ld = [{'@context': 'https://schema.org', '@type': 'Article', 'headline': f'Bhagavad Gita {key} meaning', 'inLanguage': ['en', 'hi', 'sa'],
           'description': desc, 'url': SITE + vurl(c, v), 'isPartOf': {'@type': 'Book', 'name': 'Bhagavad Gita'},
           'publisher': {'@type': 'Organization', 'name': 'Gita Scroll', 'url': SITE + '/'}}]
    page(vurl(c, v), title, desc, '\n'.join(parts),
         [('Gita Scroll', '/'), ('Bhagavad Gita', BASE), (f'Chapter {c}', curl(c)), (f'Verse {v}', vurl(c, v))], ld)

def chapter_page(c):
    ch = CH[c]; vs = [r for r in VERSES if r[0] == c]
    title = f'Bhagavad Gita Chapter {c}: {ch["tr"]} ({ch["name"]}), all {len(vs)} verses with meaning'
    desc = f'Bhagavad Gita Chapter {c}, {ch["tr"]} ({ch["meaning"]}): summary and all {len(vs)} verses in Sanskrit with meaning in Hindi and English.'
    summ = ''.join(f'<p>{E(p)}</p>' for p in ch.get('sum_en', '').split('\n') if p.strip())
    summ_hi = ''.join(f'<p>{E(p)}</p>' for p in ch.get('sum_hi', '').split('\n') if p.strip())
    items = ''.join(f'<li><a href="{vurl(c, r[1])}"><span class="n">{c}.{r[1]}</span><span class="t">{E(clip(r[4], 140))}</span></a></li>' for r in vs)
    pager = '<nav class="pager">' + (f'<a href="{curl(c - 1)}">← Chapter {c - 1}</a>' if c > 1 else '<span></span>') + \
            (f'<a href="{curl(c + 1)}">Chapter {c + 1} →</a>' if c < 18 else '<span></span>') + '</nav>'
    body = (f'<h1>Bhagavad Gita Chapter {c}: {E(ch["tr"])}</h1><p class="sub"><span lang="hi">{E(ch["name"])}</span> · {E(ch["meaning"])} · {len(vs)} verses</p>'
            f'<h2>Summary</h2><div class="summary">{summ}</div>'
            + (f'<h2 lang="hi">अध्याय {c} का सार</h2><div class="summary hi" lang="hi">{summ_hi}</div>' if summ_hi else '')
            + f'<h2>All {len(vs)} verses</h2><ul class="list">{items}</ul>{pager}')
    page(curl(c), title, desc, body, [('Gita Scroll', '/'), ('Bhagavad Gita', BASE), (f'Chapter {c}', curl(c))])

def home_page():
    title = 'Bhagavad Gita: all 18 chapters and 701 verses with meaning in Hindi and English'
    desc = 'Read the Bhagavad Gita online, free: all 18 chapters and 701 verses in Sanskrit with transliteration, simple English and Hindi meaning, and word by word.'
    chs = ''.join(f'<li><a href="{curl(n)}"><span class="n">{n}</span><span class="t"><b>{E(ch["tr"])}</b><small><span lang="hi">{E(ch["name"])}</span> · {E(ch["meaning"])}</small></span>'
                  f'<span class="c">{ch["count"]} verses</span></a></li>' for n, ch in sorted(CH.items()))
    by = {f'{r[0]}.{r[1]}': r for r in VERSES}
    fam = ''.join(f'<li><a href="{vurl(*k.split("."))}"><span class="n">{k}</span><span class="t"><span lang="sa">{E(first_line(by[k][2]))}</span>'
                  f'<small>{E(clip(by[k][4], 110))}</small></span></a></li>' for k in FAMOUS if k in by)
    body = (f'<h1>The Bhagavad Gita, verse by verse</h1>'
            f'<p class="sub">All 18 chapters and 701 verses: Sanskrit, transliteration, simple English and Hindi meaning, word by word. Free to read.</p>'
            f'<p style="margin-top:var(--space-lg)">The Bhagavad Gita is the conversation between Krishna and Arjuna on the battlefield of Kurukshetra, in 700 verses of the Mahabharata. '
            f'Arjuna, about to fight his own family, loses his courage; Krishna answers with teachings on duty, action without attachment to results, the self that never dies, devotion and a steady mind. '
            f'Each verse below links to its own page, and every one can also be read in the Gita Scroll reader, one verse per screen.</p>'
            f'<h2>The 18 chapters</h2><ul class="list chapters">{chs}</ul>'
            f'<h2>Well-known verses</h2><ul class="list">{fam}</ul>')
    ld = [{'@context': 'https://schema.org', '@type': 'Book', 'name': 'Bhagavad Gita', 'inLanguage': ['sa', 'en', 'hi'], 'url': SITE + BASE,
           'hasPart': [{'@type': 'Chapter', 'name': f'Chapter {n}: {ch["tr"]}', 'position': n, 'url': SITE + curl(n)} for n, ch in sorted(CH.items())]}]
    page(BASE, title, desc, body, [('Gita Scroll', '/'), ('Bhagavad Gita', BASE)], ld)

def main():
    out = os.path.join(APP, 'bhagavad-gita')
    if os.path.isdir(out): shutil.rmtree(out)
    home_page()
    for c in sorted(CH): chapter_page(c)
    for i, row in enumerate(VERSES): verse_page(i, row)
    urls = ['/', BASE] + [curl(c) for c in sorted(CH)] + [vurl(r[0], r[1]) for r in VERSES]
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    sm += [f'  <url><loc>{SITE}{u}</loc><lastmod>{TODAY}</lastmod></url>' for u in urls] + ['</urlset>', '']
    open(os.path.join(APP, 'sitemap.xml'), 'w', encoding='utf8', newline='\n').write('\n'.join(sm))
    open(os.path.join(APP, 'robots.txt'), 'w', encoding='utf8', newline='\n').write(
        f'User-agent: *\nAllow: /\nDisallow: /api/\n\nSitemap: {SITE}/sitemap.xml\n')
    print(f'seo pages: 1 home, {len(CH)} chapters, {len(VERSES)} verses; sitemap {len(urls)} urls; languages: {", ".join(released) or "none"}')

if __name__ == '__main__':
    main()
