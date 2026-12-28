"""4.354.1 offscreen (error E19): a file that is damaged or cut short is told in plain words, and nothing is kept of it.
Drafts > Reviewer Markups (either button) and Quick tools' Make a Word file from a PDF: a PDF cut off in the middle
brought "Stationkeeper hit a problem", and the damaged file stayed on Documents. Fictional content."""
import os, shutil, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import hangguard
hangguard.arm("QT BROKEN PDF 43541")
import app_gui as A
import docversions as DV, redlineprep as RP
from PySide6.QtWidgets import QApplication
from skqt import design as D
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info, flush=True)


def tried(fn, *a, **k):
    """What it returned, or the error's name when it was not caught (the crash window, for the person)."""
    try:
        return fn(*a, **k)
    except Exception as e:  # noqa: BLE001
        return "NOT CAUGHT " + type(e).__name__


S = os.path.join(A.BASE_DIR, "test_samples", "comments")
loose = os.path.join(tmp, "loose"); os.makedirs(loose)
GOOD, MINE = os.path.join(loose, "Kestrel review.pdf"), os.path.join(loose, "Our Volume I.docx")
shutil.copy2(os.path.join(S, "C01_prose_commented.pdf"), GOOD); shutil.copy2(os.path.join(S, "C01_prose.docx"), MINE)


def cut(src, name):
    with open(src, "rb") as f:
        b = f.read()
    out = os.path.join(loose, name)
    with open(out, "wb") as f:
        f.write(b[:len(b) // 2])
    return out


BAD, BADWORD = cut(GOOD, "Kestrel review cut.pdf"), cut(MINE, "Our Volume cut.docx")
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show(); app.processEvents()
msgs = []
_status = w.status
w.status = lambda m, *a, **k: (msgs.append(m), _status(m, *a, **k))[1]
said = lambda name: any(name in m and "damaged or was cut short" in m for m in msgs)   # noqa: E731
docs = lambda: [d["name"] for d in DV.Library(w.ws.p("documents")).load().all]   # noqa: E731

# ---- nothing open: no quick work is made for a file that cannot be read
w.go("markups"); app.processEvents()
mp = w.markups_page.pane          # 4.359.0: the Word files made from PDFs are under More
got = tried(mp.from_pdf, BAD); app.processEvents()
check("Make a Word file from the PDF, cut short: said in plain words, no crash", got is None and said("Kestrel review cut.pdf"), (got, msgs[-3:]))
check("... nothing about Shred, which could not read it either", not any("Shred" in m for m in msgs), msgs)
check("... no work is opened for it", w.ws is None, w.effort_name)
msgs.clear()
got = tried(w.tools_page.run, "redline", [BAD]); app.processEvents()
check("Quick tools' Make a Word file from a PDF: the same", not str(got).startswith("NOT") and said("Kestrel review cut.pdf") and w.ws is None, (got, msgs[-3:]))

# ---- an effort open
w.settings_page.new_effort({"name": "Heron", "path": os.path.join(tmp, "Efforts", "Heron", "Heron_Effort_List.xlsx"), "first_use": "volume"})
app.processEvents(); msgs.clear()
for name, fn in (("Make a Word file from the PDF", lambda: mp.from_pdf(BAD)), ("Put a PDF's comments into my Word file", lambda: mp.into_word(pdf=BAD, docx=MINE))):
    msgs.clear(); got = tried(fn); app.processEvents()
    check(f"{name}, in an effort: said, no crash", got is None and said("Kestrel review cut.pdf"), (got, msgs[-3:]))
    check("... and the damaged file is not on Documents", docs() == [], docs())
msgs.clear(); got = tried(mp.into_word, pdf=GOOD, docx=BADWORD); app.processEvents()
check("a Word file cut short: said, and the PDF is not added for nothing", got is None and said("Our Volume cut.docx") and docs() == [], (got, msgs[-3:], docs()))
msgs.clear(); got = tried(w.tools_page.run, "redline", [BAD, GOOD]); app.processEvents()
check("two files in Quick tools, one cut short: the good one is made, the other is said", isinstance(got, list) and got[0] is None and got[1]
      and said("Kestrel review cut.pdf") and docs() == ["Kestrel review"], (got, msgs[-4:], docs()))

# ---- a file already on Documents that was cut short since (Redlining's own buttons, Deliverables)
for name, fn in (("Prepare", lambda: RP.prepare(BAD, loose)), ("comments into a Word file", lambda: RP.into_word(BAD, MINE, loose)),
                 ("comments into a damaged Word file", lambda: RP.into_word(GOOD, BADWORD, loose))):
    try:
        fn(); got = "no error"
    except RP.Unreadable as e:
        got = str(e)
    except Exception as e:  # noqa: BLE001
        got = type(e).__name__
    check(f"{name}: a damaged file is an answer in words, not a crash", "damaged or was cut short" in got, got)
msgs.clear(); got = tried(w.redline_page.prepare, path=BAD)
check("Redlining's Prepare says it, and does not send the person to Shred", got is None and said("Kestrel review cut.pdf") and not any("Shred" in m for m in msgs), (got, msgs))

# ---- a good file still goes through
msgs.clear(); got = tried(mp.into_word, pdf=GOOD, docx=MINE); app.processEvents()
check("a good PDF and Word file still work", isinstance(got, dict) and got["comments"], (got, msgs[-3:]))
w.close()
print(f"QT BROKEN PDF 43541 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
