"""4.361.0 (G8 of the pressure test, W21; D62), offscreen: Mark submitted keeps which draft went in; Documents and Compare say so, and
Compare offers every draft of the volume, not only the next one. Fictional content."""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.update(QT_QPA_PLATFORM="offscreen", AH_TEST="1", SK_SANDBOX_TEMP="temp_qt")
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A, docversions as DV, docxw, effortrec as RR, postsub as PS
from PySide6.QtWidgets import QApplication
from skqt import design as theme, dochub as DH
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


def doc(name, *words):
    d = docxw.Doc(); d.heading("1 Bus Design", 1)
    for w_ in ("The Kestrel bus carries the payload.",) + words:
        d.para(w_)
    p = os.path.join(tmp, name); d.save(p)
    return p


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.settings_page.new_effort({"name": "Heron", "path": os.path.join(tmp, "Efforts", "Heron", "Heron_Effort_List.xlsx")})
lib = DV.Library(w.ws.p("documents")).load()
S = lambda t: [{"x": t}]
p1, p2, p3 = doc("Kestrel Vol I - Gold.docx"), doc("Kestrel Vol I - Revision 1.docx", "It adds a spare pallet."), doc("Kestrel Vol I - Revision 2.docx", "It adds a spare pallet.", "It adds a second crane.")
d, v1 = lib.add(p1, S("a"), role="reference", category="ours", draft=True)
other, o1 = lib.add(doc("Kestrel Vol II.docx", "Staffing."), S("s"), role="reference", category="ours", draft=True)
plain, _ = lib.add(doc("Kestrel notes.docx", "Notes."), S("n"), role="reference", category="ours")
d["draft"] = other["draft"] = True; lib.save()
w.go("postsub"); app.processEvents()
w.postsub_page.mark_submitted("2026-12-20T10:00")
rec = RR.Record(w.ws.root)
sent = PS.sent(rec)
check("the newest draft of each volume is kept as the submitted one", set(sent) == {v1["id"], o1["id"]}, (sent, v1["id"]))
check("... with when", set(sent.values()) == {"2026-12-20T10:00"}, sent)
lib = DV.Library(w.ws.p("documents")).load()
_, v2 = lib.add(p2, S("b"), doc_id=d["id"], draft=True); _, v3 = lib.add(p3, S("c"), doc_id=d["id"], draft=True)
w.go("library"); app.processEvents()
page = w.library_page; page.refresh(); app.processEvents()
texts = [page.table.item(r, c).text() for r in range(page.table.rowCount()) for c in range(page.table.columnCount()) if page.table.item(r, c)]
check("Documents marks the draft that was submitted", any("Draft 1, submitted" in t for t in texts), [t for t in texts if "Draft" in t])
check("... and no other of that volume", not any(("Draft 2, submitted" in t or "Draft 3, submitted" in t) for t in texts))
d = page.lib.doc(d["id"])
check("Compare opens on the submitted draft and the next", DH.compare(page, d=d, v=d["versions"][0]) == "files")
fc = w.compare_space.files
items = [fc.newer.itemText(i) for i in range(fc.newer.count())]
check("... and offers every draft of the volume", items == ["Draft 1, submitted: Kestrel Vol I - Gold.docx", "Draft 2: Kestrel Vol I - Revision 1.docx", "Draft 3: Kestrel Vol I - Revision 2.docx"], items)
check("the pair asked for is picked", fc.older.currentText().startswith("Draft 1") and fc.newer.currentText().startswith("Draft 2") and fc.result["counts"]["added"] == 1, fc.result and fc.result["counts"])
fc.newer.setCurrentIndex(2); fc.run()
check("the newest against the submitted one", fc.result["counts"]["added"] == 2, fc.result["counts"])
DH.compare(page, d=d, v=d["versions"][1])
check("opened again on another pair, nothing is listed twice", fc.newer.count() == 3 and fc.older.currentText().startswith("Draft 2") and fc.newer.currentText().startswith("Draft 3"), fc.newer.count())
w.compare_space.show_files(doc("a.docx"), doc("b.docx", "More."))
check("two loose files after that: only those two", [fc.older.itemText(i) for i in range(fc.older.count())] == ["a.docx"] and fc.newer.count() == 1, [fc.older.itemText(i) for i in range(fc.older.count())])
w.go("postsub"); w.postsub_page.mark_submitted("2026-12-26T10:00")
s2 = PS.sent(RR.Record(w.ws.root))
check("a revision marked submitted is added, and the first stays", set(s2) == {v1["id"], o1["id"], v3["id"]} and s2[v1["id"]] == "2026-12-20T10:00", s2)
w.go("home"); app.processEvents()
b = w.home_page.banner if hasattr(w.home_page, "banner") else None
if b is not None:
    check("Overview says when it was submitted", "Submitted Dec 26" in b.due.text(), b.due.text())
PS.mark_submitted(rec2 := RR.Record(tempfile.mkdtemp()), "2026-12-20T10:00")
check("marked with no drafts: nothing is said to be submitted", PS.sent(rec2) == {})
print(f"QT SUBMITTED DRAFT 43610 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.stdout.flush()
__import__("hangguard").end(0 if all(checks) else 1)
