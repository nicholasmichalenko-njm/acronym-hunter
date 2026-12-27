"""3.58.0 Final Check, offscreen. Check and Submit holds one menu item, Final Check, whose tabs are the report,
Submission Check and Final Checks; a volume's PDF is set once beside its Word file; pages that do not count are ticked
out per volume; Check gives every volume its eight sections; Export writes the Excel report and records it in the effort
record. Fictional content."""
import os, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
sys.path.insert(0, HERE)

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


app = QApplication([]); theme.apply(app)
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
from skqt import mainwin as MW
check("Submit holds Submission Check (MP1)", ("deliverables", "Submit") in dict(MW.RAIL)["Effort"] and ("finalcheck", "Submission Check") in MW.TABS["deliverables"])   # 4.61.0
check("4.91.0: the two older pages are no longer its tabs; MP1: Submit's tabs", [k for k, _t in MW.TABS["deliverables"]] == ["deliverables", "finalcheck", "postsub"])
w = MW.MainWindow(app, cfg, A.APP_VERSION); w.resize(1400, 900); w.show(); app.processEvents()
import unfiled as UF
w.work_on(UF.NAME); app.processEvents()
w.rail_go("finalcheck"); app.processEvents()
fp = w.finalcheck_page
check("the menu item opens the report, with its tabs", w.stack.currentWidget() is fp and w._tab_keys == ["deliverables", "finalcheck", "postsub"])
w.go("checks"); app.processEvents()
check("4.91.0: Checks in detail is a tab only while it is open, after the report", w.stack.currentWidget() is w.checks_page and w._tab_keys == ["deliverables", "finalcheck", "checks", "postsub"]
      and w.step_btns["deliverables"].isChecked())
w.go("finalcheck"); app.processEvents()
check("no volumes yet: one sentence and one button (4.91.0)", fp.check() == [] and fp.none.isVisibleTo(w) and not fp.rcard.isVisibleTo(w) and not fp.top.isVisibleTo(w))

# a volume: Word file and PDF
from pdfmake import make_pdf, PAGES as pages   # noqa: E402  (the engine test's fictional PDF)
docx = os.path.join(tmp, "Volume I Technical.docx")
WNS = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
with zipfile.ZipFile(docx, "w") as z:
    z.writestr("[Content_Types].xml", '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>')
    z.writestr("word/document.xml", f'<w:document {WNS}><w:body><w:p><w:r><w:t>1 Technical Approach</w:t></w:r></w:p></w:body></w:document>')
pdf = make_pdf(os.path.join(tmp, "Volume I Technical.pdf"), pages)
fp.add_volumes([docx]); app.processEvents()
check("the volume listed, its PDF not set", fp.vols.rowCount() == 1 and fp.vols.item(0, 1).text() == "not set"
      and fp.vols.item(0, 2).text() == "every page counts")
fp.vols.selectRow(0)
fp.set_pdf(pdf)
check("Set the PDF: kept beside the Word file", fp.vols.item(0, 1).text() == "Volume I Technical.pdf"
      and w.ws.get("final_pdfs", {}).get(docx) == pdf)
fp.set_exclude(["cover", "toc"])
check("Pages that do not count: kept per volume", fp.vols.item(0, 2).text() == "The cover, The table of contents"
      and w.ws.get("final_exclude", {}).get(docx) == ["cover", "toc"])
got = fp.check()
import finalcheck as FC
check("Check: the volume's eight sections, after Outline and Template (4.92.0)", got and {x["section"] for x in got[0]["lines"]} == set(FC.FIRST + FC.SECTIONS),
      {x["section"] for x in got[0]["lines"]} if got else None)
top = next(fp.tree.topLevelItem(i) for i in range(fp.tree.topLevelItemCount()) if fp.tree.topLevelItem(i).text(0) == "Volume I Technical")
check("the report tree: the volume, its sections and lines", top.text(0) == "Volume I Technical" and top.childCount() == 10)
check("... and the Format rules section says what the checks worked from (4.47.1)", [x for x in got[0]["lines"] if x["check"] == "Working from" and x["section"] == "Format rules" and "Global version" in x["detail"]], [x for x in got[0]["lines"] if x["section"] == "Format rules"])
check("the counts in the pills", fp.p_fail.text().endswith("fail") and fp.p_pass.text().endswith("pass"))
pl = [x for x in got[0]["lines"] if x["check"] == "Pages against the limit"][0]
check("the page count leaves out what was ticked", "5 of 7 pages counted" in pl["detail"], pl["detail"])
out = fp.export(os.path.join(tmp, "Submission Check.xlsx"))
check("Export writes the report", os.path.isfile(out))
import effortrec as R
ev = R.Record(w.ws.root).events(kinds=["check"])
check("... and records it in the effort record", ev and ev[0]["text"].startswith("Submission Check: 1 volume"), ev[:1])
# 4.356.0 (D62): the time left, on the page that says what is ready
import datetime
check("no due date: no time left is said", not fp.p_left.isVisibleTo(w))
rec = R.Record(w.ws.root); now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None, microsecond=0)
import tzones as TZ
z = next(iter(k for k in ("America/New_York", "US/Eastern", "ET", "Eastern") if TZ.valid(k)))
at = next(now + datetime.timedelta(minutes=k) for k in range(-1500, 1500, 1)
          if TZ.to_utc(now + datetime.timedelta(minutes=k), z) == now + datetime.timedelta(hours=2))
rec.data["due"], rec.data["zone"] = at.isoformat(timespec="seconds"), z; rec.save()
fp.refresh(); app.processEvents()
check("two hours before the customer's due time, the page says how long is left", fp.p_left.isVisibleTo(w)
      and fp.p_left.text() in ("1 hour 59 minutes left", "2 hours left"), fp.p_left.text())
fp.say_left(now + datetime.timedelta(hours=3))
check("... and says when it has passed", fp.p_left.text() == "The due time has passed", fp.p_left.text())
check("the page is no wider for it", w.width() == 1400, w.width())
check("guide topic and title", "finalcheck" in __import__("skqt.guide", fromlist=["TOPIC"]).TOPIC
      and "finalcheck" in __import__("skqt.pagetitles", fromlist=["TITLES"]).TITLES)
w.close()
n = sum(checks)
print(f"QT FINAL CHECK {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.stdout.flush()
__import__("hangguard").end(0 if n == len(checks) else 1)
