# Zahlendreher-Hinweise beim Speichern und ehrliche Meldung, wenn der Gerätespeicher nichts annimmt
# Aufruf: python3 tests/oberflaeche_hinweise.py   (pip install playwright; Chromium liegt in der Cloud-Umgebung unter /opt/pw-browsers)
import glob, os, sys
from playwright.sync_api import sync_playwright
CHROME = (glob.glob('/opt/pw-browsers/chromium-*/chrome-linux*/chrome') or [None])[0]   # None: Playwright-eigenes Chromium
APP = 'file://' + os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'index.html'))
ok = True
def pr(name, bed, info=''):
    global ok; ok &= bool(bed); print('OK  ' if bed else 'FAIL', name, info)
# Historie relativ zu heute (Literpreis-Vergleich gilt nur 180 Tage): 6,25 · 7,0 · 7,5 l/100 km → Median 7,0; Literpreise 2,0 · 2,0 · 2,1
HISTORIE = """(() => { const tag = n => { const d = new Date(Date.now() - n * 864e5); return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); };
  localStorage.clear(); localStorage.setItem('tankbuch.einstellungen', JSON.stringify({ eingerichtet: true }));
  localStorage.setItem('tankbuch.eintraege', JSON.stringify([
    { id: 'a', datum: tag(60), liter: 50, preis: 100, km: 800, voll: true, ts: 1 },
    { id: 'b', datum: tag(40), liter: 56, preis: 112, km: 800, voll: true, ts: 2 },
    { id: 'c', datum: tag(20), liter: 60, preis: 126, km: 800, voll: true, ts: 3 }])); })()"""
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=CHROME)
    for w, h in [(390, 664), (375, 553)]:
        print(f'--- {w}x{h}')
        p = b.new_context(viewport={'width': w, 'height': h}, is_mobile=True, has_touch=True).new_page()
        fehler = []; p.on('pageerror', lambda e: fehler.append(str(e)))
        p.goto(APP)
        anzahl = lambda: p.evaluate("JSON.parse(localStorage.getItem('tankbuch.eintraege') || '[]').length")
        banner = lambda: p.text_content('#update-text')
        def eingabe(liter, preis, km):
            p.fill('#f-liter', liter); p.fill('#f-preis', preis); p.fill('#f-km', km)
            p.locator('#f-km').focus()                               # iOS: Feld bleibt beim Antippen des Knopfs fokussiert
        def speichern(): p.evaluate("document.getElementById('formular').requestSubmit()"); p.wait_for_timeout(150)
        # 1) ohne Historie: 70 l erst Hinweis, zweites Speichern übernimmt; 64 l geht direkt
        p.evaluate("localStorage.clear(); localStorage.setItem('tankbuch.einstellungen', JSON.stringify({eingerichtet:true}))"); p.reload(); p.wait_for_timeout(300)
        eingabe('70', '150', '900'); speichern()
        pr('70 l: Hinweis, nicht gespeichert', anzahl() == 0 and 'mehr als in den Tank passt' in banner(), banner())
        speichern(); pr('70 l nochmal: gespeichert', anzahl() == 1)
        p.click('#btn-abbrechen'); p.wait_for_timeout(100)
        eingabe('64', '134,4', '880'); speichern(); pr('64 l: direkt gespeichert', anzahl() == 2, banner())
        # 2) mit Historie: Kilometer-Zahlendreher 480 statt 840 → 56/480 = 11,7 l/100 km, sonst im Mittel 7,0
        p.evaluate(HISTORIE); p.reload(); p.wait_for_timeout(300)
        eingabe('56', '117,6', '480'); speichern()
        pr('Kilometer vertippt: Hinweis mit eigenem Mittel', anzahl() == 3 and '11,7 l/100 km' in banner() and 'sonst im Mittel 7,0' in banner(), banner())
        p.fill('#f-km', '840'); speichern()
        pr('Kilometer korrigiert: gespeichert (6,7 l/100 km)', anzahl() == 4, banner())
        # 3) Betrag-Zahlendreher 71,16 statt 117,60 → 1,271 €/l; Median der letzten drei (2,0 · 2,1 · 2,1) = 2,100 → 39 % darunter
        p.click('#btn-abbrechen'); p.wait_for_timeout(100)
        eingabe('56', '71,16', '800'); speichern()
        pr('Betrag vertippt: Hinweis mit Abstand zur letzten Tankung', anzahl() == 4 and '1,271 €/l' in banner() and '39 % unter' in banner() and '2,100' in banner(), banner())
        speichern(); pr('gleicher Wert nochmal: gespeichert', anzahl() == 5)
        # (der eben gespeicherte Ausreißer wirkt nicht nach: Median von 2,1 · 2,1 · 1,271 bleibt 2,1)
        # 4) Gerätespeicher nimmt nichts an → keine falsche Erfolgsmeldung, Formular bleibt, nichts geht verloren
        p.click('#btn-abbrechen'); p.wait_for_timeout(100)
        p.evaluate("(() => { window.__set = Storage.prototype.setItem; Storage.prototype.setItem = function(k){ if (k === 'tankbuch.eintraege') throw new Error('voll'); return window.__set.apply(this, arguments); }; })()")
        eingabe('56', '117,6', '800'); speichern()
        pr('Speicher gesperrt: „Nicht gespeichert“, Knopf bleibt „Eintrag speichern“', anzahl() == 5 and banner().startswith('Nicht gespeichert') and p.text_content('#btn-speichern') == 'Eintrag speichern' and p.input_value('#f-liter') == '56', banner())
        p.evaluate("(() => { Storage.prototype.setItem = window.__set; })()"); speichern()
        pr('Speicher wieder frei: gespeichert', anzahl() == 6 and p.text_content('#btn-speichern') == 'Gespeichert', banner())
        pr('Startseite passt ohne Scrollen', p.evaluate("document.documentElement.scrollHeight <= innerHeight + 1"))
        pr('keine Seitenfehler', not fehler, str(fehler))
    b.close()
sys.exit(0 if ok else 1)
