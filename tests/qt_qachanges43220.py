"""4.322.0 (QA-3): an answer that changes a requirement, offscreen: the pick asks for the requirement and starts the new direction from
the customer's words; Shred, the Matrix, the author's packet, the setup document and the lead's My Work carry it, marked; an
amendment in Documents brings the Overview's line back and lists it with the closest words; a person clears it; Submission
Check warns. Fictional (Kestrel)."""
import os, sys, tempfile, time, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, ROOT)
os.environ["QT_QPA_PLATFORM"] = "offscreen"; os.environ["AH_TEST"] = "1"; os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D
import docversions as DV, effort as E, effortrec as R, finalcheck as FC, kickoff as KO, matrixdesign as MD, mywork as MW2, office_pdf as OP, qaanswers as QA, qachanges as QC, setupdoc as SD, workspace as W
OP.available = lambda: False
checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


def shot(name):
    if os.environ.get("SHOT_DIR"):
        app.processEvents(); w.grab().save(os.path.join(os.environ["SHOT_DIR"], name + ".png"))


app = QApplication([]); D.apply(app)
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
eff = os.path.join(tmp, "Kestrel"); os.makedirs(eff)
path = os.path.join(eff, "Kestrel_Effort_List.xlsx"); L = E.EffortList(path, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=path)
W.Workspace(W.data_dir_for(path), "Kestrel").set("outline_text", "Volume I Technical\n1.1 Technical Approach\n1.2 Risk")
from skqt import mainwin as MW, modes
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
sec = C.outline_label(M.outline[1]); SD.place(M, it["id"], sec)
own = it["text"]
rec = lambda: R.Record(w.ws.root)
see = lambda page: (w.go(page), app.processEvents())
QA.take(rec(), [{"no": "4", "question": "Is the limit for Volume II 20 pages?", "answer": "The limit for Volume II is increased to 30 pages.", "ref": ""}], "Q&A Set 1.xlsx", version="v1")
key = QA.items(rec())[0]["key"]

see("custqa"); cp = w.custqa_page; cp.view("answers"); av = cp.answers; av.select(key); app.processEvents()
av.radios["changes"].click(); app.processEvents()
check("the new direction starts from the customer's words", av.direction.toPlainText() == "The limit for Volume II is increased to 30 pages." and not av.save_btn.isEnabled())
check("... and no requirement is guessed", av.req_new.currentIndex() == -1)
av.req_new.setCurrentIndex(av.req_new.findData(it["id"])); av.direction.setPlainText("Volume II may be up to 30 pages."); app.processEvents()
shot("changes_pick")
check("with both, it can be kept", av.save_btn.isEnabled())
av.save_btn.click(); app.processEvents()
line = "New direction, not in an amendment yet (Q&A Set 1.xlsx, question 4): Volume II may be up to 30 pages."
check("kept, marked", QA.notes(rec()) == {it["id"]: [line]} and it["text"] == own, QA.notes(rec()))
av.filter.setCurrentIndex(av.filter.findText("Not in an Amendment Yet")); app.processEvents()
check("the list has its own view of them", av.table.rowCount() == 1 and av.table.item(0, 3).text().endswith("not in an amendment yet"), av.table.item(0, 3) and av.table.item(0, 3).text())
check("no amendment: said, nothing to press", av.mark_box.isVisibleTo(w) and not any(b.isVisibleTo(w) for b in av.mark_btns.values()), av.mark_says.text())

cells = [str(c) for row in MD.rows(M, MD.clean(dict(MD.DEFAULT)), MD.effort_ctx(w.ws))[1] for c in row]
check("the Matrix has it beside the requirement's own words", any(line in c and own[:30] in c for c in cells))
check("the author's packet has it", KO.section_pack(rec(), M, sec)["qa"][0]["answer"] == "New direction, not in an amendment yet: Volume II may be up to 30 pages.")
M.save()
see("assign"); ap = w.assign_page; ap.select(it["id"])
check("Shred: flagged on the piece", wait(lambda: getattr(ap.sel_bar, "answers", None), 5) and ap.sel_bar.answers[0].text() == line and "Not in an amendment yet" in (ap.flag_label.text() if ap.flag_label else ""), ap.flag_label and ap.flag_label.text())
out = os.path.join(tmp, "out"); os.makedirs(out)
paths = SD.export(M, out, bins=SD.review_bins(w.ws.root))
import re
xml = "".join(zipfile.ZipFile(p).read("word/document.xml").decode("utf-8") for p in paths)
check("the setup document has it under the requirement", line in re.sub(r"<[^>]+>", "", xml).replace("&amp;", "&"))
SD.setup_of(M)
SD.set_people(M, sec, lead="Dana Reyes") if hasattr(SD, "set_people") else SD.setup_of(M).setdefault("people", {}).update({sec: {"lead": "Dana Reyes"}})
M.save(); w.ws.set("compliance_path", M.path)
mine = MW2.for_effort("Kestrel", {"path": path}, "Dana Reyes")
check("the section's lead sees it in My Work", [x["text"] for x in mine["items"] if x["kind"] == "direction"] == [f"{sec}: Volume II may be up to 30 pages."], mine)
check("... and nobody else", not [x for x in MW2.for_effort("Kestrel", {"path": path}, "Pat Lee")["items"] if x["kind"] == "direction"])

see("overview"); ov = w.overview_page
check("the Overview says it quietly", ov.questions.text() == "Questions to the Customer: 1 requirement not in an amendment yet" and not ov.questions.loud, ov.questions.text())
lib = DV.Library(w.ws.p("documents")).load()
p = os.path.join(tmp, "Amendment 0002.docx"); open(p, "wb").write(b"x")
d = lib.add(p, [{"text": "This amendment changes Section L."}, {"text": "Volume II is limited to 30 pages."}], dtype="Amendment")[0]; lib.save()
see("custqa"); see("overview")
check("an amendment comes in: the line stands out", ov.questions.text().endswith(f"Amendment 0002 is in, 1 requirement to check against it") and ov.questions.loud, ov.questions.text())
check("... the checks are a link to their own list (4.378.0, D103)", ov.questions.says.text().count("<a ") == 1 and '<a href="check">1 requirement to check</a>' in ov.questions.says.text(), ov.questions.says.text())
ov.questions.says.linkActivated.emit("review"); app.processEvents(); one = av.filter.currentIndex()
ov.questions.says.linkActivated.emit("check"); app.processEvents()
check("... review opens Not Reviewed Yet, check opens Not in an Amendment Yet", (one, av.filter.currentText()) == (0, "Not in an Amendment Yet"), (one, av.filter.currentText()))
see("overview"); ov.questions.btn.click(); app.processEvents()
check("Open goes to them", av.isVisibleTo(w) and av.key == key and av.mark_box.isVisibleTo(w) and av.table.rowCount() == 1)
check("the amendment and its closest words are there", "Amendment 0002" in av.mark_says.text() and "Volume II is limited to 30 pages." in av.mark_near.text(), (av.mark_says.text(), av.mark_near.text()))
shot("changes_amendment")
hh = av.table.horizontalHeader()
check("every column of the list is in view", hh.length() <= av.table.viewport().width(), (hh.length(), av.table.viewport().width()))
import roleaccess as RA
was = w.profile; w.profile = lambda: ("Author", "own"); av.select(key); app.processEvents()
check("only the proposal manager clears it", not any(b.isEnabled() for b in av.mark_btns.values()))
w.profile = was; av.select(key); app.processEvents()
ctx = w.finalcheck_page.whole_context([], {}) if hasattr(w, "finalcheck_page") else {}
check("Submission Check warns", any(x["check"] == "Requirements changed by an answer" and x["status"] == FC.HUMAN for x in FC.whole(ctx)["lines"]), list(ctx))
av.mark_btns["not_in"].click(); app.processEvents()
check("Not in This One: still marked, not asked again for it", QC.marked(rec(), it["id"]) and not QC.due(rec(), lib))
see("overview"); check("... and the line is quiet again", not ov.questions.loud, ov.questions.text())
see("custqa"); cp.view("answers"); av.filter.setCurrentIndex(1); av.select(key); app.processEvents()
check("a mark can still be cleared later", av.mark_btns["in"].isVisibleTo(w) and av.mark_btns["in"].isEnabled())
av.mark_btns["in"].click(); app.processEvents()
check("It Is in the Amendment: the mark is off, the answer stays", QA.notes(rec())[it["id"]][0].startswith(f"Customer's answer, now in Amendment 0002"), QA.notes(rec()))
av.filter.setCurrentIndex(1); av.select(key); app.processEvents()
check("... and it can be marked again", av.unclear_btn.isVisibleTo(w))
av.unclear_btn.click(); app.processEvents()
check("... marked again", QC.marked(rec(), it["id"]))
print(f"QT QACHANGES 43220 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.stdout.flush()
import hangguard
hangguard.end(0 if all(checks) else 1)
