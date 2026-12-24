"""4.193.0 (step DV2 of claude/stationkeeper-documents-hub-direction.md, "A draft's volume: the three gaps left";
Nicholas's card answers V1 to V3 of 2026-12-14 22:50 to 22:51 MT and his "Proceed with DV2." of 2026-12-15 8:03 MT),
offscreen, on the fictional Kestrel effort. Draft of is asked in one way wherever a file becomes a draft:
  V3  Draft of starts by the structure: no structure or one volume, the whole response; several, Pick a volume, and Add
      waits. The whole response is saved as its own answer ("*whole"); a draft never asked still goes by its file.
  V2  ticking Draft on Documents asks Draft of (Cancel leaves it unticked); a draft's right-click has Draft of..., which
      moves its checks, flags, what was kept on Changes and the terms it sent back to the new name; a volume that has a
      draft already offers Make it a new version of that draft, or Cancel.
  V1  the Acronym Finder's add of one of our drafts goes through the effort's Add documents (acrcarry's ask); closed,
      nothing is added. Fictional content only."""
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
import acrcarry as AC, acrchecks as AK, acrflags as FL, compliance as C, docintake as DI, draftof as DO, draftrename as DR
import draftvols as DVL, effort as E, outline_ops as O, setupdoc as SD, workspace as W
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import adddocs as AD
from skqt import design as theme
from skqt import docstatus as DS
from skqt import draftofask as DOA
from skqt import typetags as TT
from skqt.mainwin import MainWindow

hangguard.arm("QT DRAFT OF 41930", 600)
checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "", flush=True)


import docx


def word(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    dd = docx.Document(); dd.add_paragraph(text); dd.save(path)
    return path


# ------------------------------------------------------------------ the rules alone
M2 = C.Matrix(os.path.join(tmp, "m2.xlsx"), "Kestrel"); M2.outline = []
V1, V2 = O.add_volume(M2, "Technical"), O.add_volume(M2, "Management")
SD.set_volumes(M2, "several", "", [V1, V2])
M1 = C.Matrix(os.path.join(tmp, "m1.xlsx"), "Kestrel"); M1.outline = []
O.add_volume(M1, "Technical"); SD.set_volumes(M1, "one", "Kestrel Proposal", [])
check("V3: no structure or one volume starts on the whole response; several start on nothing",
      DO.start(None) == DO.WHOLE and DO.start(M1) == DO.WHOLE and DO.start(M2) is None and DO.several(M2) and not DO.several(M1))
check("the whole response is its own answer, read as The whole response; never asked reads as nothing",
      DO.label(DO.WHOLE) == "The whole response" and DO.label("") == "" and DO.label(None) == "" and DO.label("Volume I Technical") == "Volume I Technical")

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


w.open_effort("Kestrel"); pump()
w.go("library"); pump()
pg = w.library_page; pg.refresh(); pump()
lib = pg.lib
STRUCT = [M2]
AD.host_M = lambda host: STRUCT[0]
DOA._M = lambda page: STRUCT[0]

# ------------------------------------------------------------------ V3: Add documents starts by the structure
P_T = word(os.path.join(tmp, "in", "Kestrel Technical draft.docx"), "The Kestrel Telemetry Vehicle (KTV) flies.")
P_M = word(os.path.join(tmp, "in", "Kestrel Management draft.docx"), "The Kestrel Ops Board (KOB) meets.")


def window(paths, several, vols=None):
    plan = DI.plan(lib, list(paths), DI.read, category="ours")
    return AD.AddDialog(pg, plan, lib, None, None, vols if vols is not None else DO.options(M2, lib), several, kind="draft")


dlg = window([P_T], True); dlg.show(); pump()
vol = dlg.rows[0]["vol"]
check("several volumes: a new draft's Draft of starts on Pick a volume, with the whole response, each volume and New volume...",
      vol.isVisibleTo(dlg) and [vol.itemText(i) for i in range(vol.count())] == [DO.PICK, "The Whole Response", "Volume I Technical",
                                                                              "Volume II Management", "New Volume..."], [vol.itemText(i) for i in range(vol.count())])
check("... and Add stays off until it is picked, saying why", not dlg.ok.isEnabled() and "Pick the volume" in dlg.ok.toolTip()
      and any("pick the volume" in p for p in dlg.problems()), dlg.problems())
vol.setCurrentIndex(vol.findData("Volume II Management")); pump()
check("... picked, Add is on", dlg.ok.isEnabled() and not dlg.problems(), dlg.problems())
plan = dlg.result_plan()
check("... and the volume is what the plan saves", plan[0].get("draft") and plan[0]["volume"] == "Volume II Management", plan[0].get("volume"))
dlg.close()
dlg = window([P_T], False, ["Kestrel Proposal"]); dlg.show(); pump()
vol = dlg.rows[0]["vol"]
check("one volume (or none): Draft of starts on the whole response and Add is on", vol.currentData() == DO.WHOLE and dlg.ok.isEnabled()
      and vol.itemText(0) == "The Whole Response")
check("... saved as the whole response's own answer, not as nothing", dlg.result_plan()[0]["volume"] == DO.WHOLE)
dlg.close()
check("Add documents on Documents reads the structure from the open effort's review (it read a missing host.M before)",
      AD.window.__code__.co_names.count("host_M") >= 1)

# ------------------------------------------------------------------ the drafts by name
lib.add(P_T, [{"x": "t"}], doc_name="Kestrel Technical draft", who="test", category="ours", save=False)
tech = lib.all[-1]; tech["draft"], tech["volume"] = True, DO.WHOLE
old_style = word(os.path.join(tmp, "in", "Kestrel Notes.docx"), "Notes.")
lib.add(old_style, [{"x": "n"}], doc_name="Kestrel Notes", who="test", category="ours", save=False)
notes = lib.all[-1]; notes["draft"] = True
lib.save()
names = {r.get("doc"): r["volume"] for r in DVL.drafts(w.ws, None)}
check("a draft of the whole response goes by The whole response; one never asked by its first file, as before",
      names.get(tech["id"]) == "The whole response" and names.get(notes["id"]) == "Kestrel Notes", names)
rows1 = DVL.drafts(w.ws, M1)
check("with one volume in the structure, the whole response's draft stands in that volume's row (no empty row beside it)",
      rows1[0].get("doc") == tech["id"] and not any(r["volume"] == "Kestrel Proposal" for r in rows1), [(r["volume"], r.get("doc")) for r in rows1])
rows2 = [r["volume"] for r in DVL.drafts(w.ws, M2)]
check("with several, each volume has its row and the whole response's draft is a row of its own",
      rows2[:2] == ["Volume I Technical", "Volume II Management"] and "The whole response" in rows2, rows2)

# ------------------------------------------------------------------ V2: the tick asks
P_X = word(os.path.join(tmp, "in", "Kestrel Cost draft.docx"), "The cost.")
lib.add(P_X, [{"x": "c"}], doc_name="Kestrel Cost draft", who="test", category="ours", save=False, when="2026-12-09T09:00")
cost = lib.all[-1]; lib.save()
pg.fill(); pump()
real_choose = DOA.choose
DOA.choose = lambda page, d, current=None, answer=None, run=True: None if answer is None else answer
check("ticking Draft and pressing Cancel in Draft of leaves it unticked", TT.set_type(pg, "draft", [cost["id"]]) == 0 and not lib.doc(cost["id"]).get("draft"))
DOA.choose = real_choose
n = TT.set_type(pg, "draft", [cost["id"]], volume="Volume I Technical")
cost = lib.doc(cost["id"])
check("ticking Draft asks Draft of and keeps the answer", n == 1 and cost.get("draft") and cost.get("volume") == "Volume I Technical", (n, cost.get("volume")))
dlg = DOA.DraftOf(pg, {"name": "Kestrel Cost draft"})
check("... the window offers what Add documents offers and starts where it starts (several: Pick a volume, OK off)",
      [dlg.box.itemText(i) for i in range(dlg.box.count())][:2] == [DO.PICK, "The whole response"] and "Volume II Management" in
      [dlg.box.itemText(i) for i in range(dlg.box.count())] and dlg.box.itemText(dlg.box.count() - 1) == "New volume..." and not dlg.ok.isEnabled())
dlg.close()
STRUCT[0] = M1
dlg = DOA.DraftOf(pg, {"name": "x"})
check("... with one volume it starts on the whole response, OK on", dlg.box.currentData() == DO.WHOLE and dlg.ok.isEnabled())
dlg.close()
STRUCT[0] = M2

# ------------------------------------------------------------------ V2: Draft of... changes it, and the work follows
pg.fill(); pump()
pg.table.clearSelection()
for r in range(pg.table.rowCount()):
    it = pg.table.item(r, 0)
    if it is not None and it.text() == "Kestrel Cost draft":
        pg.table.selectRow(r)
pump()
m = DS.row_menu(pg, None, False)
acts = [a.text() for a in m.actions()]
from skqt.docdetails import Details
_dt = Details(pg, lib.doc(cost["id"]))
check("a draft's Draft Of is in Details... (4.338.0)", "Details..." in acts and "Draft Of" in _dt.shown(), (acts, _dt.shown()))
_dt.deleteLater()
OLD = "Volume I Technical"
AK.add(w.ws, OLD, {"at": "2026-12-10T10:00:00", "file": "Kestrel Cost draft.docx", "terms": {"KCD": {}}}, doc=cost["id"], version=cost["versions"][0]["id"])
FL.add(w.ws, "KCD", f"{DVL.FROM}: {OLD} | section '1', para 1", "Other", "", volume=OLD)
ws_acts = dict(w.ws.get("acr_list_keeps", {}) or {}); ws_acts[OLD] = {"kept": ["KCD"]}; w.ws.set("acr_list_keeps", ws_acts)
sess = W.Workspace(w.ws.root).load_session() or {}
sess.setdefault("results", {})["KCD"] = {"category": "Acronym", "count": 2, "locations": [f"{DVL.FROM}: {OLD} | section '1', para 1"],
                                         "from_drafts": [OLD], "draft_uses": {OLD: 2}, "from_figures": {OLD: "Figure 1"}}
W.Workspace(w.ws.root).save_session(sess)
if getattr(w, "acronym_page", None) is not None:
    w.acronym_page.session = None
got = DOA.change(pg, cost, answer="Volume II Management")
NEW = "Volume II Management"
sess = W.Workspace(w.ws.root).load_session() or {}
k = sess["results"]["KCD"]
check("Draft of... changes the volume", got == NEW and lib.doc(cost["id"])["volume"] == NEW, got)
check("... its checks move to the new name", not AK.history(w.ws, OLD) and len(AK.history(w.ws, NEW)) == 1, AK.volumes(w.ws))
check("... its flags too", [f["volume"] for f in FL.flags(w.ws)] == [NEW])
check("... and what was kept on Lists (4.230.0)", NEW in (w.ws.get("acr_list_keeps", {}) or {}) and OLD not in (w.ws.get("acr_list_keeps", {}) or {}))
check("... and the terms it sent back: their volume, uses, figures and places", k["from_drafts"] == [NEW] and k["draft_uses"] == {NEW: 2}
      and k["from_figures"] == {NEW: "Figure 1"} and k["locations"] == [f"{DVL.FROM}: {NEW} | section '1', para 1"], k)
check("picking the volume it already has changes nothing", DOA.change(pg, lib.doc(cost["id"]), answer=NEW) is None)

# a volume that already has a draft
P_Y = word(os.path.join(tmp, "in", "Kestrel Cost draft 2.docx"), "The cost again.")
lib.add(P_Y, [{"x": "c2"}], doc_name="Kestrel Cost newer", who="test", category="ours", save=False, when="2026-12-12T09:00")
newer = lib.all[-1]; newer["draft"], newer["volume"] = True, "Volume I Technical"; lib.save()
AK.add(w.ws, "Volume I Technical", {"at": "2026-12-12T10:00:00", "file": "Kestrel Cost draft 2.docx", "terms": {"KCE": {}}}, doc=newer["id"], version=newer["versions"][0]["id"])
check("a volume that has a draft: Cancel changes nothing", DOA.change(pg, newer, answer=NEW, taken="Cancel") is None
      and lib.doc(newer["id"]) is not None and lib.doc(newer["id"])["volume"] == "Volume I Technical")
got = DOA.change(pg, newer, answer=NEW, taken=DOA.AS_VERSION)
c2 = lib.doc(cost["id"])
check("... Make it a new version of that draft: its file is the draft's newer version, and it leaves Documents as its own",
      got == NEW and lib.doc(newer["id"]) is None and [v["file"] for v in c2["versions"]] == ["Kestrel Cost draft.docx", "Kestrel Cost draft 2.docx"],
      (got, [v["file"] for v in c2["versions"]]))
h = AK.history(w.ws, NEW)
check("... and its check joins the draft's, in order, named by that draft", [c["at"][:10] for c in h] == ["2026-12-10", "2026-12-12"]
      and all(c.get("doc") == cost["id"] for c in h) and not AK.history(w.ws, "Volume I Technical"), [(c.get("at"), c.get("doc")) for c in h])

# ------------------------------------------------------------------ V1: the Finder's add goes through Add documents
reg = E.Registry(os.path.join(cfg, "efforts.json"))
P_F = word(os.path.join(tmp, "finder", "Kestrel Past Performance.docx"), "The Kestrel Flight Record (KFR).")
info = {"path": L.path}
seen = []


def ask_with(value):
    def ask(lib2, entries):
        d = AD.AddDialog(None, entries, lib2, None, None, DO.options(M2, lib2), True, kind="draft")
        seen.append(d)
        r = d.rows[0]["vol"]
        if value is None:
            return None
        r.setCurrentIndex(r.findData(value) if r.findData(value) >= 0 else 0)
        return d.result_plan()
    return ask


w.close_effort(); pump()
try:
    AC.add_documents(info, [P_F], "ours", ask=ask_with(None))
    closed = False
except AC.Closed:
    closed = True
import docversions as DVS
lib3 = DVS.Library(os.path.join(W.data_dir_for(L.path), "documents")).load()
check("V1: one of our drafts is handed to Add documents, on a row of type Draft; closed, nothing is added",
      closed and seen and seen[-1].type_of(0) == "draft" and not any(x.get("name") == "Kestrel Past Performance" for x in lib3.all))
drafts = {}
AC.add_documents(info, [P_F], "ours", ask=ask_with("Volume I Technical"), drafts=drafts)
lib3 = DVS.Library(os.path.join(W.data_dir_for(L.path), "documents")).load()
pp = next((x for x in lib3.all if x.get("name") == "Kestrel Past Performance"), None)
check("... Added: it is a draft of the volume picked there, and its finds follow it by that name", pp is not None and pp.get("draft")
      and pp.get("volume") == "Volume I Technical" and drafts == {"Kestrel Past Performance.docx": "Volume I Technical"}, (pp, drafts))

ok = all(checks)
print(f"{'PASS' if ok else 'FAIL'}: {sum(checks)} of {len(checks)} checks")
hangguard.end(0 if ok else 1)
