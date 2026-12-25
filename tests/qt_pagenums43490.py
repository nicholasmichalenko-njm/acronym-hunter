"""4.349.0 offscreen (XP-2 and XP-4 of open item 272): the Page Numbers page. He sets 4-39 and I-4 and sees both on the
sample pages and in the contents; a part with numbers of its own; an effort's own; a draft checked and put right in a copy.
Fictional (Kestrel)."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ.update(QT_QPA_PLATFORM="offscreen", AH_TEST="1", SK_SANDBOX_TEMP="temp_qt", SK_THEME="light")
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import effort as E, effortset as ES, globalsets as GSS, prodrules as PRL
from PySide6.QtWidgets import QApplication
from skqt import design as theme, mainwin as MW, setplace as SP
from pagedrafts import PAGE, RIGHT, draft

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
reg = E.Registry(os.path.join(cfg, "efforts.json"))
d = os.path.join(tmp, "Kestrel"); os.makedirs(d); p = os.path.join(d, "Kestrel_Effort_List.xlsx")
L = E.EffortList(p, "Kestrel"); L.pending = True; L.save(); reg.put("Kestrel", path=p)
GSS.ensure(cfg); GSS.start(cfg, p, "efforts")
app = QApplication([]); theme.apply(app)
w = MW.MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 1000); w.show(); app.processEvents()
bar, vis = w.std_bar, lambda b: b.isVisibleTo(w)
pump = lambda: [app.processEvents() for _ in range(4)]
shot = lambda n: os.environ.get("SK_SHOTS") and w.grab().save(os.path.join(os.environ["SK_SHOTS"], n + ".png"))


def choose(box, value):
    i = box.findData(value); assert i >= 0, value
    box.setCurrentIndex(i); box.activated.emit(i); pump()


def wait(pg):
    t = time.time()
    while pg.timer.isActive() and time.time() - t < 90:
        app.processEvents(); time.sleep(0.02)
    pump()


# ------------------------------------------------------------------ a Global set
SP.open_set(w, ""); pump()
check("Page Numbers is beside Page Layout", vis(bar.b_nums) and vis(bar.b_layout))
bar.b_nums.click(); pump()
pg = w.pages["pagenums"]
nums = lambda k: [x["number"] for x in pg.strip.pages if x["part"] == k]
toc = lambda: [pg.toc.itemAtPosition(i, 2).widget().text() for i in range(3)]
check("it opens on the set, with a way back", w.stack.currentWidget() is pg and w.page_title.text() == "Efforts Page Numbers" and vis(bar.b_back) and not vis(bar.b_nums), w.page_title.text())
check("one row a part, with a real example", [(b.name.text(), b.num.text()) for b in pg.part_rows.values()][:4] == [("Cover", "None"), ("Front matter", "i"), ("Response", "4-39"), ("Appendices", "A-1")],
      [(b.name.text(), b.num.text()) for b in pg.part_rows.values()])
check("the response is picked", pg.f["name"].text() == "Response" and pg.f["section"].isChecked() and vis(pg.f["look"]) and not vis(pg.b_out) and not vis(pg.b_reset))
shot("1_global")
choose(pg.f["look"], "upperRoman")
check("I-4: the pages, the contents and the row", nums("body")[2] == "IV-1" and toc() == ["III-1", "IV-1", "A-1"] and pg.part_rows["body"].num.text() == "IV-39", (nums("body"), toc()))
with ES.as_set(""):
    check("saved as it is picked", PRL.load(cfg)["company"]["heading_numbering"]["levels"][0]["fmt"] == "upperRoman")
check("and said", pg.said.text().startswith("Saved."), pg.said.text())
choose(pg.f["separator"], "period"); check("the mark between", nums("body")[2] == "IV.1")
pg.f["section"].click(); pump()
check("no section number: its rows go", not vis(pg.f["look"]) and not vis(pg.f["separator"]) and vis(pg.f["restart"]) and pg.part_rows["body"].num.text() == "39")
pg.f["section"].click(); choose(pg.f["look"], "decimal"); choose(pg.f["separator"], "hyphen")
check("4-39 again", pg.part_rows["body"].num.text() == "4-39" and nums("body") == ["3-1", "3-2", "4-1", "4-2"], nums("body"))
pg.f["before"].setText("Page "); pg.f["before"].setModified(True); pg.f["before"].editingFinished.emit(); pump()
check("words before it: on the page, never in the contents", nums("body")[0] == "Page 3-1" and toc()[0] == "3-1")
pg.part_rows["cover"].click(); pump()
check("the cover has none: only what applies shows", not vis(pg.f["section"]) and not vis(pg.f["restart"]) and not pg.f["starts"].isEnabled() and pg.part_rows["cover"].isChecked())

pg.part_rows["body"].click(); pg.b_add.click(); pump()
check("Add a Part: after the one picked, open to name", pg.f["name"].text() == "New Part" and vis(pg.b_out) and list(pg.part_rows)[3] == pg.sel, list(pg.part_rows))
pg.f["name"].setText("Cost Notes"); pg.f["name"].setModified(True); pg.f["name"].editingFinished.emit(); pump()
choose(pg.f["fmt"], "upperRoman")
check("named, with numbers of its own", pg.card.title.text() == "Cost Notes" and nums(pg.sel) == ["Page I", "Page II"], nums(pg.sel))
choose(pg.f["starts"], "style:Heading 1")
check("a place another part starts at is refused, in words", "Response starts there" in pg.said.text() and pg.f["starts"].currentData() != "style:Heading 1", pg.said.text())
pg.b_out.click(); pump(); check("Take Out This Part", "Cost Notes" not in [b.name.text() for b in pg.part_rows.values()] and pg.sel == "body")
bar.b_back.click(); pump(); check("Back to Formatting", w.stack.currentWidget() is w.pages["setfmt"])

# ------------------------------------------------------------------ an effort's own
w.open_effort("Kestrel"); pump(); w.rail_go("prodstd"); pump(); bar.b_nums.click(); pump()
check("the effort's own page, starting from its set", w.page_title.text() == "Kestrel Page Numbers" and nums("body")[0] == "3-1" and not vis(pg.b_reset), (w.page_title.text(), nums("body")))
choose(pg.f["separator"], "enDash")
check("a change is the effort's", nums("body")[0] == "3\u20131" and vis(pg.b_reset))
with ES.as_set(""):
    check("and the set keeps its own", next(x for x in PRL.load(cfg)["company"]["pagination"]["parts"] if x["key"] == "body")["numbers"]["separator"] == "hyphen")
shot("2_effort")
pg.b_reset.click(); pump(); check("Undo This Effort's Changes", nums("body")[0] == "3-1" and not vis(pg.b_reset))

# ------------------------------------------------------------------ a draft
one = draft(("Management", "Heading 1", [PAGE], RIGHT), ("Technical", "Heading 1", [PAGE], {"chapStyle": "1"}),
            ("Staffing", "Heading 1", [("STYLEREF 1 \\s", "3"), "-", PAGE], {"start": "1"}),
            ("Cost Notes", "Heading 1", [("STYLEREF 1 \\s", "4"), "-", PAGE], RIGHT))
was = open(one, "rb").read()
pg.pick_draft(one); wait(pg)
check("Check a Draft: each section, should read and reads", pg.stack.currentIndex() == 1 and pg.check_said.text() == "3 sections to look at." and vis(pg.b_fix) and not vis(pg.b_open), pg.check_said.text())
shot("3_check")
pg.fix(open_list=[]); wait(pg)
check("Fix Page Numbers in a Copy", pg.check_said.text().startswith("Fixed in a copy. The draft is not changed.") and all(r["ok"] for r in pg.check_rows) and vis(pg.b_open), pg.check_said.text())
check("... the draft is as it was", open(one, "rb").read() == was and os.path.isfile(pg.copy) and pg.copy != one)
shot("4_fixed")
pg.b_back.click(); pump(); check("Back to Page Numbers", pg.stack.currentIndex() == 0)
bad = os.path.join(tmp, "Not a draft.docx"); open(bad, "wb").write(b"no")
pg.pick_draft(bad); wait(pg); check("a file that cannot be read is said", "could not be read" in pg.check_said.text() and not vis(pg.b_fix), pg.check_said.text())
w.close()
print(f"QT PAGE NUMBERS 43490 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
