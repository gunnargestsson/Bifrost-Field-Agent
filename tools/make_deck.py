"""Build docs/Field-Agent-solution.pptx from docs/screenshots (synthetic demo data only).
Usage: python tools/make_deck.py   (needs: pip install python-pptx)"""
import pathlib
from lxml import etree
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

root = pathlib.Path(__file__).resolve().parent.parent
shots = root / "docs" / "screenshots"
INK, MUTED, TEAL = RGBColor(0x14, 0x23, 0x2B), RGBColor(0x5B, 0x6B, 0x73), RGBColor(0x0B, 0x7A, 0x75)
LIGHT, LINE, WHITE = RGBColor(0xEA, 0xF1, 0xF2), RGBColor(0xC9, 0xD3, 0xD7), RGBColor(255, 255, 255)
prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
blank = prs.slide_layouts[6]
FOOT = "Field Agent  ·  Origo  ·  18.12.2026  ·  Drafted with AI assistance (Claude); review before sharing externally"


def tb(s, x, y, w, h, text="", size=16, bold=False, color=INK, align=PP_ALIGN.LEFT):
    b = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = b.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = text
    r.font.size, r.font.bold, r.font.color.rgb, r.font.name = Pt(size), bold, color, "Calibri"
    p.alignment = align
    return b


def bullets(s, x, y, w, items, size=17, gap=8):
    b = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(5.3))
    tf = b.text_frame
    tf.word_wrap = True
    for i, it in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        head, sep, rest = it.partition("|")
        r = p.add_run()
        r.text = "•  " + head
        r.font.size, r.font.name, r.font.bold, r.font.color.rgb = Pt(size), "Calibri", bool(sep), INK
        if sep:
            r2 = p.add_run()
            r2.text = rest
            r2.font.size, r2.font.name, r2.font.color.rgb = Pt(size), "Calibri", MUTED
        p.space_after = Pt(gap)
    return b


def slide(title, sub=None):
    s = prs.slides.add_slide(blank)
    bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(0.18), prs.slide_height)
    bar.fill.solid()
    bar.fill.fore_color.rgb = TEAL
    bar.line.fill.background()
    tb(s, 0.5, 0.3, 12.3, 0.8, title, 30, True)
    if sub:
        tb(s, 0.5, 1.0, 12.3, 0.4, sub, 15, False, MUTED)
    tb(s, 0.5, 7.08, 12.3, 0.3, FOOT, 9, False, MUTED)
    return s


def phone(s, name, x, y=1.45, h=5.2, cap=None):
    pic = s.shapes.add_picture(str(shots / name), Inches(x), Inches(y), height=Inches(h))
    pic.line.color.rgb = LINE
    pic.line.width = Pt(1)
    w = pic.width / 914400
    if cap:
        tb(s, x - 0.3, y + h + 0.05, w + 0.6, 0.35, cap, 11, False, MUTED, PP_ALIGN.CENTER)


def box(s, x, y, w, h, text, fill=LIGHT):
    sh = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill
    sh.line.color.rgb = LINE
    tf = sh.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    for i, line in enumerate(text.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = line
        r.font.size, r.font.bold, r.font.color.rgb, r.font.name = Pt(15 if i == 0 else 12), i == 0, INK, "Calibri"


def arrow(s, x1, y1, x2, y2):
    c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = TEAL
    c.line.width = Pt(2.25)
    ln = c.line._get_or_add_ln()
    tail = etree.SubElement(ln, "{http://schemas.openxmlformats.org/drawingml/2006/main}tailEnd")
    tail.set("type", "triangle")


def table(s, x, y, w, rows, colw, size=13, rowh=0.5):
    t = s.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w), Inches(rowh * len(rows))).table
    for j, cw in enumerate(colw):
        t.columns[j].width = Inches(cw)
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            c = t.cell(i, j)
            c.text = ""
            r = c.text_frame.paragraphs[0].add_run()
            r.text = val
            r.font.size, r.font.name, r.font.bold = Pt(size), "Calibri", i == 0
            r.font.color.rgb = WHITE if i == 0 else INK
            c.fill.solid()
            c.fill.fore_color.rgb = TEAL if i == 0 else (LIGHT if i % 2 == 0 else WHITE)


# 1 title
s = prs.slides.add_slide(blank)
bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
bg.fill.solid()
bg.fill.fore_color.rgb = INK
bg.line.fill.background()
tb(s, 0.8, 2.0, 7.4, 1.2, "Field Agent", 54, True, WHITE)
tb(s, 0.8, 3.2, 7.4, 1.6, "A phone app for Business Central field work, built as a Claude app on the Bifröst MCP connection", 22, False, RGBColor(0xBF, 0xD9, 0xD8))
tb(s, 0.8, 5.4, 8, 0.4, "Origo  ·  18.12.2026  ·  Status: working prototype, call flow tested in UAT", 14, False, RGBColor(0x98, 0xA9, 0xB1))
tb(s, 0.8, 6.9, 11, 0.3, "Drafted with AI assistance (Claude). Screenshots: the page driven by Playwright against responses recorded in UAT, names made synthetic.", 10, False, RGBColor(0x98, 0xA9, 0xB1))
pic = s.shapes.add_picture(str(shots / "03-visit-running.png"), Inches(9.3), Inches(0.9), height=Inches(5.7))
pic.line.color.rgb = RGBColor(0x40, 0x55, 0x5E)

# 2 problem
s = slide("Field agents need one place to work, not five screens", "The goal")
bullets(s, 0.6, 1.7, 7.4, [
    "Who|  A Resource in Business Central who works on Projects at customer sites.",
    "Today|  Time, parts from the van, customer sign-off and quick notes live in different places, or on paper.",
    "Goal|  One phone app: start the visit timer, register parts, get the customer's signature, dictate a memo.",
    "Rule|  Read and write to Business Central, but every write is confirmed by the user first.",
    "Not in scope|  Service orders. Only Projects, time sheets and the field functions Bifröst adds to BC.",
], 17)
box(s, 8.6, 1.9, 4.1, 1.1, "Resource in BC\nthe signed-in user's own resource")
box(s, 8.6, 3.3, 4.1, 1.1, "Project + Task\nplanned visit for today")
box(s, 8.6, 4.7, 4.1, 1.1, "Time, parts, signature, memo\nregistered from the phone", RGBColor(0xD6, 0xEE, 0xEC))
arrow(s, 10.65, 3.0, 10.65, 3.3)
arrow(s, 10.65, 4.4, 10.65, 4.7)

# 3 scope
s = slide("What the first version does", "Scope decisions made with the product owner")
table(s, 0.6, 1.6, 12.1, [
    ["Area", "In version 1", "Decision"],
    ["Day plan", "Today's visits with customer, address, planned hours", "Read via Projects.MyDay.Get"],
    ["Time", "Visit timer, travel and work as separate timers", "Start / stop / complete; no manual hours"],
    ["Van", "View stock, register parts used on a visit", "Back office restocks the van"],
    ["Sign-off", "Customer signature and photos, required", "Visit is locked after sign-off"],
    ["Memos", "Dictated notes as BC User Tasks, assigned to the user", "Not linked to a project"],
    ["Project notes", "Add a note as a Comment Line on the project", "Existing comments are never edited"],
    ["Time sheet", "Submit only", "Approval is out of scope"],
    ["Languages", "Icelandic and English, multi-tenant", "Company chosen through Bifröst"],
], [2.0, 5.9, 4.2])

# 4 architecture
s = slide("Architecture: the phone talks to Business Central through Bifröst", "Delivery order: Claude artifact first, installable web app (PWA) later for customers' agents")
box(s, 0.6, 2.2, 2.6, 1.4, "Phone\nClaude app / browser")
box(s, 3.9, 2.2, 2.9, 1.4, "Field Agent page\nsingle HTML file, IS + EN", RGBColor(0xD6, 0xEE, 0xEC))
box(s, 7.5, 2.2, 2.4, 1.4, "Bifröst MCP\nclaude.ai connector")
box(s, 10.5, 2.2, 2.2, 1.4, "Business Central\nProjects, Resources, Items")
arrow(s, 3.2, 2.9, 3.9, 2.9)
arrow(s, 6.8, 2.9, 7.5, 2.9)
arrow(s, 9.9, 2.9, 10.5, 2.9)
bullets(s, 0.6, 4.2, 6.2, [
    "In the page|  one Bifröst client function, one confirmation sheet for all writes, drafts in browser storage.",
    "Capabilities used|  mcp (Bifröst calls), dictation, sample (AI tidy-up).",
    "Same code later|  the client module is reused by a PWA with a small backend.",
], 15)
bullets(s, 7.2, 4.2, 5.5, [
    "Identity|  the Resource comes from Help.WhoAmI.Get. If it is missing, the app stops with a clear message.",
    "Company|  selected through Bifröst; the page shows an environment badge.",
    "Cost|  every call is one Bifröst message.",
], 15)

# 5 Bifröst API
s = slide("Bifröst already has the field-technician functions", "Verified in the UAT sandbox on 17.12.2026")
table(s, 0.6, 1.6, 12.1, [
    ["Need", "Bifröst message type", "Kind"],
    ["Who am I, which resource", "Help.WhoAmI.Get", "read"],
    ["Today's visits", "Projects.MyDay.Get", "read"],
    ["Timer", "Projects.Visit.Start / Stop / Complete", "write, idempotent"],
    ["Van stock", "Projects.VanStock.Get", "read"],
    ["Parts used", "Projects.VisitItem.Register, Usage.List / Submit", "write"],
    ["Signature and photos", "Storage.Upload.Begin / Append / CommitToStaging, Projects.Visit.SignOff", "write, idempotent"],
    ["Time sheet", "Projects.MyTimeSheet.Create / Submit", "write"],
    ["Memos and notes", "Data.Records.Get / Set on User Task and Comment Line", "generic read/write"],
], [3.6, 6.4, 2.1])
tb(s, 0.6, 6.35, 12, 0.6, "Idempotent calls take a clientRequestId, so a retry after a dropped connection does not book twice.", 14, False, MUTED)

# 6 my day
s = slide("My day: planned visits, one tap to start")
bullets(s, 0.6, 1.5, 6.0, [
    "Shows|  customer, project and task, address, planned and logged hours.",
    "Two timers|  travel and work are started separately.",
    "Confirm first|  the start button opens a sheet with the exact call that will be sent.",
    "One running visit|  starting another one stops the running visit first.",
    "Resource|  taken from Help.WhoAmI.Get, never typed or picked.",
], 17)
phone(s, "01-day-is.png", 7.0, cap="Day plan (Icelandic)")
phone(s, "02-confirm-start.png", 9.9, cap="Confirmation before the write")

# 7 visit + parts
s = slide("Visit: running timer, parts and notes")
bullets(s, 0.6, 1.5, 4.6, [
    "Timer|  shows elapsed time from the start time Bifröst returned.",
    "Parts|  pick an item from the van, enter a quantity, confirm. Usage stays open until submitted.",
    "Low stock|  registering more than the van holds needs an extra yes.",
    "Project note|  a new Comment Line with a [Field note] prefix. Lines hold 80 characters, so long notes are split.",
], 15)
phone(s, "03-visit-running.png", 5.4, h=5.0, cap="Running visit")
phone(s, "04b-lowstock-warning.png", 8.0, h=5.0, cap="Low-stock warning")
phone(s, "04c-note-confirm.png", 10.6, h=5.0, cap="Project note")

# 8 sign-off
s = slide("Sign-off: customer signature and photos")
bullets(s, 0.6, 1.5, 6.0, [
    "Draw|  the customer signs with a finger on a canvas; photos come from the camera or gallery.",
    "Stage|  files are uploaded in three calls (Begin, Append, CommitToStaging) and return a stagingId.",
    "Sign|  Projects.Visit.SignOff uses the stagingIds; the visit becomes signed and locked.",
    "Order|  the visit must be completed first.",
    "Photos|  shrunk to 1280 px on the phone before upload.",
    "Checked|  Bifröst refuses an upload whose size differs from the declared size.",
], 16)
phone(s, "05-signature.png", 7.0, cap="Signature and two photos")
phone(s, "06-confirm-signoff.png", 9.9, cap="Confirm sign-off")

# 9 memos
s = slide("Memos: dictate on the go, keep them in Business Central")
bullets(s, 0.6, 1.5, 6.0, [
    "Storage|  a BC User Task assigned to the user, not linked to a project.",
    "Dictation|  the dictation capability when the device offers it, otherwise the phone keyboard microphone.",
    "AI tidy-up|  suggests a title and cleaned text. The user edits and approves; the page says when AI was used.",
    "Draft safety|  the text is kept on the device until BC confirms the save.",
    "No duplicates|  this write has no request key, so after a failure the app tells the user to check the list first.",
], 16)
phone(s, "08-memo-ai.png", 7.0, cap="Dictated text, tidied")
phone(s, "10-memo-saved.png", 9.9, cap="Saved memo in the list")

# 10 van + time + language
s = slide("Van stock, time sheet and language")
bullets(s, 0.6, 1.5, 4.6, [
    "Van|  stock in the van location, with open usage subtracted and a below-minimum flag.",
    "Time sheet|  submit only; approval stays in BC.",
    "Languages|  Icelandic and English, switch in the header.",
    "Formats|  dd.mm.yyyy, 24-hour time, comma as decimal separator.",
    "Themes|  follows light or dark on the phone.",
], 15)
phone(s, "07-van.png", 5.4, h=5.0, cap="Van stock")
phone(s, "11-timesheet.png", 8.0, h=5.0, cap="Time sheet")
phone(s, "12-day-en-dark.png", 10.6, h=5.0, cap="English, dark")

# 10b first run and guardrails
s = slide("First run and guardrails")
bullets(s, 0.6, 1.5, 6.0, [
    "Company|  the first time, the agent picks the company from the connector's list, or enters it by hand. The choice is kept on the device.",
    "Identity|  the Resource comes from Help.WhoAmI.Get. Without one, the app stops and tells the user what to ask for.",
    "Environment|  the header shows which environment is connected.",
    "Connector|  uses the viewer's own claude.ai connector, so BC permissions are the user's own.",
], 16)
phone(s, "13-company-picker.png", 7.0, cap="Choose company")
phone(s, "14-no-resource.png", 9.9, cap="No resource: stop with a message")

# 11 safety
s = slide("Safe by design: nothing is written without a confirm")
bullets(s, 0.6, 1.6, 12.0, [
    "Confirm sheet|  every write shows what it will do and the exact message type and payload before it is sent.",
    "Retries|  reads retry on a connection timeout; writes never retry on their own.",
    "Idempotency|  visit, sign-off and usage calls carry a clientRequestId. Memos and notes do not, so the app guards against double saves.",
    "Existing data|  project comments are never edited or deleted; new lines get the next free line number.",
    "Environment badge|  the header shows which environment is connected.",
    "No secrets|  the repository holds no tokens, customer data or personal data; screenshots use synthetic data.",
    "AI use|  AI-tidied memos are labelled; this deck and the code were drafted with AI assistance and need a human review.",
], 17, 10)

# 12 UAT verified
s = slide("Verified in the UAT sandbox, with demo data", "Calls made through the Bifröst Origo connector on 17.12.2026 and 18.12.2026 in a sandbox test company")
table(s, 0.6, 1.6, 12.1, [
    ["Step", "Result in UAT"],
    ["Demo data created", "3 projects with planning lines for today, 3 items, van location with 5 items, 2 memos"],
    ["Identify resource from Help.WhoAmI.Get", "Works once the resource has Use Time Sheet and the user as owner"],
    ["Day plan, company list, switch company", "Visits with customer, address, planned hours; companies listed per environment"],
    ["Create time sheet, start, stop, complete visit", "Works; hours round to 0 for a few seconds"],
    ["Register parts, list and submit usage", "Open, then Submitted; van stock shows the pending usage"],
    ["Stage a signature PNG and sign off", "Visit signed and locked"],
    ["User Task memo create, read back, base64 text", "Works for the user's own tasks"],
    ["Project note as Comment Line", "Works; line number is not assigned automatically"],
], [5.0, 7.1], 13, 0.5)

# 13 findings and risks
s = slide("What we learned, and what is still open")
bullets(s, 0.6, 1.5, 6.1, [
    "Setup needed in BC|  a van location in Technician Setup, a posting setup for it, and the time sheet owner on the resource.",
    "Line numbers|  Comment Line numbers must be assigned by the app.",
    "Size check|  uploads must declare the exact byte size.",
    "No request key|  User Task and Comment Line writes cannot be made idempotent.",
], 16)
bullets(s, 7.0, 1.5, 5.8, [
    "Open: camera|  photo capture from the camera is untested inside the Claude artifact sandbox.",
    "Open: phone test|  the page runs its live code path in the test harness. It still has to be run once inside the Claude app on a phone.",
    "Open: offline|  no offline mode in an artifact; drafts only.",
    "Open: customers' agents|  they need a claude.ai account and the connector, which points to the PWA.",
], 15)

# 14 roadmap
s = slide("Next steps")
table(s, 0.6, 1.6, 12.1, [
    ["When", "What", "Why"],
    ["Now", "Publish the page as a private artifact; test on Claude mobile with the Origo connector", "Confirms mcp, dictation and photo capture on a real phone"],
    ["Next", "Test photos and signature on iOS and Android", "Decides artifact versus PWA for sign-off"],
    ["Next", "Add unit tests with recorded, synthetic Bifröst responses", "Protects the call shapes found in UAT"],
    ["Later", "PWA with a small backend and sign-in to Bifröst", "For customers' field agents"],
    ["Later", "Offline queue for visits and parts", "Sites without coverage"],
], [1.4, 6.6, 4.1], 14, 0.7)

out = root / "docs" / "Field-Agent-solution.pptx"
prs.save(str(out))
print("saved", out, len(prs.slides._sldIdLst), "slides")
