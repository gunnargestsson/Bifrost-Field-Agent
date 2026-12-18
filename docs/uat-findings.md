# UAT findings (17.12.2026)

Environment: UAT sandbox, company "Origo Demo". Synthetic/test data only; no tokens or personal data recorded here.

## Resources
- A user can own several time-sheet Resources. `Projects.MyDay.Get` without `resourceNo` fails with `ConflictingIdentifiers` ("send resourceNo"). The app needs a resource picker.
- `MyDay.Get {resourceNo}` works; shape: `technician{resourceNo,name}`, `visits[]`, `nextVisit`, `summary`, `nextSteps[]`.
- First call may return `ConnectTimeout`; a retry succeeded. Add retry with backoff for reads.

## Van stock
- `Projects.VanStock.Get` fails with `PreconditionFailed` until a van location is registered on the Technician Setup page (admin task in BC).

## Generic writes (Data.Records.Set)
- Request shape: `{"data":[{"id"|"primaryKey":{..},"fields":{..}}]}`; `clientRequestId` is NOT accepted on this type.
- User Task insert works (write guard allows it). `primaryKey {"ID":0}` auto-assigns the ID. `Description` is a base64 BLOB and round-trips as base64. `Priority` returns the localized caption.
- Comment Line insert works but `LineNo_` is NOT auto-assigned: sending 0 stores line 0. The app must read existing lines and use max+1 (or a gap of 10000).

## Generic reads (Data.Records.Get)
- `tableView` syntax: `SORTING(ID) WHERE(Assigned To=FILTER(<guid>))` (display field names, FILTER, no braces/CONST). `CONST(...)` with braces is rejected.
- Resource filter by owner: `WHERE(Time Sheet Owner User ID=FILTER(<user>))`.
- The `fields` parameter is not defined for this type (ignored).

## Test records created in UAT
- User Task ID 1 "FA spike memo (test)"; Comment Line on a project (line 0), prefix "[Field note ...] spike test".

## Decision: resource number comes from Help.WhoAmI.Get
- The app always uses `resource.no` from `Help.WhoAmI.Get` as `resourceNo` for all `Projects.*` calls (no resource picker).
- Requirement: that Resource must have Use Time Sheet = true and Time Sheet Owner User ID = the signed-in user; otherwise `PermissionDenied`.
- If `resource` is missing in WhoAmI, the app errors out (clear message, no fallback, no picker).
- Time sheet approval is out of scope (approver field is irrelevant to the app).
- UAT: resource GTG was set up this way (Use Time Sheet on, owner = the test user; the approver was also set, which was not needed). `MyDay.Get {resourceNo:"GTG"}` now succeeds (0 visits).
- `VanStock.Get` takes no `resourceNo` parameter (unknown parameter warning); it resolves the van from the signed-in user's Technician Setup.

## End-to-end flow verified in UAT (17.12.2026), resource from WhoAmI (GTG)
Setup done through Bifrost writes: Location FAVAN1, Proj. Technician Setup (ResourceNo_=GTG, VanLocationCode=FAVAN1),
Inventory Posting Setup for FAVAN1, own item journal batch (LEIÐR|FAVAN) posted with `expectedCount`, planning line via `Projects.PlanningLine.Create`
(needs explicit `lineNo`; parameters are flat, not `lines[]`).

| Step | Message type | Notes |
|---|---|---|
| Day plan | `Projects.MyDay.Get {resourceNo, include:["address","items"]}` | visit: projectNo, taskNo, description, customerName, phone, planningDate, lineNo, plannedHours, loggedHours, timeSheetNo, timeSheetLineNo, openUsage, address{}, items[] |
| Time sheet | `Projects.MyTimeSheet.Create {startingDate (Monday), resourceNo}` | returns timeSheetNo, period |
| Start | `Projects.Visit.Start {resourceNo, projectNo, taskNo, kind, clientRequestId}` | returns visitId, startedAt |
| Parts | `Projects.VisitItem.Register {resourceNo, projectNo, taskNo, items:[{itemNo, quantity}], clientRequestId}` | takes projectNo/taskNo, not visitId; returns lines[], shortages[] |
| Stop | `Projects.Visit.Stop {resourceNo, visitId, note, clientRequestId}` | returns hours (0 when under rounding), timeSheetNo |
| Complete | `Projects.Visit.Complete {resourceNo, visitId, outcome, clientRequestId}` | |
| Report | `Projects.VisitReport.Get {resourceNo, visitId}` | signed, locked, usageLines, photoCount |
| Staging | `Storage.Upload.Begin {fileName, declaredSize}` -> `Append {uploadId, sequence, contentBase64}` -> `CommitToStaging {uploadId, contentType}` | declaredSize must equal decoded bytes (checked) |
| Sign-off | `Projects.Visit.SignOff {resourceNo, visitId, signerName, signatureStagingId, clientRequestId}` | visit becomes signed + locked |
| Usage | `Projects.Usage.List {timeSheetNo}` / `Usage.Submit {timeSheetNo}` | List has no `resourceNo` parameter; status Open -> Submitted |
| Sheet | `Projects.MyTimeSheet.Submit {timeSheetNo}` | |
| Van | `Projects.VanStock.Get {}` | items[{itemNo, description, inventory, pendingUsage, available, binCode, belowMinimum}] |

Notes: signature/photo staging works end to end, so the artifact path is feasible for sign-off if the browser can send base64 through the `mcp` capability.
Photo capture from the camera is still unproven in the artifact sandbox (no camera capability; file input untested).

## Demo data created in UAT (18.12.2026, through the Bifröst Origo connector)
- Projects `FA-1001`, `FA-1002`, `FA-1003` (`Projects.Project.Create`), each with a task and a Resource planning line for `GTG` on 2026-12-18 (FA-1001 also one on 2026-12-21).
- Items 1017 Filter, 1018 Seal kit, 1019 Hose (`Inventory.Item.Create` from template `SWP01TPL`; the fourth call hit an occupied number 1020 and was refused).
- Reorder point 5 on items 1017 and 1019; stock posted to van location `FAVAN1` with `Inventory.ItemJournal.Create` and `Post` in batch `LEIÐR|FAVAN` (20, 8 and 2 pieces). 1019 now shows `belowMinimum`.
- Two User Tasks (memos) assigned to the test user; a Comment Line with time rules on `FA-1001`.

## Real connector shapes learned
- `list_companies` answers `tenants[] > environments[] > companies[]` (fields `company`, `company_id`; environment has `environment` and `type`). Sandboxes are hidden unless `show_sandbox` is true. The page now reads this shape.
- Writes outside a known sandbox need `confirm: true` on `inbound_invoke`; the page passes it after its own confirm sheet.
- `Inventory.ItemJournal.Create` numbers new lines after the highest existing line, including blank placeholders left by earlier posts.

## How the screenshots are made
`tools/shoot.py` drives the page's live code path with Playwright. `tools/replay.py` replaces the `mcp` capability and answers from `tools/fixtures/uat-recorded.json` (recorded from UAT, names made synthetic). It checks that the page asks for the connector named "Bifröst Origo".
