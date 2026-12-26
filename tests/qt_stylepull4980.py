"""4.98.0 offscreen: pull styles from a document, the decided way (step FS2 of
claude/stationkeeper-formatting-styles-first-direction.md; UX decisions 90, 91, 117; Nicholas 2026-11-30 18:04: "have
them either be pulled from a document in the app"). Bring in styles... offers the Word files in the open effort's
Documents first; the styles are in three groups with only the used ones ticked, a base coming with its follower; a
style that differs from yours is not ticked and answers Keep mine, Take the file's as a new version or Keep both, one
box answering all; a style that only follows a changed style sits under it. Nothing of yours changes on Keep mine, and
no shared file is written. Invented style names; the two Word files are made here."""
import json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import docversions as DV
import effort as E
import stylehistory as SH
import stylelib as SL
import styleown as SO
import stylepull as SP
import teamlib as TLB
import workspace as W
from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.shared import Pt
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QComboBox, QFileDialog, QLabel, QMessageBox, QPushButton
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D, styleimport as SI
from skqt.mainwin import MainWindow
import hangguard

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


def make(path, head=14, body=11):
    """A Word file: Osprey Base (not used itself), Osprey Body on it (used), Osprey Head (used only in the header),
    Osprey Sub on Osprey Head (used), Osprey Spare (custom, not used), and Word's own styles."""
    d = Document()
    st = d.styles
    base = st.add_style("Osprey Base", WD_STYLE_TYPE.PARAGRAPH); base.font.name = "Arial"; base.font.size = Pt(10)
    b = st.add_style("Osprey Body", WD_STYLE_TYPE.PARAGRAPH); b.base_style = base; b.font.size = Pt(body)
    h = st.add_style("Osprey Head", WD_STYLE_TYPE.PARAGRAPH); h.font.name = "Arial"; h.font.size = Pt(head); h.font.bold = True
    s = st.add_style("Osprey Sub", WD_STYLE_TYPE.PARAGRAPH); s.base_style = h; s.font.italic = True
    sp = st.add_style("Osprey Spare", WD_STYLE_TYPE.PARAGRAPH); sp.font.size = Pt(8)
    d.add_paragraph("The Kestrel relay keeps its station.", style="Osprey Body")
    d.add_paragraph("Second stage", style="Osprey Sub")
    d.add_paragraph("A paragraph with no style named.")
    d.sections[0].header.paragraphs[0].text = "Kestrel volume"
    d.sections[0].header.paragraphs[0].style = d.styles["Osprey Head"]
    d.save(path)
    return path


ONE = make(os.path.join(tmp, "Osprey one.docx"))
TWO = make(os.path.join(tmp, "Osprey two.docx"), head=16, body=12)

# ---------------------------------------------------------------- what a file uses
rows = {r["name"]: r for r in SP.read(ONE)}
check("used: named in the body, in the header, or by no style at all (Normal)", rows["Osprey Body"]["used"] and rows["Osprey Sub"]["used"]
      and rows["Osprey Head"]["used"] and rows["Normal"]["used"], {k: v["used"] for k, v in rows.items() if k.startswith("Osprey")})
check("a base comes with the style that follows it, and says which", rows["Osprey Base"]["used"] and rows["Osprey Base"]["with"] == "Osprey Body", rows["Osprey Base"])
check("a custom style nothing names is not used; Word's own unused styles are not custom", not rows["Osprey Spare"]["used"] and rows["Osprey Spare"]["custom"]
      and any(not r["used"] and not r["custom"] for r in rows.values()))

cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
ED = os.path.join(tmp, "Kestrel"); os.makedirs(ED)
LIST = os.path.join(ED, "Kestrel_Effort_List.xlsx"); L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show(); app.processEvents()
pg = w.styles_page
w.go("styles"); app.processEvents()
dirty0 = bool(TLB.state(w.config_dir).get("dirty"))

# ---------------------------------------------------------------- with no effort's Word files, the file window is the way in
asked = []
QFileDialog.getOpenFileName = staticmethod(lambda *a, **k: (asked.append(1) or ("", "")))
check("no Word file in Documents: nothing is listed", SI.effort_files(pg) == [])
check("... and Bring in styles... goes to the file window as before", pg.bring_in(run=False) is None and asked == [1])

# ---------------------------------------------------------------- the three groups
dlg = pg.bring_in(ONE, run=False); app.processEvents()
by = {r["name"]: r for r in dlg.rows}
used = [r for r in dlg.rows if r["group"] == "used"]
check("three groups: used, custom not used, Word's built-in not used", {r["group"] for r in dlg.rows} == {"used", "custom", "builtin"}
      and by["Osprey Spare"]["group"] == "custom" and by["Osprey Base"]["group"] == "used")
check("only the used ones are ticked", all(r["keep"] == (r["group"] == "used") for r in dlg.rows) and dlg.count() == len(used), dlg.count())
check("Word's built-in group starts closed, the other two open", dlg.open == {"used": True, "custom": True, "builtin": False}
      and not any(r["group"] == "builtin" for r in dlg.shown) and by["Osprey Spare"] in dlg.shown)
check("the count at the top says how many are used and how many are not", f"{len(used)} used in the document" in dlg.top.text()
      and "1 custom" in dlg.top.text() and "Word's built-in" in dlg.top.text(), dlg.top.text())
check("the row of a base says what it comes with", "It comes with Osprey Body" in by["Osprey Base"]["words"], by["Osprey Base"]["words"])
check("nothing differs yet: no answer-all box and no two ways", not dlg.all_choice.isVisibleTo(dlg) and not dlg.mode_row.isVisibleTo(dlg))
n_before = dlg.table.rowCount()
check("opening Word's built-in shows its styles, unticked", dlg.open_group("builtin") is True and dlg.table.rowCount() > n_before
      and all(not r["keep"] for r in dlg.rows if r["group"] == "builtin"))
dlg.open_group("builtin", False)
dlg.tick_all(False, "used"); app.processEvents()
check("a group's tick: none of it, and Bring in waits for a tick", dlg.count() == 0 and not dlg.b_go.isEnabled())
came = SP.tick(dlg.rows, by["Osprey Body"], True)
check("ticking a style ticks the new style it is based on", came == ["Osprey Base"] and by["Osprey Base"]["keep"])
dlg.tick_all(True, "used"); app.processEvents()
c = dlg.go(); app.processEvents()
names = sorted(pg.lib.base_of(i) for i in pg.lib.items if i["kind"] == "style")
check("the used ones come in and nothing else", c["new"] == len(used) and names == sorted(r["name"] for r in used)
      and "Osprey Spare" not in names, (c, names))


def snap():
    return json.dumps(sorted((i["id"], i.get("version"), json.dumps(pg.lib.values(i), sort_keys=True, default=str))
                             for i in pg.lib.items if i["kind"] == "style"))


# ---------------------------------------------------------------- a clash is not ticked; a follower sits under its style
before = snap()
dlg = pg.bring_in(TWO, run=False); app.processEvents()
by = {r["name"]: r for r in dlg.rows}
head, sub, body, base = by["Osprey Head"], by["Osprey Sub"], by["Osprey Body"], by["Osprey Base"]
check("a style with other values differs: not ticked, on Keep mine", head["differs"] and not head["keep"] and head["choice"] == "mine"
      and body["differs"] and not body["keep"] and body["choice"] == "mine")
check("a style that differs only through its base is a follower, not a clash of its own", sub.get("follows") == "Osprey Head"
      and head["followers"] == ["Osprey Sub"] and not body.get("follows"), (sub.get("follows"), head.get("followers")))
check("the changed style says how many follow it", head["words"] == "Osprey Head differs. 1 style that follows it will change with it.", head["words"])
check("the follower is not a row of its own until opened", sub not in dlg.shown and head in dlg.shown)
ch = dlg.table.findChildren(QComboBox, "clashChoice")
check("each style that differs has the three answers, in decision 90's words", len(ch) == 2
      and [ch[0].itemText(i) for i in range(3)] == ["Keep mine", "Take the file's, as a new version", "Keep both"])
flags = [x.text() for x in dlg.table.findChildren(QLabel, "clashFlag")]
check("yours beside the file's, with what would change", any("Size: 14 pt to 16 pt" in f for f in flags) and any("Size: 11 pt to 12 pt" in f for f in flags), flags)
check("the answer-all box and the two ways show now", dlg.all_choice.isVisibleTo(dlg) and dlg.mode_row.isVisibleTo(dlg)
      and [dlg.all_choice.itemText(i) for i in range(4)] == [SI.ALL_FIRST, "Keep mine", "Take the file's, as a new version", "Keep both"])
btn = dlg.table.findChildren(QPushButton, "followersButton")
check("the followers can be opened", len(btn) == 1 and btn[0].text() == "Show the 1 that follow it" and (btn[0].click(), "Osprey Head" in dlg.open_followers)[1]
      and sub in dlg.shown and "Follows Osprey Head" in sub["words"], [b.text() for b in btn])
check("the identical ones the document uses are ticked; the foot says two differ and stay yours", base["keep"] and base["state"] == "same"
      and "2 differ and stay yours" in dlg.n_lab.text(), dlg.n_lab.text())
c = dlg.go(); app.processEvents()
check("Keep mine on both: nothing of yours changed", snap() == before and c.get("mine") == 2 and c["variant"] == 0 and c["new"] == 0, c)

# ---------------------------------------------------------------- take the file's: the style and its follower, as new versions
dlg = pg.bring_in(TWO, run=False); app.processEvents()
by = {r["name"]: r for r in dlg.rows}
check("an answer ticks the style", dlg.answer(by["Osprey Head"], "replace") == "replace" and by["Osprey Head"]["keep"]
      and "1 of yours take the file's, and 1 that follow" in dlg.n_lab.text(), dlg.n_lab.text())
c = dlg.go(); app.processEvents()
vals = {pg.lib.base_of(i): pg.lib.values(pg.lib.latest(i["id"])) for i in pg.lib.items if i["kind"] == "style"}
vers = {n: max(int(i.get("version") or 1) for i in pg.lib.items if i["kind"] == "style" and pg.lib.base_of(i) == n) for n in vals}
check("the style took the file's as a new version, and its follower with it", c["variant"] == 2 and vals["Osprey Head"]["size"] == 16
      and vals["Osprey Sub"]["size"] == 16 and vers["Osprey Head"] == 2 and vers["Osprey Sub"] == 2, (c, vers))
check("the earlier version is kept", any(pg.lib.base_of(i) == "Osprey Head" and (pg.lib.values(i) or {}).get("size") == 14 for i in pg.lib.items))
check("the one left on Keep mine is as it was", vals["Osprey Body"]["size"] == 11 and vers["Osprey Body"] == 1 and c.get("mine") == 1)
h2 = pg.lib.latest(next(i["id"] for i in pg.lib.items if pg.lib.base_of(i) == "Osprey Head"))
check("the row keeps where the style first came from", "from Osprey two.docx" in SO.source_words(pg.lib, h2)
      and "first from Osprey one.docx" in SO.source_words(pg.lib, h2), SO.source_words(pg.lib, h2))

# ---------------------------------------------------------------- keep both, and one answer for all
dlg = pg.bring_in(TWO, run=False); app.processEvents()
by = {r["name"]: r for r in dlg.rows}
check("met again: only Osprey Body still differs", [r["name"] for r in dlg.rows if r["differs"]] == ["Osprey Body"])
check("one box answers every one that differs", dlg.answer_all("both") == 1 and by["Osprey Body"]["choice"] == "both" and by["Osprey Body"]["keep"]
      and dlg.all_choice.currentIndex() == 0 and "1 come in beside yours" in dlg.n_lab.text(), dlg.n_lab.text())
c = dlg.go(); app.processEvents()
names = sorted(pg.lib.base_of(i) for i in pg.lib.items if i["kind"] == "style")
b1 = pg.lib.values(pg.lib.latest(next(i["id"] for i in pg.lib.items if pg.lib.base_of(i) == "Osprey Body")))
b2 = pg.lib.values(next(i for i in pg.lib.items if pg.lib.base_of(i) == "Osprey Body 2"))
check("Keep both: the file's comes in beside yours under a numbered name; yours is as it was", c.get("both") == 1 and "Osprey Body 2" in names
      and b1["size"] == 11 and b2["size"] == 12, (c, names))

# ---------------------------------------------------------------- into a set that holds the name with other values
rfp = SL.new_set(pg.lib, "RFP volume")
SL.add_to_set(pg.lib, rfp["id"], [next(i["id"] for i in pg.lib.items if pg.lib.base_of(i) == "Osprey Body")])
r = SP.judge(pg.lib, [x for x in SP.read(TWO) if x["name"] == "Osprey Body"], rfp["id"])
check("the set's own style of the name differs: the same three answers, on Keep mine", r[0]["differs"] and r[0]["clash"] and r[0]["choice"] == "mine" and not r[0]["keep"])
SP.answer(pg.lib, r, r[0], "replace")
SP.retarget(pg.lib, r, None)
check("picking another set keeps an answer already given", r[0]["choice"] == "replace" and r[0]["keep"])

# ---------------------------------------------------------------- the effort's Word files are offered first
w.open_effort("Kestrel"); app.processEvents()
lb = DV.Library(w.ws.p("documents")).load()
lb.add(TWO, [], doc_name="Osprey template"); lb.add(os.path.join(A.BASE_DIR, "test_samples", "Kestrel_Program_Manual.pdf"), [], doc_name="Program manual")
lb.save()
w.go("styles"); app.processEvents()
files = SI.effort_files(pg)
check("the Word files in the effort's Documents, by purpose; a PDF is not offered", len(files) == 1 and files[0][1] == "Osprey template"
      and files[0][0] == "Customer Doc" and files[0][2].lower().endswith(".docx"), files)
asked.clear()
dlg = pg.bring_in(run=False, pick=files[0][2]); app.processEvents()
src = pg.source_dialog
texts = [src.list.item(i).text().strip() for i in range(src.list.count())]
check("the window lists them under their purpose and reads the one picked, with no file window", asked == [] and dlg is not None
      and texts[0] == "Customer Doc" and texts[1].startswith("Osprey template") and os.path.basename(dlg.path) == os.path.basename(files[0][2]), texts)
check("its buttons: Another file..., Cancel, Read its styles", [b.text() for b in src.findChildren(QPushButton)] == ["Another file...", "Cancel", "Read its styles"])
dlg.reject()
check("Another file... goes to the file window", pg.bring_in(run=False, pick="") is None and pg.source_dialog.path == "")

# ---------------------------------------------------------------- 4.110.0 (FS4): the styles brought in are written as rows
import prodrules as PRL                                       # (was: the workbook is not marked to be written; rewritten at
_c = PRL.load(w.config_dir)["company"]                        # Nicholas's word of 2026-12-04, "Rewrite the 21 checks")
_rows = set(_c.get("style_defs") or {}) | set(((_c.get("book_meta") or {}).get("Styles") or {}).get("_held") or {})
check("the styles brought in are written as rows of the Styles tab, and the workbook is marked to be written",
      bool(TLB.state(w.config_dir).get("dirty")) and {"Osprey Body", "Osprey Base"} <= _rows, (TLB.state(w.config_dir), sorted(_rows)))
check("the earlier contract holds for a caller that judges the old way: every row ticked, a set's clash on Update the style",
      all(x["keep"] for x in SL.against(pg.lib, SL.read_styles(ONE))) and SO.CHOICES[0] == ("replace", "Update the style"))

print(f"\n{sum(checks)} of {len(checks)} checks passed")
hangguard.end(0 if all(checks) else 1)
