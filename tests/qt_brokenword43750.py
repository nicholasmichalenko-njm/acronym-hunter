"""4.375.0 offscreen (error E41): a Word file that is damaged or cut short does not stop Submission Check. It brought
"Stationkeeper hit a problem" and no report. Now the volume's part says the file can't be read and why, the other volumes
are checked, and a damaged part inside a file that opens costs only its own line. Fictional (Kestrel)."""
import os, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import hangguard
hangguard.arm("QT BROKEN WORD 43750")
import app_gui as A
import docx
import finalcheck as FC
from pdfmake import make_pdf, PAGES
from PySide6.QtWidgets import QApplication
from skqt import design as D
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info, flush=True)


GOOD = os.path.join(tmp, "Volume I Technical.docx")
d = docx.Document(); d.add_heading("1 Technical Approach", 1); d.add_paragraph("The Kestrel ground segment hands off each pass. TBD"); d.save(GOOD)


def cut(name):
    out = os.path.join(tmp, name)
    with open(GOOD, "rb") as f, open(out, "wb") as g:
        b = f.read(); g.write(b[:len(b) // 2])
    return out


def part(name, broken):
    """GOOD again with one part inside it cut off."""
    out = os.path.join(tmp, name)
    with zipfile.ZipFile(GOOD) as a, zipfile.ZipFile(out, "w") as b:
        for n in a.namelist():
            x = a.read(n)
            b.writestr(n, x[:len(x) // 2] if n == broken else x)
    return out


def scarred(name):
    """GOOD with some bytes changed in the middle of the packed text: it opens, and one part does not unpack."""
    out = os.path.join(tmp, name)
    with zipfile.ZipFile(GOOD) as z:
        at = z.getinfo("word/styles.xml").header_offset + 400
    b = bytearray(open(GOOD, "rb").read()); b[at:at + 40] = b"\0" * 40
    with open(out, "wb") as f:
        f.write(b)
    return out


RECIPES = [{"name": "Page", "codes": ["PAGE"], "bookmark": ""}]
CUT, BODY = cut("Volume II Management.docx"), part("Volume III Past Performance.docx", "word/document.xml")
PDF = make_pdf(os.path.join(tmp, "Volume II Management.pdf"), PAGES)


def one(path, pdf="", **ctx):
    try:
        return FC.run({"name": os.path.splitext(os.path.basename(path))[0], "docx": path, "pdf": pdf}, ctx)
    except Exception as e:  # noqa: BLE001
        return {"lines": [], "counts": {FC.FAIL: 0}, "error": type(e).__name__}


def line(r, chk):
    return next((x for x in r["lines"] if x["check"] == chk), {"status": "", "detail": ""})


for name, path in (("cut short", CUT), ("with a part that does not unpack", scarred("Volume V Cost.docx")), ("whose text is cut off inside it", BODY)):
    r = one(path)
    x = line(r, FC.WORD_OPENS)
    check(f"a Word file {name}: the report comes, with a Fail that says so", x["status"] == FC.FAIL and "damaged or was cut short" in x["detail"], (r.get("error"), x))
    check("... said once: no line says there is no Word file, or passes one", not any("No Word file" in y["detail"] or "Nothing left behind" in y["detail"] for y in r["lines"]), r["lines"])
r = one(CUT, PDF)
check("with its PDF, the PDF is still checked", any(y["section"] == "Markings" and y["status"] in (FC.PASS, FC.FAIL) for y in r["lines"]), (r.get("error"), r["lines"]))
for n in [x for x in zipfile.ZipFile(GOOD).namelist() if x != "word/document.xml"]:
    r = one(part("Volume IV " + n.replace("/", " ") + ".docx", n), other_names=["Heron Station"], recipes=RECIPES, acr_checks={})
    check(f"one damaged part of a file that opens ({n}): the report still comes", r["lines"] and not r.get("error"), r.get("error"))
r = one(GOOD)
check("a good file has no such line, and is checked as before", line(r, FC.WORD_OPENS)["status"] == "" and any("TBD" in y["detail"] or "laceholder" in y["detail"] for y in r["lines"]), r["lines"])
try:
    got = FC.whole({"written": [{"text": "Say Kestrel", "check": "phrase", "phrase": "Kestrel ground segment"}], "docx": [GOOD, CUT, BODY]})["lines"][0]["detail"]
except Exception as e:  # noqa: BLE001
    got = type(e).__name__
check("a written rule's phrase is not called missing from a file that can't be read", "Volume II" not in got and "Volume III" not in got and "File" not in got, got)

cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1400, 900); w.show(); app.processEvents()
import unfiled as UF
w.work_on(UF.NAME); app.processEvents(); w.go("finalcheck"); app.processEvents()
fp = w.finalcheck_page
fp.add_volumes([GOOD, CUT]); app.processEvents()
try:
    out = fp.check()
except Exception as e:  # noqa: BLE001
    out = "NOT CAUGHT " + type(e).__name__
vols = [r for r in out if not r.get("whole") and not r.get("lead")] if isinstance(out, list) else []
check("Submission Check on the page: both volumes are in the report", len(vols) == 2, out if isinstance(out, str) else len(vols))
check("... and the damaged one fails, holding Submit as a file not checked would", any(x["check"] == FC.WORD_OPENS and x.get("holds") for r in vols for x in r["lines"]), [x for r in vols for x in r["lines"] if x["check"] == getattr(FC, "WORD_OPENS", "")])
w.close()
print(f"QT BROKEN WORD {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
