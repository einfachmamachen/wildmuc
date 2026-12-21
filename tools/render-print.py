"""Rechnet ein Poster (site/posters/<name>.html oder eine andere Datei im gleichen Format) in Druckdateien um.

    python3 tools/render-print.py site/posters/campfire.html            # -> out/<name> 30x40.png und .pdf
    python3 tools/render-print.py mein-motiv.html "Mein Titel" out/

Ergebnis: PNG 2700 x 3600 px (rund 230 dpi auf 30 x 40 cm) und ein PDF in genau 30 x 40 cm.
Das PNG lädt man in der Werkstatt (wildmuc.de/dein-motiv/) hoch, um es an der Wand zu sehen.
Braucht: playwright (chromium), pillow.
"""
import asyncio, functools, http.server, io, os, shutil, sys, tempfile, threading
from playwright.async_api import async_playwright
from PIL import Image

SITE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'site')
FONTS = "".join("@font-face{font-family:'Josefin Sans';font-weight:%d;src:url(/fonts/josefin-sans-latin-%d-normal.woff2) format('woff2')}" % (w, w) for w in (300, 400, 700))
SCALE = 3


def serve(root, port):
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    http.server.ThreadingHTTPServer(('127.0.0.1', port), functools.partial(Q, directory=root)).serve_forever()


async def render(src, out_dir, name):
    # Die Datei wird neben die Schriften der Website gelegt, damit Josefin Sans geladen wird.
    tmp = tempfile.mkdtemp(dir=SITE, prefix='_print_')
    try:
        shutil.copy(src, os.path.join(tmp, 'p.html'))
        port = 8795
        threading.Thread(target=serve, args=(SITE, port), daemon=True).start()
        async with async_playwright() as p:
            b = await p.chromium.launch()
            ctx = await b.new_context(viewport={'width': 900, 'height': 1200}, device_scale_factor=SCALE)
            pg = await ctx.new_page()
            await pg.goto('http://127.0.0.1:%d/%s/p.html' % (port, os.path.basename(tmp)))
            await pg.add_style_tag(content=FONTS + 'html,body{margin:0}')
            await pg.evaluate('document.fonts.ready')
            await pg.wait_for_timeout(600)
            el = await pg.query_selector('x-dc > div') or await pg.query_selector('body > div')
            im = Image.open(io.BytesIO(await el.screenshot(type='png'))).convert('RGB')
            await b.close()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(out_dir, exist_ok=True)
    base = os.path.join(out_dir, name + ' 30x40')
    im.save(base + '.png')
    # 30 x 40 cm: Auflösung so setzen, dass die Seite genau diese Größe hat
    im.save(base + '.pdf', 'PDF', resolution=im.width / (30 / 2.54), quality=95)
    print(base + '.png', im.size)
    print(base + '.pdf')


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    src = sys.argv[1]
    name = sys.argv[2] if len(sys.argv) > 2 else 'WILDMUC ' + os.path.splitext(os.path.basename(src))[0]
    out = sys.argv[3] if len(sys.argv) > 3 else 'out'
    asyncio.run(render(src, out, name))
