"""4.256.0 (open item 150 c; open item 206, the small batch, his card answers of 2026-12-20): a data call, a customer
question, a Wall of Truth row or a customer person deleted in Excel and then removed by the proposal manager was kept
whole in the effort's record (removed_in_excel) with no way to bring it back. Now it is listed (removed) and Put back
(restore) returns it to the effort; the next reading writes it into the workbook again, and it is not held a second time.
Fictional data only (the Kestrel set)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "data")
os.environ["AH_TEST"] = "1"
import app_gui as A  # noqa: F401
import openpyxl
import effortbook as EB, effortbookhold as EH, effortrec as R, workspace as W
import custinfo as CI, custqa as QA, datacalls as DC, walloftruth as WT

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


def drop(name, col, *finds):
    wb = openpyxl.load_workbook(BOOK)
    ws_ = wb[name]
    h = [c.value for c in ws_[1]]
    for r in reversed(list(ws_.iter_rows(min_row=2))):
        if r[h.index(col)].value in finds:
            ws_.delete_rows(r[0].row)
    wb.properties.lastModifiedBy = "R. Diaz"
    wb.save(BOOK); wb.close()


def column(name, col):
    wb = openpyxl.load_workbook(BOOK)
    rs = [list(r) for r in wb[name].iter_rows(values_only=True)]
    wb.close()
    return [dict(zip(rs[0], r)).get(col) for r in rs[1:] if any(v not in (None, "") for v in r)]


def settle():
    n = 0
    while n < 6 and EB.tick(ws, LST, NAME, who="pat") is not None:
        n += 1


d = os.path.join(tmp, "one"); os.makedirs(d)
LST = os.path.join(d, "Kestrel_Effort_List.xlsx")
ws = W.Workspace(os.path.join(d, "appdata"), "Kestrel"); os.makedirs(ws.root, exist_ok=True)
NAME = "Kestrel"
rec = R.Record(ws.root)
rec.add_member("Pat Lee", "Proposal Manager")
dc1 = DC.add(rec, "Three past performance write-ups", owner="J. Garcia")
dc2 = DC.add(rec, "Key personnel resumes", owner="Pat Lee")
q1 = QA.add(rec, "Is the page limit for Volume I 30 pages?")
q2 = QA.add(rec, "May the cover be in colour?")
t1 = WT.add(rec, "Cleared staff", "412")
rec = R.Record(ws.root)
p1 = CI.add_contact(rec, "Avery Quill", role="Contracting Officer", email="a.quill@kestrel.example")
rec.save()
BOOK = EB.book_path(LST, NAME)
settle()

drop("Data calls", "What we need", "Three past performance write-ups")
drop("Customer Q&A", "Question", "Is the page limit for Volume I 30 pages?")
drop("Wall of Truth", "What", "Cleared staff")
drop("Customer people", "Name", "Avery Quill")
settle()
rec = R.Record(ws.root)
for _ in range(len(EH.held(rec))):
    EH.remove(rec, 0, EB.TABS, who="Pat Lee")
rec = R.Record(ws.root)
check("(four rows removed by the proposal manager)", not EH.held(rec) and DC.get(rec, dc1) is None and QA.get(rec, q1) is None
      and WT.get(rec, t1) is None and rec.contact(p1) is None)

gone = EH.removed(rec)
check("the removed rows are listed, one each, with their tab and words",
      sorted((g["tab"], g["label"]) for g in gone) == sorted([("Data calls", "Three past performance write-ups"),
                                                               ("Customer Q&A", "Is the page limit for Volume I 30 pages?"),
                                                               ("Wall of Truth", "Cleared staff"), ("Customer people", "Avery Quill")]), gone)
check("each says who deleted it in Excel and when", all(g["by"] == "R. Diaz" and g["at"] for g in gone), gone)


def find(tab):
    return next(n for n, g in enumerate(EH.removed(R.Record(ws.root))) if g["tab"] == tab)


rec = R.Record(ws.root)
check("Put back: a data call comes back whole, with its code", EH.restore(rec, find("Data calls"), who="Pat Lee")
      and (DC.get(R.Record(ws.root), dc1) or {}).get("owner") == "J. Garcia"
      and DC.code_of(DC.get(R.Record(ws.root), dc1)) == "DC-1")
rec = R.Record(ws.root)
check("Put back: a question comes back, last in the order", EH.restore(rec, find("Customer Q&A"), who="Pat Lee")
      and [q["id"] for q in QA.items(R.Record(ws.root))] == [q2, q1] and QA.get(R.Record(ws.root), q1)["n"] == 2)
rec = R.Record(ws.root)
check("Put back: a truth comes back with its value", EH.restore(rec, find("Wall of Truth"), who="Pat Lee")
      and (WT.get(R.Record(ws.root), t1) or {}).get("value") == "412")
rec = R.Record(ws.root)
check("Put back: a customer person comes back", EH.restore(rec, find("Customer people"), who="Pat Lee")
      and (R.Record(ws.root).contact(p1) or {}).get("name") == "Avery Quill")
rec = R.Record(ws.root)
check("nothing is left on the removed list", EH.removed(rec) == [], EH.removed(rec))
check("each put back is in the effort's timeline",
      sum("Put back from the removed rows" in e["text"] for e in rec.data["timeline"]) == 4)

settle()
rec = R.Record(ws.root)
check("the next reading writes them into the workbook again",
      "Three past performance write-ups" in column("Data calls", "What we need")
      and "Is the page limit for Volume I 30 pages?" in column("Customer Q&A", "Question")
      and "Cleared staff" in column("Wall of Truth", "What") and "Avery Quill" in column("Customer people", "Name"))
check("and none of them is held as deleted again", EH.held(rec) == [], EH.held(rec))
check("a data call put back keeps one row (no second copy)",
      column("Data calls", "What we need").count("Three past performance write-ups") == 1)
check("an answer to a row not on the list does nothing", not EH.restore(rec, 7))
rec = R.Record(ws.root)
rec.data.setdefault(EH.REMOVED, []).append({"tab": "Data calls", "at": "2026-12-20T10:00", "by": "R. Diaz", "item": dict(DC.get(rec, dc2))})
rec.save()
rec = R.Record(ws.root)
check("a removed row already back in the effort is not made twice, and leaves the list",
      not EH.restore(rec, 0) and EH.removed(R.Record(ws.root)) == [] and len([c for c in DC.items(R.Record(ws.root)) if c["id"] == dc2]) == 1)

print(f"{sum(checks)}/{len(checks)} passed")
sys.exit(0 if all(checks) else 1)
