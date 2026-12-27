"""4.354.0 (RL-A): a redline is a deliverable. The copy to send becomes the file of its Redline We Return, the newest
standing in; Submission Check reads that file and says what a person must look at; a renamed document keeps its redlines."""
import os, sys, tempfile, zipfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "tests"))
import openpyxl
import deliverables as DL, delivnext as DN, docversions as DV, effortrec as RR, finalcheck as FC
import oldexcel as OX, redlinedeliv as RV, redlineprep as RP, redlinework as RK, subsections as SS, workspace as W
from _redlinekit import docx, p

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  ({info})"))


d = tempfile.mkdtemp()
ws = W.Workspace(os.path.join(d, "app data"), "Kestrel")
F = os.path.join(d, "Redlines"); os.makedirs(F)
src = docx(os.path.join(d, "Terms.docx"), p("H.1 Deliver the report within five days.") + p("H.2 Keep the code."))
lib = DV.Library(ws.p("documents")).load()
did = lib.add(src, [], doc_name="Terms")[0]["id"]
rec = RR.Record(ws.root)
one = DL.add(rec, "Redlined Terms", kind="Customer file", doc_id=did, owner="", who="Avery Cole")
DL.get(rec, one)["returns"] = "redline"; rec.save()
KEEP = RK.Keeper(os.path.join(d, "Kestrel Effort Redlines.xlsx"), "Kestrel", ws, "Avery Cole")
base = RP.prepare(src, F)["path"]
K = RK.Work(KEEP, "Terms", base, F, source="Terms.docx")


def line():
    rows = SS.deliverables(RR.Record(ws.root), lib, F, [], d, RK.sent(KEEP))["lines"]
    return next((x["status"], x["detail"]) for x in rows if x["check"] == "Redlined Terms")


def item():
    return DL.get(RR.Record(ws.root), one)


check("the row's action is Redline it, whether its Word copy is made or not", [DN.next_of(item(), lib, f)["action"] for f in (F, "")] == ["redline"] * 2)
check("nothing redlined yet needs a person", line()[0] == FC.HUMAN, line())
K.add("Replace", [(0, 30, 34)], new="ten")
check("redlines with no copy to send made are a fail, and it says where", line()[0] == FC.FAIL and "Export" in line()[1], line())
t = K.export("tracked")
check("the tracked copy is not taken as the deliverable's file", RV.take(RR.Record(ws.root), did, t) == [] and not item().get("file"))
a = K.export("plain")
check("the copy to send is", RV.take(RR.Record(ws.root), did, a) == ["Redlined Terms"] and item()["file"] == a["path"] and item()["doc_id"] == did, item())
nx = DN.next_of(item(), lib, F)
check("the customer's document stays named as its source, ours beside it", nx["file"] == f"Terms; ours: {os.path.basename(a['path'])}" and nx["state"] == "In work" and nx["action"] == "redline", nx)
check("a clean copy passes", line()[0] == FC.PASS and os.path.basename(a["path"]) in line()[1], line())
K.add("Strike", [(1, 4, 8)])
check("redlines changed after it: say so", line()[0] == FC.HUMAN and "changed after" in line()[1], line())
K.undo()
check("... and not once they are as they were", line()[0] == FC.PASS, line())
b = K.export("plain"); RV.take(RR.Record(ws.root), did, b)
check("the newest stands in for the one before, which is kept", item()["file"] == b["path"] != a["path"] and os.path.isfile(a["path"]))
_r = RR.Record(ws.root); DL.get(_r, one)["file"] = t["path"]; _r.save()
check("a file with tracked changes and a name in it needs a person", line()[0] == FC.HUMAN and "tracked changes" in line()[1], line())
os.remove(t["path"])
check("a file that is gone is a fail", line()[0] == FC.FAIL and "not where" in line()[1], line())
_r = RR.Record(ws.root); DL.remove(_r, one, who="Avery Cole")
check("with its deliverable taken off, a redline is exported the same way", RV.take(RR.Record(ws.root), did, K.export("plain")) == [])

RK.named(KEEP, did, "Terms"); lib.rename(did, name="Terms and Conditions")
RK.named(KEEP, did, "Terms and Conditions")
N = RK.Work(KEEP, "Terms and Conditions", base, F, source="Terms.docx")
check("a renamed document keeps its redlines, and its last copy", len(N.marks) == 1 and N.last() is not None and N.stale() is False, (N.marks, N.last()))

# ---- Excel
xl = os.path.join(d, "Prices.xlsx"); wb = openpyxl.Workbook(); s = wb.active; s.append(["Hours", 8, "=B1+2"]); wb.save(xl)
xd = lib.add(xl, [], doc_name="Prices")[0]["id"]
_r = RR.Record(ws.root); two = DL.add(_r, "Redlined Terms", kind="Customer file", doc_id=xd, owner="", who="A"); DL.get(_r, two)["returns"] = "redline"; _r.save()
check("an Excel file with no redlines needs a person, in words that fit it", line()[0] == FC.HUMAN and "redline" in line()[1] and "tracked" not in line()[1], line())
X = RK.Work(KEEP, "Prices", xl, F, source="Prices.xlsx")
X.add("Replace", [((X.doc.sheets[0]["name"], "B1"), 0, 1)], new="10")
x = X.export("plain"); RV.take(RR.Record(ws.root), xd, x)
check("formula errors our numbers made are said", line()[0] == FC.HUMAN and "1 formula" in line()[1], line())

# ---- an old Excel file, saved as today's kind by Excel
old = os.path.join(d, "Old.xls"); open(old, "wb").write(b"\xd0\xcf\x11\xe0")
seen = []


def excel(cmd, env, _t):
    seen.append(cmd[-1])
    path, out = env["SK_LIST"].split("\t"); assert path == old
    with open(xl, "rb") as i, open(out + ".xlsx", "wb") as o:
        o.write(i.read())


got = RP.excel_copy(old, F, convert=lambda q: OX.convert(q, runner=excel))
check("an .xls is saved by Excel, hidden, into the Redlines folder, and is its prepared file", got["path"].endswith(".xlsx") and os.path.dirname(got["path"]) == F
      and "SaveAs($out + '.xlsx', 51)" in seen[0] and "'.xlsm', 52" in seen[0] and "ExportAsFixedFormat(0" not in seen[0] and RP.state(F, old)["copy"] == got["path"], (got, RP.state(F, old)))
try:
    OX.convert(old, runner=lambda *_a: None); said = ""
except ValueError as e:
    said = str(e)
check("... or it says it could not, and what to do", "Save it as .xlsx in Excel" in said, said)

ok = all(checks)
print(f"REDLINEDELIV4354 {'OK' if ok else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if ok else 1)
