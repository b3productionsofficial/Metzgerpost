"""Angebote: Gratis-Zugabe statt Streichpreis (ZG-01 … ZG-07). Mock-Datenbank."""
import os, json
HIER = os.path.dirname(os.path.abspath(__file__)); UI = os.path.join(HIER, '..', 'angebote', 'ui_test.py')
exec(open(UI).read().split('with sync_playwright()')[0].replace('__file__', repr(UI)))
OUT = os.path.join(HIER, 'out'); os.makedirs(OUT, exist_ok=True)
erg = []
def pruefe(i, ok, t): ok = bool(ok); erg.append(ok); print(('OK     ' if ok else 'FEHLER ') + i + ' ' + t)
# Pixel in der Mitte des kleinen Kreises (TV-Layout 712/277, d 219) – hellgrün, wenn der Kreis gezeichnet ist
KREIS = "()=>{const c=document.getElementById('vorschau');const s=c.width/1920;const d=c.getContext('2d').getImageData(Math.round(870*s),Math.round(310*s),1,1).data;return [d[0],d[1],d[2]]}"
def gruen(px): return px[1] > px[0] + 15 and px[1] > 150

with sync_playwright() as pw:
    b = pw.chromium.launch(); ctx = b.new_context(viewport={'width': 1440, 'height': 1000}); ctx.route('**/*', route)
    pg = ctx.new_page(); pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto('http://t.local/shared/style.css')
    pg.evaluate("s=>localStorage.setItem('__mockdb',s)", json.dumps(SEED))
    pg.evaluate("localStorage.setItem('mp_admin_selected_kunde','sorgundseitz')")
    pg.goto('http://t.local/modules/angebote/bearbeiten.html?kunde=test0001'); pg.wait_for_selector('.ag-produkt-btn'); pg.wait_for_timeout(400)
    pg.click('.ag-produkt-btn >> text=Frische Rinderlende'); pg.fill('#preis', '14,90'); pg.wait_for_timeout(900)
    ohne = pg.evaluate(KREIS)
    pruefe('ZG-01', pg.is_hidden('#zugabe-satz-feld') and not gruen(ohne), f'ohne Zugabe/Streichpreis kein kleiner Kreis, kein Satz-Feld (Pixel {ohne})')

    pg.fill('#zugabe', '500 g Zaziki'); pg.wait_for_timeout(1000)
    satz = pg.input_value('#zugabe-satz'); mit = pg.evaluate(KREIS)
    pruefe('ZG-02', satz == 'Pro kg gibt es 500 g Zaziki gratis dazu!' and gruen(mit) and pg.is_disabled('#streichpreis'),
           f'Zugabe → Kreis gezeichnet ({mit}), Satz vorgeschlagen „{satz}“, Vorher-Preis gesperrt')
    pg.locator('#vorschau').screenshot(path=OUT + '/zugabe_01_vorschau.png')

    pg.click('#einheit >> text=100 g'); pg.wait_for_timeout(300)
    s2 = pg.input_value('#zugabe-satz')
    pg.fill('#zugabe-satz', 'Ab 1 kg gibt es 500 g Zaziki gratis!'); pg.click('#einheit >> text=kg'); pg.wait_for_timeout(300)
    s3 = pg.input_value('#zugabe-satz')
    pruefe('ZG-03', s2 == 'Pro 100 g gibt es 500 g Zaziki gratis dazu!' and s3 == 'Ab 1 kg gibt es 500 g Zaziki gratis!',
           'Vorschlag folgt der Einheit, eigener Satz bleibt erhalten')

    # Enter = eigener Zeilenumbruch (max. einer)
    pg.fill('#zugabe-satz', ''); pg.click('#zugabe-satz')
    pg.keyboard.type('Pro kg 500 g Zaziki gratis!'); pg.keyboard.press('Enter'); pg.keyboard.type('Nur solange der Vorrat reicht.')
    pg.keyboard.press('Enter'); pg.keyboard.type('X'); pg.wait_for_timeout(800)
    umb = pg.input_value('#zugabe-satz')
    pruefe('ZG-08', umb == 'Pro kg 500 g Zaziki gratis!\nNur solange der Vorrat reicht. X', 'Enter bricht in die 2. Zeile um, ein 3. Umbruch wird verhindert: ' + repr(umb))
    pg.fill('#zugabe-satz', 'Ab 1 kg gibt es 500 g Zaziki gratis!')
    pg.click('#zeit-chips >> text=Nächste Woche')
    with pg.expect_navigation(timeout=20000): pg.click('#btn-speichern')
    pg.wait_for_selector('.ag-item'); pg.wait_for_timeout(400)
    db = pg.evaluate("JSON.parse(localStorage.getItem('__mockdb'))")
    neu = [a for a in db['angebote'] if a['titel'] == 'Frische Rinderlende'][0]
    liste = pg.inner_text('.ag-list') if pg.query_selector('.ag-list') else pg.inner_text('body')
    pruefe('ZG-04', neu.get('zugabe') == '500 g Zaziki' and neu.get('zugabe_satz') == 'Ab 1 kg gibt es 500 g Zaziki gratis!' and neu.get('streichpreis') is None
           and '+ 500 g Zaziki gratis' in liste and neu.get('render_tv_url'), 'gespeichert (zugabe, zugabe_satz, Bilder) und in der Liste sichtbar')

    pg.goto(f"http://t.local/modules/angebote/bearbeiten.html?kunde=test0001&id={neu['id']}"); pg.wait_for_timeout(1500)
    pruefe('ZG-05', pg.input_value('#zugabe') == '500 g Zaziki' and pg.input_value('#zugabe-satz') == 'Ab 1 kg gibt es 500 g Zaziki gratis!',
           'Bearbeiten lädt Zugabe und eigenen Satz wieder')
    pg.fill('#zugabe-satz', ''); pg.fill('#zugabe', ''); pg.fill('#streichpreis', '19,90'); pg.check('#bestaetigt'); pg.wait_for_timeout(900)
    sp = pg.evaluate(KREIS)
    pruefe('ZG-06', pg.is_disabled('#zugabe') and pg.is_hidden('#zugabe-satz-feld') and gruen(sp), 'zurück zu Streichpreis: Zugabe gesperrt, Kreis zeigt Streichpreis')
    with pg.expect_navigation(timeout=20000): pg.click('#btn-speichern')
    pg.wait_for_timeout(400)
    neu2 = [a for a in pg.evaluate("JSON.parse(localStorage.getItem('__mockdb'))")['angebote'] if a['id'] == neu['id']][0]
    pruefe('ZG-07', neu2.get('zugabe') is None and neu2.get('zugabe_satz') is None and neu2.get('streichpreis') == 19.9, 'Zugabe wird beim Wechsel sauber gelöscht')
    b.close()
fehler = [e for e in errors if 'pageerror' in e or not e.startswith('console')]
pruefe('ZG-00', not fehler, 'keine Skriptfehler ' + str(fehler[:3]))
print('ERGEBNIS', len([x for x in erg if x is True]), '/', len(erg))
