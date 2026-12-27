"""4.94.0 offscreen: Quick tools work into an effort, second step: Move to an effort... into an effort that already
exists, with Shred's marks and the matrix carried (open item 52 h). The window offers A new effort and each effort by
name; picked, the name and Saved in are not asked. The document, every piece with its type, a customer heading, an idea
card and a deliverable marked in Shred land in the effort, their piece numbers rewritten where the effort's own pieces
had them. The same document a second time is used, not copied: a piece the effort has already marked keeps its mark and
a piece it has not takes the quick work's. An effort with no matrix yet gets one. Copies from before are in the
effort's backups. Fictional (Kestrel, Heron)."""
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
import docversions as DV, effort as E, effortfolders as EF, effortrec as RR, pdfmini
import custstruct as CS, deliverables as DL, delivmark as DM, ideas as ID, quickcarry as QC, quickhomes as QH, shredtypes as ST
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
SOW = os.path.join(tmp, "Kestrel_SOW-Rev_2.pdf")
pdfmini.write(SOW, [["The contractor shall deliver a monthly status report.", "The contractor shall maintain the ground station.",
                     "The Government intends to award a single contract."]], size=9)
ANNEX = os.path.join(tmp, "Kestrel_SOW_Annex.pdf")                     # its pieces get the same numbers as the SOW's
pdfmini.write(ANNEX, [["The contractor shall submit a signed pricing form with the proposal.", "The contractor shall staff the antenna site.",
                       "Site visits are held each quarter."]], size=9)
HSOW = os.path.join(tmp, "Heron_SOW.pdf")
pdfmini.write(HSOW, [["The contractor shall test the Heron antenna.", "The contractor shall report each test."]], size=9)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()


def pump(n=3):
    for _ in range(n):
        app.processEvents(); time.sleep(0.01)


def wait(cond, secs=90):
    t = time.time()
    while not cond() and time.time() - t < secs:
        app.processEvents(); time.sleep(0.02)
    return cond()


msgs, toasts = [], []
_status, _toast = w.status, w.toast
w.status = lambda m, *a, **k: (msgs.append(m), _status(m, *a, **k))[1]
w.toast = lambda m, *a, **k: (toasts.append(m), _toast(m, *a, **k))[1]
from skqt import quickview as QV, shredpick as SP
tp = w.tools_page
done = lambda x: bool(ST._keys(x.get(ST.FIELD)) or x.get("decision"))      # noqa: E731
piece = lambda words: next((x for x in w.review.M.items if words in (x.get("text") or "")), None)      # noqa: E731


def quick(path, n):
    """Drop a file on Quick tools with nothing open: a home, extracted for the shred."""
    if w.ws is not None:
        w.close_effort(); pump()
    w.go("tools"); pump()
    tp.files_in([path], use="shred", choices={})
    wait(lambda: w.ws is not None and QH.is_quick(w.efforts, w.effort_name) and w.stack.currentWidget() is w.assign_page, 120)
    ents = SP.pending(w)
    SP.extract(w.assign_page, ents[0][1]) if ents else None
    wait(lambda: w.review is not None and len(w.review.M.items) >= n, 120)
    return w.effort_name


def set_type(words, key="requirement"):
    it = piece(words)
    w.go("assign"); pump()
    w.stepper.see("shredlist"); pump()
    lp = w.shredlist_page
    lp.select_ids([it["id"]]); pump()
    lp.set_type(key); pump()
    return it["id"]


# ---- the effort: Kestrel, made from quick work the 4.93.0 way, with one piece typed
SAVED = os.path.join(tmp, "Proposals"); os.makedirs(SAVED)
h1 = quick(SOW, 3)
set_type("monthly status report")
w.save_now(); pump()
check("Kestrel is made from quick work (4.93.0)", QV.ask_move(w, h1, ("Kestrel", SAVED)) == "Kestrel" and wait(lambda: w.effort_name == "Kestrel", 60))
wait(lambda: w.review is not None and len(w.review.M.items) >= 3, 30)
k_ids = {x["id"] for x in w.review.M.items}

# ---- new quick work: another document, marked four ways
h2 = quick(ANNEX, 3)
check("the annex is kept as quick work, and its pieces have the numbers Kestrel's pieces have", QH.is_quick(w.efforts, h2)
      and bool(k_ids & {x["id"] for x in w.review.M.items}), (sorted(k_ids), sorted(x["id"] for x in w.review.M.items)))
set_type("staff the antenna site")
M = w.review.M
a_form, a_staff, a_site = piece("pricing form"), piece("antenna site"), piece("Site visits")
CS.mark(M, a_staff, "3.1", "Staffing", 2)
ID.store(M).append({"id": "i1", "title": "Site", "note": "", "tag": "Requirement", "on": "2026-12-01", "src": a_site["id"], "file": a_site["file"]})
rec = RR.Record(w.ws.root)
DM.mark(rec, a_form, "form", "Pricing form")
w.save_now(); pump()
old = {"form": a_form["id"], "staff": a_staff["id"], "site": a_site["id"]}

# ---- the window
d = QV.MoveDialog(w, h2, QH.holds_text(*QV.counts(w)))
check("Move to an effort offers A new effort first, then Kestrel", [d.to.itemText(i) for i in range(d.to.count())] == ["A new effort", "Kestrel"]
      and not d.to.isHidden(), [d.to.itemText(i) for i in range(d.to.count())])
d.show(); pump()
check("... a new effort still asks its name and Saved in, and waits for a folder", d.target() == "" and d.name.isVisibleTo(d)
      and d.saved.isVisibleTo(d) and not d.go.isEnabled())
check("... Kestrel picked: the name and Saved in are not asked, and Move is ready", d.pick("Kestrel") and not d.name.isVisibleTo(d)
      and not d.saved.isVisibleTo(d) and not d.name_label.isVisibleTo(d) and d.go.isEnabled() and not d.reason.isVisibleTo(d))
check("... it says what moves, where, and whose mark stays", "moves into Kestrel" in d.what.text() and "nothing is read again" in d.what.text()
      and "keeps its mark" in d.what.text() and "1 document" in d.what.text(), d.what.text())
d.close()
h2_folder = os.path.dirname((w.efforts.get(h2) or {}).get("path", ""))

# ---- the move
toasts.clear()
got = QV.ask_move(w, h2, {"into": "Kestrel"})
check("Move: the window is in Kestrel, on Shred", got == "Kestrel" and wait(lambda: w.effort_name == "Kestrel", 60)
      and w.stack.currentWidget() is w.assign_page, (got, w.effort_name, msgs[-3:]))
wait(lambda: w.review is not None and len(w.review.M.items) >= 6, 30)
M = w.review.M
ids = [x["id"] for x in M.items]
check("... Kestrel holds both documents' pieces, each with a number of its own", len(M.items) == 6 and len(set(ids)) == 6, ids)
check("... Kestrel's own typed piece is as it was", done(piece("monthly status report")) and piece("monthly status report")["id"] in k_ids)
staff, form, site = piece("antenna site"), piece("pricing form"), piece("Site visits")
check("... the type set in the quick work came with its piece, nothing read again", staff is not None and done(staff), staff and staff.get(ST.FIELD))
check("... the pieces whose numbers Kestrel had taken have new ones", staff["id"] not in k_ids and form["id"] not in k_ids and site["id"] not in k_ids
      and (staff["id"] != old["staff"] or form["id"] != old["form"] or site["id"] != old["site"]), (old, staff["id"], form["id"], site["id"]))
check("... the customer heading follows its piece", CS.is_head(M, staff) and CS.heads(M)[staff["id"]].get("num") == "3.1", CS.heads(M))
card = next((c for c in ID.store(M) if c.get("src") == site["id"]), None)
check("... the idea card follows its piece", card is not None and card.get("file") == os.path.basename(ANNEX), ID.store(M))
rec = RR.Record(w.ws.root)
dl = DM.of_piece(rec, form)
check("... the deliverable marked in Shred is on Kestrel's list, on its piece", dl is not None and dl.get("name") == "Pricing form"
      and dl.get("shred_kind") == "form", [x.get("name") for x in DL.items(rec)])
lib = DV.Library(w.ws.p("documents")).load()
check("... both documents are in Kestrel's Documents, the annex's file in Kestrel's own folder", len(lib.all) == 2 and all(
    os.path.normcase(lib.path_of(x["versions"][-1])).startswith(os.path.normcase(SAVED) + os.sep) for x in lib.all), [lib.path_of(x["versions"][-1]) for x in lib.all])
check("... the home is gone: from the registry, Recent work and its folder", w.efforts.get(h2) is None and QH.names(w.efforts) == [] and not os.path.exists(h2_folder))
bk = os.listdir(os.path.join(w.ws.root, "backups"))
check("... a copy of Kestrel from before and a copy of the home are in Kestrel's backups", any(f.startswith("Kestrel before Quick work moved in") for f in bk)
      and any(f.startswith("Quick work before it moved into Kestrel") for f in bk), bk)
check("... the notice says what moved", toasts and toasts[-1].startswith(f"{h2} moved into Kestrel: 1 document") and "already had" not in toasts[-1], toasts[-1:])
check("... the line across the page is gone", not w.unfiled_strip.isVisibleTo(w))
check("... Shred is open on the document that moved, and its list names it", w.assign_page.file == os.path.basename(ANNEX)
      and w.assign_page.files.currentText() == os.path.basename(ANNEX), (w.assign_page.file, w.assign_page.files.currentText()))

# ---- the same document again: used, not copied; the effort's mark stays, an unmarked piece takes the quick work's
h3 = quick(SOW, 3)
set_type("monthly status report", "instruction")
set_type("maintain the ground station")
w.save_now(); pump()
toasts.clear()
got = QV.ask_move(w, h3, {"into": "Kestrel"})
wait(lambda: w.effort_name == "Kestrel" and w.review is not None and len(w.review.M.items) >= 6, 60)
M = w.review.M
lib = DV.Library(w.ws.p("documents")).load()
check("the same document moved in again: no second copy, no second set of pieces", got == "Kestrel" and len(lib.all) == 2
      and sum(len(x["versions"]) for x in lib.all) == 2 and len(M.items) == 6, (len(lib.all), len(M.items)))
ms = piece("monthly status report")
check("... the piece Kestrel had marked keeps Kestrel's mark", "requirement" in ST._keys(ms.get(ST.FIELD)) and "instruction" not in ST._keys(ms.get(ST.FIELD)), ms.get(ST.FIELD))
check("... the piece Kestrel had not marked takes the quick work's", done(piece("maintain the ground station")))
check("... the status line says both, and the notice stays one short line", "Kestrel already had that document: no second copy." in msgs[-1]
      and "1 piece Kestrel had already marked kept its mark." in msgs[-1] and toasts
      and toasts[-1] == f"{h3} moved into Kestrel: 1 document, 2 of 3 pieces shredded.", (toasts[-1:], msgs[-1:]))

# ---- an effort with no matrix yet
w.close_effort(); pump()
hp = os.path.join(SAVED, "Heron", "Heron_Effort_List.xlsx"); os.makedirs(os.path.dirname(hp))
L = E.EffortList(hp, "Heron"); L.pending = True; L.save(); EF.create_all(hp)
w.efforts.put("Heron", path=hp, customer_dir=EF.folder(hp, "customer"), volumes_dir=EF.folder(hp, "volumes"), first_use="volume")
h4 = quick(HSOW, 2)
set_type("test the Heron antenna")
w.save_now(); pump()
got = QV.ask_move(w, h4, {"into": "Heron"})
ok = wait(lambda: w.effort_name == "Heron" and w.review is not None and len(w.review.M.items) >= 2, 60)
check("an effort with no matrix yet gets one, with the typed piece", got == "Heron" and ok and done(piece("test the Heron antenna"))
      and os.path.isfile(w.ws.get("compliance_path") or ""), (got, w.effort_name, msgs[-3:]))

# ---- refused, and the words
msgs.clear()
h5 = QH.make(w.efforts, A.DATA_DIR, [HSOW])
check("an effort that is not there is refused, and the home stays", QV.move_into(w, h5, "Nowhere") is None and QH.is_quick(w.efforts, h5), msgs[-2:])
check("the words of the notice", QC.moved_text("SOW Rev 2", "Kestrel", 2, {"kept": 3}, 1, "2 documents")
      == "SOW Rev 2 moved into Kestrel: 2 documents. Kestrel already had 2 of the documents: no second copy. "
         "3 pieces Kestrel had already marked kept their mark. 1 to review.", QC.moved_text("SOW Rev 2", "Kestrel", 2, {"kept": 3}, 1, "2 documents"))
check("laying in keeps ours and adds what we lack", QC.lay({"a": 1, "m": {"x": "ours"}, "l": [{"id": "1"}]}, {"a": 2, "b": 3, "m": {"x": "theirs", "y": 4}, "l": [{"id": "1"}, {"id": "2"}]}) == 3)
check("their numbers are rewritten as keys, as values and in a heading line's key",
      QC.remap({"SOW-01": {"before": "SOW-02"}, "@a.pdf|1:2-3": ["a.pdf"]}, {"SOW-01": "SOW-04", "SOW-02": "SOW-05"}, {"a.pdf": "b.pdf"})
      == {"SOW-04": {"before": "SOW-05"}, "@b.pdf|1:2-3": ["b.pdf"]})
w.close()
print(f"QT QUICK INTO 4940 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
