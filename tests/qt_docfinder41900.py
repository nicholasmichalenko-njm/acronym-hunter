"""4.190.0 (the last piece of step EF2; Nicholas 2026-12-14 22:50 MT, card: "Finish on Documents (gap only)", after his
P6 of 2026-12-11: "On Documents, finds follow the file"), offscreen, on the fictional Kestrel effort. A document's
right-click on Documents offers Take out to the Acronym Finder..., right after Move to another effort...: the document
leaves the effort through its Trash and becomes a Finder job of its own, named by it, with its files, its finds, their
places and what was decided about them; the terms only it put on the effort's list leave that list when ticked, and are
in the job's list. Put back returns it to the effort. The Acronyms tab row still says In: and nothing more. Fictional
content only."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import hangguard
import app_gui as A
import acrlists as AL, acrmore as AM, acrpages as AG, doctrash as T, draftvols as DVL
import effort as E, workspace as W
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt import docmanage as DM
from skqt.mainwin import MainWindow

hangguard.arm("QT DOC FINDER 41900", 600)
checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "", flush=True)


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
A.CHOICES_FILE = os.path.join(tmp, "choices.json")
d0 = os.path.join(tmp, "Kestrel"); os.makedirs(d0)
L = E.EffortList(os.path.join(d0, "Kestrel_Effort_List.xlsx"), "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=L.path)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()


def pump(n=10):
    for _ in range(n):
        app.processEvents(); time.sleep(0.02)


import docx


def word(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    dd = docx.Document(); dd.add_paragraph(text); dd.save(path)
    return path


w.open_effort("Kestrel"); pump()
lib = DVL._library(w.ws)
sow, _v = lib.add(word(os.path.join(tmp, "in", "Kestrel_SOW.docx"), "The KSOW and the KBOTH and the KLIST. KNOT."), [{"x": "sow"}],
                  doc_name="Kestrel SOW", who="test", category="customer", save=False)
sow2, _v2 = lib.add(word(os.path.join(tmp, "in2", "Kestrel_SOW_r2.docx"), "The KSOW again."), [{"x": "sow2"}], doc_id=sow["id"],
                    doc_name="Kestrel SOW", who="test", category="customer", save=False)
pws, _v = lib.add(word(os.path.join(tmp, "in", "Kestrel_PWS.docx"), "The KBOTH."), [{"x": "pws"}], doc_name="Kestrel PWS", who="test",
                  category="customer", save=False)
lib.save()
SOW, PWS = sow["id"], pws["id"]

w.go("acronyms"); pump()
ap = w.acronym_page
s = ap.session


def find(t, places, meaning=""):
    s.results[t] = {"category": "Acronym", "count": len(places), "locations": list(places), "definitions": [meaning] if meaning else [],
                    "selected_definition": meaning, "status": "", "in_db": False, "excluded": False}


find("KSOW", ["Kestrel_SOW.docx (p. 2)", "Kestrel_SOW_r2.docx (p. 1)"], "Kestrel Statement of Work")
find("KBOTH", ["Kestrel_SOW.docx (p. 2)", "Kestrel_PWS.docx (p. 1)"])
find("KNOT", ["Kestrel_SOW.docx (p. 4)"])
s.exclude(["KNOT"])
AM.add_manual(s, "KLIST", "Acronym", "Kestrel List Term", "Kestrel_SOW.docx (p. 3)", ("results", "list"))
AM.add_manual(s, "KOURS", "Acronym", "Kestrel Ours", "Kestrel_PWS.docx (p. 1)", ("results", "list"))
s.save_now(); ap.fill(); pump()
w.go("library"); pump()
pg = w.library_page
pg.refresh(); pump()

# ------------------------------------------------------------------ where it is offered
from skqt import docfinderout as DFO, docmoveeffort as DME, docstatus as DS
from PySide6.QtWidgets import QAbstractButton
import docfinder as DF
from skqt import acrtool as AT
check("the job's list file name is the Finder's own", DF.LIST_NAME == AT.LIST_NAME)
pg.select(SOW); pump()
m = DS.row_menu(pg, run=False)
texts = [a.text() for a in m.actions()]
check("right-click a document: Take out to the Acronym Finder..., right after Move to another effort...",
      DFO.TITLE == "Take out to the Acronym Finder..." and DFO.TITLE in texts and texts.index(DFO.TITLE) == texts.index(DME.TITLE) + 1, texts)
check("the bar holds no new button", [b.text() for b in pg.bar.findChildren(QAbstractButton) if b.isVisibleTo(pg) and b.text()]
      == ["New folder", "Move to..."] and pg.bar.main.isVisibleTo(pg) and pg.bar.main.text() == "Add documents...", [b.text() for b in pg.bar.findChildren(QAbstractButton) if b.isVisibleTo(pg)])
dlg = DFO.Dialog(pg, pg.lib.doc(SOW))
check("the window says what goes, in words", "Kestrel SOW" in dlg.what.text() and "2 versions" in dlg.what.text()
      and "4 finds" in dlg.what.text() and "Kestrel" in dlg.what.text() and "Put back" in dlg.what.text(), dlg.what.text())
check("... offers the term only it put on the list, ticked", not dlg.terms.isHidden() and dlg.terms.isChecked()
      and "KLIST" in dlg.terms.text(), dlg.terms.text())
check("... its button says Take out", dlg.go.text() == "Take out")

# ------------------------------------------------------------------ a document whose files are gone: nothing happens
root = os.path.join(cfg, AT.FOLDER)
before = AL.names(root) if os.path.isdir(root) else [AL.FIRST]
gone = pg.lib.doc(PWS)
pp = pg.lib.path_of(gone["versions"][-1]); os.rename(pp, pp + ".away")
out = DFO.run(pg, pg.lib.doc(PWS), answer={"terms": True}, open_it=False); pump()
check("files not on this PC: nothing is taken out, and the reason is said", out is None and pg.lib.doc(PWS) is not None
      and "KOURS" in s.effort.rows and "not on this PC" in w.statusBar().currentMessage(), w.statusBar().currentMessage())
check("... and no half-made job is left in the Finder", (AL.names(root) if os.path.isdir(root) else [AL.FIRST]) == before, AL.names(root))
os.rename(pp + ".away", pp)

# ------------------------------------------------------------------ take the customer's document out
trash0 = len(T.entries(w.ws))
job = DFO.run(pg, pg.lib.doc(SOW), answer={"terms": True}, open_it=False); pump()
said = w.statusBar().currentMessage()
pg = w.library_page; s = w.acronym_page.session
check("Take out: done, named by the document, and Kestrel stays open", job == "Kestrel SOW" and w.effort_name == "Kestrel", (job, w.effort_name))
check("... the document has left Kestrel's Documents", pg.lib.doc(SOW) is None and pg.lib.doc(PWS) is not None)
check("... its own finds have left Kestrel's Decide", "KSOW" not in s.results and "KNOT" not in s.results, list(s.results))
check("... a term Kestrel's other document has stays, with that place", s.results["KBOTH"]["locations"] == ["Kestrel_PWS.docx (p. 1)"])
check("... the term it alone put on the list has left Kestrel's list", "KLIST" not in s.effort.rows and "KOURS" in s.effort.rows,
      list(s.effort.rows))
es = T.entries(w.ws)
check("... it is kept in Kestrel's Trash, named as taken to the Finder", len(es) == trash0 + 1
      and "Acronym Finder" in str(es[-1].get("name") or es[-1]), es[-1] if es else None)
check("... the notice names the job", "Acronym Finder" in said and "Kestrel SOW" in said and "Trash" in said, said)

folder = AL.folder(root, job)
check("the job is in the Finder's list of jobs", job in AL.names(root) and AL.job_label(root, job) == "Kestrel_SOW_r2", AL.names(root))
copied = sorted(os.listdir(os.path.join(folder, DF.FILES)))
check("... both versions' files are copied into the job", copied == ["Kestrel_SOW.docx", "Kestrel_SOW_r2.docx"], copied)
js = W.read_json(os.path.join(folder, "session.json"), {})
r = js.get("results") or {}
check("... the job reads the newest version", [os.path.basename(p) for p in (js.get("last_scan") or {}).get("paths") or []]
      == ["Kestrel_SOW_r2.docx"], js.get("last_scan"))
check("... its finds come with their places", sorted(r) == ["KBOTH", "KLIST", "KNOT", "KSOW"]
      and r["KSOW"]["locations"] == ["Kestrel_SOW.docx (p. 2)", "Kestrel_SOW_r2.docx (p. 1)"]
      and r["KBOTH"]["locations"] == ["Kestrel_SOW.docx (p. 2)"], {t: d.get("locations") for t, d in r.items()})
check("... and what was decided: the meaning picked, Not a term", r["KSOW"]["selected_definition"] == "Kestrel Statement of Work"
      and AG.state_of(r["KNOT"]) == "not", (r["KSOW"].get("selected_definition"), r["KNOT"]))
JL = E.EffortList(os.path.join(folder, DF.LIST_NAME)).load()
check("... the job's list has the listed term with its meaning", "KLIST" in JL.rows
      and "Kestrel List Term" in str(JL.rows["KLIST"]), JL.rows)

# ------------------------------------------------------------------ the Finder opens the job, with its work
tw = AT.AcronymToolWindow(cfg); pump()
tw.open_list(job); pump()
fs = tw.page.session
check("the Acronym Finder opens the job with its finds and decisions", tw.host.name == job and "KSOW" in fs.results
      and fs.results["KSOW"].get("selected_definition") == "Kestrel Statement of Work" and AG.state_of(fs.results["KNOT"]) == "not",
      (tw.host.name, list(fs.results)))
check("... its tab row says Not in an effort and names the job's file", tw.effort_tag.said.text() == "Not in an effort or program"
      and "Kestrel_SOW_r2.docx" in tw.effort_tag.doc.text(), (tw.effort_tag.said.text(), tw.effort_tag.doc.text()))
tw.close(); pump()

# ------------------------------------------------------------------ a second take-out of the same name gets its own job
check("a second job of the same name is named apart", DF.free_name(root, "Kestrel SOW") == "Kestrel SOW (2)")

# ------------------------------------------------------------------ two versions with one file name: the newer is kept
same, _a = lib.add(word(os.path.join(tmp, "a", "Kestrel_QA.docx"), "Old."), [{"x": "a"}], doc_name="Kestrel QA", who="test",
                   category="customer", save=False)
same, _b = lib.add(word(os.path.join(tmp, "b", "Kestrel_QA.docx"), "New text."), [{"x": "b"}], doc_id=same["id"], doc_name="Kestrel QA",
                   who="test", category="customer", save=False)
dest = os.path.join(tmp, "copytest")
where, newest, missing = DF._copy(lib, same, dest)
check("two versions of one file name: one copy, the newer version's", os.listdir(dest) == ["Kestrel_QA.docx"] and missing == 0
      and "New text." in "\n".join(p.text for p in docx.Document(newest).paragraphs), (os.listdir(dest), newest))

# ------------------------------------------------------------------ Put back returns it to the effort
DM.restore(pg, es[-1]["id"]); pump()
s = w.acronym_page.session
check("Put back: the document is back in Kestrel", pg.lib.doc(SOW) is not None)
check("... with its finds and decisions", s.results.get("KSOW", {}).get("selected_definition") == "Kestrel Statement of Work"
      and AG.state_of(s.results["KNOT"]) == "not", s.results.get("KSOW"))
check("... and the Finder keeps its job", job in AL.names(root))

# ------------------------------------------------------------------ the Acronyms tab row is unchanged
w.go("acronyms"); pump()
from skqt import efforttag as ET
check("the Acronyms tab row still says In: and the effort's name, with no Move or Take out", ET.NONE == "Not in an effort or program"
      and not any("Take out" in (b.text() or "") or "Move" in (b.text() or "")
                  for b in w.acronym_page.findChildren(QAbstractButton) if b.isVisibleTo(w.acronym_page)))

ok = all(checks)
print(f"{'PASS' if ok else 'FAIL'}: {sum(checks)} of {len(checks)} checks")
hangguard.end(0 if ok else 1)
