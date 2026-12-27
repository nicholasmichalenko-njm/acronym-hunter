"""4.357.0 offscreen (open item 280; his picks 2026-12-27 on the pressure test's results page): clearer screens.
I2 "Say each thing once": a notice is not said again in the status bar, stays up long enough to read, and the count on
Decide's tab says what it counts. I4 "Clean up Ctrl+K": one line for each page, by the menu's names. I5 "Give Shred's four
tabs their own titles". I7 "One main button on Setup": only the way in while there are no sections. I9 "Name every field
for a screen reader", and the faintest text dark enough. I10 "Offer a backup once". I11 "Put the empty message where the
eye is" on Documents. I12 "Show full names in Submission Check". Fictional (Kestrel)."""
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
A.CONFIG_DIR = os.path.join(tmp, "appconfig"); os.makedirs(A.CONFIG_DIR)
A.SETTINGS_FILE = os.path.join(tmp, "settings.json"); A.CHOICES_FILE = os.path.join(tmp, "choices.json")
import effort as E
from PySide6.QtWidgets import (QAbstractSpinBox, QApplication, QComboBox, QLineEdit, QMessageBox, QPlainTextEdit, QPushButton,
                               QStyleOptionViewItem)
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D, helpcenter as HC, menudef as MD
from skqt.mainwin import MainWindow, TITLES

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1400, 900); w.show()


def pump(n=5):
    for _ in range(n):
        app.processEvents(); time.sleep(0.01)


def primaries(page):
    return [b.text() for b in page.findChildren(QPushButton) if b.isVisible() and b.property("kind") == "primary"]


w.open_effort("Kestrel"); pump(20)

# ---- I2: a notice is said once
w.status("Reading the drafts"); w.toast("Kestrel Program Office added."); pump()
check("I2: a notice is not said again in the status bar, and the line before it is not left there",
      w.toaster.isVisible() and w.toaster.text() == "Kestrel Program Office added." and w.statusBar().currentMessage() == "",
      w.statusBar().currentMessage())
short = w.toaster.timer.interval()
w.toast("Kestrel Program Office added to the effort list. " * 3); pump()
check("... a long notice stays up longer, as the status bar no longer keeps it", w.toaster.timer.interval() > short >= 2600,
      (short, w.toaster.timer.interval()))
from skqt import offthread as OT
w.toast("3 documents added."); OT._hide_note(w); pump()
check("I2: a notice put away under the cover of a long job is kept in the status bar", not w.toaster.isVisible()
      and w.statusBar().currentMessage() == "3 documents added.", w.statusBar().currentMessage())
w.toaster.show_text("2 terms added & kept.", 6000, link="Undo", on_link=lambda: None); OT._hide_note(w); pump()
check("... one with a link too, in its own words", w.statusBar().currentMessage() == "2 terms added & kept.", w.statusBar().currentMessage())
from skqt import acrmove as MV


class Op:                                                # what decided() needs of the page, with no find open
    pass


w.go("acronyms"); pump(20)
op = w.acronym_page.onpage
MV.decided(op, "Added to the effort list", line="KPO added to the effort list.", move=False); pump()
check("I2: after a decision the line beside the page says it, with no notice over it",
      op.undo_lab.text() == "KPO added to the effort list." and not w.toaster.isVisible(), w.toaster.text())
from skqt import acrtabcount as TW
check("I2: the count on Decide's tab says what it counts", TW.tip("acronyms", 141) == "141 terms to decide, in every document read"
      and TW.tip("acronyms", 1) == "1 term to decide, in every document read" and TW.tip("acronyms", 0) == "", TW.tip("acronyms", 141))
import draftread as DR
said = DR.said(w.ws, {"volume": "Technical Volume", "at": "2026-12-20T11:02", "file": "Kestrel.docx"}, finds=71)
check("... and a draft's own count says it is that draft's", "71 finds to decide in this draft are on Decide." in said, said)

# ---- I4: Ctrl+K
f = HC.Finder(w)
pages = [e for e in f.entries if e[0] == "Page"]
names = [e[1] for e in pages]
check("I4: one line for each page, no name twice", len(names) == len(set(names)) and len(names) > 20,
      sorted(n for n in names if names.count(n) > 1))
want = [t for k, t in MD.TABS["assign"] if k != "assign"]
check("... a tab is named with what it stands under", all(f"Shred > {t}" in names for t in want), names)
check("... in the menu's words, none of the old names", not [n for n in names if n in ("Response Setup", "Assign", "Dashboard", "Global Standards")], names)
f.box.setText("matrix"); pump()
check("... the page named comes first", "Shred > Matrix" in f.list.item(0).text(), [f.list.item(i).text() for i in range(min(4, f.list.count()))])
f.close()

# ---- I5: Shred's four tabs
for key, title in MD.TABS["assign"]:
    w.go(key); pump()
    above = "" if key == "assign" else "Shred"
    check(f"I5: {title} is titled {title}" + (", with Shred above it" if above else ""),
          w.page_title.text() == title and w.page_crumb.text().upper() == above.upper(), (w.page_crumb.text(), w.page_title.text()))
w.go("structpass"); pump()
check("... a page opened from one says Shred above its name", w.page_crumb.text() == "Shred" and w.page_title.text() not in ("", "Shred"), (w.page_crumb.text(), w.page_title.text()))

# ---- I7: Setup
w.go("setups"); pump(10)
sp = w.setups_page
check("I7: with no sections Setup has one main button, the next step", primaries(sp) == ["Use these sections"], primaries(sp))
check("... no counts", not [p.text() for p in (sp.p_secs, sp.p_lead, sp.p_due) if p.isVisible()])
bar = [b.text() for b in sp.bar.visible_commands()] + (["More"] if sp.bar.b_more.isVisible() else []) + (["Export"] if sp.bar.b_export.isVisible() else [])
check("... and in the bar the two ways in and More", bar == ["Bring in an outline...", "Choose the Word template...", "More"], bar)
left = [a.text() for a in sp.bar.more_menu.actions() if a.isVisible() and a.text()]
check("... and in More only what works before there are sections", left == ["Edit as text / Start from", "Setup styles...", "Outline layouts..."], left)
sp.heads.setPlainText("1 Technical Approach\n  1.1 Understanding\n2 Management Approach"); sp.use_headings(); pump(10)
bar = [b.text() for b in sp.bar.visible_commands()]
check("I7: with sections, Make the setup is the one main button and the rest is back", primaries(sp) == ["Make the setup"] and len(bar) == 5
      and sp.bar.b_more.isVisible() and sp.bar.b_export.isVisible() and sp.p_secs.isVisible() and sp.p_secs.text() == "3 sections",
      (primaries(sp), bar, sp.p_secs.text()))
sp.show_view("sections"); pump()
check("... the Sections view counts who writes what", sp.p_lead.isVisible() and sp.p_due.isVisible(), (sp.p_lead.text(), sp.p_due.text()))
kept, w.review.M.outline = w.review.M.outline, []
sp.refresh(); pump()
check("... the last section taken out: the counts go again", not [p.text() for p in (sp.p_secs, sp.p_lead, sp.p_due) if p.isVisible()]
      and primaries(sp) == ["Use these sections"], ([p.text() for p in (sp.p_secs, sp.p_lead, sp.p_due) if p.isVisible()], primaries(sp)))
w.review.M.outline = kept; sp.refresh(); sp.show_view("preview"); pump()

# ---- I9: every field has a name
bare = []
for key in TITLES:
    if w.blocked(key):
        continue
    w.go(key); pump(2)
    for x in w.stack.currentWidget().findChildren(QLineEdit) + w.stack.currentWidget().findChildren(QComboBox) \
            + w.stack.currentWidget().findChildren(QAbstractSpinBox) + w.stack.currentWidget().findChildren(QPlainTextEdit):
        if x.isVisible() and not isinstance(x.parentWidget(), (QComboBox, QAbstractSpinBox)) and not x.accessibleName().strip():
            bare.append((key, type(x).__name__, getattr(x, "placeholderText", lambda: "")() or getattr(x, "currentText", lambda: "")()))
check("I9: every chooser, search box and number on every page has a name for a screen reader", not bare, bare)


def lum(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def ratio(a, b):
    a, b = sorted((lum(a), lum(b)), reverse=True)
    return (a + 0.05) / (b + 0.05)


for look in (D.LIGHT, D.DARK):
    low = {k: round(ratio(look["faint"], look[k]), 2) for k in ("bg", "surface", "surface2") if ratio(look["faint"], look[k]) < 4.5}
    check(f"I9: the faintest grey text reads at 4.5 to 1 or better ({'light' if look is D.LIGHT else 'dark'})", not low, low)

# ---- I10: a backup, offered once
w.go("overview"); pump(10)
ov = w.overview_page
check("I10: with no backup folder Overview offers one", ov.backup_offer.isVisible() and "backed up" in ov.backup_offer.say.text(), ov.backup_offer.say.text())
check("... and the status bar does not say it too", "Backups are off" not in w.statusBar().currentMessage())
ov.backup_offer.no.click(); pump()
check("I10: Not Now turns it down, and it is kept", not ov.backup_offer.isVisible() and (A.load_settings() or {}).get("backup_offer") == "no")
ov.refresh(); pump()
check("... it is not offered again", not ov.backup_offer.isVisible())
st = A.load_settings(); st.pop("backup_offer"); A.save_settings(st); ov.refresh(); pump()
w.safety.test_dir = os.path.join(tmp, "Backups"); os.makedirs(w.safety.test_dir); ov.refresh(); pump()
check("I10: once a folder is set there is nothing to offer", not ov.backup_offer.isVisible())
w.safety.test_dir = None

# ---- I11: Documents with nothing in it
w.go("library"); pump(10)
lib = w.library_page
check("I11: with no documents there is no empty table, and the way in is on the page", not lib.table.isVisible() and lib.empty.isVisible())
mid = lib.empty.title.mapTo(lib, lib.empty.title.rect().center()).y()
check("... where the eye is, not at the foot", mid < lib.height() * 0.6, (mid, lib.height()))
src = os.path.join(tmp, "Kestrel_SOW.docx")
from docx import Document
d = Document(); d.add_heading("Statement of Work", 1); d.add_paragraph("The Kestrel ground segment shall link each site."); d.save(src)
from PySide6.QtWidgets import QDialog
from skqt import adddocs as AD
AD.AddDialog.exec = lambda dlg: QDialog.Accepted
lib.add([src]); t0 = time.time()
while (lib.running() or not lib.lib.all) and time.time() - t0 < 20:
    pump()
pump(20)
check("I11: with a document the table is back and the message is gone", lib.table.isVisible() and not lib.empty.isVisible() and lib.foot.isVisible())

# ---- I12: Submission Check, two long names that differ at the end
vols = []
for n in ("I_Technical_and_Management_Approach_Final_Rev_A", "I_Technical_and_Management_Approach_Final_Rev_B"):
    p = os.path.join(tmp, f"Kestrel_Ground_Segment_Recompete_Proposal_Volume_{n}.docx")
    d = Document(); d.add_heading("1 Technical Approach", 1); d.add_paragraph("The approach."); d.save(p); vols.append(p)
w.go("finalcheck"); pump()
fc = w.finalcheck_page
fc.add_volumes(vols); w.resize(1000, 800); fc.check(); pump(20)


def whole(view, index):
    """The row is tall enough for every line of the name at the column's width."""
    o = QStyleOptionViewItem(); view.initViewItemOption(o); o.rect = view.visualRect(index)
    need = view.itemDelegateForIndex(index).sizeHint(o, index)
    return view.visualRect(index).height() >= need.height() and need.width() <= view.visualRect(index).width() + 1


ix = [fc.vols.model().index(r, 0) for r in range(2)]
check("I12: the Word file's whole name shows on its row", all(whole(fc.vols, i) for i in ix) and all(fc.vols.rowHeight(r) > 40 for r in range(2)),
      [(fc.vols.rowHeight(r), fc.vols.columnWidth(0)) for r in range(2)])
check("... the file's name itself is as it was", [fc.vols.item(r, 0).text() for r in range(2)] == [os.path.basename(p) for p in vols])
check("... and both rows are in view", fc.vols.viewport().height() >= sum(fc.vols.rowHeight(r) for r in range(2)),
      (fc.vols.viewport().height(), [fc.vols.rowHeight(r) for r in range(2)]))
tops = [fc.tree.topLevelItem(i) for i in range(fc.tree.topLevelItemCount())]
rows = [t for t in tops if "Rev_" in t.text(0)]
check("I12: the volume's whole name shows on its row of the report", len(rows) == 2 and all(whole(fc.tree, fc.tree.indexFromItem(t)) for t in rows),
      [t.text(0) for t in tops])

print(f"{sum(checks)}/{len(checks)}")
hangguard.end(0 if all(checks) else 1)
