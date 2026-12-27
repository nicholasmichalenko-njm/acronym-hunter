"""3.50.0 the Quick Parts and Layout screens, offscreen: every item previews (Word's picture when Word drew it, the
app's sketch otherwise, never a blank); Quick Parts by their categories with their pages, on their one page (4.363.0);
Layout's covers drawn from their kept page; Draw with Word runs in the background, one Word job at a time, and keeps
Quick Parts' pages by the window. Word is stood in for. Fictional content."""
import os, shutil, sys, tempfile, threading, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import templatelib as TL, libcats as LC, libimport as LI, libpreview as LP, prodrules as PRL, prodtemplate as PT
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow, RAIL

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
from skqt.mainwin import TABS as _TABS
check("Team lists Standards, its tabs Styles (3.94.0), Formatting, Layout (3.75.0) and Parts (3.87.0 Section designs; Quick Parts since 3.98.0)",
      [k for k, _t in dict(__import__("skqt.mainwin", fromlist=["x"]).RAIL)["Template"]] == ["styles", "prodstd", "designs"] and "formatstd" not in _TABS)   # 4.126.0: Check a Draft is a Quick tool   # 4.28.0: the Templates group     # 3.98.0: Quick Parts in Parts     # 3.87.0: Section designs
# a template with Quick Parts, a cover and sections, imported into the library
from _qpfixture import with_glossary
QP_SRC = os.path.join(tmp, "Kestrel Master.dotx")
with_glossary(os.path.join(HERE, "pefix", "data", "PE_Master_Effort_Template.dotx"), QP_SRC, table_hdr=True)
std = PRL.for_effort(tempfile.mkdtemp()); std["variables"]["marking"] = "Kestrel restriction"
SRC = os.path.join(tmp, "Kestrel Volume.dotx")
shutil.copyfile(PT.make(std, tempfile.mkdtemp(), "").copy, SRC)
w.go("designs"); w.designs_page.show_quick(); app.processEvents()      # 4.363.0: one Quick Parts page
qp = w.designs_page
from skqt import partrow, partvalues


def quick_part():
    return next(i for i in qp.lib.items if i["kind"] == "quickpart")


for path in (QP_SRC, SRC):
    ib = w.layoutstd_page.import_file(path, run=False)
    ib.take(); ib.reject()
qp.refresh(); app.processEvents()
first = quick_part()
kinds = [qp.tabs.tabData(i) for i in range(qp.tabs.count())]
for i, k in enumerate(kinds):
    qp.tabs.setCurrentIndex(i); app.processEvents()
    if any(x[2:] == first["id"] for x in qp.row_ids):
        break
one = next(x for x in qp.row_ids if x[2:] == first["id"])
cats = [qp.cat.itemData(r) for r in range(1, qp.cat.count())]
check("Quick Parts lists its numbered categories", cats and all(c for c in cats), cats)
partrow.word_menu(qp, one, "09 Kestrel moved", "docParts"); app.processEvents()
check("Word Menu... moves a Quick Part to another category", TL.Library(cfg).menu_of(TL.Library(cfg).get(first["id"]))[0] == "09 Kestrel moved")
check("Pages It Fills... types its pages", partvalues.pages(qp, [one], 3) and partvalues.words(qp.lib, qp.lib.get(first["id"])).endswith("fills 3 pages (typed)"),
      partvalues.words(qp.lib, qp.lib.get(first["id"])))

# Draw with Word, one job at a time, pages kept by the window
from skqt import qpjobs
gate = threading.Event()
fake_png = os.path.join(tmp, "word.png"); QImage(40, 50, QImage.Format_RGB32).save(fake_png)


def fake_draw(_p, _s):
    gate.wait(10)
    lib = TL.Library(cfg)
    return {first["id"]: LP.keep_png(lib, lib.get(first["id"]), fake_png)}, {first["id"]: 4}


job = partrow.draw(qp, [first["id"]], fn=fake_draw)
second = w.layoutstd_page.draw_word([first["id"]], fn=fake_draw)
check("Draw with Word runs in the background; a second Word job waits its turn", job is not None and second is None and job in qpjobs.RUNNING)
gate.set()
t0 = time.time()
while qpjobs.RUNNING and time.time() - t0 < 10:
    app.processEvents(); time.sleep(0.02)
app.processEvents()
check("Word's picture is kept once drawn, and its pages with it", TL.Library(cfg).get(first["id"]).get("pages") == 4
      and partvalues.words(TL.Library(cfg), TL.Library(cfg).get(first["id"])).endswith("fills 4 pages (measured)"))

# ---- Layout
w.go("layoutstd"); app.processEvents()
lay = w.layoutstd_page
lcats = [lay.cats.item(r).text() for r in range(lay.cats.count())]
check("Layout lists its categories with counts (3.90.0: covers, title pages and back covers are in Section designs)",
      {t for k, _t, _ks in LC.CATEGORIES["layout"] for t in [_t] if k not in lay.moved} <= {c.split(" (")[0] for c in lcats}, lcats)   # 4.28.0: in Page Layout's one list
cov = next((i for i in lay.lib.items if i["kind"] == "cover"), None)
check("the imported cover is in Layout > Covers", cov is not None and LC.place(lay.lib, cov) == ("layout", "covers"))
if cov is not None:
    lay.select(cov["id"]); app.processEvents()
    w.go("designs"); app.processEvents()
    import sectiondesigns as SDZ
    check("3.90.0: the imported cover moved to Section designs", any(x.get("library_family") == cov.get("family", cov["id"])
                                                                   for x in SDZ.designs(cfg, "cover")), SDZ.designs(cfg))
blank = []
for lib_key, page in (("formatting", w.formatstd_page), ("layout", lay)):
    w.go({"formatting": "formatstd", "layout": "layoutstd"}[lib_key]); app.processEvents()
    for it in [i for i in page.lib.items if LC.place(page.lib, i)[0] == lib_key and LC.place(page.lib, i)[1] not in getattr(page, "moved", ())]:
        page.select(it["id"]); app.processEvents()
        img = page.picture.grab().toImage()
        bg = img.pixel(3, 3)
        drawn = sum(1 for x in range(10, img.width() - 10, 3) for y in range(10, img.height() - 30, 3) if img.pixel(x, y) != bg)
        if page.picture.it is None or img.isNull() or drawn < 20:
            blank.append((it["kind"], it["name"]))
check("every item previews (no blank picture)", not blank, blank)
check("the sketch says Word can draw it when it can", any(LP.word_can(i) for i in lay.lib.items))

w.close()
n = sum(checks)
print(f"QT LIBRARY SCREENS {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.stdout.flush()
__import__("hangguard").end(0 if n == len(checks) else 1)
