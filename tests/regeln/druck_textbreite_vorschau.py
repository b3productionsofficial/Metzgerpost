"""Druck-Rückseite: langer Text an allen Tagen (Breite wie Freitag, nichts läuft in den Preis). Bild nach tests/regeln/out/druck_textbreite.jpg"""
import os, base64
HIER = os.path.dirname(os.path.abspath(__file__)); UI = os.path.join(HIER, '..', 'angebote', 'ui_test.py')
exec(open(UI).read().split('SEED=')[0].replace('__file__', repr(UI)))
from playwright.sync_api import sync_playwright
LANG = 'Schnitzel, Bratwürste, Frikadelle und Fleischkäse mit Kartoffelsalat'
with sync_playwright() as pw:
    b = pw.chromium.launch(); ctx = b.new_context(); ctx.route('**/*', route); pg = ctx.new_page()
    pg.goto('http://t.local/modules/mittagstisch/index.html?kunde=sorgundseitz'); pg.wait_for_timeout(2000)
    pg.add_script_tag(url='http://t.local/modules/mittagstisch/render.js'); pg.wait_for_timeout(300)
    url = pg.evaluate("""async (LANG) => {
      const G = '/modules/mittagstisch/Gerichte/backfisch.jpg'
      const tag = (txt) => ({ text: txt, bild: G, preis: '€ pro 100g' })
      const z = { kunde: 'sorgundseitz', layout: 'mittagstisch_druck', woche: '22.12.2026 - 25.12.2026',
        tage: { dienstag: tag(LANG), mittwoch: tag('Schnitzel, Bratwürste, Frikadelle und Fleischkäse'), donnerstag: tag(LANG + ' und Soße extra lang'), freitag: tag(LANG) },
        druck: { wocheLinks: '22.12.2026 - 25.12.2026', wocheRechts: '29.12.2026 - 01.01.2027',
          rechts: { dienstag: tag('Schnitzel, Bratwürste, Frikadelle und Fleischkäse'), freitag: tag(LANG) } } }
      const c = document.createElement('canvas'); await MPMittagRender.render(c, 'back', z, {}); return c.toDataURL('image/jpeg', 0.85) }""", LANG)
    open(os.path.join(HIER, 'out', 'druck_textbreite.jpg'), 'wb').write(base64.b64decode(url.split(',')[1])); b.close()
print('ok')
