"""4.187.2 (claude/stationkeeper-overview-direction.md, "Walk 1", OV4; open item 151, his "proceed with recommended",
2026-12-13 17:06 MT): a row deleted in Excel from one of the effort's tabs is held, as matrix rows are. It stays in the
effort, it is not written back into the workbook, and it waits for the proposal manager, who removes it or puts it
back. Fictional data only (the Kestrel set)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "data")
os.environ["AH_TEST"] = "1"
import app_gui as A  # noqa: F401
import openpyxl
import effortbook as EB, effortbookhold as EH, effortcal as EC, effortrec as R, meetings as MT, workspace as W
import datacalls as DC, deliverables as DV

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


def edit(path, fn, by="R. Diaz"):
    wb = openpyxl.load_workbook(path)
    fn(wb)
    wb.properties.lastModifiedBy = by
    wb.save(path); wb.close()


def tab(path, name):
    wb = openpyxl.load_workbook(path)
    rs = [list(r) for r in wb[name].iter_rows(values_only=True)]
    wb.close()
    return [dict(zip(rs[0], r)) for r in rs[1:] if any(v not in (None, "") for v in r)]


def drop_rows(name, find_col, *finds):
    def fn(wb):
        ws_ = wb[name]
        h = [c.value for c in ws_[1]]
        for r in reversed(list(ws_.iter_rows(min_row=2))):
            if r[h.index(find_col)].value in finds:
                ws_.delete_rows(r[0].row)
    return fn


def all_of(*fns):
    def fn(wb):
        for f in fns:
            f(wb)
    return fn


def settle(ws, lst, name):
    n = 0
    while n < 6 and EB.tick(ws, lst, name, who="pat") is not None:
        n += 1


d = os.path.join(tmp, "one"); os.makedirs(d)
LST = os.path.join(d, "Kestrel_Effort_List.xlsx")
ws = W.Workspace(os.path.join(d, "appdata"), "Kestrel"); os.makedirs(ws.root, exist_ok=True)
NAME = "Kestrel"
rec = R.Record(ws.root)
t1 = rec.add_task("Chase the past performance forms", owner="J. Garcia")
t2 = rec.add_task("Book the review room", owner="Pat Lee")
m1 = MT.add_meeting(rec, "Kickoff", "2026-11-02", start="09:00", end="10:00", zone="MT", participants=["Pat Lee"])
tp1 = MT.add_topic(rec, m1, "Confirm the page limit", owner="Pat Lee")
rec.save()
rec = R.Record(ws.root)
e1 = EC.add_entry(rec, kind="Milestone", date="2026-12-05", title="Draft freeze")
rec = R.Record(ws.root)
rec.add_member("Pat Lee", "Proposal Manager"); rec.add_member("J. Garcia", "Volume lead")
dc1 = DC.add(rec, "Three past performance write-ups", owner="J. Garcia")
v1 = DV.add(rec, "Volume I Technical", owner="Pat Lee")
BOOK = EB.book_path(LST, NAME)
settle(ws, LST, NAME)
def readme(path):
    wb = openpyxl.load_workbook(path)
    out = " ".join(str(r[0] or "") for r in wb["Read me"].iter_rows(values_only=True))
    wb.close()
    return out


check("the workbook is written with every row", any(x["ID"] == t1 for x in tab(BOOK, "Tasks")) and any(x["ID"] == dc1 for x in tab(BOOK, "Data calls"))
      and any(x["Title"] == "Kickoff" for x in tab(BOOK, "Meetings")))

# ------------------------------------------------------------------ rows deleted in Excel are held
edit(BOOK, all_of(drop_rows("Tasks", "ID", t1, t2), drop_rows("Data calls", "ID", dc1), drop_rows("Effort Response Team", "Name", "J. Garcia"),
                  drop_rows("Meetings", "ID", m1), drop_rows("Topics", "ID", tp1), drop_rows("Calendar", "What", "Draft freeze"),
                  drop_rows("Deliverables", "ID", v1)))
settle(ws, LST, NAME)
rec = R.Record(ws.root)
check("a task, a data call, a team member, a meeting with its topic, a calendar entry and a deliverable stay in the effort",
      {t1, t2} <= {t["id"] for t in rec.data["tasks"]} and DC.get(rec, dc1) is not None and any(m["name"] == "J. Garcia" for m in rec.team())
      and MT.get(rec, m1) is not None and len(MT.get(rec, m1)["topics"]) == 1 and any(e["id"] == e1 for e in rec.data["events"])
      and DV.get(rec, v1) is not None)
H = EH.held(rec)
check("each row deleted is held once, with its tab, what it was, and who saved the workbook",
      sorted(h["tab"] for h in H) == ["Calendar", "Data calls", "Deliverables", "Effort Response Team", "Meetings", "Tasks", "Tasks"]
      and all(h["by"] == "R. Diaz" and h["label"] and h["at"] for h in H), H)
check("... a meeting's topics are held with the meeting, not on their own", not any(h["id"] == tp1 for h in H))
check("the timeline says rows were removed in Excel and are held",
      any("removed in Excel, held for the proposal manager" in e["text"] for e in rec.data["timeline"]), [e["text"] for e in rec.data["timeline"][-3:]])
check("the rows deleted stay out of the workbook", not any(x["ID"] in (t1, t2) for x in tab(BOOK, "Tasks"))
      and not any(x["ID"] == dc1 for x in tab(BOOK, "Data calls")) and not any(x["Name"] == "J. Garcia" for x in tab(BOOK, "Effort Response Team"))
      and not any(x["Title"] == "Kickoff" for x in tab(BOOK, "Meetings")) and not any(x["What"] == "Draft freeze" for x in tab(BOOK, "Calendar"))
      and not any(x["ID"] == v1 for x in tab(BOOK, "Deliverables")))
check("... and the rows still there are untouched", any(x["Name"] == "Pat Lee" for x in tab(BOOK, "Effort Response Team")))
edit(BOOK, lambda wb: None, by="R. Diaz")                # saved again with nothing changed
settle(ws, LST, NAME)
check("a later reading does not hold them twice", len(EH.held(R.Record(ws.root))) == 7, EH.held(R.Record(ws.root)))

# ------------------------------------------------------------------ the proposal manager's answers
def find(tab_, key_id):
    return next(n for n, h in enumerate(EH.held(R.Record(ws.root))) if h["tab"] == tab_ and h["id"] == key_id)


rec = R.Record(ws.root)
check("Put back: the row is no longer held", EH.put_back(rec, find("Tasks", t1), who="Pat Lee") and not any(h["id"] == t1 for h in EH.held(R.Record(ws.root))))
settle(ws, LST, NAME)
check("... and the workbook has it again", any(x["ID"] == t1 for x in tab(BOOK, "Tasks")), tab(BOOK, "Tasks"))
check("... the task is as it was", next(t for t in R.Record(ws.root).data["tasks"] if t["id"] == t1)["owner"] == "J. Garcia")
rec = R.Record(ws.root)
check("Remove: a data call goes and is kept whole, as the app's Remove keeps it",
      EH.remove(rec, find("Data calls", dc1), EB.TABS, who="Pat Lee") and DC.get(R.Record(ws.root), dc1) is None
      and any(x["item"]["id"] == dc1 for x in R.Record(ws.root).data.get("removed_in_excel", [])))
rec = R.Record(ws.root)
check("Remove: a meeting goes with its topics and its calendar entry", EH.remove(rec, find("Meetings", m1), EB.TABS, who="Pat Lee")
      and MT.get(R.Record(ws.root), m1) is None and not any(e.get("title") == "Kickoff" for e in R.Record(ws.root).data["events"]))
rec = R.Record(ws.root)
check("Remove: a calendar entry goes", EH.remove(rec, find("Calendar", e1), EB.TABS, who="Pat Lee")
      and not any(e["id"] == e1 for e in R.Record(ws.root).data["events"]))
rec = R.Record(ws.root)
check("Remove: a deliverable goes to the removed list it can be put back from", EH.remove(rec, find("Deliverables", v1), EB.TABS, who="Pat Lee")
      and DV.get(R.Record(ws.root), v1) is None and any(x["id"] == v1 for x in DV.removed(R.Record(ws.root))))
rec = R.Record(ws.root)
check("Remove: a team member leaves the team", EH.remove(rec, find("Effort Response Team", "J. Garcia"), EB.TABS, who="Pat Lee")
      and not any(m["name"] == "J. Garcia" for m in R.Record(ws.root).team()))
settle(ws, LST, NAME)
rec = R.Record(ws.root)
check("one held row is left, and nothing removed comes back to the workbook", [h["id"] for h in EH.held(rec)] == [t2]
      and not any(x["ID"] == dc1 for x in tab(BOOK, "Data calls")) and not any(x["Title"] == "Kickoff" for x in tab(BOOK, "Meetings")))
check("an answer to a row no longer held does nothing", not EH.put_back(rec, 5) and not EH.remove(rec, 5, EB.TABS))

# ------------------------------------------------------------------ a row deleted and then brought back in Excel (Undo)
rows_t2 = None


def grab(wb):
    global rows_t2
    s = wb["Tasks"]; h = [c.value for c in s[1]]
    for r in s.iter_rows(min_row=2):
        if r[h.index("ID")].value == t3:
            rows_t2 = [c.value for c in r]


t3 = R.Record(ws.root).add_task("Order the binders", owner="Pat Lee")
settle(ws, LST, NAME)
edit(BOOK, grab)
edit(BOOK, drop_rows("Tasks", "ID", t3))
settle(ws, LST, NAME)
check("(a third task deleted in Excel is held)", any(h["id"] == t3 for h in EH.held(R.Record(ws.root))))
edit(BOOK, lambda wb: wb["Tasks"].append(rows_t2))
settle(ws, LST, NAME)
rec = R.Record(ws.root)
check("a row brought back in Excel with its ID is no longer held", not any(h["id"] == t3 for h in EH.held(rec)), EH.held(rec))
check("... the task is there once, as it was", [t["owner"] for t in rec.data["tasks"] if t["id"] == t3] == ["Pat Lee"]
      and sum(1 for t in rec.data["tasks"] if t["title"] == "Order the binders") == 1, rec.data["tasks"])
check("... and the workbook has it once", sum(1 for x in tab(BOOK, "Tasks") if x["ID"] == t3) == 1)

# ------------------------------------------------------------------ the Read me says so
check("the Read me says a row deleted waits for the proposal manager", "waits for the proposal manager" in readme(BOOK)
      and "leaves the app's list" not in readme(BOOK), readme(BOOK)[-600:])


def old_line(wb):
    for r in wb["Read me"].iter_rows(max_col=1):
        if str(r[0].value or "").startswith("A row deleted from"):
            r[0].value = ("A row taken out of these tabs leaves the app's list; a deliverable can be put back with Removed on "
                          "the Deliverables page, and the others are kept in the effort's record.")


edit(BOOK, old_line)
st = dict(ws.get(EB.KEY) or {}); st["readme"] = 4; ws.set(EB.KEY, st)
R.Record(ws.root).add_task("Order binders"); settle(ws, LST, NAME)
check("... and an older Read me's line is put right once", "waits for the proposal manager" in readme(BOOK)
      and "leaves the app's list" not in readme(BOOK), readme(BOOK)[-600:])
print(f"{sum(checks)}/{len(checks)} passed")
sys.exit(0 if all(checks) else 1)
