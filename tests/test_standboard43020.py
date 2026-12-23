"""4.302.0 (BD-C, PL-4): where things stand, by job and by document (standboard.py), a draft's page count against its limit
(pagecounts.py), where the one orange button goes and where a person stopped. Fictional content."""
import datetime, json, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import acrchecks as AK, docversions as DV, docxw, donefacts as DF, donelist as DL, draftvols as DVL, effort as E, effortdata as ED
import pagecounts as PC, standboard as SB, toollists as TL, workrecord as WR, workspace as W

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


def docx(name, text):
    d = docxw.Doc(); d.heading("1 Kestrel", 1); d.para(text); p = os.path.join(tmp, name); d.save(p); return p


eff = os.path.join(tmp, "Kestrel"); os.makedirs(eff)
path = os.path.join(eff, "Kestrel_Effort_List.xlsx")
E_ = E.EffortList(path, "Kestrel"); E_.pending = True; E_.save()
ws = W.Workspace(W.data_dir_for(path), "Kestrel")
row = lambda b, key: SB.every(b).get(key)

# review of 4.302.0: the tool's line keeps Shred's pieces on the board; every line left out is no crash
b = SB.board(ws, path, reqs={"sentences": 240, "decided": 180})
says = row(b, "shred")["says"]
SB.put(b, DL.status("shred", DF.facts("shred", ws, path, None, None), WR.Record(ws), None, DL.left_out(ws)))
check("Shred's row keeps its pieces and its state after its tool's line is read", row(b, "shred")["says"] == says and says.startswith("180 of 240 pieces")
      and row(b, "shred")["state"] == DL.IN_PROGRESS, (says, row(b, "shred")))
ws.set(DL.OUT, {j: [x[0] for x in ls] for j, _n, ls in DL.JOBS})
try:
    b = SB.board(ws, path); ok = not [r for r in b["jobs"] if r["key"] not in DL.BY_DRAFT] and SB.next_key(b) is not None
except Exception as e:  # noqa: BLE001
    ok = repr(e)
check("every line left out: a board with no such rows, and no error", ok is True, ok)
ws.set(DL.OUT, {})

# an empty effort
b = SB.board(ws, path)
check("the jobs in their order; with nothing to redline that one has no row", [r["key"] for r in b["jobs"]] == [j for j, _n, _l in DL.JOBS if j != "redline"])
check("an empty effort: every job Not started", all(r["state"] == DL.NOT_STARTED for r in b["jobs"]), [(r["key"], r["state"]) for r in b["jobs"]])
check("no draft: the edit jobs say so and lead to Documents", row(b, "techedit")["says"] == SB.NO_DRAFT and row(b, "techedit")["go"]["page"] == "library")
check("by document: only the whole effort", [r["key"] for r in b["docs"]] == [SB.WHOLE])
check("the orange button starts at Documents", SB.next_key(b) == "documents", SB.next_key(b))
check("... or at the first job the role opens", SB.next_key(b, may=lambda p: p == "acronyms") == "acronyms" and SB.next_key(b, may=lambda p: False) == "")

# two drafts and a customer document
lib = DV.Library(ws.p("documents"))
c, _ = lib.add(docx("Section L.docx", "The Offeror shall describe its approach."), [{"x": "The Offeror shall describe its approach."}], role="matrix")
files, ids = {}, {}
for n, v in (("I", "Volume I Technical"), ("II", "Volume II Management")):
    files[n] = docx(f"Kestrel {v} Draft 1.docx", f"The KTV flies {n}.")
    d, _ = lib.add(files[n], [{"x": f"The KTV flies {n}."}], role="reference", category="ours", draft=True)
    d["draft"], d["volume"] = True, v; ids[n] = d["id"]
lib.save(); TL.add(ws, "shred", [c["id"]])
b = SB.board(ws, path)
te = row(b, "techedit")
check("a job done draft by draft holds each draft", [k["go"]["doc"] for k in te["kids"]] == [ids["I"], ids["II"]] and te["says"] == "0 of 2 drafts complete", te)
check("Shred holds each document to read", [k["name"] for k in row(b, "shred")["kids"]] == [c["name"]])
check("by document: the drafts, the customer's document, the whole effort", [r["key"] for r in b["docs"]] == [ids["I"], ids["II"], f"shred|{c['id']}", SB.WHOLE],
      [r["key"] for r in b["docs"]])
d1 = row(b, ids["I"])
check("a draft holds its three jobs", [k["name"] for k in d1["kids"]] == ["Acronyms", "Technical edit", "Check a draft"], d1)
leaf = lambda rows: {k["key"] for r in rows for k in (r["kids"] or [r])}
check("nothing in one view is missing from the other", {r["key"] for r in SB.leaves(b)} <= leaf(b["docs"]) and {k["key"] for r in b["docs"][:-1] for k in (r["kids"] or [r])}
      <= {k["key"] for r in b["jobs"] for k in r["kids"]}, (leaf(b["docs"]), leaf(b["jobs"])))

# work on Volume I
rec, pl = WR.Record(ws), WR.where(ws, files["I"])
app_lines = [x[0] for x in DL.lines("techedit") if not x[2]]
rec.note("techedit", pl, {k: {"left": 0, "total": 1} for k in app_lines[:3]})
b = SB.board(ws, path); k1 = row(b, f"techedit|{ids['I']}")
check("a draft under way: its count, its state, what is next", k1["state"] == DL.IN_PROGRESS and k1["says"].startswith("3 of 10 done. Next: "), k1)
check("... the job and the document say In progress too", row(b, "techedit")["state"] == DL.IN_PROGRESS and row(b, ids["I"])["state"] == DL.IN_PROGRESS
      and row(b, ids["II"])["state"] == DL.NOT_STARTED)
check("the board and the tool's line agree", k1["says"].startswith(f"{DL.status('techedit', {}, rec, pl)['done']} of 10"))
check("what is begun comes before what is not", SB.next_key(b, may=lambda p: p in ("techedit", "acronyms")) == f"techedit|{ids['I']}", SB.next_key(b))
for k in app_lines:
    rec.note("techedit", pl, {k: {"left": 0}})
for x in DL.lines("techedit"):
    if x[2]:
        DL.tick(rec, "techedit", x[0], True, pl, who="Dana")
b = SB.board(ws, path)
check("one draft complete, the job is not", row(b, f"techedit|{ids['I']}")["state"] == DL.COMPLETE and row(b, "techedit")["state"] == DL.IN_PROGRESS
      and row(b, "techedit")["says"] == "1 of 2 drafts complete" and row(b, "techedit")["part"] == 0.5, row(b, "techedit"))

# acronyms, draft by draft
vol = next(r for r in DVL.drafts(ws, None) if r.get("doc") == ids["I"])
v1 = lib.load().find(ids["I"])["versions"][-1]["id"] if hasattr(lib, "find") else next(d for d in lib.load().all if d["id"] == ids["I"])["versions"][-1]["id"]
AK.add(ws, vol["volume"], AK.snapshot({"use": {"KTV": 1}}, vol["file"]), doc=ids["I"], version=v1)
DF.decided(WR.Record(ws), 18, 90, "Dana", {f"{DVL.FROM}: {vol['volume']}": [18, 60], "Section L.docx": [0, 30]})
a = row(SB.board(ws, path), f"acronyms|{ids['I']}")
check("a draft's finds are its own, not the effort's", a["says"].startswith("42 of 60 finds decided") and a["state"] == DL.IN_PROGRESS, a)
check("the other draft is not scanned", row(SB.board(ws, path), f"acronyms|{ids['II']}")["says"] == "Not scanned yet")
check("the same count is written once", DF.decided(WR.Record(ws), 18, 90, "Dana", {f"{DVL.FROM}: {vol['volume']}": [18, 60], "Section L.docx": [0, 30]}) is False
      and DF.decided(WR.Record(ws), 18, 90, "Dana") is False)
f2 = docx("Kestrel Volume I Technical Draft 2.docx", "The KTV flies I again and the KSF watches.")
lib.load(); lib.add(f2, [{"x": "The KTV flies I again and the KSF watches."}], doc_id=ids["I"], role="reference")
b = SB.board(ws, path); a, t = row(b, f"acronyms|{ids['I']}"), row(b, f"techedit|{ids['I']}")
check("a new draft: look again, and how far the last draft got (4.329.0)", a["state"] == t["state"] == DL.LOOK_AGAIN and a["says"] == "Draft 1 was 57%. Draft 2 is not scanned yet" and t["says"].startswith("Draft 1 was 100%"), (a, t))

# pages
rows = [{"kind": "Page limit", "subject": "Volume I", "value": "50 pages"}]
check("a limit with no count yet", PC.of(ws, path, files["I"], rows)["says"] == "Limit 50 pages, not counted yet")
check("no limit, no count: nothing", PC.of(ws, path, files["I"], []) is None)
os.makedirs(ED.folder(path), exist_ok=True)


def counted(**kw):
    e = dict({"document": os.path.basename(files["I"]).upper(), "volume": "Volume I", "pages": 53, "limit": 50, "limit_by": "name", "at": "2026-12-22 18:00:00"}, **kw)
    json.dump({"format": 1, "counts": [e]}, open(os.path.join(ED.folder(path), PC.FILE), "w"))


counted(); p = PC.of(ws, path, files["I"], rows)
check("Word's count, said as Word's, with how far over", p["says"] == "53 of 50 pages (in Word, Dec 22), 3 over" and p["over"] == 3, p)
counted(pages=48.5); check("under the limit", PC.of(ws, path, files["I"], rows)["says"] == "48.5 of 50 pages (in Word, Dec 22)")
counted(limit_by="only limit"); p = PC.of(ws, path, files["I"], [])
check("a guessed limit is not shown as this volume's", p["says"] == "53 pages (in Word, Dec 22)" and not p["over"], p)
check("another file's count is not this one's", PC.of(ws, path, files["II"], []) is None)
open(os.path.join(ED.folder(path), PC.FILE), "w").write('{"format": 1, "counts": [')
check("a file Word is still writing: no count, no error", PC.of(ws, path, files["I"], []) is None)
import finalcheck as FC
ws.set("final_last", {"files": {}, "reports": [{"volume": "Volume I", "docx": files["I"], "pdf": "", "lines": [{"check": "Pages against the limit", "detail": "49 of 60 pages counted"}]}]})
counted(); was = FC.changed; FC.changed = lambda last, volumes=(): []
check("the final PDF's count settles it", PC.of(ws, path, files["I"], rows)["says"] == "49 of 50 pages (final PDF)", PC.of(ws, path, files["I"], rows)); FC.changed = was
ws.set("final_last", None)

# where a person stopped
b = SB.board(ws, path)
check("nobody stopped anywhere yet", SB.stopped(ws, "Dana") is None)
SB.worked(ws, "Dana", {"job": "techedit", "doc": ids["II"]}); SB.worked(ws, "Lee", {"job": "shred", "page": 14})
check("each person has their own place", SB.next_key(b, SB.stopped(ws, "Dana")) == f"techedit|{ids['II']}" and SB.next_key(b, SB.stopped(ws, "Lee")) == "shred")
check("a document that is gone: the next thing begun", SB.next_key(b, {"job": "techedit", "doc": "gone"}) == SB.next_key(b))
check("a place the role cannot open is not offered", SB.next_key(b, {"job": "shred"}, may=lambda p: p == "techedit").startswith("techedit|"))
check("the words", SB.stop_says({"at": "2026-12-22T09:00:00", "page": 14}, datetime.date(2026, 12, 22)) == "You stopped here today on page 14."
      and SB.stop_says({"at": "2026-12-22T09:00:00"}, datetime.date(2026, 12, 23)) == "You stopped here Dec 22." and SB.stop_says({}) == "")
ws.set(SB.STOP, ["damaged"]); check("a damaged place is no place", SB.stopped(ws, "Dana") is None)
SB.worked(ws, "Dana", {"job": "shred"}); check("... and is written over", SB.stopped(ws, "Dana")["job"] == "shred")

# the states of a row with rows under it
r = lambda *st: SB.roll([{"state": s, "part": 1.0 if s == DL.COMPLETE else 0.0} for s in st])[0]
check("rolled up", (r(DL.COMPLETE, DL.COMPLETE), r(DL.COMPLETE, DL.NOT_STARTED), r(DL.NOT_STARTED), r(DL.COMPLETE, DL.WAITING), r(DL.LOOK_AGAIN, DL.IN_PROGRESS), r())
      == (DL.COMPLETE, DL.IN_PROGRESS, DL.NOT_STARTED, DL.WAITING, DL.LOOK_AGAIN, DL.NOT_STARTED))

# the tool's line keeps the board in step, and the menu reads it
s = DL.status("techedit", {}, WR.Record(ws), WR.where(ws, files["II"]))
s.update(state=DL.COMPLETE, done=10); b = SB.put(b, s, ids["II"])
check("put: the row changes in both views", row(b, f"techedit|{ids['II']}")["state"] == DL.COMPLETE
      and next(k for d in b["docs"] if d["key"] == ids["II"] for k in d["kids"] if k["name"] == "Technical edit")["state"] == DL.COMPLETE)
check("the menu's words", SB.of_entry(b, "documents") == "" and SB.of_entry(b, "library").split(":")[0] in DL.STATES
      and [x.split(":")[0] for x in SB.of_entry(b, "assign").split("\n")] == ["Shred", "Matrix", "Outline and Setup"], SB.of_entry(b, "assign"))
check("every button leads to a page of the app", all(r["go"]["page"] in set(SB.PAGE.values()) for r in SB.every(b).values()))
print(f"{sum(checks)}/{len(checks)}"); sys.exit(0 if all(checks) else 1)
