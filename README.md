# Bifrost-Field-Agent

A phone app for Business Central field agents, built as a Claude app on the Bifröst MCP connection.
The agent is a Resource in BC working on Projects. No service orders: only Projects, time sheets and the field functions Bifröst adds to BC.

**Status:** working prototype. The call flow is verified in a UAT sandbox through the Bifröst Origo connector. The page runs its live code path in a test harness; it still has to be run once inside the Claude app on a phone.

## What it does
- My day: planned visits from `Projects.MyDay.Get`
- Visit timer: start (travel or work), stop, complete
- Van: stock view and parts registration on a visit
- Sign-off: customer signature and photos via Bifröst staging
- Memos: dictated notes stored as BC User Tasks; project notes as Comment Lines
- Time sheet: submit only (approval is out of scope)
- Icelandic and English, light and dark. Every write needs an explicit confirm.

## Files
| Path | Content |
|---|---|
| `src/app.html` | The app: one HTML file (artifact now, PWA later) |
| `docs/Field-Agent-solution.pptx` | 15-slide presentation with screenshots |
| `docs/screenshots/` | Phone screenshots taken from demo mode (synthetic data) |
| `docs/bifrost-api.md` | Message types and call flows per screen |
| `docs/uat-findings.md` | What was verified in UAT, and what BC setup is needed |
| `docs/bifrost-feedback.md` | Report on the Bifröst message types used, with feedback and suggestions |
| `tools/shoot.py` | Drives the page with Playwright and takes the screenshots |
| `tools/replay.py`, `tools/fixtures/` | Replay bridge with responses recorded in UAT (sanitized) |
| `tools/make_deck.py` | Builds the deck (`pip install python-pptx`) |

## Run the demo
Open `src/app.html` in a browser with `?mock=1` (add `&lang=en` for English) for a built-in demo with synthetic data that never calls Bifröst. Run `python tools/shoot.py` to drive the live code path against recorded responses.

## Rules
- Resource No. always comes from `Help.WhoAmI.Get`; if missing, the app stops with a message.
- No tokens, customer data or personal data in this repository. Screenshots use synthetic data.
- Text and code drafted with AI assistance must be reviewed by a person before external use.

## Open items
Camera capture inside the Claude artifact sandbox, the claude.ai connector name, offline mode, and the PWA for customers' agents. See the last slides of the deck.
