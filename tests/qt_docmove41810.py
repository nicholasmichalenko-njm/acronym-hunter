"""4.181.0 (step DC5 of the Acronyms drafts design; Nicholas 2026-12-11 11:17 MT, card P6: "On Documents, finds follow
the file"; his go 17:09 MT: "DC5 next"), offscreen, on the fictional Kestrel and Osprey efforts. Trash takes a document
out of the acronym work (its finds leave Decide, its places leave Found in, a draft's readings leave Changes) and Put
back restores them. A document's right-click, and the row's Move to... window, offer Move to another effort...: the
document, its versions, its finds, their decisions and its drafts' readings go to the effort picked, or a new one; the
terms it alone put on the list are offered to go too. The Acronyms tab row says In: and the effort's name, nothing more.
Fictional content only."""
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
import acrchecks as AK, acrmore as AM, acrpages as AG, doctrash as T, docversions as DOCV, draftread as DR, draftvols as DVL
import effort as E, workspace as W
from PySide6.QtWidgets import QAbstractButton, QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt import docmanage as DM
from skqt.mainwin import MainWindow

hangguard.arm("QT DOC MOVE 41810", 600)
checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "", flush=True)


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
A.CHOICES_FILE = os.path.join(tmp, "choices.json")
paths = {}
for name in ("Kestrel", "Osprey"):
    d = os.path.join(tmp, name); os.makedirs(d)
    L = E.EffortList(os.path.join(d, f"{name}_Effort_List.xlsx"), name); L.pending = True; L.save()
    E.Registry(os.path.join(cfg, "efforts.json")).put(name, path=L.path)
    paths[name] = L.path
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
TV = "Technical Volume"
lib = DVL._library(w.ws)
sow, _v = lib.add(word(os.path.join(tmp, "in", "Kestrel_SOW.docx"), "The KSOW and the KBOTH and the KLIST. KNOT."), [{"x": "sow"}],
                  doc_name="Kestrel SOW", who="test", category="customer", save=False)
pws, _v = lib.add(word(os.path.join(tmp, "in", "Kestrel_PWS.docx"), "The KBOTH."), [{"x": "pws"}], doc_name="Kestrel PWS", who="test",
                  category="customer", save=False)
tv, vids = None, []
for i in (1, 2):
    p = word(os.path.join(tmp, "in", TV, f"{TV} draft {i}.docx"), f"Draft {i}. The KDRAFT link.")
    tv, v = lib.add(p, [{"x": f"tv {i}"}], doc_id=tv["id"] if tv else None, doc_name=TV, who="test", category="ours",
                    when=f"2026-12-0{i}T09:00", save=False)
    vids.append(v["id"])
tv["draft"], tv["volume"] = True, TV
lib.save()
SOW, PWS, TVID = sow["id"], pws["id"], tv["id"]

w.go("acronyms"); pump()
ap = w.acronym_page
s = ap.session


def find(t, places, meaning=""):
    s.results[t] = {"category": "Acronym", "count": len(places), "locations": list(places), "definitions": [meaning] if meaning else [],
                    "selected_definition": meaning, "status": "", "in_db": False, "excluded": False}


find("KSOW", ["Kestrel_SOW.docx (p. 2)"], "Kestrel Statement of Work")
find("KBOTH", ["Kestrel_SOW.docx (p. 2)", "Kestrel_PWS.docx (p. 1)"])
find("KNOT", ["Kestrel_SOW.docx (p. 4)"])
s.exclude(["KNOT"])
AM.add_manual(s, "KLIST", "Acronym", "Kestrel List Term", "Kestrel_SOW.docx (p. 3)", ("results", "list"))
AM.add_manual(s, "KOURS", "Acronym", "Kestrel Ours", "Kestrel_PWS.docx (p. 1)", ("results", "list"))
AM.add_manual(s, "KDRAFT", "Acronym", "", f"{DVL.FROM}: {TV}", ("results",))
for x in (s.results["KDRAFT"], s.manual_items["KDRAFT"]):
    x["from_drafts"] = [TV]
for i, vid in enumerate(vids, 1):
    AK.add(w.ws, TV, {"at": f"2026-12-0{i}T10:00:00", "file": f"{TV} draft {i}.docx", "terms": {"KDRAFT": {"text": 1}}, "figures": {},
                      "unread": [], "figure_info": {}}, doc=TVID, version=vid)
DR.mark(w.ws, {"doc": TVID, "version": vids[1], "volume": TV, "n": 2}, at="2026-12-02T10:00:00")
s.save_now(); ap.fill(); pump()
w.go("library"); pump()
pg = w.library_page
pg.refresh(); pump()

# ------------------------------------------------------------------ Trash takes a document's finds; Put back restores
eid = DM.delete(pg, pg.lib.doc(SOW), answer=True); pump()
check("Trash: a find only this document had leaves Decide", "KSOW" not in s.results, list(s.results))
check("... a term another document has keeps that document's place only", s.results["KBOTH"]["locations"] == ["Kestrel_PWS.docx (p. 1)"],
      s.results["KBOTH"]["locations"])
check("... a term on the list only it gave leaves the list and Decide (4.222.0, his words 2026-12-17)",
      "KLIST" not in s.effort.rows and "KLIST" not in s.results, s.results.get("KLIST"))
e = T.entry(w.ws, eid)
check("... the Trash keeps the document's finds with it", "KSOW" in ((e["payload"].get("acronyms") or {}).get("results") or {}),
      list(e["payload"]))
DM.restore(pg, eid); pump()
check("Put back: the find is back with its place and its meaning",
      s.results.get("KSOW", {}).get("locations") == ["Kestrel_SOW.docx (p. 2)"]
      and s.results["KSOW"]["selected_definition"] == "Kestrel Statement of Work", s.results.get("KSOW"))
check("... the shared term has both places again", sorted(s.results["KBOTH"]["locations"]) == ["Kestrel_PWS.docx (p. 1)", "Kestrel_SOW.docx (p. 2)"],
      s.results["KBOTH"]["locations"])
check("... the listed term is back on the list with its place in Found in", "KLIST" in s.effort.rows
      and s.results["KLIST"]["locations"] == ["Kestrel_SOW.docx (p. 3)"])
check("... a decision made stays made", AG.state_of(s.results["KNOT"]) == "not" and AG.state_of(s.results["KSOW"]) == "decide")

eid = DM.delete(pg, pg.lib.doc(TVID), answer=True); pump()
check("Trash a draft: its find leaves Decide", "KDRAFT" not in s.results and "KDRAFT" not in s.manual_items, s.results.get("KDRAFT"))
check("... its readings leave Changes", AK.history(w.ws, TV) == [] and TV not in AK.volumes(w.ws), AK.volumes(w.ws))
check("... and which draft was read is forgotten", DR.read_of(w.ws, TVID) == {})
DM.restore(pg, eid); pump()
check("Put back a draft: its find is back on Decide", s.results.get("KDRAFT", {}).get("from_drafts") == [TV] and "KDRAFT" in s.manual_items,
      s.results.get("KDRAFT"))
check("... its two readings are back, each its draft's", [c.get("version") for c in AK.history(w.ws, TV)] == vids, AK.history(w.ws, TV))
check("... and which draft was read", DR.read_of(w.ws, TVID).get("version") == vids[1], DR.read_of(w.ws, TVID))

eid = DM.delete(pg, pg.lib.doc(TVID), vids[1], answer=True); pump()
check("Trash one version of a draft: only its reading leaves", [c.get("version") for c in AK.history(w.ws, TV)] == vids[:1]
      and "KDRAFT" in s.results, AK.history(w.ws, TV))
DM.restore(pg, eid); pump()
check("... Put back returns the reading to its place", [c.get("version") for c in AK.history(w.ws, TV)] == vids, AK.history(w.ws, TV))

# ------------------------------------------------------------------ Move to another effort...: where it is offered
from skqt import docmoveeffort as DME
from skqt import docstatus as DS, doctree as DT
import docmove as MV
pg.refresh(); pump()
pg.select(SOW)
pump()
check("the document is selected", pg.selected_ids() == [SOW], pg.selected_ids())
m = DS.row_menu(pg, run=False)
texts = [a.text() for a in m.actions()]
check("right-click a document: Move to another effort..., after Move to...", DME.TITLE == "Move to another effort..."
      and DME.TITLE in texts and texts.index(DME.TITLE) == texts.index("Move to...") + 1, texts)
dlg = DT.PlaceDialog(pg, "Move to...", "Move 1 document to", DT.choices(pg), "", other=True)
check("the row's Move to... window ends with Another effort...", dlg.place.itemText(dlg.place.count() - 1) == "Another effort...",
      [dlg.place.itemText(i) for i in range(dlg.place.count())])
check("the bar holds no new button", [b.text() for b in pg.bar.findChildren(QAbstractButton) if b.isVisibleTo(pg) and b.text()]
      == ["New folder", "Move to..."] and pg.bar.main.isVisibleTo(pg) and pg.bar.main.text() == "Add Documents...", [b.text() for b in pg.bar.findChildren(QAbstractButton) if b.isVisibleTo(pg)])
check("the efforts offered are the others on this PC", MV.targets(w.efforts, "Kestrel") == ["Osprey"], MV.targets(w.efforts, "Kestrel"))

h = MV.holds(s, w.ws, pg.lib, pg.lib.doc(SOW))
check("what goes with the customer's document: 1 version, 4 finds, 2 of them decided, 1 term only it put on the list",
      (h["versions"], h["finds"], h["decided"], h["listed"]) == (1, 4, 2, ["KLIST"]), h)
dlg = DME.Dialog(pg, pg.lib.doc(SOW))
shown = [dlg.to.itemText(i) for i in range(dlg.to.count())]
check("the window offers the other efforts, then New effort...", shown == ["Osprey", "New effort..."], shown)
check("... says what goes, in words", "Kestrel SOW" in dlg.what.text() and "4 finds" in dlg.what.text()
      and "Osprey" in dlg.what.text(), dlg.what.text())
check("... and offers the term only this document put on the list, ticked", not dlg.terms.isHidden()
      and dlg.terms.isChecked() and "KLIST" in dlg.terms.text() and "1 term" in dlg.terms.text(), dlg.terms.text())
check("... its button says Move", dlg.go.text() == "Move")
dlg2 = DME.Dialog(pg, pg.lib.doc(PWS))
check("another document offers its own listed term",
      MV.holds(s, w.ws, pg.lib, pg.lib.doc(PWS))["listed"] == ["KOURS"] and not dlg2.terms.isHidden())
find("KOURS2", ["Kestrel_PWS.docx (p. 1)", "Kestrel_SOW.docx (p. 9)"])
s.results["KOURS"]["locations"].append("Kestrel_SOW.docx (p. 9)")
check("... a listed term found in two documents is offered by neither", MV.holds(s, w.ws, pg.lib, pg.lib.doc(PWS))["listed"] == []
      and DME.Dialog(pg, pg.lib.doc(PWS)).terms.isHidden())
s.results["KOURS"]["locations"].remove("Kestrel_SOW.docx (p. 9)"); del s.results["KOURS2"]

# ------------------------------------------------------------------ the target open in another window: nothing moves
odata = W.data_dir_for(paths["Osprey"])
other = W.Workspace(odata, "Osprey")
check("(another window holds Osprey)", other.acquire_lock())
lk = W.read_json(other.p("lock.json"), {}); lk["pid"] = os.getppid(); W.write_json(other.p("lock.json"), lk)
out = DME.run(pg, pg.lib.doc(SOW), answer={"into": "Osprey", "terms": True}); pump()
check("Osprey open in another window: nothing moves, and the reason is said", out is None and pg.lib.doc(SOW) is not None
      and "KSOW" in s.results and "another window" in w.statusBar().currentMessage(), w.statusBar().currentMessage())
os.remove(other.p("lock.json"))

# ------------------------------------------------------------------ the customer's document moves
trash0 = len(T.entries(w.ws))
out = DME.run(pg, pg.lib.doc(SOW), answer={"into": "Osprey", "terms": True}); pump()
check("Move: done, and Kestrel stays open", out == "Osprey" and w.effort_name == "Kestrel", (out, w.effort_name))
said = w.statusBar().currentMessage()
pg = w.library_page; s = w.acronym_page.session
check("... the document has left Kestrel's Documents", pg.lib.doc(SOW) is None and pg.lib.doc(PWS) is not None)
check("... its own find has left Kestrel's Decide", "KSOW" not in s.results and "KNOT" not in s.results, list(s.results))
check("... a term Kestrel's other document has stays, with that place", s.results["KBOTH"]["locations"] == ["Kestrel_PWS.docx (p. 1)"])
check("... the term it alone put on the list has left Kestrel's list", "KLIST" not in s.effort.rows and "KLIST" not in s.results
      and "KOURS" in s.effort.rows, (list(s.effort.rows), s.results.get("KLIST")))
check("... what left is kept in Kestrel's Trash, named as moved", len(T.entries(w.ws)) == trash0 + 1
      and "moved to Osprey" in T.entries(w.ws)[0]["name"], [x["name"] for x in T.entries(w.ws)])
check("... the notice says so in one line", said.startswith("Moved Kestrel SOW to Osprey"), said)

olib = DOCV.Library(os.path.join(odata, "documents")).load()
od = next((d for d in olib.all if d["name"] == "Kestrel SOW"), None)
check("Osprey's Documents has it, a customer document, one version", od is not None and od.get("category") == "customer"
      and len(od["versions"]) == 1, [d["name"] for d in olib.all])
op = olib.path_of(od["versions"][0]) if od else ""
check("... its file is a copy inside Osprey's folder", bool(op) and os.path.isfile(op)
      and os.path.normcase(os.path.abspath(op)).startswith(os.path.normcase(os.path.join(tmp, "Osprey"))), op)
check("... with its kept text", olib.text(od["versions"][0]) == [{"x": "sow"}] if od else False)
osess = W.read_json(os.path.join(odata, "session.json"), {}) or {}
ores = osess.get("results") or {}
check("Osprey has its finds with their places", ores.get("KSOW", {}).get("locations") == ["Kestrel_SOW.docx (p. 2)"]
      and ores.get("KBOTH", {}).get("locations") == ["Kestrel_SOW.docx (p. 2)"], {k: v.get("locations") for k, v in ores.items()})
check("... a meaning picked went with the find", ores.get("KSOW", {}).get("selected_definition") == "Kestrel Statement of Work")
check("... a decision went with it: Not a term is still Not a term", AG.state_of(ores.get("KNOT", {})) == "not"
      and (osess.get("omitted") or {}).get("KNOT") is True, (ores.get("KNOT"), osess.get("omitted")))
OL = E.EffortList(paths["Osprey"], "Osprey").load()
check("... the term it alone put on the list is on Osprey's list with its meaning", OL.rows.get("KLIST", {}).get("Definition") == "Kestrel List Term",
      list(OL.rows))
check("... Kestrel's other listed term did not go", "KOURS" not in OL.rows)

# ------------------------------------------------------------------ a draft moves with its readings
out = DME.run(pg, pg.lib.doc(TVID), answer={"into": "Osprey", "terms": True}); pump()
pg = w.library_page; s = w.acronym_page.session
check("Move a draft: it leaves Kestrel with its find and its readings", out == "Osprey" and pg.lib.doc(TVID) is None
      and "KDRAFT" not in s.results and AK.history(w.ws, TV) == [], (out, AK.history(w.ws, TV)))
olib = DOCV.Library(os.path.join(odata, "documents")).load()
ot = next((d for d in olib.all if d["name"] == TV), None)
check("Osprey has the draft: two versions in order, a draft of its volume", ot is not None and len(ot["versions"]) == 2
      and ot.get("draft") is True and ot.get("volume") == TV
      and [v["file"] for v in ot["versions"]] == [f"{TV} draft 1.docx", f"{TV} draft 2.docx"], ot)
ows = W.Workspace(odata, "Osprey")
oh = AK.history(ows, TV)
check("... its two readings went, each tied to Osprey's own version", ot is not None and [c.get("version") for c in oh] == [v["id"] for v in ot["versions"]]
      and all(c.get("doc") == ot["id"] for c in oh), oh)
check("... and which draft was read", ot is not None and DR.read_of(ows, ot["id"]).get("version") == ot["versions"][1]["id"], ows.get(DR.KEY))
osess = W.read_json(os.path.join(odata, "session.json"), {}) or {}
check("... its find waits on Osprey's Decide, from our drafts", (osess.get("results") or {}).get("KDRAFT", {}).get("from_drafts") == [TV]
      and "KDRAFT" in (osess.get("manual_items") or {}), (osess.get("results") or {}).get("KDRAFT"))

# ------------------------------------------------------------------ Osprey opened: it is all there
w.open_effort("Osprey"); pump()
w.go("acronyms"); pump()
check("the Acronyms tab row says In: and the effort's name, nothing more", w.effort_tag.text() == "In: Osprey" and w.effort_tag.isVisibleTo(w)
      and not w.effort_tag.findChildren(QAbstractButton), w.effort_tag.text())
s2 = w.acronym_page.session
check("Osprey's Decide holds the finds to decide", {"KSOW", "KBOTH", "KDRAFT"} <= {t for t, d in s2.results.items() if AG.state_of(d) == "decide"},
      {t: AG.state_of(d) for t, d in s2.results.items()})
import acrchecks as AKD
ds = AKD.volumes(w.ws)
check("Osprey keeps the draft's readings (4.230.0: checked on Lists against the list)", any(TV in str(x) for x in ds), ds)
w.go("library"); pump()
check("Osprey's Documents lists both", {"Kestrel SOW", TV} <= {d["name"] for d in w.library_page.lib.all})

# ------------------------------------------------------------------ New effort...
pg = w.library_page
new_dir = os.path.join(tmp, "Merlin home"); os.makedirs(new_dir)
osow = next(d for d in pg.lib.all if d["name"] == "Kestrel SOW")
out = DME.run(pg, osow, answer={"name": "Merlin", "folder": new_dir, "terms": False}); pump(20)
check("New effort...: the effort is made and the document moved into it", out == "Merlin" and "Merlin" in w.efforts.names(), (out, w.efforts.names()))
check("... and the effort the move began in is open again, on Documents", w.effort_name == "Osprey" and w.ws is not None
      and all(d["name"] != "Kestrel SOW" for d in w.library_page.lib.all), w.effort_name)
mpath = (w.efforts.get("Merlin") or {}).get("path", "")
mdata = W.data_dir_for(mpath) if mpath else ""
mlib = DOCV.Library(os.path.join(mdata, "documents")).load() if mdata else None
check("... Merlin's Documents has it", mlib is not None and [d["name"] for d in mlib.all] == ["Kestrel SOW"])
mres = (W.read_json(os.path.join(mdata, "session.json"), {}) or {}).get("results") or {}
check("... with its finds", "KSOW" in mres, list(mres))
ML = E.EffortList(mpath, "Merlin").load() if mpath else None
check("... the listed term stayed on Osprey's list when not ticked", ML is not None and "KLIST" not in ML.rows
      and "KLIST" in w.acronym_page.session.effort.rows)

# ------------------------------------------------------------------ Acronyms not looked at in this sitting
w.open_effort("Kestrel"); pump()
w.go("library"); pump()
pg = w.library_page
w.acronym_page.session = None
eid = DM.delete(pg, pg.lib.doc(PWS), answer=True); pump()
kept = (T.entry(w.ws, eid)["payload"].get("acronyms") or {}).get("results") or {}
check("Trash with Acronyms not opened yet in this sitting: the finds still go with the document", "KBOTH" in kept
      and "KBOTH" not in w.acronym_page.session.results, list(kept))
w.acronym_page.session = None
DM.restore(pg, eid); pump()
check("... and Put back still restores them", w.acronym_page.session.results.get("KBOTH", {}).get("locations") == ["Kestrel_PWS.docx (p. 1)"],
      w.acronym_page.session.results.get("KBOTH"))

ok = all(checks)
print(f"{'PASS' if ok else 'FAIL'}: {sum(checks)} of {len(checks)} checks")
hangguard.end(0 if ok else 1)
