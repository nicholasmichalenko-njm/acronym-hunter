"""4.329.0: when a new draft comes in, its row on Where Things Stand says how far the last draft got, until the tool is run
on the new one. Fictional content."""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import acrchecks as AK, docversions as DV, docxw, donefacts as DF, donelist as DL, draftvols as DVL, effort as E, standboard as SB, workrecord as WR, workspace as W

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


def docx(name, text):
    d = docxw.Doc(); d.heading("1 Kestrel", 1); d.para(text); p = os.path.join(tmp, name); d.save(p); return p


eff = os.path.join(tmp, "Kestrel"); os.makedirs(eff)
path = os.path.join(eff, "Kestrel_Effort_List.xlsx")
E_ = E.EffortList(path, "Kestrel"); E_.pending = True; E_.save()
ws = W.Workspace(W.data_dir_for(path), "Kestrel")
lib = DV.Library(ws.p("documents"))


def draft(n, doc=None):
    text = f"The KTV flies {n} times and the KSF watches."
    f = docx(f"Kestrel Volume I Technical Draft {n}.docx", text)
    lib.load()
    d, _ = lib.add(f, [{"x": text}], role="reference", **({"doc_id": doc} if doc else {}))
    if not doc:
        DVL.set_draft(lib, d)
    lib.save()
    return f, d["id"]


f1, doc = draft(1)
board = lambda: SB.board(ws, path)
row = lambda b, key: SB.every(b)[key]
top = lambda b: next(r for r in b["docs"] if r["key"] == doc)
TE, FO, AC = f"techedit|{doc}", f"formatting|{doc}", f"acronyms|{doc}"


def finish(job, place, leave=0):
    """Every line of the job done on this draft, all but the first `leave` of the app's own."""
    rec, own = WR.Record(ws), [x[0] for x in DL.lines(job) if not x[2] and (job, x[0]) not in (('formatting', 'pages'), ('formatting', 'customer'))]
    rec.note(job, place, {k: {"left": 1 if i < leave else 0, "total": 1} for i, k in enumerate(own)}, who="Dana")
    for x in DL.lines(job):
        if x[2]:
            DL.tick(rec, job, x[0], True, place, who="Dana")


b = board()
check("a first draft has no last draft", " was " not in row(b, TE)["says"] + row(b, AC)["says"] + top(b)["says"], row(b, TE))
p1 = WR.where(ws, f1)
finish("techedit", p1)
vol = next(r for r in DVL.drafts(ws, None) if r.get("doc") == doc)
AK.add(ws, vol["volume"], AK.snapshot({"use": {"KTV": 1}}, vol["file"]), doc=doc, version=p1["draft"])
DF.decided(WR.Record(ws), 18, 60, "Dana", {f"{DVL.FROM}: {vol['volume']}": [18, 60]})
b = board()
was = {k: SB.percent(row(b, k)) for k in (TE, FO, AC)}; was_top = SB.percent(top(b))
check("Draft 1 as it stood", was[TE] == 100 and was[FO] == 0 and 0 < was[AC] < 100 and "Draft 1" in top(b)["name"], was)

f2, _ = draft(2, doc)
b = board(); p2 = WR.where(ws, f2)
check("the new draft's row says how far the last one got", row(b, TE)["says"] == "Draft 1 was 100%. Draft 2 is not checked yet", row(b, TE))
check("... and its own number starts at 0, to look at again", SB.percent(row(b, TE)) == 0 and row(b, TE)["state"] == DL.LOOK_AGAIN, row(b, TE))
check("acronyms say the number the board had for Draft 1", row(b, AC)["says"] == f"Draft 1 was {was[AC]}%. Draft 2 is not scanned yet", (was, row(b, AC)))
check("a job never begun on Draft 1 says nothing of it", row(b, FO)["state"] == DL.NOT_STARTED and " was " not in row(b, FO)["says"], row(b, FO))
check("by document: the draft's own row says it too, with the number it had", top(b)["says"] == f"Draft 1 was {was_top}%. Draft 2 is not checked yet", (was_top, top(b)))
s = DL.status("techedit", {}, WR.Record(ws), p2, DL.left_out(ws))
check("the line in the tool, read again, keeps it", row(SB.put(b, s, doc), TE)["says"] == "Draft 1 was 100%. Draft 2 is not checked yet" and top(b)["says"].startswith("Draft 1 was"), row(b, TE))

# the tool is run on the new draft
finish("techedit", p2, leave=2)
b = board()
check("once the tool is run the row is the new draft's own", " was " not in row(b, TE)["says"] and row(b, TE)["says"].startswith("8 of 10 done") and SB.percent(row(b, TE)) == 80, row(b, TE))
check("... and so is the document's", top(b)["says"] == "0 of 3 jobs complete", top(b))
AK.add(ws, vol["volume"], AK.snapshot({"use": {"KTV": 1}}, f2), doc=doc, version=p2["draft"])
check("scanned: acronyms too", " was " not in row(board(), AC)["says"], row(board(), AC))

# a third draft: the last one is Draft 2, not Draft 1
f3, _ = draft(3, doc)
check("the last draft is the newest one worked on", row(board(), TE)["says"] == "Draft 2 was 80%. Draft 3 is not checked yet", row(board(), TE))
finish("formatting", WR.where(ws, f3))
f4, _ = draft(4, doc)
b = board()
check("each job names the draft it was last done on", row(b, TE)["says"].startswith("Draft 2 was 80%. Draft 4") and row(b, FO)["says"].startswith("Draft 3 was 100%. Draft 4"), (row(b, TE), row(b, FO)))
check("... so the document's row names none", " was " not in top(b)["says"], top(b))

# formatting: its page limit and the customer's rules are not in the record
rows = [{"kind": "Page limit", "subject": "Volume I", "value": "50 pages", "holds": True}]
p4, rec = WR.where(ws, f4), WR.Record(ws)
f = DF.by_draft("formatting", ws, rec, p4, f4, rows)
last = DL.status("formatting", f, rec, p4)["last"]
check("a limit never counted on the last draft is not said as done", last["label"] == "Draft 3" and last["state"] != DL.COMPLETE and last["part"] < 1, (f, last))
rec.note("formatting", WR.where(ws, f3), {}, complete=True)
f = DF.by_draft("formatting", ws, WR.Record(ws), p4, f4, rows)
check("one that was complete stays 100 when the customer adds a limit later", DL.status("formatting", f, WR.Record(ws), p4)["last"]["state"] == DL.COMPLETE, f)
before = open(ws.p(WR.FILE), encoding="utf-8").read(); board()
check("looking writes nothing", open(ws.p(WR.FILE), encoding="utf-8").read() == before)

print(f"{sum(checks)} of {len(checks)} passed")
sys.exit(0 if all(checks) else 1)
