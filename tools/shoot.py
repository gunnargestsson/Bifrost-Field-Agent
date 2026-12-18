"""Take phone screenshots of src/app.html in demo mode (synthetic data only).
Usage: python tools/shoot.py   (needs: pip install playwright; uses the installed Chrome)"""
import pathlib, sys, tempfile
from playwright.sync_api import sync_playwright

root = pathlib.Path(__file__).resolve().parent.parent
src = (root / "src" / "app.html").read_text(encoding="utf-8")
wrapped = '<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"></head>' + src + "</html>"
tmp = pathlib.Path(tempfile.mkdtemp()) / "app.html"
tmp.write_text(wrapped, encoding="utf-8")
out = root / "docs" / "screenshots"
out.mkdir(parents=True, exist_ok=True)
base = tmp.as_uri() + "?mock=1"
errors = []

def shot(page, name):
    page.wait_for_timeout(350)
    page.evaluate("document.querySelectorAll('.toast').forEach(e=>e.remove())")
    page.screenshot(path=str(out / f"{name}.png"), full_page=False)
    print("shot", name)

with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome")
    def new(scheme="light", extra=""):
        ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, color_scheme=scheme, has_touch=True, is_mobile=True)
        pg = ctx.new_page()
        pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.goto(base + extra)
        pg.wait_for_selector("#main .card, #main .empty", timeout=8000)
        return ctx, pg

    # 1 day plan (Icelandic)
    ctx, pg = new(extra="&lang=is"); shot(pg, "01-day-is")
    # 2 confirm sheet before starting work
    pg.click("button[data-kind=work] >> nth=0"); pg.wait_for_selector(".sheet"); shot(pg, "02-confirm-start")
    pg.click("#ok"); pg.wait_for_selector("#timer"); pg.wait_for_timeout(1200); shot(pg, "03-visit-running")
    # 4 parts: register 2 pieces -> confirm
    pg.wait_for_selector("#partSel"); pg.select_option("#partSel", "S-220"); pg.fill("#partQty", "2")
    pg.click("#bPart"); pg.wait_for_selector(".sheet"); shot(pg, "04-confirm-parts")
    pg.click("#ok"); pg.wait_for_timeout(500)
    # 5 stop + complete
    pg.click("#bStop"); pg.wait_for_selector(".sheet"); pg.click("#ok"); pg.wait_for_timeout(500)
    pg.click("#bDone"); pg.wait_for_selector(".sheet"); pg.click("#ok"); pg.wait_for_timeout(500)
    # 6 sign-off screen with a drawn signature
    pg.fill("#signer", "Test Customer"); pg.locator("#sig").scroll_into_view_if_needed(); pg.wait_for_timeout(300); box = pg.locator("#sig").bounding_box()
    pg.mouse.move(box["x"] + 30, box["y"] + 110); pg.mouse.down()
    for i, (dx, dy) in enumerate([(70, 30), (110, 120), (160, 50), (210, 110), (260, 40)]):
        pg.mouse.move(box["x"] + dx, box["y"] + dy, steps=6)
    pg.mouse.up()
    pg.evaluate("window.scrollTo(0, document.body.scrollHeight)"); shot(pg, "05-signature")
    pg.click("#bSign"); pg.wait_for_selector(".sheet"); shot(pg, "06-confirm-signoff"); pg.click("#ok"); pg.wait_for_timeout(900)
    # 7 van stock
    pg.click("[data-tab=van]"); pg.wait_for_timeout(600); shot(pg, "07-van")
    # 8 memo: dictated text + AI tidy
    pg.click("[data-tab=memo]"); pg.wait_for_selector("#mText")
    pg.fill("#mText", "kom a stadinn kl niu, siu ekki ljosin virka, skipti um filter og thetti slonguna, vidskiptavinur vill tilbod i nyja daelu")
    pg.click("#bTidy"); pg.wait_for_timeout(500); shot(pg, "08-memo-ai")
    pg.click("#bMemo"); pg.wait_for_selector(".sheet"); shot(pg, "09-confirm-memo"); pg.click("#ok"); pg.wait_for_timeout(900); shot(pg, "10-memo-saved")
    # 9 time sheet
    pg.click("[data-tab=time]"); pg.wait_for_timeout(300); shot(pg, "11-timesheet")
    ctx.close()

    # English, dark
    ctx, pg = new(scheme="dark", extra="&lang=en"); shot(pg, "12-day-en-dark"); ctx.close()
    b.close()

print("console errors:", errors if errors else "none")
sys.exit(1 if errors else 0)
