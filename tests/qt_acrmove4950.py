"""4.95.0 offscreen: Quick tools work into an effort, third step: the Acronym Finder (UX decision 114). The Finder says
"Kept in: <list>" and has Move to an effort... in place of Send the list to an effort. The window offers A new effort
and each effort by name, and asks what the document is and its name. Moved, the effort has the document in Documents,
the decisions in its acronym list (a term it has already decided keeps its own), every find with its places, the Later
mark with its reason, and its Acronyms page opens on the work with no empty state and no second scan. Undecided finds
stay to decide (D19). The same document a second time is used, not copied. Copies from before are in the effort's
backups, and the Finder's list starts empty. The Word dictionary made from the effort's list holds its terms, no more
and no fewer (the fifth check owed to G7). Fictional (Kestrel, Osprey, Heron)."""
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
import acrcarry as AC, acrlater as LT, acrlists as AL, acrpages as AG, customdict as CD, docversions as DV, effort as E, workspace as W
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow
from skqt import acrtoeffort as TE
from skqt.acrtool import list_rows

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
A.CHOICES_FILE = os.path.join(tmp, "choices.json")
for nm in ("Kestrel", "Osprey"):
    d = os.path.join(tmp, nm); os.makedirs(d)
    L = E.EffortList(os.path.join(d, f"{nm}_Effort_List.xlsx"), nm); L.pending = True; L.save()
    E.Registry(os.path.join(cfg, "efforts.json")).put(nm, path=L.path)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
SAMPLES = os.path.join(A.BASE_DIR, "test_samples")
DOC = os.path.join(SAMPLES, "Kestrel_Technical_Volume.docx")


def pump(n=3):
    for _ in range(n):
        app.processEvents(); time.sleep(0.01)


def scan(tw, paths):
    tw.page.scan(paths)
    while tw.page.worker is not None and tw.page.worker.isRunning():
        app.processEvents()
    pump()


def states(results):
    out = {}
    for t, d in results.items():
        if not str(t).startswith("["):
            out.setdefault(AG.state_of(d), []).append(t)
    return out


msgs, toasts = [], []
_status, _toast = w.status, w.toast
w.status = lambda m, *a, **k: (msgs.append(m), _status(m, *a, **k))[1]
w.toast = lambda m, *a, **k: (toasts.append(m), _toast(m, *a, **k))[1]

# ---- the Finder's bar
tw = w.open_tool("acronyms"); pump()
said = []
tw.host.status = lambda m: said.append(m)
from skqt import efforttag as ET
labels = [b.text() for b in (tw.b_export, tw.b_first)]
tag = tw.effort_tag
check("EF1: the Finder's tab row says Not in an effort, with Add to an effort at its far right", tag.said.text() == "Not in an effort or program"
      and tag.add.text() == "Add to an effort or program" and tw.tabs.cornerWidget(Qt.TopRightCorner) is tag, (tag.said.text(), tag.add.text()))
check("EF1: Add to an effort lists the efforts on this PC, then New effort... and New program...", ET.names(tw)[-2:] == ["New effort...", "New program..."] and "Kestrel" in ET.names(tw), ET.names(tw))
check("EF1: the button Save to an effort... is gone (Send the list to an effort went before it)", not hasattr(tw, "b_move")
      and "Save to an effort..." not in labels and not hasattr(tw, "b_send") and not hasattr(tw, "send_to_effort") and "Send the list to an effort..." not in labels, labels)
check("the Job list names a job that read nothing as New job", tw.pick.currentText() == "New job", tw.pick.currentText())
check("nothing to move before a scan", tw.move_to_effort({"into": "Kestrel"}) is None and "scan files first" in said[-1], said[-1:])

# ---- work in the Finder: two in the list, one Not a term, one for author review, the rest to decide
scan(tw, [DOC])
s = tw.page.session
todo = sorted(t for t in states(s.results).get("decide", []))
check("the scan found terms to decide", len(todo) >= 6, len(todo))
IN1, IN2, NOT, LATER, OURS = todo[0], todo[1], todo[2], todo[3], todo[4]
s.add([IN1], "the first meaning"); s.add([IN2], "the second meaning"); s.set_status([NOT], "Not a term")
LT.mark(s, [LATER], "author", "ask the lead")
s.add([OURS], "the Finder's meaning")
s.flush(); s.save_now()
before = states(s.results)
n_found = len([t for t in s.results if not str(t).startswith("[")])
places = {t: list(s.results[t].get("locations") or []) for t in (IN1, LATER)}
# Kestrel has already decided one of the terms, with another meaning
K = E.EffortList(w.efforts.get("Kestrel")["path"], "Kestrel").load()
K.add_or_update(OURS, Definition="Kestrel's own meaning", Status="In the list"); K.pending = True; K.save()
h = AC.holds(tw.host.ws.root, tw.host.effort_path)
check("what the list holds is counted from its saved files", h["documents"] == 1 and h["listed"] == 3 and h["not"] == 1 and h["later"] == 1
      and h["decide"] == len(before["decide"]) - 1, h)

# ---- the window
d = TE.MoveDialog(tw, w, w.efforts, h); d.show(); pump()
opts = [d.to.itemText(i) for i in range(d.to.count())]
check("Move to offers A new effort first, then each effort by name", opts == ["A new effort", "A new program", "Kestrel", "Osprey"], opts)
check("a new effort asks its name and Saved in, empty and never guessed, and Move waits",
      d.name.isVisibleTo(d) and d.saved.isVisibleTo(d) and d.saved.folder() == "" and not d.go.isEnabled())
check("it asks what the document is, in Documents' words, and its name (decision 114)",
      [d.kind.itemText(i) for i in range(d.kind.count())] == ["Customer document", "Reference", "One of our drafts"]
      and d.kind_label.text() == "What it is" and d.doc.isVisibleTo(d) and d.doc.text() == "Kestrel Technical Volume", d.doc.text())
check("it says what goes (QF1: the job by its first file)", "Kestrel_Technical_Volume: 1 document, 4 decisions" in d.what.text() and "still to decide" in d.what.text()
      and "1 for later" in d.what.text() and "the acronym scan is not run again" in d.what.text(), d.what.text())
d.pick("Kestrel"); pump()
check("an effort picked: the name and Saved in are not asked, and Save is ready", not d.name.isVisibleTo(d) and not d.saved.isVisibleTo(d)
      and d.go.isEnabled() and "goes into Kestrel" in d.what.text() and d.answer()["into"] == "Kestrel")
try:
    d.grab().save(os.path.join(os.environ.get("SK_SHOTS", tmp), "4950_move_window.png"))
    tw.grab().save(os.path.join(os.environ.get("SK_SHOTS", tmp), "4950_finder.png"))
except Exception:  # noqa: BLE001
    pass
d.reject()

# ---- the move, into an effort that exists
finder_root = tw.host.ws.root
asked = []
ET.pick(tw, "Kestrel", run=False, seen=asked)
check("EF1: picking an effort opens the same question with that effort chosen", asked and asked[0].target() == "Kestrel" and not asked[0].is_new(), asked)
ET.pick(tw, "New effort...", run=False, seen=asked)
check("EF1: New effort... opens it on a new effort", len(asked) == 2 and asked[1].is_new())
got = ET.pick(tw, "Kestrel", answer={"what": "customer", "doc_name": "Kestrel Technical Volume"}); pump(8)
check("the move returns the effort and the main window opens it on Acronyms", got == "Kestrel" and w.effort_name == "Kestrel"
      and w.stack.currentWidget() is w.acronym_page, (got, w.effort_name, msgs[-3:], said[-3:]))
ap = w.acronym_page
es = ap.session
check("EF1: inside the effort, the tab row reads In: Kestrel", w.effort_tag.text() == "In: Kestrel" and not w.effort_tag.isHidden(), w.effort_tag.text())
lib = DV.Library(w.ws.p("documents")).load()
check("the document is in the effort's Documents, under its name, as a Customer document", len(lib.all) == 1
      and lib.all[0]["name"] == "Kestrel Technical Volume" and lib.all[0].get("category") == "customer" and lib.role_of(lib.all[0]) == "matrix",
      [(x["name"], x.get("category")) for x in lib.all])
vfile = lib.path_of(lib.latest(lib.all[0]))
check("... as a file in the effort, not where it was scanned from", os.path.isfile(vfile) and os.path.normcase(vfile) != os.path.normcase(DOC), vfile)
got_found = len([t for t in es.results if not str(t).startswith("[")]) if es is not None else 0
check("every find is on the effort's Acronyms page, with no second scan", es is not None and got_found == n_found and ap.worker is None,
      (got_found, n_found))
check("... with its places", all(es.results[t].get("locations") == places[t] for t in places), {t: es.results[t].get("locations") for t in places})
check("no empty state: the page shows the terms", ap.empty.isHidden() and len(ap.terms) > 0, len(getattr(ap, "terms", [])))
check("the page finds the document where the effort keeps it", os.path.normcase(ap.path_of(os.path.basename(DOC))) == os.path.normcase(vfile),
      ap.path_of(os.path.basename(DOC)))
T = es.effort
check("the decisions are in the effort's list: In the list with their meanings, and Not a term",
      T.rows[IN1]["Status"] == "In the list" and T.rows[IN1]["Definition"] == "the first meaning" and T.rows[IN2]["Definition"] == "the second meaning"
      and T.rows[NOT]["Status"] == "Not a term", {t: (T.rows.get(t) or {}).get("Status") for t in (IN1, IN2, NOT)})
check("a term the effort had already decided keeps the effort's meaning; the Finder's is under Other definitions, to review",
      T.rows[OURS]["Definition"] == "Kestrel's own meaning" and "the Finder's meaning" in (T.rows[OURS].get("Other definitions") or ""), T.rows[OURS])
after = states(es.results)
check("an undecided find stays to decide (D19): none is put in the list by the move", sorted(after.get("decide", [])) == sorted(before["decide"])
      and not any(t in T.rows for t in before["decide"]), (len(after.get("decide", [])), len(before["decide"])))
check("the Later mark came with its reason and note", LT.reason_of(es, LATER) == "author" and LT.marks(es)[LATER]["note"] == "ask the lead", LT.marks(es))
check("the notice says what moved, in one short line", toasts and toasts[-1].startswith("Kestrel_Technical_Volume saved to Kestrel: 1 document, 4 decisions")
      and len(toasts[-1]) < 110, toasts[-1:])
check("the status line says what stayed the effort's own", any("had another meaning in Kestrel: its own kept, 1 to review" in m for m in msgs[-4:]), msgs[-4:])
bk = sorted(os.listdir(w.ws.p("backups")))
check("a copy of the effort from before and of the Finder's list are in the effort's backups",
      any(b.startswith("Kestrel before an Acronym Finder list moved in") for b in bk) and any(b.startswith("Acronym Finder list before it moved into Kestrel") for b in bk), bk)
check("the Finder's list starts empty, and its window is closed", not os.path.exists(os.path.join(finder_root, "session.json"))
      and not os.path.exists(os.path.join(finder_root, "Acronym_Finder_List.xlsx")) and not tw.isVisible())
import effortrec as RR
rec = RR.Record(w.ws.root)
check("the effort's record says what moved in and lists the term to review", any("Moved in from the Acronym Finder (First list)" in x.get("text", "") for x in rec.data["timeline"])
      and any(r.get("item") == OURS for r in rec.data.get("merge_review", [])), list(rec.data)[:12])
words = set(CD.from_effort(T))
listed = {t for t, r in T.rows.items() if r.get("Status") == "In the list"}
check("the Word dictionary made from the effort's list holds its terms, no more and no fewer (G7)", listed and {CD.clean_word(t) for t in listed} - {""} == words
      and NOT not in words and LATER not in words, (len(listed), len(words)))
try:
    w.grab().save(os.path.join(os.environ.get("SK_SHOTS", tmp), "4950_effort_acronyms.png"))
except Exception:  # noqa: BLE001
    pass

# ---- the same document a second time: used, not copied; nothing added twice
tw2 = w.open_tool("acronyms"); pump()
said2 = []
tw2.host.status = lambda m: said2.append(m)
check("the Finder opens again on an empty list", tw2 is not tw and not list_rows(tw2.page.session) and tw2.pick.currentText() == "New job")
scan(tw2, [DOC])
s2 = tw2.page.session
s2.add([IN1], "the first meaning"); s2.flush(); s2.save_now()
rows_before = len(E.EffortList(w.efforts.get("Kestrel")["path"], "Kestrel").load().rows)
got2 = tw2.move_to_effort({"into": "Kestrel", "what": "customer"}); pump(8)
lib = DV.Library(w.ws.p("documents")).load()
es2 = w.acronym_page.session
check("moved again: the document the effort already has is used, with no second copy", got2 == "Kestrel" and len(lib.all) == 1
      and len(lib.all[0]["versions"]) == 1 and any("already had that document: no second copy" in m for m in msgs[-4:]), (len(lib.all), msgs[-4:]))
check("... and no term, find or place is added twice", len(es2.effort.rows) == rows_before
      and len([t for t in es2.results if not str(t).startswith("[")]) == n_found and es2.results[IN1].get("locations") == places[IN1],
      (len(es2.effort.rows), rows_before))

# ---- into a new effort
tw3 = w.open_tool("acronyms"); pump()
said3 = []
tw3.host.status = lambda m: said3.append(m)
tw3.open_list(AL.create(tw3.host.root, "Heron scan")); pump()
check("a job that read nothing yet says its own folder name", tw3.pick.currentText() == "Heron scan", tw3.pick.currentText())
scan(tw3, [DOC])
s3 = tw3.page.session
s3.add([IN1], "the first meaning"); s3.flush(); s3.save_now()
named_root = tw3.host.ws.root
where = os.path.join(tmp, "My efforts"); os.makedirs(where)
check("a new effort needs a folder: nothing moves without one", tw3.move_to_effort({"name": "Heron", "folder": "", "what": "ours"}) is None
      and "Choose where it is saved." in said3[-1] and os.path.isdir(named_root), said3[-1:])
got3 = tw3.move_to_effort({"name": "Heron", "folder": where, "what": "ours", "volume": "*whole"}); pump(8)   # 4.193.0 (DV2): through Add documents
hp = (w.efforts.get("Heron") or {}).get("path", "")
check("a new effort is made where the person chose, and opens on Acronyms with the work", got3 == "Heron" and w.effort_name == "Heron"
      and os.path.normcase(hp).startswith(os.path.normcase(where)) and w.stack.currentWidget() is w.acronym_page
      and IN1 in w.acronym_page.session.effort.rows and len(w.acronym_page.terms) > 0, (got3, hp, said3[-2:]))
lib3 = DV.Library(w.ws.p("documents")).load()
check("One of our drafts goes to Our Documents as a Reference", len(lib3.all) == 1 and lib3.all[0].get("category") == "ours"
      and lib3.role_of(lib3.all[0]) == "reference", [(x["name"], x.get("category")) for x in lib3.all])
check("the named list is gone from the Finder, with a copy kept", not os.path.isdir(named_root) and "Heron scan" not in AL.names(os.path.join(cfg, "acronym_tool"))
      and any(b.startswith("Acronym Finder list before it moved into Heron") for b in os.listdir(w.ws.p("backups"))))
# 4.168.2 (DM1; Nicholas 2026-12-09 13:21 MT: "I need to be able to track a new draft against what I did"): saved as one
# of our drafts, the job's finds are that draft's first check, so the next draft's check is compared with it
import acrchecks as AK
stem = "The whole response"                          # 4.193.0 (DV2): the draft goes by its volume (it was its file's name)
h3 = AK.history(w.ws, stem)
check("DM1: a job saved as one of our drafts is that draft's first check in the effort", len(h3) == 1 and IN1 in (h3[0].get("terms") or {})
      and h3[0].get("file") == os.path.basename(DOC), (stem, [sorted((x.get("terms") or {}))[:4] for x in h3]))
check("... a job saved as a customer document keeps no draft check", AK._load(__import__("workspace").Workspace(
      __import__("workspace").data_dir_for(w.efforts.get("Kestrel")["path"]), "Kestrel")).get("volumes") == {})
import skqt.acrtoeffort as _TE
check("... the draft is named as Check the drafts names it, and only Word files are drafts",
      list(_TE._first_checks(type("S", (), {"scanned_paths": {"a.pdf": "a.pdf"}, "results": {}})())) == [])

# ---- the rules alone
check("a place follows its file's new name", AC._rename("a.pdf (p. 2)", {"a.pdf": "a_2026.pdf"}) == "a_2026.pdf (p. 2)" and AC._rename("b.pdf (p. 1)", {"a.pdf": "c.pdf"}) == "b.pdf (p. 1)")
ours = {"X": {"locations": ["a (1)"], "count": 1, "selected_definition": "ours"}}
n = AC.lay_finds(ours, {"X": {"locations": ["a (1)", "a (2)"], "selected_definition": "theirs"}, "Y": {"locations": ["a (3)"]}}, {})
check("finds laid in: ours keeps its choice and gains the places it lacks; a new term is added", n == {"added": 1, "joined": 1}
      and ours["X"]["locations"] == ["a (1)", "a (2)"] and ours["X"]["selected_definition"] == "ours" and ours["X"]["count"] == 2 and "Y" in ours, ours)
w.close()
print(f"QT ACR MOVE 4950 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
