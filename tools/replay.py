"""Replay bridge: stands in for the claude.ai `mcp` capability so the page's LIVE code path can be driven
without a phone. Reads come from tools/fixtures/uat-recorded.json (recorded from UAT, sanitized).
Writes return the response shapes seen in UAT and keep a little state (running visit, stock, memos)."""
import base64
import datetime
import json
import pathlib
import uuid

FIX = json.loads((pathlib.Path(__file__).parent / "fixtures" / "uat-recorded.json").read_text(encoding="utf-8"))
SERVER = "Bifröst Origo"

INIT_JS = """
window.claude = {
  use: async (name) => {
    if (name === 'mcp') return { callTool: async (server, tool, input, opts) => {
      const r = await window.__bridge(server, tool, JSON.stringify(input || {}));
      const j = JSON.parse(r); if (j.__error) { const e = new Error(j.message); e.code = j.code; throw e; }
      return { payload: j, content: [] }; } };
    if (name === 'sample') return { json: async (prompt) => window.__sample(prompt) };
    return null;   // dictation is not offered here, like many phones
  }
};
"""


class Replay:
    def __init__(self, noresource=False):
        self.noresource = noresource
        self.calls = []
        self.running = None
        self.visit_seq = 0
        self.stock = json.loads(json.dumps(FIX["vanstock"]["items"]))
        self.memos = json.loads(json.dumps(FIX["memos"]))
        self.usage = []
        self.comments = []
        self.selected = None

    def sample(self, prompt):
        text = prompt.split("\n\n", 1)[-1]
        first = text.split(",")[0].strip()
        return {"title": first[:60].capitalize(), "text": text[0].upper() + text[1:].replace("  ", " ")}

    def bridge(self, server, tool, raw):
        data = json.loads(raw)
        self.calls.append((tool, data.get("message_type")))
        if server != SERVER:
            return json.dumps({"__error": True, "code": "server_not_connected", "message": f"no connector {server}"})
        try:
            return json.dumps(self.handle(tool, data))
        except KeyError as e:
            return json.dumps({"__error": True, "code": "tool_error", "message": f"replay has no answer for {e}"})

    def handle(self, tool, d):
        if tool == "list_companies":
            out = json.loads(json.dumps(FIX["list_companies"]))
            if not d.get("show_sandbox"):
                out["tenants"][0]["environments"] = [e for e in out["tenants"][0]["environments"] if e["type"] != "sandbox"]
            return out
        if tool == "switch_company":
            self.selected = d["company_id"]
            return {"status": "switched", "selected": {"company_id": d["company_id"], "environment": d["environment"]}}
        t, data = d.get("message_type"), d.get("data") or {}
        sub = d.get("subject")
        if t == "Help.WhoAmI.Get":
            w = json.loads(json.dumps(FIX["whoami"]))
            if self.noresource:
                w["resource"] = None
            return w
        if t == "Projects.MyDay.Get":
            return FIX["myday"]
        if t == "Projects.VanStock.Get":
            return {"status": "Success", "location": FIX["vanstock"]["location"], "items": self.stock}
        if t == "Projects.Visit.Start":
            self.visit_seq += 1
            self.running = {"visitId": self.visit_seq, "startedAt": datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00", "Z")}
            return {"status": "Success", "visitId": self.visit_seq, "startedAt": self.running["startedAt"], "summary": "Vinna hófst."}
        if t == "Projects.Visit.Stop":
            vid = self.running["visitId"] if self.running else data.get("visitId")
            self.running = None
            return {"visitId": vid, "hours": 0, "timeSheetNo": "UTS0015", "timeSheetLineNo": 0, "day": "2026-12-18", "status": "Success"}
        if t == "Projects.Visit.Complete":
            return {"status": "Success", "visit": {"visitId": data["visitId"], "status": "Completed", "hours": 0}}
        if t == "Projects.VisitItem.Register":
            lines = []
            for it in data["items"]:
                row = next(s for s in self.stock if s["itemNo"] == it["itemNo"])
                row["pendingUsage"] += it["quantity"]
                row["available"] = row["inventory"] - row["pendingUsage"]
                lines.append({"entryNo": len(self.usage) + 1, "itemNo": it["itemNo"], "description": row["description"], "quantity": it["quantity"], "unitOfMeasure": "EIN", "locationCode": "FAVAN1", "status": "Open"})
            self.usage += lines
            return {"status": "Success", "lines": lines, "shortages": []}
        if t in ("Projects.Usage.Submit", "Projects.MyTimeSheet.Submit"):
            return {"status": "Success", "lines": [dict(u, status="Submitted") for u in self.usage]}
        if t == "Storage.Upload.Begin":
            return {"status": "Success", "data": {"uploadId": str(uuid.uuid4()), "chunkSizeHint": 251658240}}
        if t == "Storage.Upload.Append":
            return {"status": "Success", "data": {"received": len(data["contentBase64"]), "chunkCount": data["sequence"]}}
        if t == "Storage.Upload.CommitToStaging":
            return {"status": "Success", "data": {"stagingId": str(uuid.uuid4())}}
        if t == "Projects.Visit.SignOff":
            return {"status": "Success", "visit": {"visitId": data["visitId"], "signed": True, "locked": True, "signerName": data["signerName"]}}
        if t == "Data.Records.Get":
            if sub == "User Task":
                return {"status": "Success", "result": self.memos}
            if sub == "Comment Line":
                return {"status": "Success", "result": self.comments}
        if t == "Data.Records.Set":
            if sub == "User Task":
                f = data["data"][0]["fields"]
                n = str(len(self.memos) + 2)
                self.memos.insert(0, {"id": n, "primaryKey": {"ID": n}, "fields": {"Title": f["Title"], "Description": f["Description"], "CreatedDateTime": "2026-12-18T10:30:00.000Z", "CompletedDateTime": "", "PercentComplete": "0"}})
                return {"status": "Success", "insertedCount": 1}
            if sub == "Comment Line":
                self.comments += [{"primaryKey": r["primaryKey"], "fields": r["fields"]} for r in data["data"]]
                return {"status": "Success", "insertedCount": len(data["data"])}
        raise KeyError(f"{tool}:{t}:{sub}")
