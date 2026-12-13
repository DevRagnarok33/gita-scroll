"""Draw the app icon (icon.svg, icon-192.png, icon-512.png) and the WhatsApp/link preview (og.png)
in the Atelier theme: limewash paper, umber ink, the slate book-on-rehal mascot from the header.

Usage: python tools/make_brand.py   (writes into app/)
Fonts: Georgia / Segoe UI / Nirmala UI from C:/Windows/Fonts, the nearest local matches to the
site's Sentient and Hanken Grotesk (which only load as web fonts).
"""
import pathlib
import pymupdf

APP = pathlib.Path(__file__).resolve().parent.parent / "app"
FONTS = pathlib.Path("C:/Windows/Fonts")
PAPER, PAPER2, INK, INK2, MUTED, SLATE, RULE = "#f1ece6", "#e9e3db", "#1c110a", "#382e28", "#615953", "#264d71", "#c6c0b9"

# The header mascot, drawn on a 32-unit grid: an open book resting on a rehal (crossed reading stand).
MASCOT = ('<path d="M16 9.5C12.2 7 7.6 6.8 4 7.8V20.3c3.6-1 8.2-.8 12 1.7 3.8-2.5 8.4-2.7 12-1.7V7.8c-3.6-1-8.2-.8-12 1.7zM16 9.5V22"/>'
          '<path d="M7 11.4c2-.4 3.9-.2 6 .6M7 14.4c2-.4 3.9-.2 6 .6M19 12c2.1-.8 4-1 6-.6M19 15c2.1-.8 4-1 6-.6"/>'
          '<path d="M9.5 23.5 22.5 29.5M22.5 23.5 9.5 29.5"/>')

def mascot(cx, cy, scale, stroke=1.5):
    # The mascot's own centre is (16, 18.2); fill the pages faintly so the book reads at small sizes.
    return (f'<g transform="translate({cx} {cy}) scale({scale}) translate(-16 -18.2)" fill="none" stroke="{SLATE}" '
            f'stroke-width="{stroke}" stroke-linecap="round" stroke-linejoin="round">'
            f'<path d="M16 9.5C12.2 7 7.6 6.8 4 7.8V20.3c3.6-1 8.2-.8 12 1.7 3.8-2.5 8.4-2.7 12-1.7V7.8c-3.6-1-8.2-.8-12 1.7z" fill="{PAPER2}" stroke="none"/>'
            f'{MASCOT}</g>')

# --- App icon: square, full-bleed paper. The mascot stays inside the 80% circle Android masks to.
icon_svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">'
            f'<rect width="512" height="512" fill="{PAPER}"/>{mascot(256, 262, 10.5, 1.45)}</svg>\n')
(APP / "icon.svg").write_text(icon_svg, encoding="utf8")
doc = pymupdf.open(stream=icon_svg.encode(), filetype="svg")
for size in (192, 512):
    doc[0].get_pixmap(matrix=pymupdf.Matrix(size / 512, size / 512)).save(APP / f"icon-{size}.png")

# --- Link preview, 1200x630: mascot on the left, the name and a plain promise on the right.
W, H = 1200, 630
art = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}"><rect width="{W}" height="{H}" fill="{PAPER}"/>'
       f'<line x1="520" y1="150" x2="520" y2="480" stroke="{RULE}" stroke-width="2"/>{mascot(285, 320, 12.5, 1.3)}</svg>')
pdf = pymupdf.open("pdf", pymupdf.open(stream=art.encode(), filetype="svg").convert_to_pdf())
page = pdf[0]
css = f"""
@font-face {{ font-family: serif1; src: url(georgia.ttf); }}
@font-face {{ font-family: sans1; src: url(segoeuil.ttf); }}
@font-face {{ font-family: deva; src: url(Nirmala.ttc); }}
* {{ margin: 0; }}
h1 {{ font-family: serif1; font-weight: normal; font-size: 88px; color: {INK}; line-height: 1.05; }}
p {{ font-family: sans1; font-size: 34px; color: {INK2}; line-height: 1.3; margin-top: 22px; }}
p.hi {{ font-family: deva; font-size: 32px; color: {SLATE}; margin-top: 14px; }}
p.small {{ font-size: 26px; color: {MUTED}; margin-top: 30px; }}
"""
html = ("<h1>Gita Scroll</h1><p>The Bhagavad Gita, one verse at a time</p>"
        "<p class='hi'>सरल हिंदी और आसान English में</p><p class='small'>Free. No sign-up. Works offline.</p>")
spare = page.insert_htmlbox(pymupdf.Rect(580, 150, 1140, 520), html, css=css, archive=pymupdf.Archive(str(FONTS)))
assert spare[0] >= 0, "preview text did not fit"
page.get_pixmap(matrix=pymupdf.Matrix(1, 1)).save(APP / "og.png")
print("wrote icon.svg, icon-192.png, icon-512.png, og.png in", APP)
