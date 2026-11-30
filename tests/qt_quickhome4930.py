"""4.93.0 offscreen: Quick tools work into an effort, first step (Nicholas 2026-11-30 00:36: no question first). On
Quick tools, Shred to setup asks nothing: with no effort open the work is kept under the file's own name (a home the
registry marks quick, in Stationkeeper Data\\Quick work), the line across the page reads "Kept in: <name>" with Move
to an effort..., and Quick tools lists it under Recent work. It is not an effort in any list. Move to an effort...
asks the effort's name and Saved in (never guessed; the home's own name can be kept), and the effort then holds the
document and every type set in Shred, with nothing read again; the home is gone and a copy of its folder is in the
effort's backups. With an effort open, Shred to setup goes into it, asking nothing. Fictional (Kestrel, Heron)."""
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
import docversions as DV, effort as E, workspace as W, pdfmini
import homes as HM, programs as PG, quickhomes as QH, effortsummary as ES, shredtypes as ST
from PySide6.QtCore import Qt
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
from skqt import toolshome as TH, quickview as QV
tp = w.tools_page
NAME = "Kestrel SOW Rev 2"

# ---- the question is not asked
w.go("tools"); pump()
d = TH.UseDialog(tp, [SOW], w)
row = next(i for i in range(d.list.count()) if d.list.item(i).data(Qt.UserRole) == "shred")
d.list.setCurrentRow(row); pump()
check("Shred to setup on Quick tools does not ask where", d.where.isHidden() and d.ok_btn.isEnabled() and d.home() is None)
lib_row = next(i for i in range(d.list.count()) if d.list.item(i).data(Qt.UserRole) == "library")
d.list.setCurrentRow(lib_row); pump()
check("... Add to Documents still asks where", not d.where.isHidden())
d.close()
check("nothing is listed under Recent work yet, and the card is hidden", tp.fill_quick() == [] and tp.qw_card.isHidden())

# ---- with no effort open: kept under the file's name
got = tp.files_in([SOW], use="shred", choices={})
landed = wait(lambda: w.effort_name == NAME and w.stack.currentWidget() is w.assign_page, 120)
check("the work is kept under the file's own name, opened, and the window goes on to Shred", got == "shred" and landed, (got, w.effort_name, msgs[-3:]))
info = w.efforts.get(NAME) or {}
check("... a home the registry marks quick, in Stationkeeper Data\\Quick work", QH.is_quick(w.efforts, NAME) and info.get("made")
      and os.path.normcase(info.get("path", "")).startswith(os.path.normcase(QH.quick_dir(A.DATA_DIR)) + os.sep), info)
check("... the status line said where it is kept", f"Kept in: {NAME}" in msgs, msgs[-4:])
lib = DV.Library(w.ws.p("documents")).load()
check("... the document is in its Documents, as the customer's", len(lib.all) == 1 and lib.all[0].get("category", "customer") == "customer")
st = w.unfiled_strip
check("the line across the page: Kept in: <name>, with Move to an effort... and nothing else",
      st.isVisibleTo(w) and f"Kept in: {NAME}" in st.text.text() and st.move.isVisibleTo(w) and st.move.text() == "Move to an effort..."
      and not st.mk.isVisibleTo(w) and not st.add.isVisibleTo(w), st.text.text())
check("it is not an effort in any list", NAME not in PG.effort_names(w.efforts) and NAME not in [r["name"] for r in ES.all_efforts(w.efforts)]
      and not any(c["key"] == (HM.HOME, NAME) for c in HM.choices(w.efforts, NAME)))
check("the menu's switcher says Quick work, not an effort yet", w.rail_effort.cap.text() == "Quick work", w.rail_effort.cap.text())
box = [w.effort_box.itemText(i) for i in range(w.effort_box.count())]
check("... the Working on box shows it only while it is open", NAME in box, box)

# ---- a type set in Shred
pg = w.assign_page
from skqt import shredpick as SP
ents = SP.pending(w)                      # tests extract by hand; the app does it by itself after the add
SP.extract(pg, ents[0][1]) if ents else None
check("the document is extracted for the shred", wait(lambda: w.review is not None and len(w.review.M.items) >= 2, 120))
M = w.review.M
it = next(x for x in M.items if "monthly status report" in (x.get("text") or ""))
w.go("assign"); pump()
w.stepper.see("shredlist"); pump()
lp = w.shredlist_page
lp.select_ids([it["id"]]); pump()
lp.set_type("requirement"); pump()
done = lambda x: bool(ST._keys(x.get(ST.FIELD)) or x.get("decision"))      # noqa: E731
check("a piece is given a type in the home, as in any effort", done(w.review.item(it["id"])), w.review.item(it["id"]).get(ST.FIELD))
w.save_now(); pump()

# ---- Quick tools lists it
w.go("tools"); pump()
rows = [tp.qw_list.item(i).text() for i in range(tp.qw_list.count())]
check("Quick tools lists it under Recent work, with what it holds", not tp.qw_card.isHidden() and len(rows) == 1 and rows[0].startswith(NAME)
      and "1 document" in rows[0] and "(working on)" in rows[0], rows)
eff = [tp.eff.item(i).text() for i in range(tp.eff.count())]
check("... and not under Your efforts", not any(NAME in x for x in eff), eff)

# ---- Move to an effort...
dlg = QV.MoveDialog(w, NAME, QH.holds_text(*QV.counts(w)))
check("Move to an effort: the name is the home's own, Saved in is empty and never guessed, Move waits for a folder",
      dlg.windowTitle() == "Move to an effort" and dlg.name.text() == NAME and dlg.saved.folder() == "" and not dlg.go.isEnabled()
      and dlg.reason.text() == "Choose where it is saved.", (dlg.name.text(), dlg.reason.text()))
check("... it says what moves", "1 document" in dlg.what.text() and "1 of" in dlg.what.text() and "nothing is read again" in dlg.what.text(), dlg.what.text())
SAVED = os.path.join(tmp, "Proposals"); os.makedirs(SAVED)
dlg.saved.choose(SAVED); pump()
check("... with a folder chosen, Move is ready", dlg.go.isEnabled() and dlg.values() == (NAME, os.path.normpath(SAVED)))
dlg.name.setText(""); pump()
check("... an empty name is refused in a sentence", not dlg.go.isEnabled() and dlg.reason.text() == "Give the effort a name.", dlg.reason.text())
dlg.close()
old_folder = os.path.dirname(info["path"])
msgs.clear()
check("a folder that is not there is refused, and the home stays", QV.move(w, NAME, "Kestrel", os.path.join(tmp, "nowhere")) is None
      and QH.is_quick(w.efforts, NAME) and "not there" in msgs[-1], msgs[-2:])
got = tp.move_quick(answer=("Kestrel", SAVED))
moved = wait(lambda: w.effort_name == "Kestrel", 120)
kinfo = w.efforts.get("Kestrel") or {}
check("Move: the home is the effort Kestrel, saved in the folder chosen", got == "Kestrel" and moved and not kinfo.get("quick")
      and os.path.normcase(kinfo.get("path", "")).startswith(os.path.normcase(SAVED) + os.sep) and os.path.isfile(kinfo.get("path", "")), kinfo)
check("... the home is gone from the registry and from Recent work", w.efforts.get(NAME) is None and QH.names(w.efforts) == []
      and "Kestrel" in PG.effort_names(w.efforts))
check("... its own folder is gone, and a copy is in the effort's backups", not os.path.exists(old_folder)
      and any(f.startswith("Quick work before it became") for f in os.listdir(os.path.join(w.ws.root, "backups"))),
      os.listdir(os.path.join(w.ws.root, "backups")) if os.path.isdir(os.path.join(w.ws.root, "backups")) else "no backups")
lib2 = DV.Library(w.ws.p("documents")).load()
p2 = lib2.path_of(lib2.all[0]["versions"][-1]) if lib2.all else ""
check("... the document moved with it, its file in the effort's own folder", len(lib2.all) == 1 and p2 and os.path.isfile(p2)
      and os.path.normcase(p2).startswith(os.path.normcase(SAVED) + os.sep), p2)
ok = wait(lambda: w.review is not None and len(w.review.M.items) >= 2, 20)
it2 = next((x for x in w.review.M.items if "monthly status report" in (x.get("text") or "")), None) if ok else None
check("... and the type set in Shred, with nothing read again", it2 is not None and done(it2), it2 and it2.get(ST.FIELD))
check("... the window is on Shred and the notice says what moved", w.stack.currentWidget() is w.assign_page and toasts
      and toasts[-1].startswith(f"{NAME} moved to Kestrel: 1 document"), toasts[-1:])
check("... the line across the page is gone", not w.unfiled_strip.isVisibleTo(w))
check("the words: an effort that keeps the home's name", QH.moved_text("Heron SOW", "Heron SOW", 1) == "Heron SOW is an effort now: 1 document.")

# ---- with an effort open: into it, nothing asked
SOW2 = os.path.join(tmp, "Heron_SOW.pdf")
pdfmini.write(SOW2, [["The contractor shall test the Heron antenna.", "The contractor shall report each test."]], size=9)
w.go("tools"); pump()
msgs.clear()
got = tp.files_in([SOW2], use="shred", choices={})
wait(lambda: w.stack.currentWidget() is w.assign_page, 120)
lib3 = DV.Library(w.ws.p("documents")).load()
check("with an effort open, Shred to setup goes into it and makes no home", got == "shred" and w.effort_name == "Kestrel" and len(lib3.all) == 2
      and QH.names(w.efforts) == [] and "Kept in: Kestrel" in msgs, (w.effort_name, len(lib3.all), msgs[-3:]))

# ---- a second file with the same name gets its own home
w.close_effort(); pump()
n2 = QH.make(w.efforts, A.DATA_DIR, [SOW])
n3 = QH.make(w.efforts, A.DATA_DIR, [SOW])
check("a name already taken gets a number", n2 == NAME and n3 == NAME + " 2", (n2, n3))
check("Recent work is newest first", set(QH.names(w.efforts)) == {n2, n3} and len(QH.names(w.efforts)) == 2)
check("Move refuses a name another effort has", QV.name_problem(w.efforts, n2, "Kestrel") != "" and QV.name_problem(w.efforts, n2, n2) == "")
w.close()
print(f"QT QUICK HOME 4930 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
