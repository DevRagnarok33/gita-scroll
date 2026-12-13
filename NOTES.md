# Gita Scroll — work log

**Live: https://gita-scroll-f06.pages.dev** — free for everyone, no sign-up. Share the link on WhatsApp; it shows a
preview card (`app/og.png`). Link to one verse with `#v<chapter>-<verse>`, e.g. https://gita-scroll-f06.pages.dev/#v2-47

## Pages
- `/` is the landing page (`app/index.html`): what Gita Scroll is and how to use it. Every first-time visitor sees it,
  even from a shared `/app#v2-47` or `/#v2-47` link (the reader sends them to `/`, and Start reading then opens that
  verse). After that (`localStorage.seenLanding` or `last` set) verse links go straight to the reader, and the
  home-screen icon always opens the reader.
- `/bhagavad-gita/` is the home of the text for search engines: plain HTML, no JavaScript needed. One page per chapter
  (`/bhagavad-gita/chapter-2/`) and per verse (`/bhagavad-gita/chapter-2/verse-47/`): Sanskrit, transliteration,
  English, Hindi, released languages, word by word, and the real-life meanings for the free chapters only (1–2; later
  chapters just point to the app). Also writes `app/sitemap.xml` and `app/robots.txt`.
  Rebuild after `build_data.py` (new verses, languages or life meanings): `python -I -X utf8 tools/build_seo.py`, then deploy.
  To get indexed: add the site in Google Search Console and Bing Webmaster Tools and submit `/sitemap.xml`.
  Google ownership is verified by `functions/google95649ee647f0fb37.html.js` (a function, because Pages redirects static
  .html files). Keep it, or the site stops being verified.
- `/app` is the reader (`app/app.html`). `/app?q=peace` opens it with search; `/app#v2-47` opens a verse.
- Local preview that serves `/app` like Cloudflare: `python tools/serve.py` then http://localhost:8765

## What it is (`app/`)
An installable web app (PWA): opens from a link in any phone browser; "Add to Home Screen" gives an app icon,
full screen, and offline reading. No app store needed.

- Vertical swipe feed, one verse per screen: all 18 chapters, 701 verses, chapter intro cards
- Each verse: Sanskrit, transliteration, English and Hindi meaning (toggle each in **Aa**), word-by-word meaning (**Words**)
- Chapter jump, save (♡), share, resumes where you left off

## Update the live site
Hosted on Cloudflare Pages (project `gita-scroll`, no badge). Edit files in `app/`, then from this folder:
`npx wrangler pages deploy app --project-name gita-scroll --branch main --commit-dirty=true`
(only `app/` is published). Visitors get the new version next time they open the link.
Rebuild verse data: `python tools/build_data.py <folder with gita/gita data/*.json>`.
App icon and WhatsApp preview: `python tools/make_brand.py` redraws icon.svg, icon-192/512.png and og.png in the theme.
After changing og.png, bump `og.png?v=N` in index.html so WhatsApp fetches the new image.

## Translation languages
The language box in the reader swaps only the translation line; Sanskrit and English never change.
- Each language: `tools/plain_tr/<code>/01.txt`–`18.txt`, one line per verse (`verse|text`).
- `python tools/build_data.py <gita/gita data folder>` writes `app/data/tr/<code>.json` and adds the language to the box
  only when all 701 verses are present (it prints how many are missing otherwise).
- Codes the box knows: mr Marathi, bn Bengali, ta Tamil, te Telugu, or Odia, gu Gujarati, kn Kannada, ml Malayalam,
  pa Punjabi, bho Bhojpuri, gbm Garhwali (names and script fonts are in `LANGS` / `FONTS` in app.html).
- Release one at a time: `tools/plain_tr/release.txt` lists the languages that go live. A finished language not
  listed there is held back, and the app's language sheet (and the landing page line) shows it as "Coming soon".
  To release: add its code there, rerun the build, deploy.
- Done: Hindi (built in), Marathi, Tamil, Garhwali, Bengali, Telugu, Gujarati, Kannada, Malayalam (Kannada and Malayalam live 2026-12-10). Each was written for Gita Scroll; have a native speaker review before promoting it.

## Real-life meaning (जीवन में)
A fold under the translation on each verse that has one, in simple Hindi, written for the reader's age group:
teens 13–19, twenties 20–29, adults 30–59, seniors 60+. The landing page asks the age (and shows 2.47 for it);
the reader asks once on first open if not set, and Reading has the setting plus an on/off switch.
- English versions in `tools/life/en.txt` (same verses). The fold has a हिंदी / English switch; teens and twenties
  start in English, 30+ in Hindi; the reader's choice is remembered.
- Skip verses where a real-life reading makes no sense (lists of warriors in ch. 1, the glories list in ch. 10, etc.).
- Paid: chapters 1–2 are free (`FREE_CHAPTERS` in build_data.py); the rest unlock on that device for ₹101 by UPI.
  A browser can't see UPI payments, so after paying the reader confirms "Did the payment go through?" and it
  unlocks (trust-based). Each unlock is logged to D1 table `unlocks` (`functions/api/unlock.js`); compare with the
  ₹101 payments in your UPI app: `npx wrangler d1 execute gita-notes --remote --command "SELECT * FROM unlocks"`
- The landing page only says every verse is free; it doesn't mention the paid meanings.
- Chapter descriptions per language: `tools/plain_tr/<code>/chapters.txt` (`chapter|text`, short). Written for mr, ta,
  gbm; a language without one shows only the English description.
- Source: `tools/life/hi.txt`, one line per verse: `chapter.verse|teens|twenties|adults|seniors`. The build writes
  `app/data/life.json`; verses not listed show no fold, so add verses over time and redeploy.
- First batch (2026-12-05): 24 best-known verses (2.3, 2.7, 2.13, 2.14, 2.20, 2.22, 2.38, 2.47, 2.48, 2.56, 2.62,
  2.63, 3.8, 3.21, 3.35, 4.7, 4.38, 6.5, 6.6, 6.26, 6.35, 9.26, 12.13, 18.66).
- Second batch (2026-12-05): 2.11, 2.23, 2.27, 2.40, 2.50, 2.55, 2.58, 2.64, 2.70, 3.19, 3.27, 3.37, 4.8, 4.18,
  5.10, 5.18, 6.16, 6.17, 6.40, 7.19, 9.22, 9.27, 12.15, 18.78. 48 verses in all.
- Third batch (2026-12-05): 3.30, 3.42, 4.34, 4.39, 5.22, 5.29, 6.32, 6.34, 7.3, 8.7, 9.29, 12.18, 12.19, 13.8,
  14.24, 15.7, 16.1, 16.21, 17.15, 17.20, 18.26, 18.48, 18.58, 18.63. 72 verses in all.
- Fourth batch (2026-12-06): 2.60, 2.67, 2.71, 3.6, 3.9, 3.25, 4.40, 5.7, 5.23, 6.1, 6.19, 6.30, 11.33, 12.16, 12.17,
  13.28, 16.2, 16.3, 17.3, 17.16, 18.30, 18.35, 18.47, 18.61. 96 verses in all. Rerun `tools/build_seo.py` after each batch.

## Text sources and rights
- The supplied `final_geeta.pdf` (Delhi Sanskrit Akademi, 2013) uses a legacy non-Unicode Hindi font, so its text
  can't be extracted cleanly. Used only as reference.
- Verses, transliteration, word meanings: github.com/gita/gita (Unlicense = public domain dedication).
- English: a plain-language version written for this app (`tools/plain_en/01.txt`–`18.txt`, one line per verse),
  based on Swami Sivananda's translation (d. 1963; Divine Life Society distributes freely). Reading ease went from
  about 60 ("fairly difficult") to 74 ("fairly easy"). Edit a line there and rerun the build to change a verse.
- Hindi: simple everyday Hindi written for this app (`tools/plain_hi/01.txt`–`18.txt`, one line per verse).
  Replaced the Gita Press (Swami Ramsukhdas) translation on 2026-12-05, so that copyright question no longer applies.
  Long, heavy words fell from 16.5% to 2.5% of all words.

## History
- Built paid tier (Razorpay subscriptions + Supabase sign-in), then removed it on 2026-12-05: the app is free.
- Leftovers, no longer used by the app: `supabase/` folder and the Supabase project `gita-scroll`
  (ref `mmaotuicenpykgzzqiks`, free tier). DB password in `supabase/.db-password`. Safe to delete both.
- Netlify team-login protection was switched off so the site is public.
- 2026-12-05: moved from Netlify to Cloudflare Pages to get rid of the "Powered by Netlify" badge; The Netlify site was deleted the same day, so old netlify.app links no longer work.
- 2026-12-05: chapter and language pickers became themed sheets (no system dropdowns); Support sheet redesigned:
  UPI amount chips (₹21/51/101/251 or any), optional name and note, Buy Me a Coffee for cards (it has no UPI).
- Support notes: the note goes into the UPI payment's own note field (first ~50 letters) and is also saved in full
  (on Pay, or with the Send my note button; a re-sent edit updates the same row via its `cid`) by
  `functions/api/note.js` in Cloudflare D1 database `gita-notes` (bound as NOTES in wrangler.jsonc; table in
  `tools/d1/notes.sql`). Read them:
  `npx wrangler d1 execute gita-notes --remote --command "SELECT * FROM notes ORDER BY id DESC LIMIT 50"`
  Local test with functions: `npx wrangler pages dev app --port 8790`.
- Support: ☕ in the header (UPI pprateek936@oksbi with QR `app/upi-qr.png`, and buymeacoffee.com/PrateekP).

## Fonts (self-hosted)
Fonts are served from `app/fonts/` (not Google Fonts / Fontshare) so the first paint doesn't wait on other sites. `tools/fetch_fonts.py` downloads them and writes `app/fonts/fonts.css`; file names carry a content hash and `_headers` caches them for a year. If you re-run it, update the preload file names in `app/index.html`, `app/app.html` and `FONTS` in `tools/build_seo.py`. Extra reader languages (Bengali, Telugu…) still load their Noto font from Google when picked. `app/404.html` is the not-found page; `app/llms.txt` describes the site for AI tools.

## Home page 3D book, mood and progress (live 2026-12-10, SW gita-v42)
- The floating book on the home page is tools/home3d/src.js (three.js + GSAP ScrollTrigger). Rebuild with `cd tools/home3d && npm run build`, which writes app/home3d.js (665 KB, 187 KB gzip). It loads after first paint; reduced motion shows the open book still; no WebGL shows the four steps as plain text.
- In the app: the "Today" tab tracks daily verses read (3 s on a verse counts), the goal, streak and chapter bars, all in localStorage.progress. The "Mood" tab asks once a day and shows one random verse for the feeling, with "Another verse"; `app?mood=1` opens it directly.
- Tap any Sanskrit or transliterated word in the reader for its meaning, matched from the verse's word-by-word notes (about 97% of words match; compounds are split into their parts).
- The source's transliteration and word notes are grouped differently from its Sanskrit in about 60 verses (1.4-1.6, 1.20-1.21, 2.42-2.43, 11.26-11.27 ...). tools/realign.py, run by build_data.py, lines them up with the Sanskrit sound by sound and drops the duplicate copies the source carries. 11.19's word meanings were missing in the source and are written in realign.py.
