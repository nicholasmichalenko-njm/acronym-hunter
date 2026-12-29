"""TR2 (4.162.0): the slim reader trainer, offscreen (2.72.0's five steps became four). The rail has Samples, Check,
Teach and Keep it?; each step has one main button and at most five commands (house rule 8); the Trainer and Updates are
under More. Samples adds past matrices and learns from every effort this PC knows whose sensitivity allows it, with no
folder to pick; Check lists only the lines worth a look, with Keep, Drop and Fix the text; Teach runs on a worker thread
and changes nothing until Keep; Keep it? shows before and after, Keep uses the new reader, Put back returns to the one
before, and Share with everyone writes one .skknow; the GPU kit package and the kit's result; Measure's switches and the
separate Load, Export and Undo buttons are gone."""
import os, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
os.environ["AH_OCR_ENGINE"] = "tesseract"
import app_gui as A
A.TRAINING_APP = True
import corrections as CO
import compliance as CM
from PIL import Image
tmp = tempfile.mkdtemp()
A.CONFIG_DIR = os.path.join(tmp, "config"); os.makedirs(A.CONFIG_DIR)
A.DATA_DIR = os.path.join(tmp, "data")                    # TR2: the fixes kept from efforts start empty each run
A.CHOICES_FILE = os.path.join(tmp, "config", "choices.json"); A.SETTINGS_FILE = os.path.join(tmp, "settings.json")
A.KNOWLEDGE_INFO_FILE = os.path.join(A.CONFIG_DIR, "knowledge_installed.json")
A.KNOWLEDGE_BACKUP_DIR = os.path.join(A.CONFIG_DIR, "knowledge_backups")
A.MODELS_DIR = os.path.join(A.CONFIG_DIR, "models")
A.DB_FILE = os.path.join(tmp, "db.csv"); open(A.DB_FILE, "w", encoding="utf-8").write("Term,Category,Definition,Action\nSOW,Acronym,Statement of Work,Include\nTT&C,Acronym,\"Telemetry, Tracking and Command\",Include\n")
A.OCR_FIXES_FILE = os.path.join(A.CONFIG_DIR, "ocr_corrections.csv"); A.OCR_IGNORE_FILE = os.path.join(A.CONFIG_DIR, "ocr_ignore.csv")
A.COMPLIANCE_LEARNED_FILE = os.path.join(A.CONFIG_DIR, "compliance_learned.json")
open(A.OCR_FIXES_FILE, "w", encoding="utf-8").write("Misread,Correct,Note\nTT8C,TT&C,\n")
CO.set_dir(os.path.join(tmp, "team_td"))
img = Image.new("RGB", (80, 24), "white")
for i in range(40):
    CO.save_sample(img, f"TT&C link {i}", f"TT8C link {i}", 0.5, "Deck.pptx (Slide 2)", (0, 0, 80, 24))
import studio as _ST                  # 2.74.0: line names carry the time, so one run in ~70 set none aside
while not any(_ST.in_test_set(x["rel"]) for x in CO.samples()) and _ST.TEST_SHARE < 100:
    _ST.TEST_SHARE += 5
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D
from skqt.trainingwin import TrainingWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info)


def matrix(name, n):
    text = "L.4 Technical Volume\n" + " ".join([f"The Offeror shall describe item {i} of the thermal design." for i in range(n)] +
                                               [f"Background paragraph {i} explains the history of the office." for i in range(n)])
    M = CM.Matrix(os.path.join(tmp, name), "K")
    M.items = CM.extract([("Section L.docx", [("Page 1", text)])])
    M.outline = CM.parse_outline("Volume I\n1.1 Thermal\n1.2 History")
    for it in M.items:
        if "shall" in it["text"]:
            it["decision"], it["map"] = "Keep", "1.1 Thermal"
        elif "Background" in it["text"]:
            it["decision"] = "Drop"
    M.save()
    return M.path


app = QApplication([]); D.apply(app)
w = TrainingWindow(app); w.resize(1360, 880); w.show(); app.processEvents()
w.declare_answer = 0                   # 2.97.0: the test matrices carry no marking: declared General business
check("four steps on the rail", list(w.step_btns) == ["samples", "check", "teach", "keep"], list(w.step_btns))
from skqt.commandbar import MAX
check("each step: one main button, at most five commands", all(b.main is not None and len(b.commands) <= MAX
      and sum(1 for c in b.commands if c.property("kind") == "primary" or c is b.main) == 1 for b in w.bars.values()), list(w.bars))
acts = [a.text() for a in w.more_menu.actions()]
check("the Trainer and Updates are under More", acts == ["Box text by hand (the Trainer)", "Updates and security"], acts)
names = {b.text() for b in w.findChildren(QPushButton)}
check("Measure's switches and Load, Export and Undo are gone", not names & {"Run the tests", "Load trained models...",
      "Export Knowledge Pack...", "Undo last knowledge change", "4 Measure", "5 Build the pack"}, names & {"Run the tests"})
res = w.gather_matrices([matrix("Kestrel_Matrix.xlsx", 20), matrix("Osprey_Matrix.xlsx", 18)])
g = w.lbl_samples.text()
check("Samples: matrices learned, lines counted", [n for _f, n in res] == [40, 36] and "Past compliance matrices: 2" in g
      and "Corrected lines: 40" in g, g)
# Learn from every effort on this PC: no folder to pick; only an effort at most CUI with its sensitivity set
import effort as E, workspace as W, effortrec as R, branding as BR, efftrain as ET, secure, sensitivity as S
from types import SimpleNamespace
reg = E.Registry(os.path.join(A.CONFIG_DIR, "efforts.json"))
for name, sens in (("Kestrel", "CUI"), ("Osprey", "")):
    d = os.path.join(tmp, name); os.makedirs(d)
    lp = os.path.join(d, f"{name}_Effort_List.xlsx"); L = E.EffortList(lp, name); L.pending = True; L.save()
    root = W.data_dir_for(lp); os.makedirs(root, exist_ok=True)
    if sens:
        BR.set_identity(R.Record(root), sensitivity=sens)
    secure.EFFORT_LEVEL = S.CUI
    ET.add(SimpleNamespace(ws=SimpleNamespace(root=root), effort=object()), "misread", "KSTR", "KSTL", [f"{name}.pdf (p.1)"])
    reg.put(name, path=lp)
secure.EFFORT_LEVEL = -1
got = w.learn_effort(ask=False)
check("Learn from every effort: no folder, only the allowed effort", got["efforts"] == 1 and got["new"] == 1 and got["fixes"] == 1
      and "Osprey" in w.left_out and "Fixes from efforts: 1" in w.lbl_samples.text(), (got, w.lbl_samples.text()))
check("... the same fix twice counts once", w.learn_effort(ask=False)["new"] == 0)
# Check: the lines worth a look (here every picture is blank)
w.go("check"); app.processEvents()
check("Check: the lines worth a look, with why", w.table.rowCount() == 40 and w.table.item(0, 0).text() == "Picture blank"
      and "worth a look" in w.lbl_check.text(), w.lbl_check.text())
w.table.selectRow(0); app.processEvents()
rel = w.selected()[0]
check("a line's picture and texts on the side", w.pic.pixmap() is not None and not w.pic.pixmap().isNull()
      and "Read as: TT8C" in w.lbl_pic.text(), w.lbl_pic.text())
w.set_rejected(True, [rel])
check("Drop: never taught, shown as Dropped", next(x for x in CO.samples() if x["rel"] == rel)["rejected"]
      and any(w.table.item(r, 4).text() == "Dropped" for r in range(w.table.rowCount())))
w.set_rejected(False, [rel])
check("Keep puts it back", not next(x for x in CO.samples() if x["rel"] == rel)["rejected"])
check("Fix the text", w.fix_text(rel, "TT&C link fixed") and next(x for x in CO.samples() if x["rel"] == rel)["text"] == "TT&C link fixed")
# Teach
w.go("teach"); app.processEvents()
check("Teach says how many lines there are to teach", "40 lines to teach" in w.lbl_teach.text(), w.lbl_teach.text())

# 4.373.0 (PR-4): practice words from the lists ticked, none until ticked
check("one tick for each list, none ticked, each with how many it holds", [(k, b.isChecked()) for k, b in w.practice.items()] == [("acronyms", False), ("units", False), ("parts", False)]
      and w.practice["acronyms"].text() == "Acronyms and abbreviations (2)", [b.text() for b in w.practice.values()])
check("a list with nothing in it cannot be ticked", not w.practice["units"].isEnabled())
import tess_train as TT
_real, asked = TT.train, {}


def _train(*a, **k):
    asked.update(k, there=all(os.path.isfile(p) for p, _t in k["practice"]))
    return {"better": True}


TT.train = _train
w._default_train(lambda *_a: None)
check("nothing ticked: only the corrected lines are taught", not asked["practice"] and not asked["checks"])
w.practice["acronyms"].click()
check("the tick is kept", __import__("studio").load_state(A.CONFIG_DIR)["practice"] == ["acronyms"])
w._default_train(lambda *_a: None)
check("ticked: practice pictures are drawn for the teaching, with a set held back by type", len(asked["practice"]) >= 200 and asked["there"] and len(asked["checks"]) == 6, len(asked["practice"]))
check("... and are gone when it ends", not any(os.path.exists(p) for p, _t in asked["practice"]))
TT.train = _real


def fake_better(say):
    say("Training the new reader", 0.5)
    say("Testing it on held-out lines", 0.96)
    return {"better": True, "model": os.path.join(tmp, "model", "acronym.traineddata"), "samples": 40, "check_lines": 8,
            "words_correct_before_pct": 80.0, "words_correct_after_pct": 92.5, "chars_correct_before_pct": 95.0,
            "chars_correct_after_pct": 98.0, "date": "2026-10-28", "fixed_examples": [("TT&C link 3", "TT8C link 3")],
            "new_mistakes": []}


loaded = []
A.load_trained_models = lambda folder: loaded.append(folder) or ["acronym.traineddata"]
w.train_fn = fake_better
r = w.improve(wait=True)
check("Teach the reader runs on a worker thread and changes nothing yet", r and r.get("better") and not loaded
      and w.stack.currentWidget() is w.pages["keep"], w.stage.text())
check("Keep it?: before and after, and Keep is offered", "80% before, 92% after" in w.lbl_score.text().replace("93%", "92%")
      and "TT&C link 3" in w.lbl_score.text() and w.btn_keep.isEnabled(), w.lbl_score.text())
check("Keep uses the new reader on this PC", w.keep_reader() and loaded == [os.path.join(tmp, "model")] and not w.btn_keep.isEnabled())
w.train_fn = lambda say: {"better": False, "samples": 40, "check_lines": 8, "words_correct_before_pct": 90.0,
                          "words_correct_after_pct": 88.0}
loaded.clear()
w.improve(wait=True)
w.train_fn, was_fn = (lambda say: {"better": False, "samples": 40, "check_lines": 8, "words_correct_before_pct": 90.0, "words_correct_after_pct": 95.0, "practice_lines": 400,
                                   "worse": ["Small print"], "types": [{"type": "Small print", "before": 90.0, "after": 80.0, "lines": 40}]}), w.train_fn
w.improve(wait=True)
check("a type of picture that got worse is named, and there is nothing to keep", w.lbl_keep.text() == "Nothing to keep. The new reader reads these worse than the one you have: small print." and not w.btn_keep.isEnabled()
      and "80% after (worse)" in w.lbl_score.text(), w.lbl_keep.text())
w.train_fn = was_fn; w.improve(wait=True)
check("not better: nothing to keep", not loaded and not w.btn_keep.isEnabled() and "Not better" in w.lbl_keep.text(), w.lbl_keep.text())
w.train_fn = lambda say: (_ for _ in ()).throw(RuntimeError("lstmtraining stopped"))
w.improve(wait=True)
check("a failure says so and leaves the reader alone", "lstmtraining stopped" in w.lbl_score.text()
      and w.stage.text().startswith("Stopped") and w.btn_teach.isEnabled())
rep = w.prepare_package(show=False)
check("Make a GPU kit package", "Training package written to" in rep, rep.splitlines()[0])
kit = os.path.join(tmp, "kit_out"); os.makedirs(kit)
w.load_models(kit)
check("Bring back the kit's result: held for Keep", w.btn_keep.isEnabled() and "GPU kit" in w.lbl_keep.text() and not loaded)
w.keep_reader()
check("... and Keep uses it", loaded == [kit])
tp = w.open_trainer()
check("Box text by hand: the Trainer is a page of this window", w.stack.currentWidget() is w.trainer and tp is w.trainer
      and not any(b.isChecked() for b in w.step_btns.values()))
# Share with everyone
w.go("keep"); app.processEvents()
pack = os.path.join(tmp, "Stationkeeper Knowledge 2026-11-03.skknow")
info = w.build_pack(pack)
check("Share with everyone writes one .skknow with the areas kept", info and zipfile.is_zipfile(pack), w.statusBar().currentMessage())
# TR4 (4.163.0): with a linked folder it can write to, Share with everyone puts the reader there as the next version
import readerfolder as RF
linked = os.path.join(tmp, "Linked"); os.makedirs(linked)
info = w.build_pack(linked=linked)
check("... into the linked folder as reader version 1, which this PC already has", info and info.get("shared") == 1
      and RF.read(RF.where(linked), 1) and RF.in_use(A.CONFIG_DIR) == 1 and "version 1" in w.statusBar().currentMessage(),
      w.statusBar().currentMessage())
# a colleague's Stationkeeper takes it by itself and says so
from types import SimpleNamespace
from skqt import readerview as RV
import globalfolder as GF
said, took = [], []
real_install = A.install_knowledge_pack
A.install_knowledge_pack = lambda p: took.append(p)
GF.folder = lambda settings=None: linked
other = SimpleNamespace(config_dir=os.path.join(tmp, "colleague"), status=said.append)
check("a colleague's PC takes the shared reader and says so in the status line", RV.check(other) and took == [RF.pack_path(RF.where(linked), 1)]
      and "now in use" in said[-1] and "Put back the reader" in said[-1], said)
check("... once", RV.check(other) == "" and len(took) == 1)
A.install_knowledge_pack = real_install
w.close()
n = sum(checks)
print(f"QT TRAINING PASS ({n}/{len(checks)})" if n == len(checks) else f"QT TRAINING FAIL ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
