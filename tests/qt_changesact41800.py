"""4.180.0 (step DC4 of the Acronyms drafts design; Nicholas 2026-12-11 11:15 MT, card P4: "On Changes, where it is
shown"), offscreen, on the fictional Kestrel effort. A New line opens the decision card and its place in the draft
beside the list, the same card and keys as Decide; after the decision the line says what was decided and the next New
line is picked. Gone offers Take out of the list and Keep when no draft uses the term any more, only says so when
another does, and Show where it was opens the draft before at the place. Meaning differs shows each meaning with Use
this one. First use moved offers Open on First use. Nothing is marked done: a line shows its decision and the counts on
the headings stay the counts of what changed. Fictional content only."""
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
import acrchecks as AK, acrmore as AM, draftvols as DV, effort as E
from PySide6.QtWidgets import QAbstractButton, QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow

hangguard.arm("QT CHANGES ACT 41800", 600)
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


import docx


def draft(path, paras):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    dd = docx.Document()
    for style, text in paras:
        dd.add_heading(text, 1) if style == "h" else dd.add_paragraph(text)
    dd.save(path)
    return path


w.open_effort("Kestrel"); pump()
TV, MV = "Technical Volume", "Management Volume"
TEXT = {
    (TV, 1): [("h", "1.1 Approach"), ("p", "The Kestrel Ground Segment (KGS) links both sites.")],
    (TV, 2): [("h", "1.1 Approach"), ("p", "The Kestrel Ground Segment (KGS) links both sites. The KGONE relay and the "
                                           "KSTAY bus are kept. The KMV plan follows.")],
    (TV, 3): [("h", "1.1 Approach"), ("p", "The Kestrel Ground Station (KGS) links both sites. KNAV and KNEX carry the "
                                           "load, with KTHREE in reserve."),
              ("h", "2.4 Schedule"), ("p", "The KMV plan follows.")],
    (MV, 1): [("h", "1.0 Team"), ("p", "The KSTAY bus is managed here.")],
}
lib = DV._library(w.ws)
ids, files = {}, {}
for vol, n in ((TV, 3), (MV, 1)):
    doc = None
    for i in range(1, n + 1):
        p = draft(os.path.join(tmp, "files", vol, f"{vol} draft {i}.docx"), TEXT[(vol, i)])
        doc, v = lib.add(p, [{"x": f"{vol} {i}"}], doc_id=doc["id"] if doc else None, doc_name=vol, who="test", category="ours",
                         when=f"2026-12-0{i}T09:00", save=False)
        ids[(vol, i)], files[(vol, i)] = (doc["id"], v["id"]), p
    doc["draft"], doc["volume"] = True, vol
lib.save()


def term(text=1, head="1.1 Approach", spelled=(), first=True):
    return {"text": text, "figures": [], "para": 3, "head": head, "spelled_first": first, "spelled_as": list(spelled)}


def keep(vol, i, at, terms):
    snap = {"at": at, "file": f"{vol} draft {i}.docx", "terms": terms, "figures": {}, "unread": [], "figure_info": {}}
    AK.add(w.ws, vol, snap, doc=ids[(vol, i)][0], version=ids[(vol, i)][1])


w.go("acronyms"); pump()
ap = w.acronym_page
s = ap.session
for t, m in (("KGS", "Kestrel Ground Segment"), ("KGONE", "Kestrel Gone Relay"), ("KSTAY", "Kestrel Stay Bus"),
             ("KMV", "Kestrel Mission Vehicle")):
    AM.add_manual(s, t, "Acronym", m, "", ("results", "list"))
keep(TV, 1, "2026-12-01T10:00:00", {"KGS": term()})
keep(TV, 2, "2026-12-02T10:00:00", {"KGS": term(), "KGONE": term(), "KSTAY": term(), "KMV": term()})
keep(TV, 3, "2026-12-03T10:00:00", {"KGS": term(spelled=("Kestrel Ground Station",)), "KMV": term(head="2.4 Schedule"),
                                    "KNAV": term(), "KNEX": term(), "KTHREE": term()})
keep(MV, 1, "2026-12-02T11:00:00", {"KSTAY": term(head="1.0 Team")})
DV.send_unlisted(s, TV, {"findings": [{"term": t, "kind": "unlisted"} for t in ("KNAV", "KNEX", "KTHREE")]})
ap.fill(); pump()
left0 = ap._counts["To decide"]

w.go("acrchanges"); pump()
cp = w.acrchanges_page
cp.pick_draft(TV); pump()
from skqt import acrselbar as SB


def row(t, kind=None):
    return next((i for i, r in enumerate(cp.rows) if r["term"] == t and (kind is None or r["kind"] == kind)), None)


def line(t, kind=None):
    it = cp._items().get(row(t, kind))
    return it.text(1) if it is not None else None


def heads():
    return [cp.tree.topLevelItem(i).text(0) for i in range(cp.tree.topLevelItemCount())]


def acts(t, kind=None):
    return [a for a, _f in cp.actions(cp.rows[row(t, kind)])]


check("the fixture: three New lines, two Gone, one Meaning differs, one First use moved",
      heads()[:4] == ["New (3)", "Gone (2)", "Meaning differs (1)", "First use moved (1)"], heads())
check("a New line no longer sends him to another tab to decide", "decide it on Our drafts" not in (line("KNAV") or "")
      and "Not in the list yet" in (line("KNAV") or ""), line("KNAV"))
check("before a line is picked the place beside the list is not shown", not cp.place.isVisibleTo(w))

# ---- New: the card and the place in the draft, beside the list
cp.select(row("KNAV")); pump(20)
pl = cp.place
check("picking a New line shows its place in the draft beside the list", pl.isVisibleTo(w) and pl.state == "text"
      and "KNAV and KNEX carry the load" in getattr(pl, "src_text", ""), (pl.state, pl.empty.text()))
check("... the place says which draft it is", "Draft 3 of Technical Volume" in pl.where.text(), pl.where.text())
check("... with the term's decision card open, the same card as Decide", pl.bar is not None
      and [x.get("term") for x in pl.selected()] == ["KNAV"]
      and any(b.text().startswith("Not a term") for b in pl.bar.findChildren(QAbstractButton)),
      [b.text() for b in pl.bar.findChildren(QAbstractButton)] if pl.bar is not None else None)
from PySide6.QtWidgets import QLabel
check("... the card says the place as written (a section's name in quotes is not shown as code)",
      not any("&#x27;" in x.text() for x in pl.bar.findChildren(QLabel)) and any("section '1.1 Approach'" in x.text() for x in pl.bar.findChildren(QLabel)),
      [x.text() for x in pl.bar.findChildren(QLabel)][:6])
check("... the list keeps room for what changed beside the place", cp.tree.width() >= 420 and cp.tree.columnWidth(1) >= 150, (cp.tree.width(), cp.tree.columnWidth(1)))
check("... the pages list of Decide is not shown here", not pl.list.isVisibleTo(w) and not pl.progress_lab.isVisibleTo(w))
check("Enter on a line whose card is open goes to the card and opens no other tab", cp.enter_line() == "card"
      and w.stack.currentWidget() is cp, cp.enter_line())
check("X, as on Decide: Not a term", SB.key(pl, "X")); pump(20)
check("the line now says what was decided", (line("KNAV") or "").endswith("Not a term."), line("KNAV"))
check("... the heading still counts what changed", heads()[0] == "New (3)", heads())
check("... and the next New line is picked, its card open", (cp.current() or {}).get("term") == "KNEX" and pl.bar is not None
      and [x.get("term") for x in pl.selected()] == ["KNEX"], (cp.current(), pl.bar))
check("one state: the term left Decide's count too", ap._counts["To decide"] == left0 - 1, (left0, ap._counts["To decide"]))
check("Undo on the place's line takes it back", "Undo" in pl.undo_lab.text())
pl.undo_last(); pump(20)
check("... and the line says so again", "Not in the list yet" in (line("KNAV") or "") and ap._counts["To decide"] == left0, line("KNAV"))
cp.select(row("KNEX")); pump(20)
pl.bar.typed.setText("Kestrel Next Exchange")
SB.key(pl, "enter"); pump(20)
check("Enter with a meaning: the line reads Added with its meaning", "Added to the list" in (line("KNEX") or "")
      and "Kestrel Next Exchange" in (line("KNEX") or ""), line("KNEX"))
check("... and the term is on the effort's list", "KNEX" in s.effort.rows)
check("... the next New line still to decide is picked", (cp.current() or {}).get("term") in ("KNAV", "KTHREE"), cp.current())
cp.fill(); pump()
check("a decision shows again when the page is filled again (it is the term's state, nothing is ticked)",
      "Added to the list" in (line("KNEX") or ""), line("KNEX"))

# ---- Gone
cp.select(row("KSTAY")); pump(5)
check("the picked line's sentence is said in full above the list", cp.said.isVisibleTo(w) and cp.said.text().startswith("KSTAY: ")
      and "Still used in Management Volume" in cp.said.text(), cp.said.text())
check("the list has two columns and nothing to scroll sideways for", cp.tree.columnCount() == 2
      and cp.tree.horizontalScrollBar().maximum() == 0, cp.tree.horizontalScrollBar().maximum())
check("Gone, another draft still uses it: the line says which, and offers only Show where it was",
      "Still used in Management Volume" in (line("KSTAY") or "") and acts("KSTAY") == ["Show where it was"], (line("KSTAY"), acts("KSTAY")))
check("Gone, no draft uses it any more: Take out of the list, Keep, Show where it was",
      "No draft uses it any more" in (line("KGONE") or "") and acts("KGONE") == ["Take out of the list", "Keep", "Show where it was"],
      (line("KGONE"), acts("KGONE")))
check("... the actions are on the line itself", cp.row_links(row("KGONE")) == ["Take out of the list", "Keep", "Show where it was"],
      cp.row_links(row("KGONE")))
cp.select(row("KGONE")); pump(10)
cp.act("Show where it was"); pump(20)
check("Show where it was opens the draft before at the place", pl.isVisibleTo(w) and pl.state == "text"
      and "The KGONE relay" in getattr(pl, "src_text", "") and "Draft 2 of Technical Volume" in pl.where.text(), (pl.state, pl.where.text()))
check("... with no decision card: that draft is not the one being decided", pl.bar is None)
cp.select(row("KGONE")); cp.act("Keep"); pump(10)
check("Keep: the line says Kept on the list, and the term stays", (line("KGONE") or "").endswith("Kept on the list.")
      and "KGONE" in s.effort.rows and acts("KGONE") == ["Take out of the list", "Show where it was"], (line("KGONE"), acts("KGONE")))
cp.fill(); pump()
check("... and it is still said after the page is filled again", (line("KGONE") or "").endswith("Kept on the list."), line("KGONE"))
cp.select(row("KGONE")); cp.act("Take out of the list"); pump(10)
check("Take out of the list: the term leaves the effort's list and the line says so", "KGONE" not in s.effort.rows
      and (line("KGONE") or "").endswith("Taken out of the list.") and acts("KGONE") == ["Show where it was"], (line("KGONE"), acts("KGONE")))
check("... Gone still counts two", heads()[1] == "Gone (2)", heads())

# ---- Meaning differs
i = row("KGS", AK.DIFFER)
kids = cp.meanings_of(i)
check("Meaning differs: each meaning found sits under the line, the list's last",
      [k[0] for k in kids] == ["Kestrel Ground Station", "Kestrel Ground Segment"] and "this draft" in kids[0][1].lower()
      and "the list" in kids[1][1].lower(), kids)
check("... Use this one is offered for the meaning the list does not have", cp.meaning_links(i) == [["Use this one"], []], cp.meaning_links(i))
cp.select(i); pump(20)
check("... picking the line shows the place in the draft", pl.isVisibleTo(w) and "Kestrel Ground Station (KGS)" in getattr(pl, "src_text", ""))
cp.use_meaning(i, "Kestrel Ground Station"); pump(10)
check("Use this one: the list's definition follows", s.effort.rows["KGS"]["Definition"] == "Kestrel Ground Station", s.effort.rows.get("KGS"))
check("... the line stays and says what the list now says", "The list now says Kestrel Ground Station" in (line("KGS", AK.DIFFER) or "")
      and heads()[2] == "Meaning differs (1)", (line("KGS", AK.DIFFER), heads()))

# ---- First use moved
check("First use moved offers Open on First use", acts("KMV", AK.MOVED) == ["Open on First use"], acts("KMV", AK.MOVED))
cp.select(row("KMV", AK.MOVED)); pump(10)
cp.act("Open on First use"); pump()
check("... which opens First use", w.stack.currentWidget() is w.draftacr_page)

# ---- the keyboard and the right-click reach the same actions
w.go("acrchanges"); pump()
cp.pick_draft(TV); pump()
cp.select(row("KSTAY")); pump(5)
check("the line's menu (right-click or the Menu key) lists the same actions", cp.menu_labels() == ["Show where it was", "Open on Lists"], cp.menu_labels())
cp.select(row("KMV", AK.MOVED)); pump(10)
check("a line with a place shows it", cp.side.isVisibleTo(w))
cp.pick_draft(MV); pump(10)
check("another draft picked: the place of the old one is put away", not cp.side.isVisibleTo(w))
cp.pick_draft(TV); pump(10)
cp.select(row("KSTAY")); pump(5)
check("Enter on a line with no card opens the term where it is kept, as before", cp.enter_line() == "acrlist"
      and w.stack.currentWidget() is w.acrlist_page)
src = open(os.path.join(os.path.dirname(HERE), "skqt", "acrchangespage.py"), encoding="utf-8").read()
check("the card side is in its own file (DC3's note for this step)", os.path.isfile(os.path.join(os.path.dirname(HERE), "skqt", "acrchangeplace.py"))
      and "class Place" not in src)
print(f"QT CHANGES ACT 41800 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
