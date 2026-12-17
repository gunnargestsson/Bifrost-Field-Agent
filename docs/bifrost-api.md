# Bifrost API reference for Field Agent

Source: `describe_message_type` help of the Origo ehf. production company (help checked 2026-12-15),
Bifrost Foundation 28.0.x, Bifrost Projects 28.1.3.x, Bifrost Attachments 28.3.x. All values below are
shapes with placeholders. Message types marked "known" are summarised from earlier work and were not
re-verified here.

## 1. Overview

- All calls go through `/tasks` (read = direction Outbound, write = Inbound). Envelope: `{type, subject?, data}`.
- Every call is metered (`chargeable`), except `Help.*` types.
- The caller is the signed-in user. Self-service types resolve the technician resource from
  **Time Sheet Owner User ID** on the Resource card (or Resource No. in Bifrost User Setup).
  If the user owns more than one resource, send `resourceNo` on every Projects.* call.
- Formats in requests: dates `YYYY-MM-DD`, date-times ISO 8601 (`Z` or offset), decimals with a dot,
  booleans `true/false`. Answers use English enum names, except `Data.Records.*`, which answers captions
  in the call language (`lcid`).
- Write types refuse unknown keys (`UnknownParameter`). Read types only warn unless root `strict:true`.
- Always check `status` (`Success`/`Error`); BC business failures arrive in a 200 answer with `code`, `error`, `nextStep`.
- Start of session: `Help.WhoAmI.Get`, read `personalization.languageId` and pass it as `lcid`.

## 2. Permissions needed

| Need | Permission set |
|---|---|
| All Bifrost reads | `BIFROST Read ori` |
| Day plan, visit brief, visits (start/stop/complete/sign-off), van stock | `PROJ FIELD TECH ori` (+ `PROJ VISIT ori` per Stop/Complete errors) |
| Own time sheet read/write/submit | `PROJ TS SELF ori` |
| Upload (signature, photos) | `BIFROST Attach ori` |
| Generic `Data.Records.Get/Set` | BC read/write permission on the table, plus Bifrost write guard (see 9) |

User must also be Time Sheet Owner User ID on a Resource, otherwise `PermissionDenied` / `PreconditionFailed`.

## 3. Observed response shapes (read-only calls)

`Help.WhoAmI.Get` (free, no data). Fields used by the app:
```
status, personalization{languageId, localeId, timeZone, profileId, company},
user{userName, fullName, userSecurityId}, resource{no, name, type},
employee{no, firstName, lastName, managerNo, resourceNo} | null,
environment{name, companyId, companyName, isProduction, isSandbox},
userSetup{timeSheetAdmin}, unreadNotifications[], pendingApprovals[] | null,
bifrost{foundation{version}, apps[{name, version, appId}]}, setupMode{active}
```
Use `resource.no` as the technician resource. Sections are `null` when not set up or not readable.

`Projects.MyDay.Get` (no params needed; `date` defaults to today):
```
{ status, technician{resourceNo, name}, visits[], nextVisit | null,
  summary: "<n> planned visits for <date>.", nextSteps[] }
```
The sampled day had an empty `visits[]` (no per-visit shape observed). Per-visit field list must come from
`describe_message_type Projects.MyDay.Get` or a day with planned visits (open question 1).

## 4. Message types (detail)

### Projects.Visit.Start (known)
Starts a visit on a project task. Only one running visit per resource; a second start returns
`PreconditionFailed` ("Stop the running visit... or send autoStop true"). Write, not idempotent without `clientRequestId`.

### Projects.Visit.Stop (write)
Stops the caller's running visit and adds the rounded hours to the day's open job line.

| Param | Type | Req | Notes |
|---|---|---|---|
| visitId | int | no | Omitted = the running visit |
| at | string (ISO datetime) | no | Omitted = now. Older than setup tolerance is refused |
| note | string(250) | no | Stored on the visit |
| resourceNo | string(20) | no | Required if user owns several resources |
| clientRequestId | string(100) | no | Same key returns the first result, writes nothing new |

Response: `{status, visitId, hours, timeSheetNo, timeSheetLineNo, day, summary, nextSteps[]}`;
error adds `code`. `nextSteps` = `Projects.Visit.Complete`, `Projects.MyTimeSheet.Submit`.
Behaviour: travel uses the travel work type from Projects Setup, work uses the task line. A missing time
sheet line is created when the caller is planned on the task. **Zero hours after rounding keeps the visit and
creates no day.** Submitted/approved lines are left unchanged. Nothing deleted or submitted.
Errors: PermissionDenied, MissingParameter, InvalidParameterFormat, UnknownParameter, RecordNotFound,
ConflictingIdentifiers, PreconditionFailed, BusinessCentralError, Retryable.

### Projects.Visit.Complete (write)
Stops a running visit first (so Stop is not required before it), marks the visit Completed, and optionally
writes mileage as an open resource usage line.

| Param | Type | Req | Notes |
|---|---|---|---|
| visitId | int | cond. | Omit only when projectNo + taskNo name the visit |
| projectNo / taskNo | string | cond. | Must match visitId if both sent |
| mileageKm | number | no | Positive; omitted = no mileage. Creates an **open** usage line (mileage resource + unit from Projects Setup) |
| outcome | string(250) | no | Stored on the visit |
| resourceNo | string(20) | no | As above |
| clientRequestId | string(100) | no | Same key returns the first result |

Response: `{status, visit{status:"Completed", visitId}, usageEntryNo?, summary, nextSteps[]}`;
nextSteps: `Projects.Visit.SignOff`, `Projects.FollowUp.Request`, `Projects.MyTimeSheet.Submit`, `Projects.Usage.Submit`.
Stop/Complete need **no extra required params**; everything is optional. Hours and usage lines already open
stay. Nothing deleted or submitted. Same error list as Stop. Related: `Projects.FollowUp.Request`.

### Projects.VisitItem.Register (known)
Registers item/part usage on a visit (parts from van). Creates an open usage line; submit later with
`Projects.Usage.Submit`. Parameter list not re-verified.

### Projects.VanStock.Get (known)
Read: items in the technician's van location. Used by the parts picker. Not re-verified.

### Projects.VisitBrief.Get (read, idempotent)
Brief for one task. Needs `BIFROST Read ori` + `PROJ FIELD TECH ori`.

| Param | Type | Req |
|---|---|---|
| projectNo | string(20) | **yes** |
| taskNo | string(20) | **yes** |
| resourceNo | string(20) | if several resources |
| detail | string | no (compact default) |

Response: `{status, project{projectNo, description}, task{taskNo, description},
site{name, address, address2, city, postCode, country, phone}, planned{resources[], items[]
(no, description, remainingQuantity, unitOfMeasure, lineNo)}, myTime{loggedHours, timeSheetNo, timeSheetLineNo},
myUsage[] (entryNo, timeSheetNo, lineNo, type, no, date, quantity, unitOfMeasure, status, reversed, ...),
recordIds{project, task}, history[] (reserved, empty), followUps[], summary, nextSteps[]}`.
`nextSteps` carry ready-made calls (create missing sheet, add missing task line); nothing is written.
Errors: MissingParameter, InvalidParameterFormat, UnknownParameter, RecordNotFound, ConflictingIdentifiers
(several resources, send resourceNo), PermissionDenied, PreconditionFailed (no resource mapped to caller).

### Projects.VisitReport.Get (read)
Visit, usage quantities (no prices), recipient, report. Params: `visitId` or `projectNo`+`taskNo`+`date`,
optional `resourceNo`. Owner of the visit only. Response: `{visit, usageLines[], recipient, report, summary, nextSteps[]}`.
Notes from help: render the report only after the visit is completed and signed; **show the recipient and get
explicit customer consent before sending; Projects does not send email.** Declared `idempotent:false` despite
being a read (treat as repeatable). Errors share one generic text: use your completed visit.

### Projects.Visit.SignOff (known, detail from its help)
Write. Locks a completed visit with the customer signature.

| Param | Type | Req | Notes |
|---|---|---|---|
| visitId or projectNo+taskNo+date | | one form | |
| signerName | string(100) | **yes** | Name of the customer who signed |
| signatureStagingId | GUID | **yes** | Staged PNG or JPEG, max 5 MiB |
| photoStagingIds | GUID[] | no | Up to 10 staged PNG/JPEG. Consumed atomically |
| clientRequestId | string | **yes** | Retry the same signature with the same id |
| resourceNo | string(20) | no | |

Signature must be drawn by the customer, never generated by the assistant. Visit must be completed first
(`Projects.Visit.Complete`). Staging ids are consumed by this call ("take"); they must be created by the same
user in the same company.

### Projects.MyTimeSheet.Get (read, idempotent)
Own sheets only (Owner User ID = caller).

| Param | Type | Notes |
|---|---|---|
| timeSheetNo | string(20) | optional |
| from, to | date | both or neither; `from <= to` (MissingParameter / InvalidParameter) |
| status | string | line status Open, Submitted, Rejected, Approved |
| take | int | 1..100, default 20 |
| skip | int | >= 0 |

Response: `{status, hasMore, timeSheets[{timeSheetNo, timeSheetId, resourceNo, startingDate, endingDate,
lines[{lineNo, type, status, projectNo, taskNo, causeOfAbsenceCode, workTypeCode, description, chargeable,
posted, days[{date,hours}], totalHours, comments[{date,comment}]}]}]}`.
A rejection comment is returned on its line. Usage (item/resource) lines are not included. Time sheet tables
are closed to the generic Data readers by default, so use this type.
No sheet for a period: create it with `Projects.MyTimeSheet.Create` (not described here).

### Projects.MyTimeSheetLine.Set (write, not idempotent)
Adds or edits lines and daily hours on the caller's own sheet. Single transaction, all or nothing.

| Param | Type | Req | Notes |
|---|---|---|---|
| timeSheetNo | string(20) | **yes** | Own sheet |
| lines | array 1..100 | **yes** | See below |

Line keys: `type` (`project` or `resource`; legacy `Job`/`Resource`) required for a new line; `projectNo`,
`projectTaskNo` (alias `taskNo`) required for a new project line; `hours[{date, quantity}]` (alias
`days[{date, hours}]`); `lineNo` to edit an own Open/Rejected unposted line (omit to add); `chargeable`
(JSON boolean; omitted keeps the existing value or BC default); `workTypeCode`, `description` optional.
Dates must be inside the sheet period, hours 0..24, each date once per line, line type cannot change.
Response: `{status, timeSheetNo, lines[{lineNo, status, created, deleted, chargeable, totalHours}]}`.
Rules: an edited Rejected line returns to Open. **An explicit hours edit that leaves an existing line with
zero total hours deletes the line and its details (`deleted:true`)**; there is no separate delete type.
Chargeable-only edits keep hours and description. Submitted, Approved and posted lines: `PreconditionFailed`.
Before writing, read the project's Comment Line notes (section 7) for chargeable/task/work type guidance.
Errors: PermissionDenied (not owner / wrong sheet), MissingParameter, InvalidParameter, InvalidParameterFormat,
UnknownParameter, RecordNotFound, PreconditionFailed, BusinessCentralError (whole call rolled back), Retryable.
No `clientRequestId`: **hours are set per date (absolute), so re-sending the same payload is effectively safe,
but a call without `lineNo` creates a second line.** Always send `lineNo` when editing.

### Projects.MyTimeSheet.Submit (write, idempotent)
Submits own Open/Rejected lines.

| Param | Type | Notes |
|---|---|---|
| timeSheetNo | string(20) | Send this, or `resourceNo`+`date` (not both: ConflictingIdentifiers) |
| resourceNo, date | string, date | alternative selector |
| lineNos | int[] | omit = all open lines; empty array = none |

Response: `{status, lines[{timeSheetNo, lineNo, status, changed, lineType}]}`. Already Submitted lines return
`changed:false`, so a retry is safe. `PreconditionFailed` when no open lines exist. `InvalidLine` if a selected
line is Approved or refused by BC; all selected lines roll back on failure. Retryable on locks.

### Projects.Usage.List (read, idempotent)
Params (all optional): `timeSheetNo`, `status` (Open, Submitted, Approved, Rejected, Transferred, Posted),
`pending` (true = Submitted lines addressed to caller as approver), `skip` (0), `take` (default 50, max 200).
Response: `{status, lines[]}` (own usage lines; line field list not documented, see VisitBrief `myUsage` for the
shape). Note: the help error list is copied from another type; expect the standard error codes.

### Projects.Usage.Submit (write, not idempotent)
Params: `timeSheetNo` (string, **required**), `entryNos` (int[], optional; omit = every eligible line of the sheet).
Only Open or Rejected usage lines are sent; only the sheet owner may submit. Response: `{status, lines[]}`.
Nothing is posted. Failure rolls back everything. Errors: MissingParameter, InvalidParameterFormat,
MultipleErrors, PermissionDenied, BusinessCentralError, Retryable. No `clientRequestId`; re-submitting
already Submitted lines is not documented, so refresh with `Usage.List` before retrying.

### Storage.Upload.Begin / Append / CommitToStaging (write, `BIFROST Attach ori`)
Chunked upload that ends in a staging id, consumed by `Projects.Visit.SignOff`. No storage connection needed.

1. `Storage.Upload.Begin` `{fileName (required, leaf name only, no folders), declaredSize? (int bytes)}`
   (omit `storageCode`, `path`, `folderPath`). Returns `data{uploadId, chunkSizeHint, maxChunkBytes (251658240), path:"" , storageCode:""}`.
2. `Storage.Upload.Append` `{uploadId, sequence (1-based, contiguous), contentBase64}` per chunk, max 240 MiB
   decoded per chunk. A small PNG fits in one chunk (`sequence:1`). Re-sending a sequence replaces that chunk,
   so Append is safe to retry. Returns `data{received, chunkCount}`.
3. `Storage.Upload.CommitToStaging` `{uploadId, fileName?, contentType? (e.g. image/png)}`. Returns
   `data{stagingId, size, fileName, nextStep}`. Not idempotent: it commits the session, so a second call fails
   with `PreconditionFailed` (session no longer open). Retry only after a transport failure by checking
   `Storage.Upload.Status` (exists, not described here).

If `declaredSize` is above 0 the commit is refused unless the received size matches. Sessions are per user;
another user gets `RecordNotFound`. `Storage.Upload.Abort` discards an open session. The answer payload lives in `data` (not top level).
Staging rows are consumed by the consuming type's take, else removed by Foundation retention (duration not stated).
`Data.Records` cannot read staging rows. Errors: MissingParameter, InvalidParameter(Format), MultipleErrors,
RecordNotFound, PreconditionFailed (not open, chunk gap, size mismatch), BusinessCentralError, Retryable.

### Help.WhoAmI.Get
See section 3. Idempotent read; first call creates the user's own Bifrost user setup row.

## 5. Per-screen call flow

**My Day**
1. `Help.WhoAmI.Get` once per session (language, resource no).
2. `Projects.MyDay.Get` `{date?}`. Each visit gives project/task; `nextVisit` highlights the next one.
3. Tap a visit: `Projects.VisitBrief.Get` `{projectNo, taskNo}`. Show site, planned items, my time, my usage, follow-ups.
   If `nextSteps` contain a create-sheet or add-line step, offer it (see Timesheet).

**Visit timer**
1. `Projects.Visit.Start` (known). Show elapsed time locally from the start time returned.
2. Stop: `Projects.Visit.Stop` `{visitId?, at?, note?, clientRequestId}`. Show `hours` and `day` from the answer.
   If `hours` is 0, tell the user nothing was booked (visit remains).
3. Finish: `Projects.Visit.Complete` `{visitId, outcome?, mileageKm?, clientRequestId}`. Can be called while the
   timer is running (it stops it). Refresh the brief afterwards.

**Parts from van**
1. `Projects.VanStock.Get` to pick an item.
2. `Projects.VisitItem.Register` for the visit (open usage line).
3. `Projects.Usage.List` `{timeSheetNo, status:"Open"}` to show unsent usage; `Projects.Usage.Submit` `{timeSheetNo, entryNos?}` to send.

**Timesheet**
1. `Projects.MyTimeSheet.Get` `{from, to}` for the week. Show Rejected lines with `comments`.
2. Missing sheet: `Projects.MyTimeSheet.Create` (not described).
3. Before the first write per project, read the project notes (section 7).
4. `Projects.MyTimeSheetLine.Set` `{timeSheetNo, lines:[{lineNo?, type:"project", projectNo, projectTaskNo, hours:[{date, quantity}], chargeable?}]}`.
5. `Projects.MyTimeSheet.Submit` `{timeSheetNo, lineNos?}`. Reflect `changed:false` as "already sent".

**Sign-off with staging**
1. Visit must be completed (`Visit.Complete`).
2. Optional preview: `Projects.VisitReport.Get` `{visitId}`; show quantities and recipient.
3. For the signature PNG and each photo (max 10): Begin `{fileName, declaredSize}`, Append `{uploadId, sequence:1, contentBase64}`,
   CommitToStaging `{uploadId, contentType}`. Keep `stagingId` values.
4. `Projects.Visit.SignOff` `{visitId, signerName, signatureStagingId, photoStagingIds?, clientRequestId}`.
   Generate `clientRequestId` once per sign-off attempt and persist it with the staging ids.
5. Do not email the report without explicit customer consent (Projects does not send mail).

**Memos as User Task** (table 1170, section 8)

**Project notes as Comment Line** (table 97, section 7)

## 6. Idempotency rules

| Type | Retry behaviour |
|---|---|
| Visit.Stop, Visit.Complete | Send `clientRequestId`; same key returns the first result |
| Visit.SignOff | `clientRequestId` required; same key + same signature is a retry |
| MyTimeSheet.Submit | Idempotent (`changed:false`) |
| MyTimeSheetLine.Set | No key. Edit with `lineNo` + absolute hours; without `lineNo` a retry duplicates the line |
| Usage.Submit | No key; re-read `Usage.List` before retry |
| Storage.Upload.Append | Safe (same sequence replaces); Begin/Commit not idempotent |
| Data.Records.Set | Not idempotent. Insert without key duplicates (auto key); read first (`Data.Records.Get`) after a timeout |
| expectedCount | Only for irreversible posting types (`ConfirmationRequired` / `ConfirmationMismatch`). None of the types here use it |
| Retryable | Safe to resend the same call after a few seconds; nothing was changed |

Generate `clientRequestId` (UUID) when the user acts, store it with the pending action, reuse on retry.
Max 100 characters.

## 7. Project notes: Comment Line (table 97), Table Name = Job

Field jsonNames (from `Help.Fields.Get`, subject `Comment Line`):

| # | jsonName | Type | Notes |
|---|---|---|---|
| 1 | TableName | Option (PK) | Use `Job` for projects. Enum values: G/L Account, Customer, Vendor, Item, Resource, Job, Resource Group, Bank Account, ... |
| 2 | No_ | Code(20) (PK) | Project number |
| 3 | LineNo_ | Integer (PK) | Line no (auto: send 0 or empty string in primaryKey to let the table assign) |
| 4 | Date | Date | |
| 5 | Code | Code(10) | |
| 6 | Comment | Text(80) | One note per line, max 80 chars |

Read (all notes of a project):
```json
{"type":"Data.Records.Get","subject":"Comment Line",
 "data":{"tableView":"WHERE(Table Name=CONST(Job),No.=CONST(<projectNo>))","take":100}}
```
Answer: `{status, noOfRecords, securityFiltered, result:[{id, primaryKey{TableName, No_, LineNo_}, fields{Date, Code, Comment}}]}`.
All values are strings; option values under `primaryKey` are English names, under `fields` captions (language of call).
Sort `SORTING(Line No.)` is possible. Write (new note), only after the user confirms:
```json
{"type":"Data.Records.Set","subject":"Comment Line",
 "data":{"data":[{"primaryKey":{"TableName":"Job","No_":"<projectNo>","LineNo_":0},
                  "fields":{"Date":"<YYYY-MM-DD>","Comment":"<text up to 80>"}}]}}
```
Whether `LineNo_:0` auto-assigns for Comment Line (the Comment Line table assigns via its own trigger in standard
BC only through the page) is unverified: safer to read the max `LineNo_` first and send max+10000 (open question 3).
Update: send `id` (SystemId) + changed `fields`. The write guard (section 9) applies.

## 8. Memos: User Task (table 1170)

Field jsonNames (`Help.Fields.Get`, subject `User Task`):

| # | jsonName | Type | Notes |
|---|---|---|---|
| 1 | ID | Integer (PK) | Auto-assigned on insert: `primaryKey:{"ID":0}` |
| 2 | Title | Text(250) | Subject |
| 3 | CreatedBy | GUID | User security id |
| 4 | CreatedDateTime | DateTime | |
| 5 | AssignedTo | GUID | User security id (`user.userSecurityId` from WhoAmI) |
| 7 / 8 | CompletedBy / CompletedDateTime | GUID / DateTime | Set to complete a task |
| 9 | DueDateTime | DateTime | |
| 10 | PercentComplete | Integer | 0..100 |
| 11 | StartDateTime | DateTime | |
| 12 | Priority | Option | "", Low, Normal, High |
| 13 | Description | **BLOB** | Base64 of the memo text (see below) |
| 17 | ObjectType | Option | Report (3), Page (8) |
| 18 | ObjectID | Integer | |
| 19 | ParentID | Integer | |
| 20 | UserTaskGroupAssignedTo | Code(20) | |
| 14-16 | *UserName FlowFields | Code | Not writable; only returned when listed in `fieldNumbers` |

Read own tasks:
```json
{"type":"Data.Records.Get","subject":"User Task",
 "data":{"tableView":"SORTING(Due DateTime) WHERE(Assigned To=CONST(<userSecurityId>))","take":50}}
```
`fieldNumbers` omitted returns every Normal field; **BLOB Description comes back as Base64 text** (decode UTF-8).
A BLOB cannot be used in `tableView`. GUID filter values are written without braces.

Create memo:
```json
{"type":"Data.Records.Set","subject":"User Task",
 "data":{"data":[{"primaryKey":{"ID":0},
   "fields":{"Title":"<title>","AssignedTo":"<userSecurityId>","Description":"<base64 of UTF-8 text>",
             "DueDateTime":"<ISO datetime>","Priority":"Normal"}}]}}
```
Send keys in dependency order (controlling field first). Complete: update by `id` with `PercentComplete:100`,
`CompletedBy`, `CompletedDateTime`. BC's own trigger may set some of these (`FieldChangedByBC` warning).
Malformed base64 is refused with `InvalidParameterFormat` before any write.

## 9. Data.Records.Get / Set essentials

Get params: `tableName`/`tableNumber` (or `subject`), `fieldNumbers[]`, `tableView`, `startDateTime`/`endDateTime`
(filters SystemModifiedAt), `skip`, `take` (default 100, max 1000). Response `{status, noOfRecords, result[], securityFiltered, warnings?}`.
Table key resolution: tableName, tableNumber, tableNo, tableId, then subject.
View syntax: `SORTING(field) WHERE(Display Name=CONST(x),Other=FILTER(a|b))`, display (not json) field names,
dates `YYYY-MM-DD`, decimals with a dot, booleans Yes/No/true/false/1/0. Unknown field = `InvalidFilterField`, not wider result.
Set params: `subject`/table, `data[]` (**an object `{data:[...]}`, a bare array is refused**), each entry only
`id`, `primaryKey`, `fields`, `identityInsert`; `force` (not needed here and requires `BIFROST Force ori`).
All or nothing. Answer `{status, result[], insertedCount, modifiedCount}`.
Write guard (Bifrost Setup): default **Blocked** = only fields covered by Change Log may be written;
otherwise `BlockedByWriteGuard`. Comment Line and User Task need Change Log coverage, a guard exception or
guard mode Open (open question 2). Both tables were not flagged closed-by-default or write-restricted in `Help.Fields.Get`
(`writeRestricted:false` on all fields). Other errors: RecordNotFound, PermissionDenied, InvalidParameter(Format),
MultipleErrors, PreconditionFailed (record exists/gone), BusinessCentralError, Retryable.

## 10. Error codes to surface in the app

| Code | User message / action |
|---|---|
| PermissionDenied | "Missing access"; show `nextStep` (needs PROJ FIELD TECH / PROJ TS SELF / Attach permission sets, or owner mismatch) |
| PreconditionFailed | Often "no resource mapped", "visit already running", "line already submitted/approved", "no open lines". Show `error` text |
| ConflictingIdentifiers | Several resources: ask which `resourceNo`; or visitId does not match project/task |
| RecordNotFound | Stale project/task/visit/sheet: refresh My Day |
| MissingParameter / InvalidParameter(Format) / UnknownParameter / MultipleErrors | Client bug: log with `parameter`, `received`, `expected`; do not show raw to user |
| InvalidLine | Time sheet line cannot be submitted: show `error`, fix line |
| BlockedByWriteGuard | Memo/note save not allowed: tell admin to configure Change Log or exception |
| BusinessCentralError | Show BC text (may be in server locale); nothing changed |
| Retryable | Auto-retry once after a few seconds with the same `clientRequestId` |
| QUOTA_EXHAUSTED, EULA_REQUIRED, TRIAL_NOT_STARTED, SESSION_APPROVAL_REQUIRED, USER_INACTIVE | Blocking: do not retry; show `nextStep` / `requestUrl` |
| ConfirmationRequired / Mismatch | Not used by these types |

Always show `nextStep` when present. Business Central text in errors can use server locale regardless of `lcid`.

## 11. Open questions

1. Exact shape of a `visits[]` element in `Projects.MyDay.Get` (sampled day was empty), including `visitId`,
   `projectNo`, `taskNo`, state of running visit, and the full parameter list of `Visit.Start`, `VisitItem.Register`, `VanStock.Get`.
2. Write guard mode in production: are `Comment Line` (97) and `User Task` (1170) covered by Change Log or exceptions?
   Test only in a sandbox. Not testable here (production, writes forbidden).
3. Does `Comment Line` accept `LineNo_: 0` for auto numbering, and is a 80-char limit acceptable for notes?
4. Is there a signature size or pixel limit besides 5 MiB, and how long do unconsumed staging rows live ("Foundation retention")?
5. Does `Projects.MyTimeSheet.Create` take `resourceNo`+`startingDate`? (not described here).
6. `Projects.Usage.List` line fields and behaviour of `Usage.Submit` on already Submitted lines are undocumented.
7. Should `User Task.AssignedTo` be filtered by `userSecurityId` (GUID) from WhoAmI? Matches the field type but not verified with data.
