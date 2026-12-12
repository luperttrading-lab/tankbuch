# Führung: Kilometer-Zeile leuchtet, großer Kamera-Knopf, Weg von Hand (4 Bildschirmgrößen)
# Aufruf: python3 tests/oberflaeche_fuehrung.py   (pip install playwright; Chromium liegt in der Cloud-Umgebung unter /opt/pw-browsers)
import glob, os
CHROME = (glob.glob('/opt/pw-browsers/chromium-*/chrome-linux*/chrome') or [None])[0]   # None: Playwright-eigenes Chromium
APP = 'file://' + os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'index.html'))
import sys
from playwright.sync_api import sync_playwright
LUTZ = os.path.join(os.path.dirname(__file__), '..', '3-icon.png')   # irgendein Bild: offline nicht lesbar → nachgebautes Bildmodell
SDK = 'https://cdn.jsdelivr.net/npm/@anthropic-ai/sdk@1.3.0/+esm'
FAKE = '''class APIError extends Error {} class AuthenticationError extends APIError {} class RateLimitError extends APIError {}
export default class Anthropic { constructor(o){ this.beta = { messages: { create: async () => ({ stop_reason: 'end_turn',
  content: [{ type: 'text', text: JSON.stringify({ lesbar: true, betrag: 74.29, liter: 34.73, preis_pro_liter: 2.139 }) }] }) } }; } }
Anthropic.APIError = APIError; Anthropic.AuthenticationError = AuthenticationError; Anthropic.RateLimitError = RateLimitError;'''
ok = True
def pr(name, bed, info=''):
    global ok; ok &= bool(bed); print('OK  ' if bed else 'FAIL', name, info)
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=CHROME)
    for w, h in [(390, 664), (390, 763), (375, 553), (430, 833)]:
        print(f'--- {w}x{h}')
        ctx = b.new_context(viewport={'width': w, 'height': h}, is_mobile=True, has_touch=True, device_scale_factor=2)
        ctx.route(SDK, lambda r: r.fulfill(status=200, body=FAKE, headers={'content-type': 'text/javascript', 'access-control-allow-origin': '*'}))
        p = ctx.new_page(); fehler = []; p.on('pageerror', lambda e: fehler.append(str(e)))
        p.goto(APP)
        p.evaluate("localStorage.clear(); localStorage.setItem('tankbuch.einstellungen', JSON.stringify({eingerichtet:true})); localStorage.setItem('tankbuch.apikey', 'sk-ant-test')")
        p.reload(); p.wait_for_timeout(400)
        hv = lambda: p.evaluate("document.getElementById('z-km').classList.contains('hervor')")
        kn = lambda: p.evaluate("!document.getElementById('btn-foto-gross').hidden")
        passt = lambda: p.evaluate("document.documentElement.scrollHeight <= innerHeight + 1")
        pr('beim Öffnen leuchtet Gefahren', hv() and not kn() and passt())
        p.click('.held'); p.wait_for_timeout(100)
        pr('Tipp woanders → zurück', not hv())
        p.reload(); p.wait_for_timeout(300)
        p.click('#f-km'); p.keyboard.type('420'); p.wait_for_timeout(100)
        pr('Kilometer drin → Kamera-Knopf (schon beim Tippen)', kn() and not hv())
        p.locator('#f-km').blur(); p.wait_for_timeout(500)          # nach dem Schließen der Tastatur rechnet passeGroesseAn() die Zeilen neu
        bb = p.locator('#btn-foto-gross').bounding_box()
        r1 = p.locator('#f-liter').evaluate("e => e.closest('.zeile').getBoundingClientRect().toJSON()")
        r2 = p.locator('#f-preis').evaluate("e => e.closest('.zeile').getBoundingClientRect().toJSON()")
        bez = p.evaluate("Math.max(...[...document.querySelectorAll('#formular .zeile .bez')].slice(1, 3).map(e => e.getBoundingClientRect().right))")
        mitte = bb['y'] + bb['height'] / 2
        pr('Knopf mittig auf der Linie Getankt/Bezahlt', abs(mitte - r1['bottom']) <= 2 and bb['y'] > r1['top'] and bb['y'] + bb['height'] < r2['bottom'] and passt(),
           f"Knopf y {bb['y']:.0f}-{bb['y']+bb['height']:.0f}, Linie {r1['bottom']:.0f}, Zeilen {r1['top']:.0f}-{r2['bottom']:.0f}")
        pr('verdeckt weder Beschriftung noch Zahlen', bb['x'] > bez + 4 and bb['x'] + bb['width'] <= r1['right'] - 90,
           f"Knopf x {bb['x']:.0f}-{bb['x']+bb['width']:.0f}, Beschriftung bis {bez:.0f}, rechts {r1['right']:.0f}")
        pr('Text passt in den Knopf', p.evaluate("(b => b.scrollWidth <= b.clientWidth + 1 && b.scrollHeight <= b.clientHeight + 1)(document.getElementById('btn-foto-gross'))"))
        with p.expect_file_chooser() as fc: p.click('#btn-foto-gross')
        # der Knopf steckt in der <label>-Zeile „Getankt“: der Tipp darf das Literfeld nicht fokussieren (sonst wäre der Knopf sofort weg)
        pr('Knopf-Tipp fokussiert nicht das Literfeld', p.evaluate("document.activeElement.id") != 'f-liter' and kn())
        fc.value.set_files(LUTZ)
        p.wait_for_function("document.getElementById('foto-karte').open", timeout=30000); p.wait_for_timeout(150)
        p.click('#fk-uebernehmen'); p.wait_for_timeout(150)
        pr('Meldung passt zur Reihenfolge (Kilometer stehen schon drin)', p.text_content('#update-text') == 'Übernommen – jetzt speichern', p.text_content('#update-text'))
        pr('Foto übernommen → Knopf weg', p.input_value('#f-liter') == '34,73' and p.input_value('#f-preis') == '74,29' and p.input_value('#f-km') == '420' and not kn())
        # manueller Weg
        p.evaluate("localStorage.removeItem('tankbuch.entwurf')"); p.reload(); p.wait_for_timeout(300)
        p.click('#f-km'); p.keyboard.type('380'); p.locator('#f-km').blur(); p.wait_for_timeout(100)
        rb = p.locator('#f-liter').evaluate("e => e.getBoundingClientRect().toJSON()")
        p.mouse.click(rb['right'] - 20, rb['top'] + rb['height'] / 2); p.wait_for_timeout(100)
        pr('rechts auf Zahl → von Hand, Knopf weg', not kn() and p.evaluate("document.activeElement.id") == 'f-liter')
        p.keyboard.type('40,5'); pr('Tippen klappt', p.input_value('#f-liter') == '40,5')
        # Bearbeiten eines Eintrags: keine Führung
        p.fill('#f-preis', '80'); p.evaluate("document.activeElement.blur()")
        p.evaluate("document.getElementById('formular').requestSubmit()"); p.wait_for_timeout(200)
        pr('gespeicherter Eintrag: keine Führung', not hv() and not kn())
        p.click('#btn-abbrechen'); p.wait_for_timeout(150)
        pr('Neue Tankung: Führung wieder da', hv() and not kn())
        pr('keine Seitenfehler', not fehler, str(fehler))
        ctx.close()
    # Kilometerstand-Modus: die Stand-Zeile leuchtet
    ctx = b.new_context(viewport={'width': 390, 'height': 664}, is_mobile=True, has_touch=True)
    p = ctx.new_page(); p.goto(APP)
    p.evaluate("localStorage.clear(); localStorage.setItem('tankbuch.einstellungen', JSON.stringify({eingerichtet:true, kmModus:'stand'}))")
    p.reload(); p.wait_for_timeout(300)
    pr('Stand-Modus: Kilometerstand leuchtet', p.evaluate("document.getElementById('z-stand').classList.contains('hervor') && !document.getElementById('z-km').classList.contains('hervor')"))
    b.close()
sys.exit(0 if ok else 1)
