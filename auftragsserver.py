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
SEED = json.loads("{\"version\":0,\"revision\":\"C\",\"teams\":[{\"id\":\"sales\",\"team\":\"Vertrieb\",\"question\":\"Mehrkosten und Termin mit Kunden geklärt?\",\"proof\":\"Kundenmail K-217 · 10.12. · Mehrkosten und Liefertermin 18.01. für L-019 bestätigt.\",\"confirmed\":true,\"seen\":true},{\"id\":\"engineering\",\"team\":\"Konstruktion\",\"question\":\"Zeichnungsstand und Einsatzlos festgelegt?\",\"proof\":\"Zeichnung Z-4711 Rev. C · Änderungsvermerk 07 · Seriennummer je Modul; Einsatz vorgesehen ab L-019.\",\"confirmed\":true,\"seen\":true},{\"id\":\"buy\",\"team\":\"Einkauf\",\"question\":\"Was passiert mit den bereits bestellten Etiketten?\",\"proof\":\"Bestellung PO-5532 · Position 10 · 500 Chargenetiketten für das bisherige Verfahren bestellt.\",\"confirmed\":false,\"seen\":false},{\"id\":\"shop\",\"team\":\"Fertigung\",\"question\":\"Ist der Arbeitsauftrag für L-019 auf dem richtigen Stand?\",\"proof\":\"Arbeitsauftrag FA-019 · L-019 · aktuell Rev. B; Umstellung auf Modulkennzeichnung nicht bestätigt.\",\"confirmed\":false,\"seen\":true}],\"history\":[\"Rev. B gilt für das laufende Los L-018.\",\"Rev. C angefragt: Modulkennzeichnung statt Karton-Charge.\",\"Rev. C: Vertrieb und Konstruktion bestätigt.\"]}")
DECISIONS = {
    "buy": "Fiktive Rückmeldung: Restbestand geklärt; Modulkennzeichnung separat beschafft.",
    "shop": "Fiktive Rückmeldung: Arbeitsvorbereitung bestätigt den vorbereiteten Stand für L-019.",
    "engineering": "Fiktive Rückmeldung: Zeichnung und Loszuordnung geprüft.",
    "sales": "Fiktive Rückmeldung: Preis und Termin bestätigt.",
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
        raise ValueError(f"{key}: Bitte einen Text mit maximal {limit} Zeichen eingeben.")
    return value.strip()

def create_case(db, data):
    try:
        labels = {"order":"Auftrag", "title":"Kurzbeschreibung", "mail":"Kundenmail",
                  "effective":"Geltende Revision", "revision":"Angefragte Revision", "lot":"Betroffenes Los"}
        if not isinstance(data, dict):
            raise ValueError("Ungültige Eingabe.")
        values = {}
        for key, limit in (("order",60),("title",120),("mail",4000),("effective",30),("revision",30),("lot",60)):
            try:
                values[key] = field(data, key, limit)
            except ValueError:
                raise ValueError(f"{labels[key]}: Bitte 1 bis {limit} Zeichen eingeben.") from None
        if values["effective"].casefold() == values["revision"].casefold():
            raise ValueError("Geltende und angefragte Revision müssen sich unterscheiden.")
        labels = {"sales":"Vertrieb","engineering":"Konstruktion","buy":"Einkauf","shop":"Fertigung","quality":"Qualität"}
        tasks = data.get("tasks")
        if not isinstance(tasks, dict) or not tasks or not tasks.keys() <= labels.keys():
            raise ValueError("Bitte mindestens einen Prüfauftrag erfassen.")
        teams = [dict(id=k, team=labels[k], question=field(tasks,k,300),
                      seen=False, confirmed=False) for k in labels if k in tasks]
    except ValueError as exc:
        return 400, {"error":str(exc)}
    ts = now()
    state = dict(values, teams=teams, version=0,
                 history=[stamp(f'Angelegt · Anfrage Rev. {values["revision"]} für Los {values["lot"]}', ts)])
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
                           title=state.get("title","Pumpenmodul · Beispielfall"),
                           lot=state.get("lot","L-019"), revision=state["revision"]))
    return result

def case_path(path):
    match = re.fullmatch(r"/api/case(?:\?id=([1-9][0-9]{0,17}))?",path)
    return int(match[1] or "4711") if match else None

def change(db, event, case_id=4711):
    if not isinstance(event, dict) or type(event.get("version")) is not int:
        return 400, {"error":"Ungültige Eingabe."}
    action, subject = event.get("action"), event.get("id")
    with connect(db) as con:
        con.execute("BEGIN IMMEDIATE")
        state = get_state(con, case_id)
        if state is None:
            return 404, {"error":"Vorgang nicht gefunden."}
        demo = case_id == 4711
        team_ids = tuple(t["id"] for t in state["teams"])
        if action in ("seen", "confirm", "note"):
            allowed = subject in team_ids and (demo is False or action != "note")
        else:
            allowed = action == "revision" and demo and subject is None
        if not allowed:
            return 400, {"error":"Aktion nicht zulässig."}
        if not demo and action in ("confirm","note"):
            try:
                reply = field(event, "reply", 1500)
                evidence = field(event, "evidence", 300) if action=="confirm" or event.get("evidence") else ""
            except ValueError:
                return 400, {"error":"Bitte eine Rückmeldung (bis 1500 Zeichen) und beim Abschließen einen Beleg (bis 300 Zeichen) eingeben."}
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
                    t["proof"] = ("Kundenmail K-221 + Zeichnung Z-4711 Rev. D · Codeposition präzisiert; Einsatzlos erneut bestätigen."
                                  if t["id"]=="engineering" else
                                  "Kundenmail K-221 · geänderte Codeposition. Arbeitsauftrag FA-019 gegen Rev. D prüfen.")
                else:
                    t["carried"] = t["confirmed"]
            state["revision"] = "D"
            msg = "Rev. D angefragt · Codeposition geändert. Nur Konstruktion und Fertigung neu prüfen. Preis, Termin und Etikettenbedarf unverändert."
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
            description = ("gesehen, noch nicht bestätigt" if action=="seen" else
                           ("Abgeschlossen: " if action=="confirm" else "In Klärung: ") + t["decision"])
            if not demo and action != "seen" and evidence:
                description += " · Beleg: " + evidence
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
            return self.write_response(403,{"error":"Nur lokaler Zugriff."})
        if self.path == "/":
            return self.write_response(200,self.server.page.read_bytes(),"text/html; charset=utf-8")
        if self.path == "/api/cases":
            with connect(self.server.db) as con:
                return self.write_response(200,case_list(con))
        case_id = case_path(self.path)
        if case_id is not None:
            with connect(self.server.db) as con:
                state = get_state(con, case_id)
                return self.write_response(200,state) if state else self.write_response(404,{"error":"Vorgang nicht gefunden."})
        return self.write_response(404,{"error":"Nicht gefunden."})

    def do_POST(self):
        port = self.server.server_port
        origin = self.headers.get("Origin")
        if (not self.valid_host() or origin not in (f"http://127.0.0.1:{port}",f"http://localhost:{port}")):
            return self.write_response(403,{"error":"Nur lokale Browser-Anfragen."})
        case_id = case_path(self.path)
        creating = self.path == "/api/cases"
        if case_id is None and not creating:
            return self.write_response(404,{"error":"Nicht gefunden."})
        if self.headers.get_content_type() != "application/json":
            return self.write_response(415,{"error":"JSON erforderlich."})
        try:
            n = int(self.headers.get("Content-Length","0"))
            if not 0 < n <= 32768:
                return self.write_response(400,{"error":"Ungültige Eingabe."})
            payload = json.loads(self.rfile.read(n))
        except (ValueError, UnicodeError):
            return self.write_response(400,{"error":"Ungültiges JSON."})
        try:
            code, result = create_case(self.server.db,payload) if creating else change(self.server.db,payload,case_id)
        except sqlite3.Error:
            return self.write_response(503,{"error":"Datenbank gerade nicht verfügbar."})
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
