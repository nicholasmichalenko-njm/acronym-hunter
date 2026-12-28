"""4.176.0 (step DC1 of the Acronyms drafts design; Nicholas 2026-12-11 11:14 MT, card P1: "Read it at once, one way
in"), offscreen, on the fictional Kestrel effort: filing a draft on Documents reads it. Every way a draft lands there
runs the same step; the read runs off the window's thread, one draft at a time; a line under the Acronyms tab row says
what is being read and then how it stands against the effort's list, with Open Lists (4.230.0, DL1: the Changes tab is
gone); a read that fails says so with Read it again and the file stays filed. Check a new draft... is gone from the empty
states, which say File a draft on Documents.
An effort that closes while a draft is read keeps nothing of that reading.
4.234.0 (step NR1 of the Documents hub; his card N4 of 2026-12-18 20:10 MT, "Offer it, one click"): filing a draft
offers it; the line says "Draft 2 of Technical Volume is new." with Check it, and nothing is read until it is pressed.
Fictional content only."""
import os, shutil, sys, tempfile, threading, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import hangguard
import pickversion as PV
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
w.go("draftacr"); pump()
fp = w.draftacr_page
check("First use with no draft: File a draft on Documents, with Open Documents", fp.empty.isVisibleTo(w) and buttons(fp.empty) == ["Open Documents"]
      and "Documents" in " ".join(x.text() for x in fp.empty.findChildren(type(fp.said))), buttons(fp.empty))
next(b for b in fp.empty.findChildren(QAbstractButton) if b.text() == "Open Documents").click(); pump()
check("... Open Documents opens Documents", w.stack.currentWidget() is w.library_page)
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
PV.all_on(w.ws)                                            # 4.235.0 (NR2): the draft picked onto Acronyms' list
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
_show = w.toaster.show_text                          # 4.357.0 (I2): a notice is said once, by the toaster
w.toaster.show_text = lambda text, *a, **k: (said.append(str(text)), _show(text, *a, **k))[1]
check("nothing waits, so nothing is read", DRD.notice(w, now=True) == 0 and not rd.busy() and len(hist()) == 1)

v2 = changed(DOC, os.path.join(F1, "Technical Volume v2.docx"), "System Requirements Review (SRR)",
             "Zenith Quarterly Experiment Review (ZQXR)", "SRR", "ZQXR")
os.utime(v2, (time.time() + 5, time.time() + 5))
w.go("library"); pump()
check("the newer file in the folder is offered", lp.offer.isVisibleTo(w))
n = lp.offer.file()
check("4.234.0 (NR1, N4): filed, the draft is offered and nothing is read", n == 1 and not rd.busy() and len(hist()) == 1
      and len(rd.offered) == 1, (n, rd.busy(), rd.offered))
w.go("acronyms"); pump()
line = DRD.line_of(w)
check("... the line under the tabs says it is new, with Check it", line.isVisibleTo(w) and line.say.text() == "Draft 2 of Technical Volume is new."
      and line.button.text() == "Check it" and line.button.isVisibleTo(w), (line.say.text(), line.button.text()))
check("... and it is still not read on its own", not rd.busy() and len(hist()) == 1)
line.button.click(); pump()
w.go("library"); pump()
check("Check it reads it", rd.busy() or len(hist()) == 2)
check("the message says it is being read", any("Draft 2 of Technical Volume" in s and "read" in s.lower() for s in said), said[-3:])
ok = until(lambda: not rd.busy())
h = hist()
check("the draft was read: its check is kept beside the first", ok and len(h) == 2 and h[-1]["file"] == "Technical Volume v2.docx", [x["file"] for x in h])
check("... off the window's thread", [t for v, t, _ in ran if t != "end"] and all(t != threading.get_ident() for v, t, _ in ran if t != "end"), ran)
check("... and the page he was on did not change", w.stack.currentWidget() is lp)
d1 = DO.draft_named(lib(), TV)
check("... the version read is kept with the effort", DR.read_of(w.ws, d1["id"]).get("version") == d1["versions"][-1]["id"])
msg = w.toaster.text()
check("a short message says how the draft stands against the list and offers Open Lists (4.230.0, DL1)",
      "Draft 2 of Technical Volume" in msg and "Open Lists" in msg and "not in the list yet" in msg, msg)

# ---- the line under the tab row, on all four tabs
seen = {}
for key in ("acronyms", "acrlist", "draftacr"):
    w.go(key); pump()
    line = DRD.line_of(w)
    seen[key] = (line is not None and line.isVisibleTo(w) and line.height() >= 14 and line.say.isVisibleTo(w), line.say.text() if line else "")
check("the line shows under the tab row on Decide, Lists and First use", all(v[0] for v in seen.values()), seen)
check("... in Documents' words, with when it was read and how it stands against the list", all(v[1].startswith("Draft 2 of Technical Volume read today ")
      and "not in the list yet" in v[1] for v in seen.values()), seen["acronyms"][1])
check("... below the tabs, above the page", line.mapTo(w, line.rect().topLeft()).y() >= w.page_tabs.mapTo(w, w.page_tabs.rect().bottomLeft()).y() - 2
      and line.mapTo(w, line.rect().bottomLeft()).y() <= w.stack.mapTo(w, w.stack.rect().topLeft()).y() + 2)
w.go("acronyms"); pump()
check("... with one button, Open Lists, that can be seen", line.button.isVisibleTo(w) and line.button.text() == "Open Lists"
      and line.button.width() > 40)
line.button.click(); pump()
check("Open Lists opens Lists on the draft against the list: ZQXR not in the list yet", w.stack.currentWidget() is w.acrlist_page
      and w.acrlist_page.groups.get("ZQXR") == "Not in the list yet", sorted(w.acrlist_page.groups.items())[:8])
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
w.go("library"); pump(); lp.refresh(); pump(30)
check("a new version added to a draft is offered when Documents shows it, not read", not rd.busy() and len(hist()) == 2 and len(rd.offered) == 1)
rd.ask()
ok = until(lambda: len(hist()) == 3 and not rd.busy())
check("... and read once asked", ok and hist()[-1]["file"] == "Technical Volume v3.docx",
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
lp.fill(); pump(30)
check("given the type Draft, it is offered", not rd.busy() and "Management Volume" not in AK.volumes(w.ws) and len(rd.offered) == 1)
DRD.ask(w)
ok = until(lambda: "Management Volume" in AK.volumes(w.ws) and not rd.busy())
check("... and read once asked (Draft 1)", ok and len(hist("Management Volume")) == 1, AK.volumes(w.ws))
w.go("acronyms"); pump()
check("... the line says how it stands against the list, with its finds on Decide (4.230.0: no draft before needed)",
      "Draft 1 of Management Volume read today" in DRD.line_of(w).say.text() and "on Decide" in DRD.line_of(w).say.text(), DRD.line_of(w).say.text())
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
w.go("acronyms"); pump()
check("two drafts filed together: the line says both are new", DRD.line_of(w).say.text() == "Draft 4 of Technical Volume and 1 more draft are new."
      or DRD.line_of(w).say.text() == "Draft 2 of Management Volume and 1 more draft are new.", DRD.line_of(w).say.text())
rd.ask()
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
DRD.notice(w, now=True); rd.ask()
busy5 = rd.busy()
LB = DVS.Library(w.ws.p("documents")).load(); LB.add(v6, [], doc_id=d1["id"]); LB.save()
DRD.notice(w, now=True); rd.ask()
ok = until(lambda: not rd.busy())
h = hist()
check("the draft overtaken while it was read keeps no reading; the newest is read", busy5 and ok and len(h) == 5
      and h[-1]["file"] == "Technical Volume v6.docx" and "Technical Volume v5.docx" not in [x["file"] for x in h], [x["file"] for x in h])

# ---- a draft that cannot be read: said, with Read it again; the file stays filed
bad = os.path.join(tmp, "Management Volume v3.docx")
with open(bad, "wb") as fh:
    fh.write(b"this is not a Word file")
LB = DVS.Library(w.ws.p("documents")).load(); LB.add(bad, [], doc_id=dm["id"]); LB.save()
DRD.notice(w, now=True); rd.ask(); ok = until(lambda: not rd.busy())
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
DRD.notice(w, now=True); rd.ask()
busy7 = rd.busy()
root = w.ws.root
w.close_effort(); pump()
ok = until(lambda: not rd.busy())
import workspace as W
h = AK.history(W.Workspace(root, "Kestrel"), TV)
check("the effort closed while its draft was read: the reader ends cleanly and keeps nothing", busy7 and ok and len(h) == 5
      and "Technical Volume v7.docx" not in [x["file"] for x in h], [x["file"] for x in h])
w.open_effort("Kestrel"); pump()
w.go("acronyms"); pump(30)
check("opened again, Acronyms offers the draft that was waiting", not rd.busy() and len(hist()) == 5
      and DRD.line_of(w).button.text() == "Check it", DRD.line_of(w).say.text())
DRD.line_of(w).button.click()
ok = until(lambda: len(hist()) == 6 and not rd.busy())
check("... and Check it reads it", ok and hist()[-1]["file"] == "Technical Volume v7.docx", [x["file"] for x in hist()])

# ---- the offer line (4.230.0: on First use; the Changes tab is gone)
v8 = changed(v7, os.path.join(F1, "Technical Volume.docx"), "Mesa Uplink Gate (MUGX)", "North Vector Hub (NVHB)", "MUGX", "NVHB")
os.utime(v8, (time.time() + 60, time.time() + 60))
w.go("draftacr"); pump(); fp.offer.refresh(); pump()
check("First use shows the offer when the folder holds a newer file", fp.offer.isVisibleTo(w) and fp.offer.button.text() == "File as the next draft"
      and fp.offer.button.isVisibleTo(w), fp.offer.say.text())
n = fp.offer.file(); pump(); rd.ask()
ok = until(lambda: len(hist()) == 7 and not rd.busy())
check("... the read that failed is forgotten once its file is no longer the draft's newest", not rd.failed, rd.failed)
w.go("acrlist"); pump()
check("filed: read, and Lists shows it against the list without Read again", n == 1 and ok and w.acrlist_page.groups.get("NVHB") == "Not in the list yet"
      and not fp.offer.isVisibleTo(w), (n, ok, [x["file"] for x in hist()], AK.volumes(w.ws), sorted(w.acrlist_page.groups.items())[:8], rd.failed))

# ---- 4.178.0 (DC2): one reading per draft
n_h, last = len(hist()), hist()[-1]
check("each reading names the draft's document and version", all(c.get("doc") == d1["id"] and c.get("version") for c in hist())
      and len({c["version"] for c in hist()}) == n_h, [(c.get("doc"), c.get("version")) for c in hist()])
w.go("acronyms"); pump()
w.draftacr_page.check(); pump()
h = hist()
check("Read again replaces the draft's reading: no check is added", len(h) == n_h and h[-1]["version"] == last["version"]
      and h[-1]["at"] >= last["at"], (len(h), n_h))
w.go("acrlist"); pump()
check("... and Lists still checks the draft against the list", w.acrlist_page.groups.get("NVHB") == "Not in the list yet", sorted(w.acrlist_page.groups.items())[:8])

DR.read_one = _one
w.close(); pump()
check("the window closes with no read left running", not rd.busy())
print(f"QT DRAFT READ 41760 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
