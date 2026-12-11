"""4.176.0 (step DC1 of the Acronyms drafts design; Nicholas 2026-12-11 11:14 MT, card P1: "Read it at once, one way
in"), offscreen, on the fictional Kestrel effort: filing a draft on Documents reads it. Every way a draft lands there
runs the same step; the read runs off the window's thread, one draft at a time; a line under the Acronyms tab row says
what is being read and then what changed, with Open Changes; a read that fails says so with Read it again and the file
stays filed. Check a new draft... is gone from Changes and from the empty states, which say File a draft on Documents.
An effort that closes while a draft is read keeps nothing of that reading. Fictional content only."""
import os, shutil, sys, tempfile, threading, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import hangguard
import app_gui as A
import acrchecks as AK, docversions as DVS, draftvols as DV, draftoffer as DO, effort as E
from PySide6.QtWidgets import QAbstractButton, QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow

hangguard.arm("QT DRAFT READ 41760", 600)
checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "", flush=True)


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
A.CHOICES_FILE = os.path.join(tmp, "choices.json")
d = os.path.join(tmp, "Kestrel"); os.makedirs(d)
L = E.EffortList(os.path.join(d, "Kestrel_Effort_List.xlsx"), "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=L.path)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
DOC = os.path.join(A.BASE_DIR, "test_samples", "Kestrel_Technical_Volume.docx")
NOTE = os.path.join(A.BASE_DIR, "test_samples", "Kestrel_Design_Note.docx")
TV = "Technical Volume"


def pump(n=10):
    for _ in range(n):
        app.processEvents(); time.sleep(0.02)


def until(cond, secs=120):
    t0 = time.time()
    while not cond() and time.time() - t0 < secs:
        app.processEvents(); time.sleep(0.02)
    pump(5)
    return cond()


def lib():
    return DV._library(w.ws)


def hist(v=TV):
    return AK.history(w.ws, v)


def buttons(x):
    return [b.text() for b in x.findChildren(QAbstractButton) if b.isVisibleTo(w)]


import docx


def changed(src, dst, old_long, new_long, old, new):
    dd = docx.Document(src)
    for p in dd.paragraphs:
        for r in p.runs:
            if old in r.text:
                r.text = r.text.replace(old_long, new_long).replace(old, new)
    dd.save(dst)
    return dst


F1 = os.path.join(tmp, "drafts folder"); os.makedirs(F1)
w.open_effort("Kestrel"); pump()

# ---- one way in: Check a new draft... is gone, and an effort with no draft says where a draft goes
w.go("acrchanges"); pump()
cp = w.acrchanges_page
check("Changes bar: Go to next change (main) and Read this draft again (4.179.0); Check a new draft... is gone",
      cp.bar.labels() == ["Go to next change", "Read this draft again"], cp.bar.labels())
check("Changes with no draft: File a draft on Documents, with Open Documents, on a page that can be seen",
      cp.empty.isVisibleTo(w) and buttons(cp.empty) == ["Open Documents"]
      and "File a draft on Documents" in " ".join(x.text() for x in cp.empty.findChildren(type(cp.said))),
      buttons(cp.empty))
next(b for b in cp.empty.findChildren(QAbstractButton) if b.text() == "Open Documents").click(); pump()
check("... Open Documents opens Documents", w.stack.currentWidget() is w.library_page)
w.go("draftacr"); pump()
fp = w.draftacr_page
check("First use with no draft: the same way in, Open Documents", fp.empty.isVisibleTo(w) and buttons(fp.empty) == ["Open Documents"]
      and "Documents" in " ".join(x.text() for x in fp.empty.findChildren(type(cp.said))), buttons(fp.empty))
try:
    from skqt import acrnewdraft  # noqa: F401
    gone = False
except ImportError:
    gone = True
check("the Check a new draft window is no longer in the app", gone)
check("no button anywhere says Check a new draft...", not any("Check a new draft" in b.text() for b in w.findChildren(QAbstractButton)))

# ---- the reader is started by the app (skqt_main); a window without it behaves as before
from skqt import draftreader as DRD
import draftread as DR
check("a window whose reader was not started files a draft and reads nothing by itself", DRD.of(w) is None and DRD.notice(w) == 0)
src_main = open(os.path.join(os.path.dirname(HERE), "skqt_main.py"), encoding="utf-8").read()
check("the app starts the reader with its window", "draftreader" in src_main and ".install(" in src_main)

# ---- an effort whose drafts were read before this release is not read again at its first open
shutil.copy(DOC, os.path.join(F1, "Technical Volume.docx"))
DV.set_folder(w.ws, DV.LOOSE, F1)
w.go("library"); pump()
lp = w.library_page
check("Documents offers the folder's Word file", lp.offer.isVisibleTo(w) and lp.offer.button.text() == "File as the next draft")
n = lp.offer.file(); pump()
check("filed with no reader: nothing is read", n == 1 and hist() == [], hist())
from skqt import acrdecidetab as DT
w.go("acronyms"); pump()
DT.read_again(w.acronym_page); until(lambda: w.acronym_page.worker is None); pump(20)
check("Read again reads it: one check kept", len(hist()) == 1 and hist()[0]["file"] == "Technical Volume.docx", hist())
d1 = DO.draft_named(lib(), TV)
check("... and the draft's newest version is marked as read", DR.read_of(w.ws, d1["id"]).get("version") == d1["versions"][-1]["id"],
      DR.read_of(w.ws, d1["id"]))
w.ws.set(DR.KEY, {})                                       # as an effort read before 4.176.0: no mark kept
check("a draft read before this release (its check holds the newest file) is not waiting to be read",
      DR.waiting(w.ws, None) == [], DR.waiting(w.ws, None))

# ---- the reader: filing reads, off the window's thread
rd = DRD.install(w)
check("install gives the window one reader, the same one each time", rd is DRD.install(w) and DRD.of(w) is rd)
ran = []
_one = DR.read_one


def spy(job, *a, **k):
    ran.append((job["volume"], threading.get_ident(), time.time()))
    try:
        return _one(job, *a, **k)
    finally:
        ran.append((job["volume"], "end", time.time()))


DR.read_one = spy
said = []
_status = w.status
w.status = lambda text, *a, **k: (said.append(str(text)), _status(text, *a, **k))[1]
check("nothing waits, so nothing is read", DRD.notice(w, now=True) == 0 and not rd.busy() and len(hist()) == 1)

v2 = changed(DOC, os.path.join(F1, "Technical Volume v2.docx"), "System Requirements Review (SRR)",
             "Zenith Quarterly Experiment Review (ZQXR)", "SRR", "ZQXR")
os.utime(v2, (time.time() + 5, time.time() + 5))
w.go("library"); pump()
check("the newer file in the folder is offered", lp.offer.isVisibleTo(w))
n = lp.offer.file()
check("File as the next draft returns at once with the draft being read", n == 1 and rd.busy() and len(hist()) == 1, (n, rd.busy()))
line = DRD.line_of(w)
check("the message says it is being read", any("Draft 2 of Technical Volume" in s and "read" in s.lower() for s in said), said[-3:])
ok = until(lambda: not rd.busy())
h = hist()
check("the draft was read: its check is kept beside the first", ok and len(h) == 2 and h[-1]["file"] == "Technical Volume v2.docx", [x["file"] for x in h])
check("... off the window's thread", [t for v, t, _ in ran if t != "end"] and all(t != threading.get_ident() for v, t, _ in ran if t != "end"), ran)
check("... and the page he was on did not change", w.stack.currentWidget() is lp)
d1 = DO.draft_named(lib(), TV)
check("... the version read is kept with the effort", DR.read_of(w.ws, d1["id"]).get("version") == d1["versions"][-1]["id"])
msg = w.toaster.text()
check("a short message says what changed and offers Open Changes", "Draft 2 of Technical Volume" in msg and "Open Changes" in msg
      and "1 new" in msg and "1 gone" in msg, msg)

# ---- the line under the tab row, on all four tabs
seen = {}
for key in ("acronyms", "acrlist", "acrchanges", "draftacr"):
    w.go(key); pump()
    line = DRD.line_of(w)
    seen[key] = (line is not None and line.isVisibleTo(w) and line.height() >= 14 and line.say.isVisibleTo(w), line.say.text() if line else "")
check("the line shows under the tab row on Decide, List, Changes and First use", all(v[0] for v in seen.values()), seen)
check("... in Documents' words, with when it was read and what changed", all(v[1].startswith("Draft 2 of Technical Volume read today ")
      and "1 new, 1 gone" in v[1] for v in seen.values()), seen["acronyms"][1])
check("... below the tabs, above the page", line.mapTo(w, line.rect().topLeft()).y() >= w.page_tabs.mapTo(w, w.page_tabs.rect().bottomLeft()).y() - 2
      and line.mapTo(w, line.rect().bottomLeft()).y() <= w.stack.mapTo(w, w.stack.rect().topLeft()).y() + 2)
w.go("acronyms"); pump()
check("... with one button, Open Changes, that can be seen", line.button.isVisibleTo(w) and line.button.text() == "Open Changes"
      and line.button.width() > 40)
line.button.click(); pump()
kinds = {(r["kind"], r["term"]) for r in cp.rows}
check("Open Changes opens Changes on what changed: ZQXR New, SRR Gone", w.stack.currentWidget() is cp and ("New", "ZQXR") in kinds
      and ("Gone", "SRR") in kinds, sorted(kinds)[:8])
check("... where the line needs no button to the page it is on", not line.button.isVisibleTo(w))
w.go("library"); pump()
check("the line is the Acronyms pages' own: Documents does not show it", not line.isVisibleTo(w))
w.go("acronyms"); pump()
rs = w.acronym_page.read_said.text()
check("Decide's read line names the draft as Documents does, with when it was read",
      "Draft 2 of Technical Volume, read today " in rs and w.acronym_page.read_said.isVisibleTo(w), rs)
n_h = len(hist())
check("the same draft is not read twice: nothing waits", DRD.notice(w, now=True) == 0 and not rd.busy() and len(hist()) == n_h)

# ---- every way a draft lands on Documents: a new version added there, and a document given the type Draft
v3 = changed(v2, os.path.join(tmp, "Technical Volume v3.docx"), "Zenith Quarterly Experiment Review (ZQXR)",
             "Wide Yaw Vector (WXYV)", "ZQXR", "WXYV")
LB = DVS.Library(w.ws.p("documents")).load()
LB.add(v3, [], doc_id=d1["id"]); LB.save()
w.go("library"); pump(); lp.refresh()
ok = until(lambda: len(hist()) == 3 and not rd.busy())
check("a new version added to a draft on Documents is read when Documents shows it", ok and hist()[-1]["file"] == "Technical Volume v3.docx",
      [x["file"] for x in hist()])
w.go("acronyms"); pump()
check("... and the line is in step", "Draft 3 of Technical Volume read today" in DRD.line_of(w).say.text(), DRD.line_of(w).say.text())
w.go("library"); pump()
mv = os.path.join(tmp, "Management Volume.docx"); shutil.copy(NOTE, mv)
LB = DVS.Library(w.ws.p("documents")).load()
dm, _v = LB.add(mv, [], doc_name="Management Volume", category="ours"); LB.save()
lp.refresh(); pump(30)
check("one of our documents that is not a draft is not read by itself", not rd.busy() and AK.volumes(w.ws) == [TV], AK.volumes(w.ws))
LB = DVS.Library(w.ws.p("documents")).load()
DV.set_draft(LB, LB.doc(dm["id"]), True)
lp.fill(); pump()
ok = until(lambda: "Management Volume" in AK.volumes(w.ws) and not rd.busy())
check("given the type Draft, it is read (Draft 1)", ok and len(hist("Management Volume")) == 1, AK.volumes(w.ws))
w.go("acronyms"); pump()
check("... the line says it is the first draft, with its finds on Decide", "Draft 1 of Management Volume read today" in DRD.line_of(w).say.text()
      and "first draft" in DRD.line_of(w).say.text(), DRD.line_of(w).say.text())
w.go("library"); pump()
cust = os.path.join(tmp, "Kestrel_Customer_Note.docx"); dd = docx.Document(); dd.add_paragraph("The Kestrel customer note names the Orbital Test Range (OTR)."); dd.save(cust)
LB = DVS.Library(w.ws.p("documents")).load()
LB.add(cust, [], doc_name="Customer Note", category="customer"); LB.save()
lp.refresh(); pump(30)
check("a customer's document added on Documents is not read by itself (call 9)", not rd.busy() and DR.waiting(w.ws, None) == []
      and sorted(AK.volumes(w.ws)) == ["Management Volume", TV])

# ---- several at once: one after another, one line each (call 8)
del ran[:]; del said[:]
v4 = changed(v3, os.path.join(tmp, "Technical Volume v4.docx"), "Wide Yaw Vector (WXYV)", "Quiet Jet Kernel (QJKV)", "WXYV", "QJKV")
mv2 = os.path.join(tmp, "Management Volume v2.docx"); dd = docx.Document(mv); dd.add_paragraph("The Kestrel Flight Readiness Board (KFRB) meets weekly."); dd.save(mv2)
LB = DVS.Library(w.ws.p("documents")).load()
LB.add(v4, [], doc_id=d1["id"]); LB.add(mv2, [], doc_id=dm["id"]); LB.save()
got = DRD.notice(w, now=True)
ok = until(lambda: not rd.busy())
spans = {}
for v, t, at in ran:
    spans.setdefault(v, []).append(at)
order = sorted(spans.values())
check("two drafts filed together are both read", got == 2 and ok and len(hist()) == 4 and len(hist("Management Volume")) == 2, (got, len(hist())))
check("... one after another, never two at a time", len(order) == 2 and order[0][1] <= order[1][0], order)
done = [s for s in said if " read today " in s]
check("... with one line for each draft", len(done) == 2 and any("Draft 4 of Technical Volume" in s for s in done)
      and any("Draft 2 of Management Volume" in s for s in done), done)

# ---- a newer draft of the same document filed while one is read: only the newest is kept
v5 = changed(v4, os.path.join(tmp, "Technical Volume v5.docx"), "Quiet Jet Kernel (QJKV)", "Polar Orbit Xenon (POXN)", "QJKV", "POXN")
v6 = changed(v5, os.path.join(tmp, "Technical Volume v6.docx"), "Polar Orbit Xenon (POXN)", "Lunar Relay Zone (LRZQ)", "POXN", "LRZQ")
LB = DVS.Library(w.ws.p("documents")).load(); LB.add(v5, [], doc_id=d1["id"]); LB.save()
DRD.notice(w, now=True)
busy5 = rd.busy()
LB = DVS.Library(w.ws.p("documents")).load(); LB.add(v6, [], doc_id=d1["id"]); LB.save()
DRD.notice(w, now=True)
ok = until(lambda: not rd.busy())
h = hist()
check("the draft overtaken while it was read keeps no reading; the newest is read", busy5 and ok and len(h) == 5
      and h[-1]["file"] == "Technical Volume v6.docx" and "Technical Volume v5.docx" not in [x["file"] for x in h], [x["file"] for x in h])

# ---- a draft that cannot be read: said, with Read it again; the file stays filed
bad = os.path.join(tmp, "Management Volume v3.docx")
with open(bad, "wb") as fh:
    fh.write(b"this is not a Word file")
LB = DVS.Library(w.ws.p("documents")).load(); LB.add(bad, [], doc_id=dm["id"]); LB.save()
DRD.notice(w, now=True); ok = until(lambda: not rd.busy())
w.go("acronyms"); pump()
line = DRD.line_of(w)
check("a draft that cannot be read: the line says so", ok and "Draft 3 of Management Volume could not be read" in line.say.text()
      and "stays" in line.say.text(), line.say.text())
check("... with Read it again, which can be seen", line.button.isVisibleTo(w) and line.button.text() == "Read it again")
check("... nothing is kept of it, and the file stays filed", len(hist("Management Volume")) == 2
      and len(lib().doc(dm["id"])["versions"]) == 3)
check("... and it is not tried again by itself", DRD.notice(w, now=True) == 0 and not rd.busy())
del ran[:]
line.button.click(); ok = until(lambda: not rd.busy())
check("Read it again reads it again", ok and [v for v, t, _ in ran if t != "end"] == ["Management Volume"], ran)
LB = DVS.Library(w.ws.p("documents")).load()
dmm = LB.doc(dm["id"]); dmm["versions"] = dmm["versions"][:2]; LB.save()      # the file taken off again

# ---- the effort closes while a draft is read: nothing half kept; read when the effort is next open
v7 = changed(v6, os.path.join(tmp, "Technical Volume v7.docx"), "Lunar Relay Zone (LRZQ)", "Mesa Uplink Gate (MUGX)", "LRZQ", "MUGX")
LB = DVS.Library(w.ws.p("documents")).load(); LB.add(v7, [], doc_id=d1["id"]); LB.save()
DRD.notice(w, now=True)
busy7 = rd.busy()
root = w.ws.root
w.close_effort(); pump()
ok = until(lambda: not rd.busy())
import workspace as W
h = AK.history(W.Workspace(root, "Kestrel"), TV)
check("the effort closed while its draft was read: the reader ends cleanly and keeps nothing", busy7 and ok and len(h) == 5
      and "Technical Volume v7.docx" not in [x["file"] for x in h], [x["file"] for x in h])
w.open_effort("Kestrel"); pump()
w.go("acronyms"); pump()
ok = until(lambda: len(hist()) == 6 and not rd.busy())
check("opened again, Acronyms reads the draft that was waiting", ok and hist()[-1]["file"] == "Technical Volume v7.docx", [x["file"] for x in hist()])

# ---- the offer line on Changes
v8 = changed(v7, os.path.join(F1, "Technical Volume.docx"), "Mesa Uplink Gate (MUGX)", "North Vector Hub (NVHB)", "MUGX", "NVHB")
os.utime(v8, (time.time() + 60, time.time() + 60))
w.go("acrchanges"); pump()
check("Changes shows the offer when the folder holds a newer file", cp.offer.isVisibleTo(w) and cp.offer.button.text() == "File as the next draft"
      and cp.offer.button.isVisibleTo(w), cp.offer.say.text())
n = cp.offer.file()
ok = until(lambda: len(hist()) == 7 and not rd.busy())
kinds = {(r["kind"], r["term"]) for r in cp.rows}
check("... the read that failed is forgotten once its file is no longer the draft's newest", not rd.failed, rd.failed)
check("filed from Changes: read, and Changes shows it without Read again", n == 1 and ok and ("New", "NVHB") in kinds and ("Gone", "MUGX") in kinds
      and not cp.offer.isVisibleTo(w), (n, ok, [x["file"] for x in hist()], AK.volumes(w.ws), sorted(kinds)[:8], rd.failed))

# ---- 4.178.0 (DC2): one reading per draft
n_h, last = len(hist()), hist()[-1]
check("each reading names the draft's document and version", all(c.get("doc") == d1["id"] and c.get("version") for c in hist())
      and len({c["version"] for c in hist()}) == n_h, [(c.get("doc"), c.get("version")) for c in hist()])
w.go("acronyms"); pump()
w.draftacr_page.check(); pump()
h = hist()
check("Read again replaces the draft's reading: no check is added", len(h) == n_h and h[-1]["version"] == last["version"]
      and h[-1]["at"] >= last["at"], (len(h), n_h))
w.go("acrchanges"); pump()
cp.pick_draft(TV); pump()                                 # Read again read every draft; Changes opens on the one read last
kinds2 = {(r["kind"], r["term"]) for r in cp.rows}
check("... and Changes still compares it with the draft before", ("New", "NVHB") in kinds2 and ("Gone", "MUGX") in kinds2, sorted(kinds2)[:8])
items = [cp.f_base.itemText(i) for i in range(cp.f_base.count())]
check("Compare lists the draft with each draft before it as Documents names them, newest first (4.179.0, DC3)", cp.f_base.isVisibleTo(w)
      and items[0] == "Draft 8 with Draft 7" and items[-1] == "Draft 8 with Draft 1" and not any("check " in s for s in items), items)
cp.f_base.setCurrentIndex(len(items) - 1); pump()
check("... and picking one compares with that draft", cp.f_base.currentText() == "Draft 8 with Draft 1" and cp.rows
      and all(r["said"].startswith("In Draft 1,") for r in cp.rows if r["kind"] == "Gone"), [r["said"][:30] for r in cp.rows][:4])
cp.f_base.setCurrentIndex(0); pump()

DR.read_one = _one
w.close(); pump()
check("the window closes with no read left running", not rd.busy())
print(f"QT DRAFT READ 41760 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
