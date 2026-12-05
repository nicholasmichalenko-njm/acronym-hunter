"""4.114.0 offscreen (Nicholas 2026-12-05): a document is made a deliverable from Documents (right-click and More:
Make it a deliverable..., asking what happens to it and which deliverable); Acronyms is a left-hand menu item again
(Head start and Our drafts, the words of claude/stationkeeper-acronyms-direction.md), and Drafts opens on Status;
Shred's menu shows its groups apart from their options (a band for the group's name, the options set in under it).
Fictional (Heron)."""
# 4.121.0 (AC1): checks rewritten for The list as Acronyms' own tab, at Nicholas's word of 2026-12-05 on a card, "Rewrite them (Recommended)".
import os, shutil, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
import deliverables as DL, delivdoor as DD, docintake as DI, docversions as DV, effort as E, effortrec as RR, workspace as W
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme, docstatus as DS, makedeliv as MK, shredmenu as SM, usedfor as UF
import skqt.mainwin as MW
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


tmp = tempfile.mkdtemp()
cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
ED = os.path.join(tmp, "Heron"); CD = os.path.join(ED, "Customer documents"); os.makedirs(CD)
LIST = os.path.join(ED, "Heron_Effort_List.xlsx"); L = E.EffortList(LIST, "Heron"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Heron", path=LIST, customer_dir=CD)
ws = W.Workspace(W.data_dir_for(LIST), "Heron")
SAMP = os.path.join(A.BASE_DIR, "test_samples", "rfp_walk")
P1 = os.path.join(CD, "Heron Pricing Form.pdf"); shutil.copy2(os.path.join(SAMP, "SOW.pdf"), P1)
P2 = os.path.join(CD, "Heron Past Performance.pdf"); shutil.copy2(os.path.join(SAMP, "Section_L_print.pdf"), P2)
lib0 = DV.Library(ws.p("documents")).load()
lib0.add(P1, DI.read(P1), doc_name="Pricing Form", role="reference", initial="PF", dtype="Other")
lib0.add(P2, DI.read(P2), doc_name="Past Performance Questionnaire", role="reference", initial="PP", dtype="Other")
rec0 = RR.Record(ws.root)
d_price = DL.add(rec0, "Pricing Form", kind="Form"); DL.get(rec0, d_price)["shred_kind"] = "form"; rec0.save()
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show(); app.processEvents()
w.open_effort("Heron"); app.processEvents()

# 1. Documents: Make it a deliverable
w.go("library"); app.processEvents()
lp = w.library_page
lib = DV.Library(ws.p("documents")).load()
dpf, dpp = lib.doc_of_file("Heron Pricing Form.pdf"), lib.doc_of_file("Heron Past Performance.pdf")
lp.selected_ids = lambda: [dpf["id"]]
m = DS.row_menu(lp, run=False)
words = [a.text() for a in m.actions() if a.text()]
check("the right-click menu says Make it a deliverable..., right after Open", words[:2] == ["Open", "Make it a deliverable..."], words)
check("the Documents bar's More has it too", "Make the selected a deliverable..." in [a.text() for a in lp.bar.more_menu.actions()]
)
dlg = MK.ask(lp, dpf, run=False)
kinds = [dlg.kind.itemData(i) for i in range(dlg.kind.count())]
check("the window asks what happens to it: fill in, hand in, redline", kinds == ["fill", "submit", "redline"], kinds)
dlg.kind.setCurrentIndex(0); app.processEvents()
check("... and which deliverable: the matching one suggested, a new one last", dlg.which.currentData() == d_price
      and dlg.which.currentText().endswith("(suggested)") and dlg.which.itemData(dlg.which.count() - 1) == DD.NEW,
      [dlg.which.itemText(i) for i in range(dlg.which.count())])
dlg.kind.setCurrentIndex(1); app.processEvents()
check("another kind lists only its own (no Form for File to submit)", d_price not in [dlg.which.itemData(i) for i in range(dlg.which.count())])
n = MK.make(lp, [dpf["id"]], mark="fill", deliverable=d_price)
lib = DV.Library(ws.p("documents")).load(); rec = RR.Record(ws.root)
check("made: Form to fill in, attached to Pricing Form, no second deliverable", n == 1 and lib.returns_of(lib.doc(dpf["id"])) == ["fill"]
      and DL.get(rec, d_price)["doc_id"] == dpf["id"] and len(DL.items(rec)) == 1, [(x["name"], x.get("doc_id")) for x in DL.items(rec)])
check("made again with the same mark: nothing changes, nothing is taken off", MK.make(lp, [dpf["id"]], mark="fill", deliverable=d_price) == 0
      and DV.Library(ws.p("documents")).load().returns_of(lib.doc(dpf["id"])) == ["fill"])
n = MK.make(lp, [dpp["id"]], mark="submit", deliverable=DD.NEW)
lib = DV.Library(ws.p("documents")).load(); rec = RR.Record(ws.root)
check("a new deliverable when none fits", n == 1 and lib.returns_of(lib.doc(dpp["id"])) == ["submit"] and len(DL.items(rec)) == 2,
      [(x["name"], x.get("our_doc")) for x in DL.items(rec)])
lp.selected_ids = lambda: [dpf["id"], dpp["id"]]
check("several selected: Make these 2 deliverables...", "Make these 2 deliverables..." in [a.text() for a in DS.row_menu(lp, run=False).actions()])

# 2. Acronyms in the left-hand menu
items = [t for _g, its in MW.RAIL for _k, t in its]
check("Acronyms is a left-hand menu item, after Drafts", "Acronyms" in items and items.index("Acronyms") == items.index("Drafts") + 1, items)
check("its tabs: Head start (the customer's documents), Our drafts, and The list last", MW.TABS["acronyms"][:2] == [("acronyms", "Head start"), ("draftacr", "Our drafts")]
      and MW.TABS["acronyms"][-1] == ("acrlist", "The list"))
check("Drafts no longer holds them", not {"acronyms", "draftacr"} & {k for k, _t in MW.TABS["drafts"]}, MW.TABS["drafts"])
w.step_btns["acronyms"].click(); app.processEvents()
check("the item opens Head start, lit, titled Acronyms, Abbreviations and Units", w.stack.currentWidget() is w.acronym_page
      and w.step_btns["acronyms"].isChecked() and w._tab_keys[:2] == ["acronyms", "draftacr"] and w._tab_keys[-1] == "acrlist"
      and w.page_title.text() == "Acronyms, Abbreviations and Units", (w._tab_keys, w.page_title.text()))
w.page_tabs.setCurrentIndex(1); app.processEvents()
check("Our drafts opens each volume's draft against the list, the same item lit", w.stack.currentWidget() is w.draftacr_page
      and w.step_btns["acronyms"].isChecked() and not w.step_btns["drafts"].isChecked())
w.go("acrlist"); app.processEvents()
check("the whole list opens as Acronyms > The list", w.stack.currentWidget() is w.acrlist_page and w.step_btns["acronyms"].isChecked())
w.step_btns["drafts"].click(); app.processEvents()
check("Drafts opens on Status", w.stack.currentWidget() is w.drafts_page and w._tab_keys[0] == "drafts", w._tab_keys)

# 3. Shred's menu: groups apart from their options
w.go("assign"); app.processEvents()
pg = w.assign_page
SM.on(pg); app.processEvents()
f = SM.refresh(pg); app.processEvents()
check("every open group has a body holding its options", f is not None and set(f.bodies) == {g for g, _n, _o in SM.groups()}
      and all(f.rows[k].parentWidget() is f.bodies[g] for g, _n, opts in SM.groups() for k, _w, _t in opts),
      sorted(getattr(f, "bodies", {})))
g = f.groups["requirements"]
check("a group's name is a band of its own: bold, its own background, a rule above", g.objectName() == "shredGroup"
      and "font-weight:700" in g.styleSheet() and "background" in g.styleSheet() and "border-top" in g.styleSheet(), g.styleSheet())
b = f.bodies["requirements"]
check("its options sit in from it, with a line down their left", b.layout().contentsMargins().left() == SM.INDENT
      and "border-left" in b.styleSheet() and f.options["instruction"].mapTo(f, f.options["instruction"].rect().topLeft()).x() > g.mapTo(f, g.rect().topLeft()).x() + 8)
SM.fold(pg, "requirements"); app.processEvents()
f = pg.sel_bar
check("a folded group shows its name and no body", "requirements" in f.groups and "requirements" not in f.bodies and "instruction" not in f.options)
SM.fold(pg, "requirements"); app.processEvents()
w.close()
print(f"QT MENUS 41140 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
