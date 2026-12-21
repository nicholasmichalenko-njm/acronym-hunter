"""TL1-TL3 (4.272.0 to 4.274.0, open item 217; reader training direction, "Training library in Stationkeeper", his card
answers of 2026-12-21 09:00 to 09:11 MT): the Training library without windows. Lines are read from every allowed effort
(sensitivity set, at most CUI) and from the library's own folder; a line with no picture is not shown; Taught yet says
Sent, In the trainer or Not yet; Fix the text and Remove act where the line is kept. A session reads pictures with both
readers, least sure first (the readers disagreeing halves the score, a line only docTR found comes first), keeps every
answer as a sample where its line came from, survives a restart, comes back to skipped lines, refuses files whose
sensitivity is not set or above CUI, and deletes its pictures when it ends. Send to the trainer carries the loose lines.
The SCIF build leaves every new module out. Fictional (Kestrel, Osprey)."""
import json, os, sys, tempfile, zipfile
from types import SimpleNamespace
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
import secure, sensitivity as S
import efftrain as ET, trainlib as TL, trainsession as TS, trainpack as TP, workspace as W, effort as E, effortrec as R
import branding as BR, scifbuild as SB
from PIL import Image, ImageDraw

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


tmp = tempfile.mkdtemp()
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
data = os.path.join(tmp, "data"); os.makedirs(data)
img = Image.new("RGB", (60, 18), "white")
secure.ACTIVE = False
reg = E.Registry(os.path.join(cfg, "efforts.json"))


def effort(name, sens):
    d = os.path.join(tmp, name); os.makedirs(d)
    lp = os.path.join(d, f"{name}_Effort_List.xlsx")
    L = E.EffortList(lp, name); L.pending = True; L.save()
    root = W.data_dir_for(lp); os.makedirs(root, exist_ok=True)
    if sens:
        BR.set_identity(R.Record(root), sensitivity=sens)
    reg.put(name, path=lp)
    return root


k_root = effort("Kestrel", "CUI")
o_root = effort("Osprey", "")                          # no sensitivity set: left out
secure.EFFORT_LEVEL = S.CUI
s = SimpleNamespace(ws=SimpleNamespace(root=k_root), effort=object())
a = ET.add(s, "misread", "KSTR", "KSTL", ["Kestrel_SOW.pdf (p.2)"], crop=img)
b = ET.add(s, "confirmed", "TWTA", "TWTA", ["Kestrel_SOW.pdf (p.3)"], crop=img)
c = ET.add(s, "missed", "", "KQ-9", ["Kestrel_SOW.pdf (p.4)"])     # no picture: not a library line
ET.add_at(o_root, "misread", "OSPR", "OSPY", ["x"], crop=img)

# ------------------------------------------------------------------ TL1: the library's lines
srcs, left = TL.sources(reg, data)
check("allowed efforts and the loose folder are the sources", [n for n, _r in srcs] == ["Kestrel", TL.LOOSE], srcs)
check("an effort with no sensitivity set is left out", left == ["Osprey"], left)
rows = TL.rows(srcs, sent={a["id"]})
check("picture lines only (a missed term with no picture is not shown)", sorted(r["id"] for r in rows) == sorted([a["id"], b["id"]]))
r_a = next(r for r in rows if r["id"] == a["id"]); r_b = next(r for r in rows if r["id"] == b["id"])
check("a sent line says Sent, the other Not yet", r_a["taught"] == "Sent" and r_b["taught"] == "Not yet")
check("a line from an effort says which", r_a["from"] == "Kestrel" and os.path.isfile(r_a["crop"]))
check("the trainer's ids say In the trainer",
      next(r for r in TL.rows(srcs, sent={a["id"]}, trainer={a["id"]}) if r["id"] == a["id"])["taught"] == "In the trainer")
c2 = TL.counts(rows)
check("counts: 2 lines, 1 waiting, 2 that teach", c2 == {"lines": 2, "waiting": 1, "teach": 2}, c2)
st = TL.reader_state(cfg, data)
check("no report and no shared reader: nothing claimed", st == {"lines": None, "score": None, "version": None}, st)
os.makedirs(os.path.join(data, "training_data", "model"))
with open(os.path.join(data, "training_data", "model", "training_report.json"), "w") as f:
    json.dump({"train_lines": 120, "words_correct_after_pct": 93.5}, f)
st = TL.reader_state(cfg, data)
check("the trainer's report gives the lines and the score", st["lines"] == 120 and st["score"] == 93.5, st)
got = TL.fix(r_b, "TWTA-2")
check("Fix the text: a confirmed line fixed differently becomes a misread with the new text",
      got and got["kind"] == "misread" and got["right"] == "TWTA-2" and got["id"] == b["id"])
got = TL.fix(r_b, "TWTA")
check("... and fixed back to what was read is confirmed again", got and got["kind"] == "confirmed")
check("Fix the text refuses an empty text", TL.fix(r_b, "  ") is None)
crop_a = r_a["crop"]
check("Remove takes the line and its picture out of the effort", TL.remove(r_a) and not os.path.isfile(crop_a)
      and all(x["id"] != a["id"] for x in ET.load(k_root)))
check("SCIF-ready keeps and shows nothing", (setattr(secure, "ACTIVE", True), TL.ok())[1] is False)
secure.ACTIVE = False

# ------------------------------------------------------------------ TL2: a session
pic = Image.new("RGB", (400, 120), "white")
d = ImageDraw.Draw(pic); d.rectangle((10, 10, 200, 40), outline="black"); d.rectangle((10, 60, 200, 90), outline="black")
pfile = os.path.join(tmp, "drop.png"); pic.save(pfile)
pdf_page = os.path.join(tmp, "scan.pdf"); pic.save(pdf_page, "PDF")
docx = os.path.join(tmp, "Kestrel_Draft.docx")
with zipfile.ZipFile(docx, "w") as z:
    import io
    bb = io.BytesIO(); pic.save(bb, "PNG"); z.writestr("word/media/image1.png", bb.getvalue()); z.writestr("word/document.xml", "<w/>")
check("a picture file is one picture", len(TS.pictures(pfile)) == 1)
check("a scanned PDF page is a picture", len(TS.pictures(pdf_page)) == 1, TS.pictures(pdf_page))
check("a Word file's pictures are read from inside it", len(TS.pictures(docx)) == 1)


def first(_im):
    return [((10, 10, 200, 40), "KESTREL LINK", 0.9, "read"), ((10, 60, 200, 90), "SOW 3.1", 0.8, "read"),
            ((220, 10, 380, 40), "GND", 1.0, "second reader")]


def second(_im):
    return [((10, 10, 200, 40), "KESTREL LINK"), ((10, 60, 200, 90), "S0W 3.1")]


lines = TS.read_lines(pic, first, second)
order = [x["read"] for x in sorted(lines, key=lambda x: x["score"])]
check("least sure first: only docTR, then the readers disagreeing (halved), then the sure",
      order == ["GND", "SOW 3.1", "KESTREL LINK"], [(x["read"], x["score"]) for x in lines])
check("the disagreeing line keeps what docTR read", next(x for x in lines if x["read"] == "SOW 3.1")["other"] == "S0W 3.1")

sess = TS.Session(data)
check("files with no sensitivity set are not read", sess.start([pfile], -1, read=first, second=second) == 0)
check("files above CUI are not read", sess.start([pfile], S.SECRET, read=first, second=second) == 0)
n = sess.start([pfile], S.PROP, [("Kestrel", k_root)], read=first, second=second)
check("a session from a dropped file has its three lines", n == 3, n)
check("... least sure first", [x["read"] for x in sess.lines] == ["GND", "SOW 3.1", "KESTREL LINK"])
x = sess.next()
check("Skip comes back at the end", sess.answer(x["key"], "skipped") is True and sess.next()["read"] == "SOW 3.1")
y = sess.next()
got = sess.answer(y["key"], "fixed", "SOW 3.1a")
check("a fix saves a misread sample in the library's own folder, with its sensitivity",
      got and got["kind"] == "misread" and got["right"] == "SOW 3.1a" and got["level"] == S.PROP
      and any(z["id"] == got["id"] for z in ET.load(TL.loose_root(data))))
again = TS.Session(data)
check("the session survives a restart and picks up where it left off", again.load() and again.next()["read"] == "KESTREL LINK")
z = again.next()
got = again.answer(z["key"], "fixed", "KESTREL LINK")
check("a fix that matches the reading is a confirm", got and got["kind"] == "confirmed")
check("the skipped line comes again", again.next()["read"] == "GND")
got = again.answer(again.next()["key"], "not text")
check("Not text saves a not-text sample", got and got["kind"] == "not text")
check("then the session is done", again.next() is None and again.done() == 3)
loose_rows = TL.rows(TL.sources(reg, data)[0])
check("the session's lines are in the library as Not in an effort", sum(1 for r in loose_rows if r["from"] == TL.LOOSE) == 3)
again.end()
check("ending the session deletes its pictures and its file", not os.path.exists(os.path.join(TL.loose_root(data), TS.PICS))
      and not os.path.exists(again.path))
check("... the samples it saved stay", len(ET.load(TL.loose_root(data))) == 3)

# an effort's documents
import docversions as DV
lib = DV.Library(os.path.join(k_root, "documents"))
lib.add(docx, [], doc_name="Kestrel Draft")
lib.save()
check("an effort's documents give the session their pictures", TS.effort_files(k_root) == [os.path.abspath(docx)], TS.effort_files(k_root))
s2 = TS.Session(data)
n = s2.start([], -1, [("Kestrel", k_root)], read=first, second=second)
got = s2.answer(s2.next()["key"], "confirmed")
check("an effort line's answer is kept in that effort", n == 3 and got and any(z["id"] == got["id"] for z in ET.load(k_root))
      and "level" not in got)
s2.end()

# a picture whose words are marked above CUI is left out
def secret(_im):
    return [((10, 10, 200, 40), "SECRET//NOFORN", 0.9, "read")]


s3 = TS.Session(data)
check("a picture marked above CUI gives no lines", s3.start([pfile], S.CUI, read=secret, second=lambda _i: None) == 0)

# ------------------------------------------------------------------ TL3: Send to the trainer carries the loose lines
import app_gui as A
A.DATA_DIR = data
g = type("G", (TP.TrainingGather,), {})()
g.efforts, g.matrix = reg, None
roots = g.tp_effort_roots()
check("the library's own folder goes with Send to the trainer", TL.loose_root(data) in roots and k_root in roots, roots)
check("... and its highest sensitivity is the file's", getattr(g, "tp_top", -1) >= S.PROP)

# a samples file from another PC cannot point outside its folder
outside = os.path.join(tmp, "outside.png"); img.save(outside)
rows_ = ET.load(k_root) + [{"id": "eeeeeeeeeeee", "kind": "misread", "read": "X", "right": "Y", "where": "",
                            "crop": "training_crops/../../outside.png", "when": "2026-12-21T09:00:00"}]
W.write_json(ET.path_of(k_root), {"format": 1, "samples": rows_})
check("a picture path that leaves the folder is not shown", all(r["id"] != "eeeeeeeeeeee" for r in TL.rows([("Kestrel", k_root)])))
ET.remove_at(k_root, "eeeeeeeeeeee")
check("... and Remove never deletes it", os.path.isfile(outside))

# an answer for an effort removed since the session began is not kept (its folder is not made again)
import shutil
s4 = TS.Session(data)
s4.start([], -1, [("Kestrel", k_root)], read=first, second=second)
shutil.rmtree(k_root)
check("an effort removed since the session began gets no answer", s4.answer(s4.next()["key"], "confirmed") is None
      and not os.path.exists(k_root))
s4.end()

# ------------------------------------------------------------------ TL4: only the fixes ticked go out with a reader
import fixshare as FS, zipfile as ZF
A.CONFIG_DIR = cfg; A.OCR_FIXES_FILE = os.path.join(cfg, "ocr_corrections.csv")
A.write_ocr_fix_rows([["0RBIT", "ORBIT", ""], ["KSTR", "KSTL", "Kestrel"]])
A.SANDBOX_TEMP = tmp
pk = os.path.join(tmp, "p1.skknow"); info = A.make_knowledge_pack(pk, "t")
check("nothing ticked: no misread fix goes out", "ocr_corrections.csv" not in info["files"] and info["counts"]["ocr_fixes"] == 0, info)
FS.set_shared(cfg, ["0RBIT"])
pk = os.path.join(tmp, "p2.skknow"); info = A.make_knowledge_pack(pk, "t")
with ZF.ZipFile(pk) as z:
    body = z.read("knowledge/ocr_corrections.csv").decode("utf-8-sig")
check("only the ticked fix goes out", "0RBIT" in body and "KSTR" not in body and info["counts"]["ocr_fixes"] == 1, body)
check("the fixes on this PC stay as they were", len(A.read_ocr_fix_rows()) == 2)

# ------------------------------------------------------------------ the SCIF build
for m in ("trainlib", "trainsession", "skqt.trainlibpage", "skqt.trainsessview", "skqt.trainsend", "skqt.fixshareview"):
    check(f"the SCIF build leaves {m} out", m in SB.LEFT_OUT)
print(f"{sum(checks)}/{len(checks)} passed")
sys.exit(0 if all(checks) else 1)
