# Bifröst message types: usage report, feedback and suggestions

Date: 18.12.2026. Environment: UAT sandbox (company Origo Demo), through the Bifröst Origo connector (earlier calls through the `bifrost` MCP server).
Scope: what the Field Agent app needed, what worked, what was awkward, and what would make the next integrator's work easier.
Everything below was observed in real calls during the build. Items marked "unverified" were read from help but not exercised.

## 1. Message types used

| Area | Message type | Result in UAT | Notes |
|---|---|---|---|
| Identity | `Help.WhoAmI.Get` | Works | Large answer; only `user`, `resource`, `environment` are needed |
| Identity | `list_companies`, `switch_company` (tools) | Works | Nested answer, see finding 12 |
| Day plan | `Projects.MyDay.Get` | Works | Needs `resourceNo` when the user owns several resources |
| Timer | `Projects.Visit.Start / Stop / Complete` | Works | `clientRequestId` supported |
| Van | `Projects.VanStock.Get` | Works after setup | Needs a van location in Technician Setup |
| Parts | `Projects.VisitItem.Register` | Works | Takes `projectNo`/`taskNo`, not `visitId` |
| Usage | `Projects.Usage.List / Submit` | Works | No `resourceNo` parameter |
| Time sheet | `Projects.MyTimeSheet.Create / Submit` | Works | Submit answered "Open, changed false" with no hours |
| Sign-off | `Storage.Upload.Begin / Append / CommitToStaging`, `Projects.Visit.SignOff`, `Projects.VisitReport.Get` | Works | Size check is strict |
| Setup data | `Projects.Project.Create`, `Projects.PlanningLine.Create` | Works | See finding 7 |
| Setup data | `Inventory.Item.Create`, `Inventory.ItemJournal.Create / Post` | Works | See findings 8 to 10 |
| Memos, notes | `Data.Records.Get / Set` on User Task, Comment Line, Resource, Location and others | Works | See findings 4 to 6 |

## 2. What worked well

- Error answers carry a stable `code`, the affected `parameter`, and a `nextStep` that was usually enough to fix the call without reading help. Examples: `ConflictingIdentifiers` ("send resourceNo"), the Technician Setup message on `VanStock.Get`, the declared-size mismatch on `CommitToStaging`.
- `clientRequestId` on visit calls makes retries safe.
- The `expectedCount` confirmation on `ItemJournal.Post` stopped a wrong post: it excludes blank placeholder lines and is checked.
- `Help.Fields.Get` made the generic `Data.Records.Set` usable for tables without a typed message (Technician Setup, Location, Item Journal Batch).
- `UnknownParameter` is caught before anything runs on write types.
- Sandbox writes run without extra confirmation; `confirm: true` is required elsewhere. A sensible guard.

## 3. Findings and suggestions

Severity: **High** blocks or misleads an integrator, **Medium** costs time, **Low** polish.

### Consistency of the resource parameter (Medium)
1. `MyDay.Get`, `Visit.*` and `VisitItem.Register` take `resourceNo`; `VanStock.Get` and `Usage.List` reject it as unknown. With several owned resources it is unclear which one `VanStock.Get` uses.
   Suggest: accept `resourceNo` everywhere, or document how the owner's single resource is chosen. Return `resourceNo` in every answer.
2. `ConflictingIdentifiers` on `MyDay.Get` says "send resourceNo" but does not list the resources the user owns.
   Suggest: include `resources: [{no, name}]` in the error so a client can offer a choice.
3. `Help.WhoAmI.Get` returns a `resource` (via the employee link) that was not a time sheet resource of the user. The first call with it failed with `PermissionDenied`. We now require it to be the user's time sheet resource, which needed a BC change.
   Suggest: add `fieldTechnician: {resourceNo, vanLocation, ready: true/false, missing: []}` to WhoAmI, so a client can show exactly what setup is missing.

### Generic writes (High for memos and notes)
4. `Data.Records.Set` has no `clientRequestId`. A memo saved twice after a timeout creates two User Tasks. The app can only warn the user.
   Suggest: accept `clientRequestId` on `Data.Records.Set`, or add typed messages (see section 4).
5. `Comment Line` does not auto-assign `LineNo_`; sending 0 stores line 0 and a second note would collide. The `Comment` field holds 80 characters, so notes must be split. Callers must read the existing lines first.
   Suggest: a typed `Projects.Note.Add` that numbers lines, splits text, and adds the author prefix.
6. `tableView` rules are easy to get wrong: `CONST({guid})` is refused, display names with spaces and `FILTER(...)` work. The `fields` parameter on `Data.Records.Get` is silently ignored (warning only).
   Suggest: put two working examples (GUID filter, display-name field) at the top of the Data.Records.Get help.

### Projects and items (Medium)
7. `Projects.PlanningLine.Create` needs an explicit `lineNo` and the caller must find a free one. A request with a `lines` array (the shape `Projects.Project.Create` uses) answered `UnknownParameter` and suggested `lineNo`, which is a misleading near match.
   Suggest: auto-assign `lineNo`, accept `lines[]`, and make the near-match hint smarter.
8. `Inventory.Item.Create` needs `templateCode` and cannot set the item number. One call failed because the number series returned an item number (1020) that already had ledger entries: "cannot change Type because item ledger entries exist". The cause is not visible in that message.
   Suggest: skip occupied numbers and retry, or return a clear `NumberSeriesOutOfSync` error.
9. `Inventory.ItemJournal.Post` posts every line of a batch, including other people's lines. We created our own batch to avoid posting someone else's test lines. There is no message type to create a batch (we used `Data.Records.Set`).
   Suggest: `Post` with `documentNo` or `lineIds`, and an `Inventory.ItemJournal.CreateBatch`.
10. A missing Inventory Posting Setup for a new location surfaced only at post time, with a clear message. A `Check` pass for new locations would catch it earlier. Low.

### Answers and parameters (Medium)
11. Unknown parameters on read types: the conventions text says reads only warn unless `strict: true`. In practice `VanStock.Get` and `Usage.List` returned `status: Error, code: UnknownParameter`, while `Data.Records.Get` only warned. Please make this consistent with the documentation.
12. `list_companies` returns tenants, then environments, then companies. This is not stated in the tool description and cost us a bug in the page (flat list assumed). It also lists every company in the sign-in tenant, including other customers' production companies. A field agent app should show only companies enabled for field work.
    Suggest: document the shape; add an admin flag "enabled for Field Technician API" and a filter parameter.
13. `nextSteps` has three shapes: strings with message type names (`Visit.Stop`), objects with `type` and `parameters` (`MyDay.Get`), and a long sentence (`VisitReport.Get`). Please use one structure: `{type, parameters, reason}`.
14. Answer texts follow the user's language (Icelandic here), with US-style dates inside BC texts ("12/17/26"). Machine-readable keys next to the translated `summary` would let a client show its own language.
15. `Visit.Stop` answered `Success` with `hours: 0` for a visit of a few seconds and no sign of rounding. Suggest `roundedFrom` and `minimumApplied` fields so the app can explain "0 hours".
16. `MyTimeSheet.Submit` answered `Success`, line status `Open`, `changed: false` when the sheet had no hours. A client cannot tell "nothing to submit" from "failed". Suggest `nothingToSubmit: true`.
17. `Visit.Start` and the other visit types are described as "known" in places and fully in others. A complete help page for each, with a request and response example, would help. (Unverified: some parameters we did not use, such as `autoStop` and `at`.)

### Cost and size (Medium)
18. `describe_message_type` repeats the same ~10 KB conventions text in every answer, and the `Data.Records.Set` help is about 49 KB. In an AI session this is the largest cost of exploring the API.
    Suggest: `include_conventions` (default false after the first answer) and a `sections` parameter (for example `parameters,errors,examples`).
19. `Help.WhoAmI.Get` returns notifications, approvals and a system prompt. Suggest an `include` list.
20. Every screen load costs several chargeable messages (WhoAmI, MyDay, VanStock, User Task list). Suggest an aggregated read, for example `Projects.FieldDay.Get`, returning resource, visits, running visit and van stock in one message.

### Staging (Low)
21. `Storage.Upload.Begin` returns `chunkSizeHint` of about 240 MiB, which is not realistic for base64 through a chat connector. A hint of 1 to 4 MiB would guide clients better. Staging retention is not stated; please document the lifetime of an unused `stagingId`.
22. One failed `CommitToStaging` (declared size 68, received 70) left an open upload. Its cleanup is not documented.

### Transient errors (Low)
23. The first `MyDay.Get` of a session timed out (`error_type: ConnectTimeout`, no `code`); the retry worked. Suggest stamping such errors `retryable: true` with `retryAfterMs`, as the artifact `mcp` capability does.

## 4. Suggested new message types

| Suggestion | Why |
|---|---|
| `Projects.Visit.Get {running: true}` or `runningVisit` inside `MyDay.Get` | The app keeps the running visit in browser storage; a second device or a cleared browser loses it |
| `Projects.Note.Add / List` | Typed project notes: numbering, 80-character split, author prefix, idempotency |
| `Memo.Create / List / Complete` (User Task for the caller) | Idempotent memos without the generic table writes |
| `Projects.FieldDay.Get` | One message per screen load |
| `Projects.Visit.AddPhoto` | Photos after sign-off or per visit step |
| `Inventory.ItemJournal.CreateBatch` | Safe test and seed batches |

## 5. Method and limits

- Calls were made in a sandbox with synthetic setup data. Production behaviour (permissions, write guard, quotas) was not exercised.
- The `bifrost` MCP server was used first, then the Bifröst Origo connector; behaviour looked identical.
- The page itself has run against recorded UAT responses in a test harness (`tools/replay.py`), not yet inside the Claude app on a phone.
- Feedback on wording and shapes reflects one integrator's first pass. Please treat the numbered items as suggestions to discuss.
