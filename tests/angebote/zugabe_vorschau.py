"""Zugabe im kleinen Kreis (statt Streichpreis) – rendert Beispiele nach tests/angebote/out/zugabe_*.jpg"""
import base64, json, os
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'render_tests.py')).read().split('CASES=')[0])
FAELLE = [
  {'name': 'zugabe_gyros', 'angebot': {'titel': 'Gyros mit Zaziki', 'preis': 15.4, 'einheit': 'kg', 'zugabe': '500 g Zaziki', 'zugabe_satz': 'Pro kg gibt es 500 g Zaziki gratis dazu!\nNur solange der Vorrat reicht.',
    'gueltig_von': '2026-12-21', 'gueltig_bis': '2026-12-24', 'bild_url': '/modules/mittagstisch/Gerichte/gyros.jpg'}},
  {'name': 'zugabe_lang', 'angebot': {'titel': 'Leberkäse', 'preis': 1.99, 'einheit': '100g', 'zugabe': 'je kg ein Glas süßer Senf',
    'gueltig_von': '2026-12-21', 'gueltig_bis': '2026-12-24', 'bild_url': '/modules/angebote/produktbilder/sorgundseitz/rinderleber.jpg'}},
]
with sync_playwright() as pw:
    b = pw.chromium.launch(); pg = b.new_page(); pg.route('http://t.local/**', handler); pg.goto('http://t.local/__harness')
    res = pg.evaluate("""async (cases)=>{
      const v=await (await fetch('/modules/angebote/vorlagen/sorgundseitz/preis-angebot.json')).json(); const out={};
      for(const c of cases){ for(const f of ['tv','feed','story']){ const cv=document.createElement('canvas');
        await MPAngebotRenderer.render(cv,v,f,c.angebot,'/modules/angebote/vorlagen/sorgundseitz/'); out[c.name+'_'+f]=cv.toDataURL('image/jpeg',0.92) }}
      return out}""", FAELLE)
    os.makedirs(S + '/out', exist_ok=True)
    for k, v in res.items(): open(f'{S}/out/{k}.jpg', 'wb').write(base64.b64decode(v.split(',')[1]))
    print('rendered', len(res)); b.close()
