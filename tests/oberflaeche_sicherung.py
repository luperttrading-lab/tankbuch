# Sicherungs-Erinnerung: Punkt am Zahnrad ab 3 ungesicherten Tankungen, Stand in den Einstellungen, Export vermerkt die Sicherung
# Aufruf: python3 tests/oberflaeche_sicherung.py   (pip install playwright; Chromium liegt in der Cloud-Umgebung unter /opt/pw-browsers)
import glob, json, os, sys, tempfile
from playwright.sync_api import sync_playwright
CHROME = (glob.glob('/opt/pw-browsers/chromium-*/chrome-linux*/chrome') or [None])[0]   # None: Playwright-eigenes Chromium
APP = 'file://' + os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'index.html'))
BILDER = os.environ.get('TANKBUCH_BILDER')          # optional: Ordner für Bildschirmfotos
ok = True
def pr(name, bed, info=''):
    global ok; ok &= bool(bed); print('OK  ' if bed else 'FAIL', name, info)
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=CHROME)
    p = b.new_context(viewport={'width': 375, 'height': 553}, is_mobile=True, has_touch=True, device_scale_factor=2, accept_downloads=True).new_page()
    fehler = []; p.on('pageerror', lambda e: fehler.append(str(e)))
    p.goto(APP)
    p.evaluate("localStorage.clear(); localStorage.setItem('tankbuch.einstellungen', JSON.stringify({eingerichtet:true}))"); p.reload(); p.wait_for_timeout(300)
    punkt = lambda: p.evaluate("document.getElementById('btn-einstellungen').classList.contains('faellig')")
    stand = lambda: p.text_content('#sicherung-stand')
    banner = lambda: p.text_content('#update-text')
    zeit = lambda: p.evaluate("(JSON.parse(localStorage.getItem('tankbuch.sicherung') || '{}')).zeit || null")
    passt = lambda: p.evaluate("document.documentElement.scrollHeight <= innerHeight + 1")
    def tanken(km):
        if p.locator('#btn-abbrechen').is_visible(): p.click('#btn-abbrechen'); p.wait_for_timeout(80)
        p.fill('#f-liter', '40'); p.fill('#f-preis', '80'); p.fill('#f-km', km)
        p.evaluate("document.activeElement.blur(); document.getElementById('formular').requestSubmit()"); p.wait_for_timeout(150)
    pr('leer: kein Punkt, kein Text', not punkt() and stand() == '')
    tanken('600'); tanken('610')
    pr('2 Tankungen: noch kein Punkt', not punkt() and banner() == 'Eintrag gespeichert', banner())
    tanken('620')
    pr('3. Tankung: Punkt am Zahnrad + Hinweis', punkt() and banner() == 'Eintrag gespeichert · 3 Tankungen ohne Sicherung – unter ⚙ exportieren' and passt(), banner())
    p.wait_for_timeout(400)
    if BILDER: p.screenshot(path=os.path.join(BILDER, 'sicherung_start.png'))
    p.click('#btn-einstellungen'); p.wait_for_timeout(250)
    pr('Einstellungen: „Noch nie gesichert“', stand() == 'Noch nie gesichert – 3 Tankungen liegen nur auf diesem Gerät.' and p.evaluate("document.getElementById('btn-export').classList.contains('faellig')"), stand())
    if BILDER:
        p.locator('#btn-export').scroll_into_view_if_needed(); p.wait_for_timeout(200); p.screenshot(path=os.path.join(BILDER, 'sicherung_einstellungen.png'))
    # Teilen abgebrochen: zählt nicht, kein Download
    p.evaluate("""(() => { Object.defineProperty(navigator, 'canShare', { value: () => true, configurable: true });
      Object.defineProperty(navigator, 'share', { value: () => Promise.reject(new DOMException('abgebrochen', 'AbortError')), configurable: true }); })()""")
    geladen = []; p.on('download', lambda d: geladen.append(d))
    p.click('#btn-export'); p.wait_for_timeout(300)
    pr('Teilen abgebrochen: nicht vermerkt, kein Download', zeit() is None and not geladen and stand().startswith('Noch nie gesichert'), stand())
    # Teilen geklappt: vermerkt
    p.evaluate("(() => { Object.defineProperty(navigator, 'share', { value: () => Promise.resolve(), configurable: true }); })()")
    p.click('#btn-export'); p.wait_for_timeout(300)
    heute = p.evaluate("new Date().toLocaleDateString('de-DE', { day: '2-digit', month: '2-digit', year: 'numeric' })")
    pr('Teilen geklappt: „alles gesichert“', zeit() is not None and stand() == 'Letzte Sicherung: ' + heute + ' – alles gesichert.' and not geladen, stand())
    # ohne Teilen-Funktion: Download, ebenfalls vermerkt; Datei enthält die Einträge, aber keinen Sicherungsvermerk
    p.evaluate("(() => { localStorage.removeItem('tankbuch.sicherung'); Object.defineProperty(navigator, 'canShare', { value: undefined, configurable: true }); })()"); p.reload(); p.wait_for_timeout(300)
    p.click('#btn-einstellungen'); p.wait_for_timeout(200)
    with p.expect_download() as dl: p.click('#btn-export')
    datei = os.path.join(tempfile.mkdtemp(), 'sicherung.json'); dl.value.save_as(datei)
    inhalt = json.load(open(datei, encoding='utf-8'))
    pr('Download: vermerkt, 3 Einträge in der Datei', zeit() is not None and len(inhalt['eintraege']) == 3 and 'sicherung' not in json.dumps(inhalt), stand())
    p.click('#btn-einstellungen-zu'); p.wait_for_timeout(200)
    pr('nach dem Export: Punkt weg', not punkt())
    p.wait_for_timeout(20); tanken('630')
    pr('neue Tankung danach: 1 offen, kein Punkt', not punkt() and banner() == 'Eintrag gespeichert' and stand() == 'Letzte Sicherung: ' + heute + ' – seitdem 1 neue Tankung.', stand())
    # neues Gerät: Sicherung einspielen → gilt als gesichert, kein Punkt
    p.evaluate("localStorage.clear(); localStorage.setItem('tankbuch.einstellungen', JSON.stringify({eingerichtet:true}))"); p.reload(); p.wait_for_timeout(300)
    p.click('#btn-einstellungen'); p.wait_for_timeout(200)
    p.set_input_files('#f-import', datei); p.wait_for_timeout(300); p.click('#frage-import-merge'); p.wait_for_timeout(300)
    n = p.evaluate("JSON.parse(localStorage.getItem('tankbuch.eintraege')).length")
    pr('Sicherung eingespielt: 3 Einträge, nichts offen', n == 3 and not punkt() and stand().endswith('– alles gesichert.'), stand())
    pr('keine Seitenfehler', not fehler, str(fehler))
    b.close()
sys.exit(0 if ok else 1)
