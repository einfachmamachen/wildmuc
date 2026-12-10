"""Rechnet alle Motive einmal vorab in Bilder um (site/img/...).

Die Seite zeigt diese Bilder statt der gefilterten Zeichnungen, weil iPhones
bei vielen SVG-Filtern gleichzeitig einzelne Motive leer lassen.
Nach jeder Änderung an site/motifs oder site/posters neu ausführen:
    python3 tools/render-images.py
Braucht: playwright (chromium), pillow.
"""
import asyncio, glob, io, os, sys, threading, functools, http.server
from playwright.async_api import async_playwright
from PIL import Image, ImageFilter, ImageEnhance

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'site')
PORT = 8791
FONTS = "".join("@font-face{font-family:'Josefin Sans';font-weight:%d;src:url(/fonts/josefin-sans-latin-%d-normal.woff2) format('woff2')}" % (w, w) for w in (300, 400, 700))

def serve():
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    h = functools.partial(Q, directory=ROOT)
    http.server.ThreadingHTTPServer(('127.0.0.1', PORT), h).serve_forever()

async def main(only):
    threading.Thread(target=serve, daemon=True).start()
    for d in ('card', 'card-s', 'poster', 'poster-s'):
        os.makedirs(os.path.join(ROOT, 'img', d), exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for kind, src, w, h, scale in (('card', 'motifs', 800, 1128, 1), ('poster', 'posters', 900, 1200, 1)):
            ctx = await b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=scale)
            for f in sorted(glob.glob(os.path.join(ROOT, src, '*.html'))):
                key = os.path.basename(f)[:-5]
                if only and key not in only:
                    continue
                pg = await ctx.new_page()
                await pg.goto('http://127.0.0.1:%d/%s/%s.html' % (PORT, src, key))
                await pg.add_style_tag(content=FONTS + 'html,body{margin:0}')
                await pg.evaluate('document.fonts.ready')
                await pg.wait_for_timeout(500)
                el = await pg.query_selector('x-dc > div')
                im = Image.open(io.BytesIO(await el.screenshot(type='png'))).convert('RGB')
                im.save(os.path.join(ROOT, 'img', kind, key + '.webp'), 'WEBP', quality=68, method=6)
                sm = im.resize((300, round(300 * im.height / im.width)), Image.LANCZOS)
                sm.save(os.path.join(ROOT, 'img', kind + '-s', key + '.webp'), 'WEBP', quality=78, method=6)
                if kind == 'card':
                    # Hintergrund für Motive ohne eigenes Foto: Bildfläche der Karte, unscharf und entsättigt
                    bg = os.path.join(ROOT, 'img', 'bg')
                    os.makedirs(bg, exist_ok=True)
                    c = im.crop((int(im.width * .08), int(im.height * .05), int(im.width * .92), int(im.height * .78)))
                    c.thumbnail((640, 640))
                    c = c.filter(ImageFilter.GaussianBlur(9))
                    c = ImageEnhance.Color(c).enhance(0.15)
                    c.save(os.path.join(bg, key + '.jpg'), quality=74)
                await pg.close()
        await b.close()

asyncio.run(main(set(sys.argv[1:])))
