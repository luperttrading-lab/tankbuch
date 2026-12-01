# Verbrauchskarte, wenn erst Kilometer eingetragen sind
# Aufruf: python3 tests/oberflaeche_anzeige.py   (pip install playwright; Chromium liegt in der Cloud-Umgebung unter /opt/pw-browsers)
import glob, os
CHROME = (glob.glob('/opt/pw-browsers/chromium-*/chrome-linux*/chrome') or [None])[0]   # None: Playwright-eigenes Chromium
APP = 'file://' + os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'index.html'))
import sys
from playwright.sync_api import sync_playwright
ok = True
def pr(n, b, i=''):
    global ok; ok &= bool(b); print('OK  ' if b else 'FAIL', n, i)
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=CHROME)
    p = b.new_context(viewport={'width': 390, 'height': 664}, is_mobile=True, has_touch=True).new_page()
    p.goto(APP)
    txt = lambda: (p.text_content('#a-verbrauch'), p.text_content('#a-kosten'), p.text_content('#held-marke'))
    # ohne Historie
    p.evaluate("localStorage.clear(); localStorage.setItem('tankbuch.einstellungen', JSON.stringify({eingerichtet:true}))"); p.reload(); p.wait_for_timeout(300)
    p.click('#f-km'); p.keyboard.type('420'); p.wait_for_timeout(100)
    pr('ohne Historie, nur km: „–“ statt 0,0', txt()[0] == '–' and txt()[1] == '–', str(txt()))
    p.fill('#f-liter', '34,73'); p.fill('#f-preis', '74,29'); p.wait_for_timeout(100)
    # 34,73 l / 420 km = 8,27 → 8,3; 74,29 € / 420 km = 0,177 €/km (von Hand gerechnet)
    pr('mit Liter und Betrag: richtige Werte', txt()[0] == '8,3' and txt()[1] == '0,177', str(txt()))
    # mit Historie: letzte Tankung bleibt stehen, bis Liter/Betrag getippt werden
    p.evaluate("""localStorage.clear(); localStorage.setItem('tankbuch.einstellungen', JSON.stringify({eingerichtet:true}));
      localStorage.setItem('tankbuch.eintraege', JSON.stringify([
        {id:'a', datum:'2026-11-01', liter:50, preis:100, km:700, voll:true, ts:1},
        {id:'b', datum:'2026-11-20', liter:53.42, preis:108.39, km:718, voll:true, ts:2}]))""")
    p.reload(); p.wait_for_timeout(300)
    vor = txt()
    p.click('#f-km'); p.keyboard.type('500'); p.wait_for_timeout(100)
    pr('mit Historie, nur km: letzte Tankung bleibt', txt() == vor and vor[2].startswith('Letzte Tankung'), f'{vor} → {txt()}')
    b.close()
sys.exit(0 if ok else 1)
