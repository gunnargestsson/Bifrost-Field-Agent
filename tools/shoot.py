"""Drive src/app.html with Playwright and take phone screenshots.
The page runs its LIVE code path (company picker, switch_company, WhoAmI, day plan ...). A replay bridge (tools/replay.py)
stands in for the claude.ai mcp capability and answers from responses recorded in the UAT sandbox (sanitized).
Usage: python tools/shoot.py   (needs: pip install playwright; uses the installed Chrome)
The script clicks through the real UI: pick the company, start a visit, register parts, add a note, stop, complete,
draw a signature, add photos, sign off, tidy and save a memo, submit the time sheet."""
import base64, pathlib, sys, tempfile
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from replay import Replay, INIT_JS

root = pathlib.Path(__file__).resolve().parent.parent
src = (root / "src" / "app.html").read_text(encoding="utf-8")
wrapped = '<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"></head>' + src + "</html>"
work = pathlib.Path(tempfile.mkdtemp())
(work / "app.html").write_text(wrapped, encoding="utf-8")
out = root / "docs" / "screenshots"
out.mkdir(parents=True, exist_ok=True)
base = (work / "app.html").as_uri() + "?x=1"
errors = []

PHOTO_JS = """(n) => { const c = document.createElement('canvas'); c.width = 900; c.height = 600; const x = c.getContext('2d');
 const g = x.createLinearGradient(0,0,900,600); g.addColorStop(0, n ? '#5f7a86' : '#8aa0a8'); g.addColorStop(1, '#d9e2e5'); x.fillStyle = g; x.fillRect(0,0,900,600);
 x.fillStyle = '#2d3f47'; x.fillRect(150,230,600,260); x.fillStyle = '#0b7a75'; x.fillRect(190,270,200,180);
 x.fillStyle = '#ffffff'; x.beginPath(); x.arc(620,360,95,0,7); x.fill(); x.fillStyle = '#2d3f47'; x.beginPath(); x.arc(620,360,55,0,7); x.fill();
 x.fillStyle = '#c9d3d7'; x.fillRect(150,490,600,24);
 return c.toDataURL('image/jpeg', 0.85).split(',')[1]; }"""


def shot(page, name):
    page.wait_for_timeout(350)
    page.evaluate("document.querySelectorAll('.toast').forEach(e=>e.remove())")
    page.screenshot(path=str(out / f"{name}.png"), full_page=False)
    print("shot", name)


def photo(page, n):
    p = work / f"photo{n}.jpg"
    p.write_bytes(base64.b64decode(page.evaluate(PHOTO_JS, n)))
    return str(p)


with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome")

    def new(scheme="light", extra="", noresource=False, pick=True, shots=None):
        rp = Replay(noresource=noresource)
        ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, color_scheme=scheme, has_touch=True, is_mobile=True)
        pg = ctx.new_page()
        pg.expose_function("__bridge", rp.bridge)
        pg.expose_function("__sample", rp.sample)
        pg.add_init_script(INIT_JS)
        pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.goto(base + extra)
        pg.wait_for_selector("[data-co]", timeout=8000)           # first run: company picker
        if shots:
            shot(pg, shots[0])                                     # production companies only
        pg.check("#coSb"); pg.wait_for_selector("button[data-co]:has-text('Origo Demo')")
        if shots:
            shot(pg, shots[1])                                     # with sandbox environments
        pg.click("button[data-co]:has-text('Origo Demo')")
        pg.wait_for_selector("#main .card, #main .empty", timeout=8000)
        return ctx, pg, rp

    # day plan, confirm, running visit
    ctx, pg, rp = new(extra="&lang=is", shots=("13a-company-picker-prod", "13-company-picker"))
    pg.wait_for_selector("button[data-start]"); shot(pg, "01-day-is")
    pg.click("button[data-kind=work] >> nth=0"); pg.wait_for_selector(".sheet"); shot(pg, "02-confirm-start")
    pg.click("#ok"); pg.wait_for_selector("#timer"); pg.wait_for_timeout(1500); shot(pg, "03-visit-running")

    # parts: low-stock warning first (cancel), then a normal registration
    pg.wait_for_selector("#partSel"); pg.select_option("#partSel", "1019"); pg.fill("#partQty", "3")
    pg.click("#bPart"); pg.wait_for_selector(".sheet"); shot(pg, "04b-lowstock-warning"); pg.click("#cx"); pg.wait_for_timeout(300)
    pg.select_option("#partSel", "1018"); pg.fill("#partQty", "2")
    pg.click("#bPart"); pg.wait_for_selector(".sheet"); shot(pg, "04-confirm-parts"); pg.click("#ok"); pg.wait_for_timeout(500)

    # project note
    pg.fill("#noteTxt", "Compressor mount was loose. Tightened and checked vibration. Customer asked about a service contract.")
    pg.click("#bNote"); pg.wait_for_selector(".sheet"); shot(pg, "04c-note-confirm"); pg.click("#ok"); pg.wait_for_timeout(500)

    # stop + complete
    pg.click("#bStop"); pg.wait_for_selector(".sheet"); pg.click("#ok"); pg.wait_for_timeout(500)
    pg.click("#bDone"); pg.wait_for_selector(".sheet"); pg.click("#ok"); pg.wait_for_timeout(500)

    # sign-off with two photos and a drawn signature
    pg.set_input_files("#photo", photo(pg, 0)); pg.wait_for_timeout(500)
    pg.set_input_files("#photo", photo(pg, 1)); pg.wait_for_timeout(500)
    pg.fill("#signer", "Test Customer"); pg.locator("#sig").scroll_into_view_if_needed(); pg.wait_for_timeout(300)
    box = pg.locator("#sig").bounding_box()
    pg.mouse.move(box["x"] + 30, box["y"] + 110); pg.mouse.down()
    for dx, dy in [(70, 30), (110, 120), (160, 50), (210, 110), (260, 40)]:
        pg.mouse.move(box["x"] + dx, box["y"] + dy, steps=6)
    pg.mouse.up(); pg.evaluate("window.scrollTo(0, document.body.scrollHeight)"); shot(pg, "05-signature")
    pg.click("#bSign"); pg.wait_for_selector(".sheet"); shot(pg, "06-confirm-signoff"); pg.click("#ok"); pg.wait_for_timeout(900)

    # van stock after usage
    pg.click("[data-tab=van]"); pg.wait_for_timeout(600); shot(pg, "07-van")

    # memo: dictated text, AI tidy, confirm, saved list
    pg.click("[data-tab=memo]"); pg.wait_for_selector("#mText")
    pg.fill("#mText", "kom a stadinn kl niu, siu ekki ljosin virka, skipti um filter og thetti slonguna, vidskiptavinur vill tilbod i nyja daelu")
    pg.click("#bTidy"); pg.wait_for_timeout(500); shot(pg, "08-memo-ai")
    pg.click("#bMemo"); pg.wait_for_selector(".sheet"); shot(pg, "09-confirm-memo"); pg.click("#ok"); pg.wait_for_timeout(900); shot(pg, "10-memo-saved")

    # time sheet
    pg.click("[data-tab=time]"); pg.wait_for_timeout(300); shot(pg, "11-timesheet")
    ctx.close()

    # English, dark; no-resource stop
    ctx, pg, rp = new(scheme="dark", extra="&lang=en"); pg.wait_for_selector("button[data-start]"); shot(pg, "12-day-en-dark"); ctx.close()
    ctx, pg, rp = new(extra="&lang=en", noresource=True); shot(pg, "14-no-resource"); ctx.close()
    b.close()

print("console errors:", errors if errors else "none")
sys.exit(1 if errors else 0)
