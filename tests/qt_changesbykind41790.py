"""4.179.0 (step DC3 of the Acronyms drafts design; Nicholas 2026-12-11 11:15 MT, card P3: "One draft at a time, by
kind"), offscreen, on the fictional Kestrel effort. Changes shows one draft at a time: Draft picks the volume's draft
(it opens on the draft read last), Compare lists that draft with each draft before it in Documents' words, Also changed
names the other drafts with changes and a click picks one, and the changes sit under headings New, Gone, Meaning
differs, First use moved, In a figure and Flags sent to authors, each with its count, each folding. The bar is Go to
next change and Read this draft again. The tab names carry counts. A volume with one draft says it is the first, with
Open on Decide. Fictional content only."""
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
import acrchecks as AK, acrflags as FL, acrmore as AM, docversions as DVS, draftvols as DV, effort as E
from PySide6.QtWidgets import QAbstractButton, QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow

hangguard.arm("QT CHANGES BY KIND 41790", 600)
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


def buttons(x):
    return [b.text() for b in x.findChildren(QAbstractButton) if b.isVisibleTo(w) and b.text()]


w.open_effort("Kestrel"); pump()
TV, MV, PP, CV = "Technical Volume", "Management Volume", "Past Performance", "Cost Volume"
lib = DV._library(w.ws)
ids = {}
for vol, n in ((TV, 3), (MV, 2), (PP, 2), (CV, 1)):
    doc = None
    for i in range(1, n + 1):
        p = os.path.join(tmp, "files", vol, f"{vol} draft {i}.docx")
        os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w", encoding="utf-8").write(f"{vol} {i}")
        doc, v = lib.add(p, [{"x": f"{vol} {i}"}], doc_id=doc["id"] if doc else None, doc_name=vol, who="test", category="ours",
                         when=f"2026-12-0{i}T09:00", save=False)
        ids[(vol, i)] = (doc["id"], v["id"])
    doc["draft"], doc["volume"] = True, vol
lib.save()


def term(text=1, head="1.1 Approach", spelled=(), figures=(), first=True):
    return {"text": text, "figures": list(figures), "para": 3 if text else 0, "head": head if text else "",
            "spelled_first": first, "spelled_as": list(spelled)}


def keep(vol, i, at, terms, **more):
    snap = dict({"at": at, "file": f"{vol} draft {i}.docx", "terms": terms, "figures": {}, "unread": [], "figure_info": {}}, **more)
    for t, e in terms.items():
        for lab in e["figures"]:
            snap["figures"].setdefault(lab, []).append(t)
    AK.add(w.ws, vol, snap, doc=ids[(vol, i)][0], version=ids[(vol, i)][1])


w.go("acronyms"); pump()
s = w.acronym_page.session
AM.add_manual(s, "KGS", "Acronym", "Kestrel Ground Segment", "", ("results", "list"))
keep(TV, 1, "2026-12-01T10:00:00", {"KGS": term(), "KOLD": term(), "KMV": term(head="1.1 Approach")})
keep(TV, 2, "2026-12-02T10:00:00", {"KGS": term(), "KMV": term(head="1.1 Approach"), "KGONE": term(), "KFIG": term()})
keep(TV, 3, "2026-12-03T10:00:00", {"KGS": term(spelled=("Kestrel Ground Station",)), "KMV": term(head="2.4 Schedule"),
                                    "KNEW": term(), "KNEX": term(), "KFIG": term(text=0, figures=("Figure 2",))},
     unread=["Figure 5"])
keep(MV, 1, "2026-12-01T11:00:00", {"KMO": term()})
keep(MV, 2, "2026-12-02T11:00:00", {"KMO": term(), "KMA": term(), "KMB": term()})
keep(PP, 1, "2026-12-01T12:00:00", {"KPP": term()})
keep(PP, 2, "2026-12-02T12:00:00", {"KPP": term()})
keep(CV, 1, "2026-12-02T13:00:00", {"KCV": term()})

w.go("acrchanges"); pump()
cp = w.acrchanges_page

# ---- the bar and the two choosers
check("the bar is Go to next change (main) and Read this draft again", buttons(cp.bar) == ["Go to next change", "Read this draft again"], [b.text() for b in cp.bar.findChildren(QAbstractButton)])
check("Draft opens on the draft read last", cp.f_draft.isVisibleTo(w) and cp.f_draft.currentData() == TV, cp.f_draft.currentData())
check("... and lists each volume's draft", [cp.f_draft.itemText(i) for i in range(cp.f_draft.count())] == [TV, CV, PP, MV],
      [cp.f_draft.itemText(i) for i in range(cp.f_draft.count())])
check("Compare lists the draft with each draft before it, in Documents' words", cp.f_base.isVisibleTo(w)
      and [cp.f_base.itemText(i) for i in range(cp.f_base.count())] == ["Draft 3 with Draft 2", "Draft 3 with Draft 1"],
      [cp.f_base.itemText(i) for i in range(cp.f_base.count())])
check("the filter by kind is gone", not hasattr(cp, "f_kind"))

# ---- the headings
heads = [(cp.tree.topLevelItem(i).text(0), cp.tree.topLevelItem(i).childCount()) for i in range(cp.tree.topLevelItemCount())]
check("the headings, in order, each with its count; one with nothing shows its zero and no rows",
      heads == [("New (2)", 2), ("Gone (1)", 1), ("Meaning differs (1)", 1), ("First use moved (1)", 1), ("In a figure (3)", 3),
                ("Flags sent to authors (0)", 0)], heads)
check("the lines under New are the draft's new terms", [r["term"] for r in cp.rows if r["kind"] == AK.NEW] == ["KNEW", "KNEX"], cp.rows)
check("In a figure holds Only in a figure now, Changed in a figure and Could not read", {(r["kind"], r["term"]) for r in cp.rows if r["head"] == "In a figure"}
      == {(AK.ONLY_FIG, "KFIG"), (AK.FIG_CHANGED, "Figure 2"), (AK.UNREAD, "Figure 5")}, [(r["kind"], r["term"]) for r in cp.rows])
check("the tree can be seen and every heading starts open", cp.tree.isVisibleTo(w) and all(cp.tree.topLevelItem(i).isExpanded()
      for i in range(cp.tree.topLevelItemCount()) if cp.tree.topLevelItem(i).childCount()))
h0 = cp.tree.topLevelItem(0); h0.setExpanded(False); pump(2)
cp.fill(); pump(2)
check("a heading folded stays folded when the page fills again", not cp.tree.topLevelItem(0).isExpanded())
cp.tree.topLevelItem(0).setExpanded(True)

# ---- going through the changes
first = cp.next_change()
second = cp.next_change()
check("Go to next change goes line by line, past the headings", first and second and (first["term"], second["term"]) in
      (("KNEX", "KGONE"), ("KNEW", "KNEX")) and cp.current() is second, (first, second))
for _ in range(len(cp.rows)):
    cp.next_change()
check("... and comes round again", cp.current() is second)

# ---- comparing with an older draft
cp.f_base.setCurrentIndex(1); pump()
kinds = {(r["kind"], r["term"]) for r in cp.rows}
check("Draft 3 with Draft 1: what changed since Draft 1", (AK.GONE, "KOLD") in kinds and (AK.NEW, "KFIG") in kinds and (AK.GONE, "KGONE") not in kinds, sorted(kinds))
check("... a Gone line says which draft", any(r["said"].startswith("In Draft 1,") for r in cp.rows if r["kind"] == AK.GONE), [r["said"] for r in cp.rows][:3])
cp.f_base.setCurrentIndex(0); pump()

# ---- the other drafts
also = cp.also.text()
check("Also changed names the other drafts with changes and their counts; No change names the rest", cp.also.isVisibleTo(w)
      and "Also changed:" in also and "Management Volume (2)" in also and "No change: Past Performance" in also and CV not in also.split("No change")[0], also)
cp.pick_draft(MV); pump()
check("picking a draft named there shows it: Draft 2 with Draft 1, two New", cp.f_draft.currentData() == MV
      and [cp.f_base.itemText(i) for i in range(cp.f_base.count())] == ["Draft 2 with Draft 1"]
      and [r["term"] for r in cp.rows] == ["KMA", "KMB"], (cp.f_draft.currentData(), cp.rows))
check("... and Also changed now names Technical Volume with its count", "Technical Volume (8)" in cp.also.text(), cp.also.text())
cp.pick_draft(PP); pump()
check("a draft with no change says so", "Nothing changed" in cp.said.text() and cp.said.isVisibleTo(w), cp.said.text())

# ---- a first draft
cp.pick_draft(CV); pump()
check("a volume with one draft: it is the first draft, with Open on Decide", cp.first.isVisibleTo(w)
      and cp.first_say.text().startswith("Draft 1 is the first draft of Cost Volume.") and buttons(cp.first) == ["Open on Decide"]
      and not cp.tree.isVisibleTo(w) and not cp.f_base.isVisibleTo(w), (cp.first_say.text(), buttons(cp.first)))
cp.open_decide(); pump()
ap = w.acronym_page
check("Open on Decide opens Decide (4.212.0, AM3: every find, no Showing)", w.stack.currentWidget() is ap and ap.showing_box.currentText() == "Showing: everything",
      ap.showing_box.currentText())

# ---- the counts on the tab names
w.go("acrchanges"); pump()
tabs = [w.page_tabs.tabText(i) for i in range(w.page_tabs.count())]
check("the tab names carry counts: Changes has the changes of every draft's newest comparison, added up",
      "Changes (10)" in tabs and any(t == "Lists" for t in tabs), tabs)
AM.add_manual(s, "KQZ", "Acronym", "", "From our drafts: Technical Volume", ("results",))
w.go("acronyms"); pump(); w.acronym_page.fill(); pump()
tabs2 = [w.page_tabs.tabText(i) for i in range(w.page_tabs.count())]
check("... Decide has the finds to decide", tabs2[0] == f"Decide ({w.acronym_page._counts['To decide']})" and w.acronym_page._counts["To decide"] >= 1, tabs2)
w.go("acrchanges"); pump()
keep(MV, 2, "2026-12-02T11:30:00", {"KMO": term(), "KMA": term()})
cp.fill(); pump()
check("... and follows the page", "Changes (9)" in [w.page_tabs.tabText(i) for i in range(w.page_tabs.count())],
      [w.page_tabs.tabText(i) for i in range(w.page_tabs.count())])
w.resize(1280, 800); pump()
row = w.page_tabs
check("at 1280 px wide the four tabs fit their row: no scroll arrows", row.width() >= row.sizeHint().width() - 1
      and row.tabRect(row.count() - 1).right() <= row.width(), (row.width(), row.sizeHint().width()))
w.resize(1500, 950); pump()

# ---- a double-click still opens a term where it is decided
cp.pick_draft(TV); pump()
cp.select(next(i for i, r in enumerate(cp.rows) if r["term"] == "KGS"))
check("a term in the list opens on List", cp.open_current() == "acrlist" and w.stack.currentWidget() is w.acrlist_page)
w.go("acrchanges"); pump()

# ---- Read this draft again reads only the draft picked
read = []
fp = w.draftacr_page
real = DV.check_acronyms
def spy(ws, M, entries, *a, **k):
    read.append(k.get("only"))
    return []
DV.check_acronyms = spy
cp.read_again(); pump()
DV.check_acronyms = real
check("Read this draft again reads the draft picked, not every draft", read == [[TV]], read)

w.close(); pump()
print(f"QT CHANGES BY KIND 41790 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
