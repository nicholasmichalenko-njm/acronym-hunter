"""4.187.7 (fix): a term our draft sends to Decide shows on the page and carries its count. Nicholas, 2026-12-14 10:28 MT:
"I need to be able to see the candidate on the page..right now it shows this place cannot be shown here. The term is
listed in the list. Also the count is zero for every candidate in the list". The cause: a term from a draft was kept
at its volume's name alone ("From our drafts: <volume>"), so On the page had one page with no text to show, and the
term's count stayed 0. Each term now keeps its places in the draft's text (the section and paragraphs, as a scan
keeps a customer's Word file), so On the page lists the draft's sections and shows each, and the count is its uses in
the draft. The Changes tab counts no change for a first draft (his words, 10:31 MT: "how could there already be 21
changes if it's the first draft I've uploaded"). Offscreen, on the fictional Kestrel effort. Fictional content only."""
import os, shutil, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import hangguard
import app_gui as A
import draftvols as DV, effort as E
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow

hangguard.arm("QT DRAFT PAGES 41877", 600)
checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "", flush=True)


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
A.CHOICES_FILE = os.path.join(tmp, "choices.json")
d = os.path.join(tmp, "Kestrel"); os.makedirs(d)
L = E.EffortList(os.path.join(d, "Kestrel_Effort_List.xlsx"), "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=L.path)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()


def pump(n=10):
    for _ in range(n):
        app.processEvents(); time.sleep(0.02)


w.open_effort("Kestrel"); pump()
NAME = "Kestrel Ground Response - 4 Dec 26 (2)"                 # a draft named with brackets of its own, as his was
src = os.path.join(A.BASE_DIR, "test_samples", "Kestrel_Technical_Volume.docx")
p = os.path.join(tmp, "files", NAME + ".docx"); os.makedirs(os.path.dirname(p))
shutil.copy(src, p)
lib = DV._library(w.ws)
doc, _v = lib.add(p, [{"x": "1"}], doc_name=NAME, who="test", category="ours", when="2026-12-14T09:00", save=False)
doc["draft"] = True
lib.save()
w.go("acronyms"); pump()
ap = w.acronym_page
__import__("listcard").as_finder_list(ap)   # 4.212.0 (AM3): the list card as the Acronym Finder shows it
from skqt import acrdecidetab as DT, acrselect as SL
from PySide6.QtWidgets import QPushButton
# ---- the empty page: Select a file and Add a file, not Read again (his words, 10:55 MT)
pump(5)
btns = [b.text() for b in ap.empty.findChildren(QPushButton)] if ap.empty.isVisibleTo(w) else None
check("the empty Decide page offers Select a file, not Scan again (4.212.0, AM3: files are added on Documents)", btns == ["Select a Document..."], btns)
got = SL.files(ap)
check("Select a file lists the effort's draft by its volume", [(k, n) for k, n, _p in got] == [(SL.DRAFT, NAME)], got)
SL.choose(ap, run=False)
check("... in a window with a box to tick for it", len(ap._select_dialog.shown()) == 1 and NAME in ap._select_dialog.shown()[0].name,
      ap._select_dialog.shown())
ap._select_dialog.close()
SL.read(ap, SL.files(ap)); pump(30)
check("reading it sends its terms to Decide", any(NAME in (dd.get("from_drafts") or []) for dd in ap.session.results.values()))
DT.read_again(ap); pump(30)
t0 = time.time()
while ap.worker is not None and time.time() - t0 < 300:
    pump()
pump(20)
s = ap.session
mine = {t: dd for t, dd in s.results.items() if NAME in (dd.get("from_drafts") or [])}
check("the draft sends its terms to Decide", len(mine) >= 10, len(mine))

# ---- the count
rep_use = (w.ws.get("acronym_volume_use", {}) or {})
check("every term from the draft counts its uses, none is 0", mine and all((dd.get("count") or 0) > 0 for dd in mine.values()),
      [t for t, dd in mine.items() if not dd.get("count")])
check("... the count is the draft's uses, as Found in reads them", all(dd["count"] == (rep_use.get(t) or {}).get(NAME, dd["count"])
                                                                      for t, dd in mine.items()),
      [(t, dd["count"], rep_use.get(t)) for t, dd in mine.items()][:5])
ap.fill(); pump(5)
tl = [t for t in sorted(mine) if t in ap.terms]
check("... and the list shows it", tl and all(ap.table.item(ap.terms.index(t), 2).text() not in ("", "0") for t in tl),
      [(t, ap.table.item(ap.terms.index(t), 2).text()) for t in tl][:5])

# ---- its places
from skqt.whereview import parse_loc
locs = [loc for dd in mine.values() for loc in dd.get("locations") or []]
check("each term is kept at its place in the draft, not the volume's name alone",
      all(loc != f"{DV.FROM}: {NAME}" for dd in mine.values() if not dd.get("from_figures") for loc in dd["locations"]), locs[:4])
check("... a place still names the draft first, so Showing: our drafts lets it in",
      all(parse_loc(loc)[0] == f"{DV.FROM}: {NAME}" for loc in locs) and all(DT._from_drafts(parse_loc(loc)[0]) for loc in locs), locs[:4])
check("... with its paragraph", all(parse_loc(loc)[2] for loc in locs if "|" in loc), locs[:4])
op = ap.onpage
op.fill(keep=False); pump(10)
keys = [op.list.item(i).data(0x0100) for i in range(op.list.count()) if op.list.item(i).data(0x0100)]
check("On the page lists the draft's sections, not one page", len(keys) > 1, keys)
labels = [op.list.item(i).text().strip() for i in range(op.list.count()) if op.list.item(i).data(0x0100)]
check("... each named by its section", any("SCOPE OF WORK" in x for x in labels), labels)
shown = {}
for k in keys:
    op.go(k); op.wait(60); pump(3)
    shown[k] = op.state
bare = f"{DV.FROM}: {NAME}"                       # on the PC the figures are read: a find only there is at the draft's name
check("... and each is shown, none 'cannot be shown here'", all(v in ("text", "picture") for k, v in shown.items() if k != bare), shown)
if bare in shown:
    op.go(bare); op.wait(60); pump(3)
    check("... the draft's own name (finds outside its sections) says where they are", "cannot" not in op.empty.text(), op.empty.text())
k0 = next(k for k in keys if "SCOPE" in k)
op.go(k0); op.wait(60); pump(3)
check("... with the finds boxed in its text", op.state == "text" and op.items and "SCOPE OF WORK" not in op.where.text()[:0]
      and any(x["term"] in mine for x in op.items), (op.state, [x["term"] for x in op.items][:6]))
paras = [parse_loc(k)[2] for k in keys if DV.SEP in k]
check("... in the order of the draft", paras == sorted(paras), keys)

import acrmore as AM
said = lambda: op.text.toPlainText() + op.empty.text()
AM.add_manual(s, "KFIG", "Acronym", "", f"{DV.FROM}: {NAME}", ("results",))
s.results["KFIG"]["from_drafts"], s.results["KFIG"]["from_figures"] = [NAME], {NAME: "In Figure 4"}
op.fill(keep=False); pump(3)
op.go(f"{DV.FROM}: {NAME}"); pump(3)
check("a term only in the draft's figures: its page says which figure, not 'cannot be shown'",
      op.state == "text" and "Figure 4" in said() and "cannot" not in said(), (op.state, said()))     # 4.356.0 (D55): as text, each find with its card
held = {t: dd.pop("from_figures") for t, dd in s.results.items()          # every find at the draft's name (on the PC the
        if f"{DV.FROM}: {NAME}" in (dd.get("locations") or []) and dd.get("from_figures")}   # figures are read, too)
op.fill(keep=False); pump(3)
keys2 = [op.list.item(i).data(0x0100) for i in range(op.list.count()) if op.list.item(i).data(0x0100)]
op.go(f"{DV.FROM}: {NAME}"); pump(3)
check("a term at the draft's name with no figure named (read on the PC): says where, not 'cannot be shown'",
      op.state == "text" and "text boxes" in said() and "cannot" not in said(), (op.state, said()))
check("... and the draft's sections still list in order beside it",
      [parse_loc(k)[2] for k in keys2 if DV.SEP in k] == sorted(parse_loc(k)[2] for k in keys2 if DV.SEP in k), keys2)
for t, ff in held.items():
    if t in s.results:
        s.results[t]["from_figures"] = ff
AM.remove_manual(s, "KFIG") if hasattr(AM, "remove_manual") else (s.results.pop("KFIG", None), s.manual_items.pop("KFIG", None))
op.fill(keep=False); pump(3)

# ---- As a list: its place view
ap.tabs.setCurrentIndex(1); pump(5)
t1 = sorted(mine)[0]
ap.select(t1); pump(20)
wv = ap.where_view
txt = wv.text.toPlainText() if wv is not None and hasattr(wv.text, "toPlainText") else ""
check("As a list: the term's place shows its passage in the draft", wv is not None and wv.state == "text" and t1 in txt,
      (getattr(wv, "state", None), txt[:160]))

# ---- read again: the places are the new reading's, not added twice
before = {t: list(dd["locations"]) for t, dd in mine.items()}
ap.tabs.setCurrentIndex(0); pump(3)
DT.read_again(ap); pump(30)
t0 = time.time()
while ap.worker is not None and time.time() - t0 < 300:
    pump()
pump(10)
after = {t: list(s.results[t]["locations"]) for t in before if t in s.results}
check("Read again keeps each place once", after == before, [(t, before[t], after.get(t)) for t in before if after.get(t) != before[t]][:3])

# ---- a reading saved before 4.187.7 (the volume's name alone) gets its places at the next reading
t2 = sorted(mine)[1]
for x in (s.results[t2], s.manual_items.get(t2)):
    if x is not None:
        x["locations"], x["count"] = [f"{DV.FROM}: {NAME}"], 0
DT.read_again(ap); pump(30)
t0 = time.time()
while ap.worker is not None and time.time() - t0 < 300:
    pump()
pump(10)
check("an older reading's term gets its places and count at the next reading", s.results[t2]["locations"] == before[t2]
      and s.results[t2]["count"] > 0, (s.results[t2]["locations"], s.results[t2]["count"]))

# ---- Changes: nothing counted for a first draft
from skqt import acrtabcount as TC
from skqt import listgroups as LGD                    # 4.230.0 (DL1): Lists counts the draft against the list
check("a first draft: the Lists tab counts green plus red", TC.of(w, "acrlist") == LGD.count(w), (TC.of(w, "acrlist"), LGD.count(w)))
w.grab().save(os.path.join(tmp, "decide.png"))

# ---- List with nothing added yet (4.356.0, D58: the draft's own finds show, never "The list is empty" over them): its rows stay together (his words, 10:31 MT: "spacing and nav is weird on the List tab")
w.go("acrlist"); pump(10)
lp = w.acrlist_page
lp.fill(); pump(5)
y_bar = lp.bar.mapTo(w, lp.bar.rect().bottomLeft()).y()
y_f = lp.f_status.mapTo(w, lp.f_status.rect().topLeft()).y()
check("List, nothing added: the filters sit just under the bar, no wide gaps", lp.table.isVisibleTo(w) and not lp.empty.isVisibleTo(w) and 0 <= y_f - y_bar < 110, (y_bar, y_f))

print(f"QT DRAFT PAGES 41877 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
