import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing, contextmanager
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).parent

@contextmanager
def process(db):
    with tempfile.TemporaryFile() as logs:
        p = subprocess.Popen([sys.executable, "-B", str(ROOT/"auftragsserver.py"), "--port", "0", "--db", str(db)], stdout=subprocess.PIPE, stderr=logs, text=True)
        try:
            url=p.stdout.readline().strip()
            if not url.startswith("http://127.0.0.1:"):
                logs.seek(0)
                raise RuntimeError(logs.read().decode(errors="replace"))
            yield url
        finally:
            p.terminate()
            p.wait(timeout=10)
            p.stdout.close()

def req(url, path="/api/case", event=None, origin=None):
    if event is None:
        request=Request(url+path)
    else:
        request=Request(url+path, json.dumps(event).encode(), {"Content-Type":"application/json","Origin":origin or url})
    try:
        with urlopen(request, timeout=5) as r:
            return r.status, r.read()
    except HTTPError as r:
        with r:
            return r.code, r.read()

def team(state, id):
    return next(t for t in state["teams"] if t["id"]==id)

class Integration(unittest.TestCase):
    def test_ui_and_api_are_local_only(self):
        with tempfile.TemporaryDirectory() as folder, process(Path(folder)/"test.db") as url:
            self.assertIn(b"Vorgang wird geladen",req(url,"/")[1])
            self.assertEqual(req(url,"/auftragsserver.py")[0],404)
            self.assertEqual(req(url,event={"version":0,"action":"revision"},origin="https://invalid.example")[0],403)
            self.assertEqual(req(url,event={"version":0,"action":"release"})[0],400)
            self.assertEqual(json.loads(req(url)[1])["version"],0)

    def test_workflow_survives_two_server_restarts(self):
        with tempfile.TemporaryDirectory() as folder:
            db=Path(folder)/"test.db"
            with process(db) as url:
                code, payload=req(url,event={"version":0,"action":"seen","id":"buy"})
                self.assertEqual(code,200)
                s=json.loads(payload)
                self.assertTrue(team(s,"buy")["seen"])
                self.assertFalse(team(s,"buy")["confirmed"])
                self.assertEqual(req(url,event={"version":0,"action":"revision"})[0],409)
            with process(db) as url:
                self.assertEqual(json.loads(req(url)[1]),s)
                self.assertEqual(req(url,event={"version":1,"action":"confirm","id":"buy"})[0],200)
                code,payload=req(url,event={"version":2,"action":"revision"})
                self.assertEqual(code,200)
                updated=json.loads(payload)
                self.assertEqual(updated["revision"],"D")
                self.assertTrue(team(updated,"buy")["carried"])
                self.assertTrue(team(updated,"sales")["carried"])
                self.assertFalse(team(updated,"engineering")["confirmed"])
                self.assertIn("Rev. D",team(updated,"engineering")["proof"])
                self.assertIn("Restbestand", " ".join(updated["history"]))
            with process(db) as url:
                self.assertEqual(json.loads(req(url)[1]),updated)
                self.assertEqual(req(url,event={"version":3,"action":"revision"})[0],409)
            with closing(sqlite3.connect(db)) as con:
                rows=con.execute("SELECT action,revision FROM events ORDER BY version").fetchall()
                self.assertEqual(rows,[("seen","C"),("confirm","C"),("revision","D")])


    def test_create_and_track_actual_cases_without_touching_demo(self):
        data = {"order":"4720","title":"Neue Zeichnung","lot":"L-019","effective":"B","revision":"C",
                "mail":"Hallo, bitte für L-019 Rev. C.\nDanke <J.>","tasks":{"buy":"Teile bestellt?","shop":"Umstellung möglich?"}}
        with tempfile.TemporaryDirectory() as folder:
            db=Path(folder)/"test.db"
            with process(db) as url:
                self.assertEqual(req(url,event={"version":0,"action":"revision"})[0],200)
                before=json.loads(req(url)[1])
                self.assertEqual(req(url,"/api/cases",{**data,"tasks":{}})[0],400)
                code,body=req(url,"/api/cases",data)
                self.assertEqual(code,201)
                first=json.loads(body)
                path=f'/api/case?id={first["case_id"]}'
                self.assertEqual(first["mail"],data["mail"])
                self.assertEqual(first["effective"],"B")
                self.assertEqual([t["id"] for t in first["teams"]],["buy","shop"])
                self.assertEqual(req(url,path,{"version":0,"action":"revision"})[0],400)
                self.assertEqual(req(url,path,{"version":0,"action":"confirm","id":"buy","reply":"Geklärt"})[0],400)
                self.assertEqual(req(url,path,{"version":0,"action":"note","id":"buy","reply":"Lieferant antwortet morgen."})[0],200)
                self.assertEqual(req(url,path,{"version":0,"action":"seen","id":"shop"})[0],409)
                code,body=req(url,path,{"version":1,"action":"confirm","id":"buy","reply":"Teile umbestellbar.","evidence":"PO-4720 · Pos. 10"})
                self.assertEqual(code,200)
                updated=json.loads(body)
                self.assertTrue(team(updated,"buy")["confirmed"])
                self.assertFalse(team(updated,"shop")["confirmed"])
                self.assertIn("Lieferant antwortet morgen.", " ".join(updated["history"]))
                self.assertEqual(req(url,"/api/cases",{**data,"lot":"L-020"})[0],201)
            with process(db) as url:
                self.assertEqual(json.loads(req(url,path)[1]),updated)
                self.assertEqual(json.loads(req(url)[1]),before)
                self.assertEqual(len(json.loads(req(url,"/api/cases")[1])),3)
                self.assertEqual(req(url,"/api/case?id=1")[0],404)
                self.assertEqual(req(url,path,{"version":2,"action":"release"})[0],400)
            with closing(sqlite3.connect(db)) as con:
                rows=con.execute("SELECT action FROM events WHERE case_id=? ORDER BY version",(first["case_id"],)).fetchall()
                self.assertEqual(rows,[("created",),("note",),("confirm",)])

if __name__=="__main__":
    unittest.main(verbosity=2)
