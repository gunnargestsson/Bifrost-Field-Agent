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
