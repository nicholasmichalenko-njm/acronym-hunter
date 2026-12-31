"""4.330.0 (NT-1, open item 259) offscreen: Add a Note at the top right of every page; the note waits under To Sort on
Overview's Notes tab, which shows every note's name, topics, who and when, finds, filters and groups them; topics are
Global or the effort's own; the Tools menu is gone and each of its tools is on its page. Fictional (Kestrel)."""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
os.environ.update(QT_QPA_PLATFORM="offscreen", AH_TEST="1", SK_SANDBOX_TEMP="temp_qt")
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import effort as E, effortrec as R, workspace as W, deliverables as DL
import noteslist as NB, notetopics as NT
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton
QMessageBox.information = staticmethod(lambda *a, **k: None)
asked = []
QMessageBox.question = staticmethod(lambda *a, **k: (asked.append(a[2] if len(a) > 2 else ""), QMessageBox.Yes)[1])
from skqt import design as D, menudef as MD, loosetools as LT, quicknote as QNV
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


A.SETTINGS_FILE = os.path.join(tmp, "test_settings.json")
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
ws0 = W.Workspace(W.data_dir_for(LIST), "Kestrel")
rec0 = R.Record(ws0.root); vol = DL.add(rec0, "Volume I Technical", "Volume")
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1440, 900); w.show()


def pump(n=6):
    for _ in range(n):
        app.processEvents()


def rec():
    return R.Record(ws0.root)


# ---- nothing open: the two loose-file tools are on the start page
w.go("overview"); pump()
land = next(x for x in w.stack.currentWidget().findChildren(__import__("skqt.landing", fromlist=["x"]).Landing))
check("with nothing open, the start page has Make a Word File from a PDF and Full Text", [b.text() for b in land.loose_btns]
      == ["Make a Word File from a PDF...", "Full Text..."] and all(b.isVisibleTo(w) for b in land.loose_btns))
check("no Tools menu on the bar", not hasattr(w, "tools_btn") and not any(b.text() == "Tools" for b in w.findChildren(QPushButton)))

w.open_effort("Kestrel"); pump()
check("Add a Note is a real button at the top right, not a quiet one", w.note_btn.text() == "Add a Note" and w.note_btn.property("kind") != "ghost"
      and w.note_btn.menu() is None and w.note_btn.isVisibleTo(w))
for step in ("overview", "library", "drafts", "settings"):
    w.go(step); pump()
    if not w.note_btn.isVisibleTo(w):
        check(f"Add a Note shows on {step}", False)
check("... on every page", w.note_btn.isVisibleTo(w))

# ---- the box
w.go("library"); pump()
d = QNV.open_note(w, run=False)
check("the box: the note, Name, Topics and Send To, the last three marked optional", d.windowTitle() == "Add a Note" and d.box is not None and d.name is not None
      and d.topics is not None and d.send_to is not None and "optional" in d.name.placeholderText().casefold())
check("Save waits for words", not d.save_btn.isEnabled())
d.box.setPlainText("Gate 3 is closed on Fridays, so the site visit starts at Gate 1."); check("... then opens", d.save_btn.isEnabled())
d.topics.toggle("customer"); d.topics.toggle("risk"); d.name.setText("Site visit call")
got = d.keep()
n = NB.get(rec(), got)
check("saved alone it waits under To Sort", [x["id"] for x in NB.waiting(rec())] == [got] and n["name"] == "Site visit call" and n["topics"] == ["customer", "risk"], n)
check("the page stays where it was", w.stack.currentWidget() is w.pages["library"])
q = QNV.open_note(w, "Can we park by the hangar?", "question"); s = QNV.open_note(w, "Slides go 48 hours early.", f"deliverable:{vol}")
check("a note sent to an open question or a deliverable stays a note and does not wait", {q, s} <= {x["id"] for x in NB.rest(rec())}
      and NB.get(rec(), q)["question"] and len(DL.get(rec(), vol).get("discussion", [])) == 1)

# ---- the tab
check("Notes is Overview's last tab", MD.TABS["home"][-1] == ("notes", "Notes"))
w.go("notes"); pump()
p = w.notes_page
check("it opens on its own page, under Overview", w.stack.currentWidget() is p and w._tab_keys[-1] == "notes" and w.page_title.text() == "Overview", w._tab_keys)
check("To Sort is on top with what waits; every other note is under it", [h for h, _x in p.shown] == ["To Sort", "Notes"] and [x["id"] for x in p.shown[0][1]] == [got]
      and {x["id"] for x in p.shown[1][1]} == {q, s}, p.shown)
p.select(got); pump()
row = p.item_of(got)
check("a row says the name, the topics by name, who and when", row.text(0) == "Site visit call" and row.text(1) == "Customer, Risk" and row.text(2) == n["who"] and row.text(3), [row.text(i) for i in range(4)])
check("the note beside the list: its words, name and topics", p.text.toPlainText() == n["text"] and p.name.text() == "Site visit call" and p.topics.ids() == ["customer", "risk"])
p.text.setPlainText("Gate 3 is closed on Fridays. Start at Gate 1."); p.name.setText("Site visit"); p.select(q); pump()
check("a change is kept when another note is picked", NB.get(rec(), got)["text"].endswith("Start at Gate 1.") and NB.get(rec(), got)["name"] == "Site visit")
p.select(got); p.topics.toggle("risk"); pump()
check("a topic is taken off at once", NB.get(rec(), got)["topics"] == ["customer"] and p.item_of(got).text(1) == "Customer")
p.search.setText("hangar"); pump()
check("Find looks in the words", [x["id"] for _h, xs in p.shown for x in xs] == [q], p.shown)
p.search.clear(); p.set_filter(topic="customer"); pump()
check("filtered by topic, and the filter says so", [x["id"] for _h, xs in p.shown for x in xs] == [got] and "Customer" in p.filter_btn.text(), p.filter_btn.text())
p.set_filter(topic="risk"); pump()
check("nothing matches: it says so, with the way back", p.none.isVisibleTo(w) and p.clear_btn.isVisibleTo(w))
p.clear_btn.click(); pump()
check("Show All brings them back", len([1 for _h, xs in p.shown for _x in xs]) == 3)
p.set_group("topic"); pump()
check("grouped by topic, To Sort still on top", [h for h, _x in p.shown] == ["To Sort", "No Topic"], [h for h, _x in p.shown])
p.set_group(""); p.select(got); p.keep_btn.click(); pump()
check("Keep as a Note: it leaves To Sort", not NB.waiting(rec()) and [h for h, _x in p.shown] == ["Notes"] and not p.keep_btn.isVisibleTo(w))
p.select(got); p.delete(); pump()
check("Delete asks, then it is gone", asked and NB.get(rec(), got) is None and p.item_of(got) is None, asked)

# ---- topics
dlg = p.open_topics(run=False)
own = dlg.add("Site Visit", glob=False); ours = dlg.add("Range Safety", glob=True)
check("a topic for this effort, one for every effort", [t["name"] for t in NT.own(rec())] == ["Site Visit"] and "Range Safety" in [t["name"] for t in NT.shared(cfg)] and own and ours)
check("a name in use says so", dlg.add("RISK", glob=True) is None and "Risk" in dlg.says.text(), dlg.says.text())
dlg.pick(ours); dlg.rename("Range"); dlg.color("#111111"); dlg.pick(own); dlg.remove()
check("renamed, recolored, removed", next(t for t in NT.shared(cfg) if t["id"] == ours) == {"id": ours, "name": "Range", "color": "#111111"} and not NT.own(rec()))
dlg.close()
import globalstd as GS, formats as FM
check("the Global topics are part of the Global Standards, with a number of their own", GS.MORE["notetopics"][1] == [NT.FILE] and FM.FORMATS["note topics"][2] == NT.FORMAT)
check("... changed from Notes, not from Words and Terms (his card of 2026-12-23)", "notetopics" not in w.refs_page.by)

# ---- the tools, on their pages
lib = w.pages["library"]
ran, was = [], LT.run
LT.run = lambda h, k, paths=None: ran.append(k)
lib.foot.linkActivated.emit("redline"); lib.foot.linkActivated.emit("fulltext"); LT.run = was
check("Documents: Make a Word File from a PDF and Full Text are links under the list, with no More menu (his words 2026-12-10)", LT.WORD in lib.foot.text()
      and LT.FULL in lib.foot.text() and ran == ["redline", "fulltext"] and not lib.bar.more_menu.actions(), (lib.foot.text(), ran))
acts = [a.text() for a in w.assign_page.focus_more.menu().actions() if a.isVisible()]
check("Shred > More: neither Themes nor Shred Accuracy (4.355.0, LU-5: out of sight)", not {"Themes", "Shred Accuracy"} & set(acts), acts)
import roleaccess as _RA
_RA.set_tools(cfg, _RA.PM, _RA.tools_of(_RA.PM) | {"training"})        # 4.363.0: only for the role it is ticked for
w.go("settings"); pump()
check("Settings: Training Library", w.settings_page.train_btn.text() == "Training library..." and w.settings_page.train_btn.isVisibleTo(w.settings_page.tr))
import roleaccess as RA
was = RA.allowed
RA.allowed = lambda prof, page, *a: False if page in ("shredacc", "training") else was(prof, page, *a)
w.settings_page.refresh(); pump()
check("a role that may not open the Training Library is not offered it", not w.settings_page.train_btn.isVisibleTo(w.settings_page.tr))
RA.allowed = was; w.refresh_access(); pump()
check("... and one that gets it is, with no restart (4.378.0, D82)", w.settings_page.train_btn.isVisibleTo(w.settings_page.tr))
w.go("notes"); pump()
nid = NB.add(rec(), "The offeror shall fly.", who="Pat Lee", config_dir=cfg, on="requirement", on_id="r1", label="L.2, p. 4"); p.refresh(); p.select(nid); pump()
check("a customer's words: one full stop before where they came from (4.378.0, D82)", ".m. From L.2" in p.by_line.text() and ".." not in p.by_line.text(), p.by_line.text())
RA.allowed = was
kept = NB.add(rec(), "Bring two IDs to the gate.", name="Gate", who="R. Diaz", config_dir=cfg)
w.go("notes"); pump(); p.select(kept); pump()
p.text.setPlainText("  "); p.keep_changes()
check("a note emptied by accident keeps its words, and the page shows them again", NB.get(rec(), kept)["text"] == "Bring two IDs to the gate."
      and p.text.toPlainText() == "Bring two IDs to the gate." and p.keep_changes() is False, p.text.toPlainText())
if os.environ.get("SHOT_DIR"):
    for i, (t, nm, tp) in enumerate((("Gate 3 is closed on Fridays, so the site visit starts at Gate 1. Bring two IDs.", "Site visit call", ["customer", "risk"]),
                                     ("The customer called the KRI turnover the thing they lost sleep over last year.", "", ["customer"]),
                                     ("Price volume needs the labor categories exactly as Section B spells them.", "Labor categories", ["price", "submission"]))):
        NB.add(rec(), t, name=nm, topics=tp, who=("R. Diaz", "A. Lee", "R. Diaz")[i], sort=i < 2, config_dir=cfg)
    w.go("notes"); pump(); p.select(NB.waiting(rec())[1]["id"]); pump(20); w.grab().save(os.path.join(os.environ["SHOT_DIR"], "notes.png"))
    d = QNV.open_note(w, run=False); d.topics.toggle("customer"); d.show(); pump(10); d.grab().save(os.path.join(os.environ["SHOT_DIR"], "add.png")); d.close()
    dlg = p.open_topics(run=False); dlg.show(); pump(10); dlg.grab().save(os.path.join(os.environ["SHOT_DIR"], "topics.png")); dlg.close()
print(f"NOTES 43300 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.stdout.flush()
import hangguard; hangguard.end(0 if all(checks) else 1)
