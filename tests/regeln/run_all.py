"""Alle Regeltests auf einmal – nach jeder Änderung laufen lassen.
Aufruf: python3 tests/regeln/run_all.py      (ca. 3–4 Minuten, kein Internet nötig)
Prüft jede Regel aus docs/REGELN.md anhand der Ausgaben der Einzeltests."""
import subprocess, os, re, sys, time
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))

def lauf(cmd, cwd=REPO, timeout=400):
    t = time.time()
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
        out = r.stdout + r.stderr
    except subprocess.TimeoutExpired:
        out = 'TIMEOUT'
    return out, time.time() - t

# (Regel, Beschreibung, Test, Muster das in der Ausgabe vorkommen MUSS)
PRUEFUNGEN = {
  'regeln': (['node', 'tests/regeln/regeln_test.js'], [
    ('S1-01..S3-03', 'Regel-Logik (Node, alle Fälle)', r'\n\d+ OK, 0 FEHLER'),
  ]),
  'bildschirme': (['python3', 'tests/bildschirme/screens_test.py'], [
    ('S1-03', 'Sonntag zeigt nächste Woche', r"2026-10-25 .*\['MT\[di 27\.10\]', 'S:gyros'\]"),
    ('S1-05', 'Mittwoch groß', r"2026-10-28 .*'MT\[mi 27\.10\]'"),
    ('S1-08', 'Datum-Sonderlayout zuerst', r"2026-10-30 .*'MT\[fr 27\.10\]', 'A:lende', 'S:backschinken'"),
    ('S1-03', 'Samstag schon nächste Woche', r"2026-10-31 .*'MT\[di 03\.11\]'"),
    ('S1-04', 'ohne Woche kein Mittagstisch', r"2026-11-10 .*\['S:gyros', 'S:kotelett'\]"),
    ('S1-10', 'Angebot im Wechsel (Folie 2 = Angebot)', r'Folie 2 aktiv: a:lende'),
    ('S1-07', 'manuell am Sendetag', r"manuell 2026-10-28 \['MT\[do 27\.10\]'\]"),
    ('S1-07', 'manuell abgelaufen', r'manuell 2026-10-29 .*Automatik'),
    ('LZ-04', 'neue Woche ohne Neuladen sichtbar', r"neue Woche: \['S:gyros', 'S:kotelett'\] -> \['MT\[di 10\.11\]'"),
    ('S1-13', 'leerer Kunde → Hinweis', r'leerer Kunde: show'),
    ('S2-02', 'Screen 2 mit Angeboten', r"2026-10-28 \['S:kotelett', 'A:nur2', 'S:gyros', 'A:lende'\]"),
    ('S2-01', 'Screen 2 Rotation', r'rotation: kotelett\.jpg -> gyros\.jpg'),
    ('S1-06', 'keine JS-Fehler', r'FEHLER: \[\]'),
  ]),
  'screen3': (['python3', 'screen_test.py'], [
    ('S3-02', 'Angebot läuft ab Montag', r"2026-10-26 \['lende\.jpg', 'gulasch\.jpg', 'lende\.jpg', 'gyros\.jpg'\]"),
    ('S3-01', 'nach Ende nur Bilder', r"2026-11-03 \['gulasch\.jpg', 'gyros\.jpg'\]"),
    ('LZ-04', 'beendetes Angebot verschwindet', r"nach beenden: \['lende\.jpg', 'gulasch\.jpg', 'gyros\.jpg'\]"),
    ('S1-13', 'leer → Hinweis', r'leerer kunde: show'),
  ]),
  'angebote_render': (['python3', 'render_tests.py'], [
    ('AN-01..06', 'alle Folien gerendert', r'rendered 16'),
  ]),
  'angebote_ui': (['python3', 'ui_test.py'], [
    ('AN-07..11', 'Oberfläche ohne Fehler', r'FEHLER: \[\]'),
  ]),
  'display_manager': (['python3', 'tests/regeln/dm_test.py'], [
    ('DM-01', 'Warnung ohne Woche (Karte + Ablauf)', r'DM-01 ohne Woche, Karte: True \| Warnung im Ablauf: True'),
    ('DM-01', 'keine Warnung mit Woche', r'DM-01 mit Woche, Warnung: False'),
    ('DM-02', 'Angebote an den Karten', r'Mittagstisch \|\| Heute: 6 Folien · Runde 1 min · 1 Angebot'),
    ('DM-04', 'Live-Vorschau zeigt auf v2', r'DM-04 Live-Vorschau: screen-v2\.html\?kunde=6544d8e6'),
    ('DM-05', 'Ablauf = TV-Regeln (Mi)', r"DM-05 Ablauf S1 Mi: \['M:Mittwoch', 'A:Frische', 'S:Warme', 'A:Frische', 'S:20', 'A:Frische'\]"),
    ('DM-05', 'Ablauf für anderes Datum (So)', r"DM-05 Ablauf S1 So 01\.11\.: \['M:Dienstag', 'S:Warme'\]"),
    ('DM-06', 'Pausieren nimmt aus der Runde', r"DM-06 pausiert gespeichert: False \| Ablauf: \['M:Mittwoch', 'A:Frische', 'S:Warme', 'A:Frische'\]"),
    ('DM-06', 'Reihenfolge + Tage ändern', r"DM-06 Reihenfolge/Tage: \['20', 'Warme Theke'\] \[0, 1, 2, 3, 4, 5, 6\] False"),
    ('DM-06', 'Umbenennen', r'DM-06 Name: Gruppenbild'),
    ('DM-06', 'Datum statt Wochentage', r'DM-06 Datum: datum 2026-10-28'),
    ('S1-01', 'Mittagstisch-Tage ändern wirkt', r"S1-01 MT-Tage ohne Mi: \[0, 1, 2, 4, 5, 6\] \| Ablauf: \['S:Gruppenbild'"),
    ('S1-07', 'manuell nur heute + zurück', r"S1-07 manuell: 4 \| Ablauf: \['M:Donnerstag'\] \| Karte manuell: True"),
    ('S1-07', 'Zurück zur Automatik', r'S1-07 zurück: False'),
    ('S2-01', 'Bild pausieren (Screen 2)', r"S2-01 pausiert: \[None, False\] \| Ablauf: \['B:Sortiment'\]"),
    ('S2-03', 'Takt speichern', r'S2-03 Takt: 12'),
    ('DM-07', 'Bilder optimieren: verkleinert, Original gemerkt', r'DM-07 Ergebnis: ✅ 1 Bild optimiert: .* Original gemerkt: /modules/display/assets/Bildschirm_1_Dienstag\.png'),
    ('S3-02', 'Ablauf Screen 3', r"DM-05 Ablauf S3: \['A:Frische', 'B:Grillsaison'\]"),
    ('DM', 'Handy ohne seitliches Scrollen', r'Handy scrollWidth: 390'),
    ('DM', 'keine JS-Fehler', r'errors \[\]'),
  ]),
  'generator': (['python3', 'tests/regeln/generator_test.py'], [
    ('GE-01', 'Woche beim gewählten Kunden', r"nach Speichern 1 \[\['6544d8e6'"),
    ('GE-02', 'gleiche Woche aktualisiert (1 Eintrag)', r"nach Speichern 2 \[\['6544d8e6', '2026-02-18', '[^']*', 'Cordon"),
  ]),
  'generator_paritaet': (['python3', 'tests/regeln/generator_paritaet_test.py'], [
    ('GE-03', 'neuer Renderer = alter: Story', r'GE-03 story .* PIXELGLEICH'),
    ('GE-03', 'neuer Renderer = alter: Feed', r'GE-03 feed .* PIXELGLEICH'),
    ('GE-03', 'neuer Renderer = alter: Druck vorne', r'GE-03 front .* PIXELGLEICH'),
    ('GE-03', 'neuer Renderer = alter: Druck hinten', r'GE-03 back .* PIXELGLEICH'),
  ]),
  'generator_neu': (['python3', 'tests/regeln/generator_neu_test.py'], [
    ('GE-04', 'Gerichte: Vorlage → Bibliothek, anlegen/bearbeiten/entfernen', r'(?s)(OK     GE-04.*){5}'),
    ('GE-05', 'Wochen-Knöpfe → Label Di–Fr', r'OK     GE-05'),
    ('GE-06', 'Live-Vorschau = Renderer', r'OK     GE-06 Vorschau Feed = Renderer'),
    ('GE-07', 'Instagram-Text', r'OK     GE-07'),
    ('GE-08', 'Download PNG', r'OK     GE-08'),
    ('GE-09', 'Speichern Bildschirm 1 (Kunde, Format, aktualisieren, TV findet sie)', r'(?s)(OK     GE-09.*){3}'),
    ('GE-10', 'gespeicherte Woche öffnen', r'OK     GE-10'),
    ('GE-11', 'Druck vorne/hinten + zweite Woche', r'OK     GE-11'),
    ('GE-12', 'Handy ohne seitliches Scrollen', r'OK     GE-12'),
    ('GE-13', 'Deckblatt-Datum über beide Wochen, eigener Text bleibt', r'OK     GE-13'),
    ('GE-14', 'Druck: beide Wochen auf einmal für Bildschirm 1', r'OK     GE-14'),
    ('GE-15', 'Wochenpreis als festen Preis speichern (💾 im Preisfeld)', r'OK     GE-15'),
    ('GE', 'keine JS-Fehler', r'OK     GE-00'),
  ]),
  'dashboard': (['python3', 'tests/regeln/dashboard_test.py'], [
    ('DB-01', 'Status Mittagstisch diese Woche (gleiche Regel wie TV)', r'(?s)(OK     DB-01.*){2}'),
    ('DB-02', 'Hinweis nächste Woche fehlt', r'OK     DB-02'),
    ('DB-03', 'Angebote nur eigene, laufende', r'OK     DB-03'),
    ('DB-04', 'Links mit gewähltem Kunden', r'OK     DB-04'),
    ('DB-05', 'Handy ohne seitliches Scrollen', r'OK     DB-05'),
    ('DB', 'keine JS-Fehler', r'OK     DB-00'),
  ]),
  'mandanten_ui': (['python3', 'tests/regeln/mandanten_ui_test.py'], [
    ('MA-01', 'ausgeschaltet = alles wie bisher', r'(?s)(OK     MA-01.*){3}'),
    ('MA-02', 'Admin legt neue Metzgerei mit Code an', r'OK     MA-02'),
    ('MA-03', 'Admin arbeitet „als Kunde“', r'OK     MA-03'),
    ('MA-04', 'Code einlösen (falsch abgelehnt)', r'OK     MA-04'),
    ('MA-05', 'danach eigene Kunden-ID', r'OK     MA-05'),
    ('MA', 'keine JS-Fehler', r'OK     MA-00'),
  ]),
  'textpassung': (['python3', 'tests/bildschirme/textpassung_test.py'], [
    ('S1-12', 'lange Gerichtnamen enden über dem Preis (alle 4 Layouts)', r'(?s)(OK     S1-12.*){4}'),
    ('S1-13', 'kurze Gerichtnamen behalten ihre Schriftgröße', r'(?s)(OK     S1-13.*){4}'),
    ('S1', 'keine JS-Fehler', r'OK     S1-00'),
  ]),
  'tv_status': (['python3', 'tests/regeln/tv_status_test.py'], [
    ('TV-01', 'ohne Fernseher: „keine Meldung“', r'OK     TV-01'),
    ('TV-02', 'laufender Bildschirm meldet sich online', r'OK     TV-02'),
    ('TV-03', 'Test-Vorschau zählt nicht', r'OK     TV-03'),
    ('TV-04', 'Anzeige läuft unbeeinflusst', r'OK     TV-04'),
    ('TV-05', 'Display Manager: „Jetzt am Fernseher“ + Adresse', r'OK     TV-05'),
    ('TV-06', 'Fernseher mit falscher Kunden-ID wird erkannt', r'OK     TV-06'),
    ('TV-07', 'auch Bildschirm 1 (Mittagstisch)', r'OK     TV-07'),
    ('TV-08', 'Adresse für den Fernseher + Hinweis bei abweichender Adresse', r'OK     TV-08'),
    ('TV-09', 'Online-Meldungen gebündelt (Supabase-Limit pro Gerät)', r'OK     TV-09'),
    ('TV', 'keine JS-Fehler', r'OK     TV-00'),
  ]),
  'vorlagen': (['python3', 'tests/regeln/vorlagen_test.py'], [
    ('VL-01', 'Vorlagen-Seite: 4 Formate + aktuelle Vorschau', r'OK     VL-01'),
    ('VL-02', 'falsches Seitenverhältnis wird abgelehnt', r'OK     VL-02'),
    ('VL-03', 'Vorher/Nachher-Vorschau mit neuem Bild', r'OK     VL-03'),
    ('VL-04', 'Übernehmen speichert + aktiviert', r'OK     VL-04'),
    ('VL-05', 'Generator nutzt neue Vorlage, Download klappt', r'OK     VL-05'),
    ('VL-06', 'andere Formate bleiben unverändert', r'OK     VL-06'),
    ('VL-07', 'kleines Bild → Hinweis, Verlauf bleibt', r'OK     VL-07'),
    ('VL-08', 'zurück zu Standard / älterer Version', r'OK     VL-08'),
    ('VL-09', 'alte Admin-Seite nur für Admins', r'OK     VL-09'),
    ('VL', 'keine JS-Fehler', r'OK     VL-00'),
  ]),
  'zugabe': (['python3', 'tests/regeln/zugabe_test.py'], [
    ('ZG-01', 'ohne Zugabe kein kleiner Kreis', r'OK     ZG-01'),
    ('ZG-02', 'Zugabe im Kreis + Satz vorgeschlagen, Streichpreis gesperrt', r'OK     ZG-02'),
    ('ZG-03', 'Vorschlag folgt Einheit, eigener Satz bleibt', r'OK     ZG-03'),
    ('ZG-04', 'Zugabe gespeichert + in der Liste', r'OK     ZG-04'),
    ('ZG-05', 'Bearbeiten lädt Zugabe wieder', r'OK     ZG-05'),
    ('ZG-06', 'Wechsel zurück zu Streichpreis', r'OK     ZG-06'),
    ('ZG-07', 'Zugabe sauber gelöscht', r'OK     ZG-07'),
    ('ZG-08', 'Enter = eigene 2. Zeile im Satz', r'OK     ZG-08'),
    ('ZG', 'keine JS-Fehler', r'OK     ZG-00'),
  ]),
}
CWD = {'screen3': os.path.join(REPO, 'tests', 'angebote'), 'angebote_render': os.path.join(REPO, 'tests', 'angebote'),
       'angebote_ui': os.path.join(REPO, 'tests', 'angebote')}

nur = sys.argv[1:]
gesamt_ok = gesamt_fehler = 0
for name, (cmd, checks) in PRUEFUNGEN.items():
    if nur and name not in nur: continue
    out, dauer = lauf(cmd, cwd=CWD.get(name, REPO))
    print(f'\n── {name} ({dauer:.0f} s)')
    for regel, text, muster in checks:
        if re.search(muster, out):
            gesamt_ok += 1; print(f'  OK    {regel:10} {text}')
        else:
            gesamt_fehler += 1; print(f'  FEHLT {regel:10} {text}')
    if name == 'regeln':
        for z in out.splitlines():
            if z.startswith('FAIL') or z.startswith('       '): print('        ' + z)
    if any(not re.search(m, out) for _, _, m in checks) and name != 'regeln':
        print('  ── Ausgabe (Ende):'); print('\n'.join('     ' + z for z in out.strip().splitlines()[-12:]))
print(f'\nERGEBNIS: {gesamt_ok} OK, {gesamt_fehler} FEHLT')
sys.exit(1 if gesamt_fehler else 0)
