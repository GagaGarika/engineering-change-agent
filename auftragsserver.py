"""Local order-change demo. Python standard library only."""
import argparse
import json
import re
import sqlite3
import threading
import webbrowser
from contextlib import contextmanager
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SEED = json.loads("{\"version\":0,\"revision\":\"C\",\"teams\":[{\"id\":\"sales\",\"team\":\"Sales\",\"question\":\"Have extra costs and delivery timing been agreed with the customer?\",\"proof\":\"Customer email K-217 · December 10 · extra costs and January 18 delivery for L-019 confirmed.\",\"confirmed\":true,\"seen\":true},{\"id\":\"engineering\",\"team\":\"Engineering\",\"question\":\"Are the drawing revision and first affected lot defined?\",\"proof\":\"Drawing Z-4711 Rev. C · change note 07 · one serial number per module, planned from L-019 onward.\",\"confirmed\":true,\"seen\":true},{\"id\":\"buy\",\"team\":\"Purchasing\",\"question\":\"What happens to the labels already ordered?\",\"proof\":\"Purchase order PO-5532 · line 10 · 500 batch labels ordered for the existing process.\",\"confirmed\":false,\"seen\":false},{\"id\":\"shop\",\"team\":\"Production\",\"question\":\"Is the work order for L-019 at the correct revision?\",\"proof\":\"Work order FA-019 · L-019 · currently Rev. B; switch to module-level labeling not confirmed.\",\"confirmed\":false,\"seen\":true}],\"history\":[\"Rev. B applies to the current lot L-018.\",\"Rev. C requested: label individual modules instead of carton batches.\",\"Rev. C: Sales and Engineering confirmed.\"]}")
DECISIONS = {
    "buy": "Simulated response: Remaining stock accounted for; module labels sourced separately.",
    "shop": "Simulated response: Production planning confirms the revision prepared for L-019.",
    "engineering": "Simulated response: Drawing and lot assignment reviewed.",
    "sales": "Simulated response: Price and delivery date confirmed.",
}

@contextmanager
def connect(db):
    connection = sqlite3.connect(db, timeout=5)
    try:
        connection.execute("PRAGMA foreign_keys=ON")
        with connection:
            yield connection
    finally:
        connection.close()

def init(db):
    db.parent.mkdir(parents=True, exist_ok=True)
    with connect(db) as con:
        con.execute("CREATE TABLE IF NOT EXISTS cases (id INTEGER PRIMARY KEY, version INTEGER NOT NULL, payload TEXT NOT NULL)")
        con.execute("CREATE TABLE IF NOT EXISTS events (case_id INTEGER NOT NULL REFERENCES cases(id), version INTEGER NOT NULL, ts TEXT NOT NULL, action TEXT NOT NULL, subject TEXT, revision TEXT NOT NULL, payload TEXT NOT NULL, PRIMARY KEY (case_id, version))")
        con.execute("INSERT OR IGNORE INTO cases VALUES (4711, 0, ?)", (json.dumps(SEED, ensure_ascii=False),))

def get_state(con, case_id=4711):
    row = con.execute("SELECT payload FROM cases WHERE id=?", (case_id,)).fetchone()
    return json.loads(row[0]) if row else None

def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

def stamp(text, ts):
    return text + " · " + ts.replace("T", " ").replace("+00:00", " UTC")

def field(data, key, limit):
    value = data.get(key)
    if not isinstance(value, str) or not 0 < len(value.strip()) <= limit or chr(0) in value:
        raise ValueError(f"{key}: Enter text no longer than {limit} characters.")
    return value.strip()

def create_case(db, data):
    try:
        labels = {"order":"Order", "title":"Short description", "mail":"Customer email",
                  "effective":"Current revision", "revision":"Requested revision", "lot":"Affected lot"}
        if not isinstance(data, dict):
            raise ValueError("Invalid input.")
        values = {}
        for key, limit in (("order",60),("title",120),("mail",4000),("effective",30),("revision",30),("lot",60)):
            try:
                values[key] = field(data, key, limit)
            except ValueError:
                raise ValueError(f"{labels[key]}: Enter 1 to {limit} characters.") from None
        if values["effective"].casefold() == values["revision"].casefold():
            raise ValueError("Current and requested revisions must differ.")
        labels = {"sales":"Sales","engineering":"Engineering","buy":"Purchasing","shop":"Production","quality":"Quality"}
        tasks = data.get("tasks")
        if not isinstance(tasks, dict) or not tasks or not tasks.keys() <= labels.keys():
            raise ValueError("Add at least one review task.")
        teams = [dict(id=k, team=labels[k], question=field(tasks,k,300),
                      seen=False, confirmed=False) for k in labels if k in tasks]
    except ValueError as exc:
        return 400, {"error":str(exc)}
    ts = now()
    state = dict(values, teams=teams, version=0,
                 history=[stamp(f'Created · requested Rev. {values["revision"]} for lot {values["lot"]}', ts)])
    with connect(db) as con:
        con.execute("BEGIN IMMEDIATE")
        cursor = con.execute("INSERT INTO cases(version,payload) VALUES(0,?)", ("{}",))
        state["case_id"] = cursor.lastrowid
        payload = json.dumps(state, ensure_ascii=False)
        con.execute("UPDATE cases SET payload=? WHERE id=?", (payload,state["case_id"]))
        con.execute("INSERT INTO events VALUES (?,0,?,'created',NULL,?,?)",
                    (state["case_id"],ts,state["revision"],payload))
        return 201,state

def case_list(con):
    result = []
    for case_id, payload in con.execute("SELECT id,payload FROM cases ORDER BY id DESC"):
        state = json.loads(payload)
        result.append(dict(id=case_id, order=state.get("order","4711"),
                           title=state.get("title","Pumpenmodul · Sample case"),
                           lot=state.get("lot","L-019"), revision=state["revision"]))
    return result

def case_path(path):
    match = re.fullmatch(r"/api/case(?:\?id=([1-9][0-9]{0,17}))?",path)
    return int(match[1] or "4711") if match else None

def change(db, event, case_id=4711):
    if not isinstance(event, dict) or type(event.get("version")) is not int:
        return 400, {"error":"Invalid input."}
    action, subject = event.get("action"), event.get("id")
    with connect(db) as con:
        con.execute("BEGIN IMMEDIATE")
        state = get_state(con, case_id)
        if state is None:
            return 404, {"error":"Case not found."}
        demo = case_id == 4711
        team_ids = tuple(t["id"] for t in state["teams"])
        if action in ("seen", "confirm", "note"):
            allowed = subject in team_ids and (demo is False or action != "note")
        else:
            allowed = action == "revision" and demo and subject is None
        if not allowed:
            return 400, {"error":"Action not allowed."}
        if not demo and action in ("confirm","note"):
            try:
                reply = field(event, "reply", 1500)
                evidence = field(event, "evidence", 300) if action=="confirm" or event.get("evidence") else ""
            except ValueError:
                return 400, {"error":"Enter a response (up to 1,500 characters) and, when completing a review, evidence (up to 300 characters)."}
        if event["version"] != state["version"]:
            return 409, {"state":state}
        rev = state["revision"]
        if action == "revision":
            if rev != "C":
                return 409, {"state":state}
            for t in state["teams"]:
                if t["id"] in ("engineering","shop"):
                    t.update(confirmed=False, seen=False, carried=False)
                    t.pop("decision", None)
                    t["proof"] = ("Customer email K-221 + drawing Z-4711 Rev. D · code position clarified; reconfirm the first affected lot."
                                  if t["id"]=="engineering" else
                                  "Customer email K-221 · code position changed. Review work order FA-019 against Rev. D.")
                else:
                    t["carried"] = t["confirmed"]
            state["revision"] = "D"
            msg = "Rev. D requested · code position changed. Only Engineering and Production need to review again. Price, delivery date, and label requirements are unchanged."
        else:
            t = next(t for t in state["teams"] if t["id"]==subject)
            if t["confirmed"] or (action == "seen" and t["seen"]):
                return 409, {"state":state}
            t["seen"] = True
            if action in ("confirm","note"):
                t["confirmed"] = action == "confirm"
                t["decision"] = DECISIONS[subject] if demo else reply
                if not demo:
                    t["proof"] = evidence
            description = ("seen, not yet confirmed" if action=="seen" else
                           ("Completed: " if action=="confirm" else "Under review: ") + t["decision"])
            if not demo and action != "seen" and evidence:
                description += " · Evidence: " + evidence
            msg = f'Rev. {rev} · {t["team"]} · ' + description
        ts = now()
        state["history"].append(stamp(msg, ts))
        state["version"] += 1
        payload = json.dumps(state, ensure_ascii=False)
        con.execute("UPDATE cases SET version=?, payload=? WHERE id=?", (state["version"],payload,case_id))
        con.execute("INSERT INTO events VALUES (?, ?, ?, ?, ?, ?, ?)", (case_id,state["version"],ts,action,subject,state["revision"],payload))
        return 200,state

class Handler(BaseHTTPRequestHandler):
    def write_response(self, code, payload, kind="application/json; charset=utf-8"):
        if not isinstance(payload, bytes):
            payload = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type",kind)
        self.send_header("Content-Length",str(len(payload)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("X-Frame-Options","DENY")
        self.end_headers()
        self.wfile.write(payload)

    def valid_host(self):
        port = self.server.server_port
        return self.headers.get("Host") in (f"127.0.0.1:{port}",f"localhost:{port}")

    def do_GET(self):
        if not self.valid_host():
            return self.write_response(403,{"error":"Local access only."})
        if self.path == "/":
            return self.write_response(200,self.server.page.read_bytes(),"text/html; charset=utf-8")
        if self.path == "/api/cases":
            with connect(self.server.db) as con:
                return self.write_response(200,case_list(con))
        case_id = case_path(self.path)
        if case_id is not None:
            with connect(self.server.db) as con:
                state = get_state(con, case_id)
                return self.write_response(200,state) if state else self.write_response(404,{"error":"Case not found."})
        return self.write_response(404,{"error":"Not found."})

    def do_POST(self):
        port = self.server.server_port
        origin = self.headers.get("Origin")
        if (not self.valid_host() or origin not in (f"http://127.0.0.1:{port}",f"http://localhost:{port}")):
            return self.write_response(403,{"error":"Only local browser requests are allowed."})
        case_id = case_path(self.path)
        creating = self.path == "/api/cases"
        if case_id is None and not creating:
            return self.write_response(404,{"error":"Not found."})
        if self.headers.get_content_type() != "application/json":
            return self.write_response(415,{"error":"JSON required."})
        try:
            n = int(self.headers.get("Content-Length","0"))
            if not 0 < n <= 32768:
                return self.write_response(400,{"error":"Invalid input."})
            payload = json.loads(self.rfile.read(n))
        except (ValueError, UnicodeError):
            return self.write_response(400,{"error":"Invalid JSON."})
        try:
            code, result = create_case(self.server.db,payload) if creating else change(self.server.db,payload,case_id)
        except sqlite3.Error:
            return self.write_response(503,{"error":"Database currently unavailable."})
        return self.write_response(code,result)

def serve(port, db, page, open_browser=False):
    http = ThreadingHTTPServer(("127.0.0.1",port),Handler)
    with http:
        init(db)
        http.db, http.page = db,page
        url = f"http://127.0.0.1:{http.server_port}"
        print(url,flush=True)
        if open_browser:
            threading.Timer(.25,webbrowser.open,args=(url,)).start()
        try:
            http.serve_forever()
        except KeyboardInterrupt:
            pass

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--port",type=int,default=8765)
    p.add_argument("--db",type=Path,default=Path.home()/".engineering-change-agent"/"order-4711.sqlite3")
    p.add_argument("--open",action="store_true")
    args=p.parse_args()
    serve(args.port,args.db,ROOT/"auftragsaenderung-app.html",args.open)
