"""4.321.0 (QA-2): the customer's answers on their own view of Customer Q&A, offscreen: a Q&A file in Documents is offered, never read by
itself; read, ours are filled in and every other company's is listed; one the app is unsure of asks; each pick needs what it
needs and goes where it says (the matrix, the author's packet, the Wall of Truth); the Overview's line counts what is left; only
the proposal manager, or the question's owner, reviews. Fictional (Kestrel)."""
import os, shutil, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, ROOT)
os.environ["QT_QPA_PLATFORM"] = "offscreen"; os.environ["AH_TEST"] = "1"; os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D
import custqa as Q, docversions as DV, effort as E, effortrec as R, kickoff as KO, matrixdesign as MD, office_pdf as OP, qaanswers as QA, roleaccess as RA, walloftruth as WT, workspace as W
OP.available = lambda: False
checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


app = QApplication([]); D.apply(app)
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
eff = os.path.join(tmp, "Kestrel"); os.makedirs(eff)
path = os.path.join(eff, "Kestrel_Effort_List.xlsx"); L = E.EffortList(path, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=path)
W.Workspace(W.data_dir_for(path), "Kestrel").set("outline_text", "Volume I Technical\n1.1 Technical Approach\n1.2 Risk")
from skqt import mainwin as MW, modes, custqaanswers as CA
modes.save(hide_other_roles=False)
w = MW.MainWindow(app, cfg, A.APP_VERSION); w.resize(1440, 900); w.show(); app.processEvents()
w.open_effort("Kestrel"); app.processEvents()


def wait(cond, secs=120):
    t = time.time()
    while not cond() and time.time() - t < secs:
        app.processEvents(); time.sleep(0.02)
    return cond()


w.read_page.read([os.path.join(A.BASE_DIR, "test_samples", "rfp_walk", "Section_L_print.pdf")], os.path.join(eff, "Kestrel_Compliance_Matrix.xlsx"))
check("the matrix is made", wait(lambda: w.review is not None and w.stack.currentWidget() is w.assign_page))
M = w.review.M
it = M.items[2]; it["decision"] = "Keep"
import compliance as C
sec = C.outline_label(M.outline[1])
import setupdoc as SD
SD.place(M, it["id"], sec) if hasattr(SD, "place") else None
rec = lambda: R.Record(w.ws.root)
see = lambda page: (w.go(page), app.processEvents())
r = rec()
ids = [Q.add(r, "Will the Government accept a 25-page Volume II?", sid=it["id"]), Q.add(r, "Is CDRL A003 due monthly or quarterly?", owner="Dana Reyes"),
       Q.add(r, "Does an alternate site at Point Alder count against the page limit, and may we propose one?")]
for i in ids:
    Q.update(r, i, status="Submitted")
lib = DV.Library(w.ws.p("documents")).load()
src = os.path.join(tmp, "Q&A Set 1.xlsx"); shutil.copy(os.path.join(ROOT, "test_samples", "qa", "qa_set.xlsx"), src)
d, v = lib.add(src, [{"text": "Questions and answers"}], dtype="Q&A")[:2]
lib.save()

see("overview")
ov, cp = w.overview_page, w.custqa_page
check("a Q&A file in Documents: the Overview says so", ov.questions.text() == "Questions to the Customer: Answers are in, not read yet" and ov.questions.loud, ov.questions.text())
check("... and nothing read it by itself", not Q.get(rec(), ids[0]).get("answer"))
ov.questions.btn.click(); app.processEvents()
av = cp.answers
was_rows = av.none.text()
from skqt.doctypeui import type_box
check("empty: it says where a document's kind is set, by the words the app has for it (4.356.0, D58)", "Details..." in was_rows and "Kind" in was_rows
      and "Q&A" in [x.itemText(i) for x in [type_box("")] for i in range(x.count())] and "with the type Q&A" not in was_rows, was_rows)
check("Open goes to the answers", w.stack.currentWidget() is cp and av.isVisibleTo(w) and not cp.table.isVisibleTo(w))
check("the file is offered", cp.offer.isVisibleTo(w) and "Q&A Set 1.xlsx" in cp.offer.says.text(), cp.offer.says.text())
cp.offer.read_btn.click(); app.processEvents()
check("one click reads it", not cp.offer.isVisibleTo(w) and Q.get(rec(), ids[0])["answer"] == "No. Volume II remains at 20 pages." and av.table.rowCount() == 6, av.table.rowCount())
check("ours are first", [x["mine"] for x in av.rows] == [True, True, False, False, False, False])
if os.environ.get("SHOT_DIR"):
    app.processEvents(); w.grab().save(os.path.join(os.environ["SHOT_DIR"], "answers_open.png"))

# ---- the first: explains a requirement
av.select("q:" + ids[0]); app.processEvents()
check("its card: whose, the question, the answer and the file", "Your question 1" in av.whose.text() and "25-page" in av.question.text() and av.answer.text().startswith("No. Volume II") and "Q&A Set 1.xlsx" in av.source.text())
check("no pick is made for them, and Save waits for one", not av.pick() and not av.save_btn.isEnabled())
av.radios["explains"].click(); app.processEvents()
check("the requirement the question was asked about is there", av.req.currentData() == it["id"] and av.save_btn.isEnabled(), av.req.currentText())
if os.environ.get("SHOT_DIR"):
    app.processEvents(); w.grab().save(os.path.join(os.environ["SHOT_DIR"], "answers_explains.png"))
av.req.setEditText("nothing like it"); app.processEvents()
check("words that are no requirement do not count", not av.save_btn.isEnabled())
av.req.setCurrentIndex(av.req.findData(it["id"])); app.processEvents()
av.save_btn.click(); app.processEvents()
check("saved, and on to the next", QA.get(rec(), "q:" + ids[0])["pick"] == "explains" and av.key == "q:" + ids[1], av.key)
line = "Customer's answer (Q&A Set 1.xlsx, question 1): No. Volume II remains at 20 pages."
ctx = MD.effort_ctx(w.ws)
for layout in ("outline", "sentences"):
    des = MD.clean(dict(MD.DEFAULT if layout == "outline" else MD.SENTENCES))
    cells = [c for row in MD.rows(M, des, ctx)[1] for c in row]
    check(f"the matrix has it with the requirement ({layout})", any(line in str(c) and it["text"][:30] in str(c) for c in cells),
          ([c for c in cells if it["text"][:30] in str(c)], [c for c in cells if "Customer's answer" in str(c)], ctx.get("answers"), it["id"]))
check("... and the matrix's own words are not touched", "_said" not in it and line not in it["text"])
labs = SD.item_sections(M, it)
check("... and the author's packet", labs and [x["answer"] for x in KO.section_pack(rec(), M, labs[0])["qa"]] == ["No. Volume II remains at 20 pages."], labs)
see("assign"); w.assign_page.select(it["id"]); wait(lambda: getattr(w.assign_page.sel_bar, "answers", None), 5)
f = w.assign_page.sel_bar
check("... and Shred's menu, under what it is marked as", [x.text() for x in getattr(f, "answers", [])] == [line], [x.text() for x in getattr(f, "answers", [])])
see("custqa"); cp.view("answers"); app.processEvents()

# ---- a fact
fact = next(x for x in av.rows if "ground stations does" in x["question"])
av.select(fact["key"]); av.radios["fact"].click(); app.processEvents()
check("a fact asks what it is and how we write it, and fills in neither", av.fact.text() == "" and av.value.text() == "" and not av.save_btn.isEnabled())
av.fact.setText("Ground stations in operation"); av.value.setText("4"); app.processEvents(); av.save_btn.click(); app.processEvents()
check("... it is on the Wall of Truth", [(t["label"], t["value"]) for t in WT.items(rec())] == [("Ground stations in operation", "4")])

# ---- one it is unsure of
ask = next(x for x in av.rows if "Point Alder" in x["question"])
av.select(ask["key"]); app.processEvents()
check("one it is unsure of: asked, with ours beside it, and no picks yet", av.ask_box.isVisibleTo(w) and not av.pick_box.isVisibleTo(w) and len(av.ask_btns) == 2 and "alternate site" in av.ask_box.findChildren(type(av.whose))[1].text(), ask)
if os.environ.get("SHOT_DIR"):
    app.processEvents(); w.grab().save(os.path.join(os.environ["SHOT_DIR"], "answers_ask.png"))
av.ask_btns[0].click(); app.processEvents()
check("this is ours: it is our question now, still to review", av.key == "q:" + ids[2] and Q.get(rec(), ids[2])["status"] == "Answered" and av.pick_box.isVisibleTo(w), av.key)

# ---- who may
was = w.profile
w.profile = lambda: (RA.AUTHOR if hasattr(RA, "AUTHOR") else "Author", "own")
from skqt import sharedfacts as SF
me = SF.who; SF.who = lambda: "Dana Reyes"
av.select("q:" + ids[2]); app.processEvents()
check("a role that is not the proposal manager does not review", not av.radios["nothing"].isEnabled() and av.may_line.isVisibleTo(w))
av.select("q:" + ids[1]); app.processEvents()
check("... but a question's owner reviews that one", av.radios["nothing"].isEnabled() and not av.may_line.isVisibleTo(w))
av.radios["nothing"].click(); av.save_btn.click(); app.processEvents()
check("... nothing for us", QA.get(rec(), "q:" + ids[1])["pick"] == "nothing")
w.profile = was; SF.who = me

see("overview")
check("the Overview counts what is left", ov.questions.text().endswith("Answers in, 3 to review"), ov.questions.text())
check("... as a link to them (4.378.0, D103)", '<a href="review">3 to review</a>' in ov.questions.says.text(), ov.questions.says.text())
see("custqa")
while av.table.rowCount():
    av.select(av.rows[0]["key"]); av.radios["nothing"].click(); av.save_btn.click(); app.processEvents()
check("none left: it says so", av.none.isVisibleTo(w) and "reviewed" in av.none.text(), av.none.text())
av.filter.setCurrentIndex(1); app.processEvents()
check("All lists every one, with what it does", av.table.rowCount() == 6 and av.table.item(0, 3).text().startswith("Explains a Requirement"), [av.table.item(k, 3).text() for k in range(av.table.rowCount())])
av.select("q:" + ids[0]); app.processEvents()
check("a reviewed one shows its pick and can be changed", av.pick() == "explains" and av.req.currentData() == it["id"])
av.radios["nothing"].click(); av.save_btn.click(); app.processEvents()
check("... and the matrix drops it", not QA.notes(rec()))
see("overview")
check("reviewed: the line is quiet", not ov.questions.loud and ov.questions.text().endswith("All 3 answered"), ov.questions.text())

# ---- a file that is not one, and a file nobody can read
see("custqa")
p2 = os.path.join(tmp, "Q&A cover letter.docx"); shutil.copy(os.path.join(ROOT, "test_samples", "Kestrel_Design_Note.docx"), p2)
lib = DV.Library(w.ws.p("documents")).load(); lib.add(p2, [{"text": "Cover letter"}], dtype="Q&A"); lib.save()
cp.refresh(); app.processEvents(); cp.offer.read_btn.click(); app.processEvents()
check("a file with none in it: said, and it can be set aside", cp.offer.isVisibleTo(w) and "No questions and answers" in cp.offer.says.text(), cp.offer.says.text())
cp.offer.skip_btn.click(); app.processEvents()
check("... Not This One", not cp.offer.isVisibleTo(w) and not CA.files(w, rec()))
cp.view("ours"); app.processEvents()
check("Our Questions is one click away", cp.table.isVisibleTo(w) and cp.table.rowCount() == 3 and not av.isVisibleTo(w))
print(f"QT QAANSWERS 43210 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.stdout.flush()
import hangguard
hangguard.end(0 if all(checks) else 1)
