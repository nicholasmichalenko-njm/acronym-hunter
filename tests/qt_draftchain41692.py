"""4.169.2: a draft's checks follow the document, and the first check is counted like the later ones. Nicholas,
2026-12-10 10:41 MT: "I added the draft of the effort. Now how would I see the differences in finds across the drafts
for acronyms". Two faults were found on 4.169.1. (1) A draft filed in Documents was named by its newest file, so a new
version with another file name started a history of its own and Changes had nothing to compare. It is now named by the
document's first Word file, whatever later versions are called. (2) The first check saved from the Acronym Finder held
every find of the scan, while a draft's check holds the list's terms and the terms not in the list, so the same file
read twice showed terms as Gone. The Finder's check is now read again as a draft's check, from the file it was made
from, the first time the drafts are read. Fictional content (the Kestrel set; a second draft made here)."""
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
import acrchecks as AK, acrfirstcheck as FC, docversions as DV, draftvols as DR, effort as E
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
A.CHOICES_FILE = os.path.join(tmp, "choices.json")
d = os.path.join(tmp, "Kestrel"); os.makedirs(d)
L = E.EffortList(os.path.join(d, "Kestrel_Effort_List.xlsx"), "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=L.path)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
DOC = os.path.join(A.BASE_DIR, "test_samples", "Kestrel_Technical_Volume.docx")
STEM = "Kestrel_Technical_Volume"


def pump(n=10):
    for _ in range(n):
        app.processEvents(); time.sleep(0.02)


def wait(page):
    t0 = time.time()
    while page.worker is not None and time.time() - t0 < 300:
        app.processEvents(); time.sleep(0.05)
    pump(30)


def read_again():
    from skqt import acrdecidetab as DT
    w.go("acronyms"); pump()
    DT.read_again(w.acronym_page); wait(w.acronym_page)
    w.go("acrchanges"); pump()
    return [(r["volume"], r["kind"], r["term"]) for r in w.acrchanges_page.rows]


def rows():
    return [(r["volume"], os.path.basename(r["file"] or "")) for r in DR.drafts(w.ws, w.draftacr_page.M())]


# ---- a job saved from the Finder as one of our drafts
tw = w.open_tool("acronyms"); pump()
tw.add_files([DOC]); wait(tw.page)
got = tw.move_to_effort({"into": "Kestrel", "what": "ours", "doc_name": "Technical Volume", "volume": STEM}); pump()   # 4.193.0 (DV2): Draft of, a new volume
h = AK.history(w.ws, STEM)
check("saved as one of our drafts: the first check is kept, and marked as the Finder's", got == "Kestrel" and len(h) == 1 and FC.finder_made(h[0]), [x.get("by") for x in h])
n_finder = len(h[0]["terms"])

# ---- fault 2: the same file read as a draft shows nothing changed
ch = read_again()
h = AK.history(w.ws, STEM)
check("the drafts read once: the Finder's check gives way to the draft's own reading, from its own file (4.178.0, DC2: one reading per draft)",
      len(h) == 1 and not FC.finder_made(h[0]) and h[0]["file"] == "Kestrel_Technical_Volume.docx" and any(e["para"] for e in h[0]["terms"].values())
      and h[0].get("version"), (len(h), h[0].get("by"), h[0].get("version")))
check("... so the same file read twice shows no change (4.169.1 said about thirty were Gone)", [c for c in ch if c[1] in ("New", "Gone")] == [],
      (ch[:6], n_finder, len(h[0]["terms"])))
read_again()
check("... and read a third time it is still one reading", len(AK.history(w.ws, STEM)) == 1)
check("... and Changes says it is the first draft", "is the first draft of" in w.acrchanges_page.first_say.text(), w.acrchanges_page.first_say.text())

# ---- fault 1: draft 2, a new version with another file name
import docx
v2 = os.path.join(tmp, "Kestrel_Technical_Volume_v2 final.docx")          # SRR gone, ZQXR new
dd = docx.Document(DOC)
for p in dd.paragraphs:
    for r in p.runs:
        if "SRR" in r.text:
            r.text = r.text.replace("System Requirements Review (SRR)", "Zenith Quarterly Experiment Review (ZQXR)").replace("SRR", "ZQXR")
dd.save(v2)
lib = DV.Library(w.ws.p("documents")).load()
lib.add(v2, [], doc_id=lib.all[0]["id"]); lib.save()
check("a new version with another file name: still the one draft, named as before, read from the new file",
      rows() == [(STEM, "Kestrel_Technical_Volume_v2 final.docx")], rows())
ch = read_again()
kinds = {(k, t) for v, k, t in ch if v == STEM}
h = AK.history(w.ws, STEM)
check("... its reading joins the document's history", len(h) == 2 and h[-1]["file"] == "Kestrel_Technical_Volume_v2 final.docx"
      and sorted(AK._load(w.ws)["volumes"]) == [STEM], (len(h), sorted(AK._load(w.ws)["volumes"])))
check("... and Changes compares it with the draft before: ZQXR New, SRR Gone", ("New", "ZQXR") in kinds and ("Gone", "SRR") in kinds, sorted(kinds)[:12])
check("... with nothing else Gone", [t for k, t in kinds if k == "Gone"] == ["SRR"], sorted(kinds)[:12])
cp = w.acrchanges_page
cp.f_base.setCurrentIndex(cp.f_base.count() - 1); pump()
check("... Compare with the first draft shows the same two", {("New", "ZQXR"), ("Gone", "SRR")} <= {(r["kind"], r["term"]) for r in cp.rows}, [(r["kind"], r["term"]) for r in cp.rows][:8])

# ---- draft 3, filed on Documents and read (4.176.0, DC1: Check a new draft... is gone; the filing is draftoffer's)
from skqt import acrdecidetab as DT
import draftoffer as DO
ap = w.acronym_page
line, tip = DT.reads_line(ap)
check("Decide says what Read again reads, by name: the files read before and each draft as Documents names it",
      line.startswith("Read again reads: 1 file(s) read before (Kestrel_Technical_Volume.docx); Draft 2 of Kestrel_Technical_Volume, read today ")
      and "Kestrel_Technical_Volume: Kestrel_Technical_Volume_v2 final.docx" in tip, (line, tip))
w.go("acronyms"); pump()
check("... and after a reading, when it was read, on a line that can be seen", ap.read_said.text().startswith("Read at ") and "Draft 2 of Kestrel_Technical_Volume" in ap.read_said.text()
      and ap.read_said.isVisibleTo(w) and ap.read_said.height() >= 14 and ap.read_said.width() > 100, (ap.read_said.text(), ap.read_said.geometry()))
heard = []
fp = w.draftacr_page; fp.echo = heard.append; fp._say("Kestrel_Technical_Volume: a.docx"); fp.echo = None
check("... and while a draft is read, its name and file", heard == ["Kestrel_Technical_Volume: a.docx"], heard)
v3 = os.path.join(tmp, "Tech Vol draft 3.docx")                             # ZQXR gone again, WXYV new
d3 = docx.Document(v2)
for p in d3.paragraphs:
    for r in p.runs:
        if "ZQXR" in r.text:
            r.text = r.text.replace("Zenith Quarterly Experiment Review (ZQXR)", "Wide Yaw Vector (WXYV)").replace("ZQXR", "WXYV")
d3.save(v3)
lib = DV.Library(w.ws.p("documents")).load()
got = DO.file_draft(lib, v3, lib.all[0]["id"]); pump()
lib = DV.Library(w.ws.p("documents")).load()
check("the next draft filed: a new version of the draft, in Our Documents", got is not None and got[1] == "added" and len(lib.all) == 1
      and len(lib.all[0]["versions"]) == 3 and lib.all[0].get("draft") and lib.all[0].get("category") == "ours", [(x["name"], len(x["versions"])) for x in lib.all])
ch = read_again()
h = AK.history(w.ws, STEM)
check("... read, its reading kept, one for each of the three drafts", len(h) == 3 and h[-1]["file"] == "Tech Vol draft 3.docx", (len(h), h[-1]["file"]))
cp = w.acrchanges_page
cp.f_base.setCurrentIndex(cp.f_base.findData(AK.BEFORE)); pump()
kinds = {(r["kind"], r["term"]) for r in cp.rows}
check("... against the draft before: WXYV New, ZQXR Gone, nothing else Gone", ("New", "WXYV") in kinds and [t for k, t in kinds if k == "Gone"] == ["ZQXR"], sorted(kinds)[:10])
got = DO.file_draft(DV.Library(w.ws.p("documents")).load(), v3, "")
check("the same file again is not copied again", got is not None and got[1] == "same"
      and len(DV.Library(w.ws.p("documents")).load().all[0]["versions"]) == 3)
from PySide6.QtWidgets import QAbstractButton
check("Changes' bar has two commands; First use and Changes say Open Documents when empty (Check a new draft... is gone, 4.176.0)",
      cp.bar.labels() == ["Go to next change", "Read this draft again"]
      and [b.text() for b in w.draftacr_page.empty.findChildren(QAbstractButton)] == ["Open Documents"]
      and [b.text() for b in cp.empty.findChildren(QAbstractButton)] == ["Open Documents"], cp.bar.labels())
STEM_ROW = (STEM, "Tech Vol draft 3.docx")

# ---- a second document is a draft of its own
other = os.path.join(tmp, "Kestrel_Management_Volume.docx"); docx.Document(os.path.join(A.BASE_DIR, "test_samples", "Kestrel_Design_Note.docx")).save(other)
lib = DV.Library(w.ws.p("documents")).load()
dn, _v = lib.add(other, [], doc_name="Management Volume", category="ours"); DR.set_draft(lib, dn, True); lib.save()
check("another document marked a draft is a row of its own, named by its file", rows() == [STEM_ROW, ("Kestrel_Management_Volume", "Kestrel_Management_Volume.docx")], rows())
check("... and with two drafts the question picks none for a file that matches neither by itself", DO.likely(lib, {"choice": "new"}) == "")

# ---- from the review of pull request 17
cust = os.path.join(tmp, "Kestrel_Customer_Note.docx"); dd = docx.Document(); dd.add_paragraph("The Kestrel customer note names the Orbital Test Range (OTR)."); dd.save(cust)
lib = DV.Library(w.ws.p("documents")).load()
dc, _v = lib.add(cust, [], doc_name="Customer Note", category="customer"); lib.save()
got = DO.file_draft(lib, cust, ""); pump()
lib = DV.Library(w.ws.p("documents")).load()
check("a file Documents already holds as the customer's is not made one of our drafts",
      got is not None and got[1] == "other" and not (lib.doc(dc["id"]) or {}).get("draft"), got and got[1])
d0 = lib.all[0]
check("a draft is named by its first Word version even when that file is not on this PC",
      DR._first_name(lib, {"versions": [{"path": os.path.join(tmp, "gone", "First Name.docx")}, {"path": v2}]}, v2) == "First Name"
      and DR._first_name(lib, d0, v2) == STEM, DR._first_name(lib, d0, v2))
same = os.path.join(tmp, "two"); os.makedirs(same)
for sub_ in ("a", "b"):
    os.makedirs(os.path.join(same, sub_)); dd = docx.Document(); dd.add_paragraph(f"Kestrel note {sub_} names the Ground Test Article (GTA)."); dd.save(os.path.join(same, sub_, "Same Name.docx"))
    dx, _v = lib.add(os.path.join(same, sub_, "Same Name.docx"), [], doc_name=f"Same {sub_}", category="ours"); DR.set_draft(lib, dx, True)
lib.save()
check("two drafts each with a file of one name: a check named for neither takes no file on a guess; a name only one holds is found",
      DR.version_file(w.ws, "Named for neither", "Same Name.docx") == "" and os.path.basename(DR.version_file(w.ws, "Named for neither", "Kestrel_Management_Volume.docx")) == "Kestrel_Management_Volume.docx",
      DR.version_file(w.ws, "Named for neither", "Same Name.docx"))

# ---- the rules alone
real = {"at": "2026-01-01T00:00:00", "file": "a.docx", "terms": {"X": {"text": 2, "figures": [], "para": 4, "head": "1", "spelled_first": True, "spelled_as": ["x"]}}}
old = {"at": "2026-01-01T00:00:00", "file": "a.docx", "terms": {"X": {"text": 2, "figures": [], "para": 0, "head": "", "spelled_first": True, "spelled_as": []}},
       "figures": {}, "unread": [], "figure_info": {}}
check("a check from before 4.169.2 with no first use in it is taken as the Finder's; a draft's check is not; an empty one is not",
      FC.finder_made(old) and not FC.finder_made(real) and not FC.finder_made(dict(old, terms={})) and FC.finder_made(dict(real, by="finder")))
AK.add(w.ws, "No file", dict(old, file="gone.docx"))
check("a Finder's check whose file is no longer on this PC is left as it is", FC.repair(w.ws, ["No file"], lambda p: None) == [] and FC.finder_made(AK.history(w.ws, "No file")[0]))
check("a check that could not be made leaves the Finder's as it is", AK.replace(w.ws, STEM, 9, real) is False and AK.replace(w.ws, "nowhere", 0, real) is False)
w.close()
print(f"QT DRAFT CHAIN 41692 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
