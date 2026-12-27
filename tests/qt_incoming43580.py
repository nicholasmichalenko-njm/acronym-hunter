"""4.358.0 (ID-1, ID-2), offscreen: a draft added with edits lost and an old picture opens one window that says so; a clean
draft opens none; the draft's row on Documents leads back to it; the Word copy is a working file no tool lists, and one
button makes it the next draft, with the reminder to send it to the editor. Fictional (Kestrel)."""
import hashlib, os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
import docchoice as DC, docversions as DV, draftoffer as DO, draftvols as DVO, effort as E, grmodel as G, grstore, incoming as IN
from incoming43580 import D1, figure, png, swap, with_pictures
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt import incomingwin as IW
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


tmp = tempfile.mkdtemp()
cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
ED = os.path.join(tmp, "Kestrel"); os.makedirs(ED)
LIST = os.path.join(ED, "Kestrel_Effort_List.xlsx"); L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1400, 900); w.show(); app.processEvents()
w.open_effort("Kestrel"); app.processEvents()
w.go("library"); app.processEvents()
page = w.library_page


def idle(secs=60):
    t = time.time()
    while time.time() - t < secs:
        app.processEvents(); time.sleep(0.01)
        if not page.running() and not IW.busy(page):
            app.processEvents()
            return True
    return False


B = [("Antenna", "#dbe9ff"), ("Receiver", "#ffe9cc"), ("Console", "#d8f5d8"), ("Log", "#eeeeee")]
V2, V3 = png(figure(B)), png(figure(B[:2] + [("Display", "#ffc9c9")] + B[3:]))
store = grstore.Store(w.ws.p("graphics_review")); eid = store.new_effort("Kestrel"); store.set_current(eid)
st = store.load(eid); G.add_person(st, "Dana", "Designer"); G.add_person(st, "Lee", "Author")
pid = None
for name, data in (("Pass flow v2.png", V2), ("Pass flow v3.png", V3)):
    t = store.take_bytes(eid, data); a = (name, t["file"], t["w"], t["h"], "Dana")
    pid = G.add_version(st, pid, *a) and pid if pid else G.add_picture(st, *a)
G.version(st, pid, 2)["decisions"]["Lee"] = G.APPROVED_AS_IS
store.save(eid, st)

sent = os.path.join(tmp, "sent"); os.makedirs(sent)
D2 = swap(D1, ("four satellites", "six satellites"), ("eight hours", "four hours"))
D3 = swap(D1, ("ninety days", "one hundred twenty days"))
f1 = with_pictures(sent, "Volume II.docx", [V3], lines=D1)
f2 = with_pictures(sent, "Volume II b.docx", [V3], lines=D2)
f3 = with_pictures(sent, "Volume II c.docx", [V2], lines=D3)


def add(path, doc=""):
    page.incoming = None
    row = {"choice": "version", "doc": doc, "place": ""} if doc else {"choice": "new", "doc": None, "draft": True, "volume": "*whole", "place": ""}   # as the window sets them
    page.add([path], category="ours", choices={os.path.basename(path): row}); idle()
    return page.lib


add(f1)
doc = next(d for d in page.lib.all if d.get("draft"))["id"]
check("Draft 1 opens no window", page.incoming is None)
add(f2, doc)
check("a clean new draft opens no window", page.incoming is None and len(page.lib.doc(doc)["versions"]) == 2)


def row_of():
    page.fill()
    return next(r for r in range(page.table.rowCount()) if page.table.item(r, 0) is not None and page.table.item(r, 0).text().startswith("Volume II"))


check("... and its row says nothing of it", "lost" not in page.table.item(row_of(), 5).text(), page.table.item(row_of(), 5).text())
add(f3, doc)
win = page.incoming
check("Draft 3 opens one window", win is not None and win.isVisible() and win.title.text() == "Draft 3 is missing 2 edits from Draft 2", win and win.title.text())
said = win.view.toPlainText()
check("... each edit under its section, and the old picture", said.index("2 Technical Approach") < said.index("six satellites") < said.index("2.2 Reliability") < said.index("four hours")
      and "is version 2. Version 3 is approved." in said, said)
check("... three buttons, Make a Word Copy the main one", [b.text() for b in win.buttons() if b.isVisible()] == ["Close", "Open Compare", "Make a Word Copy"]
      and win.main.property("kind") == "primary", [b.text() for b in win.buttons()])
win.b_close.click(); app.processEvents()
r = row_of()
check("closed: the draft's row says what waits", page.table.item(r, 5).text() == "2 lost edits, 1 old picture", page.table.item(r, 5).text())
page.incoming = None
page.table.cellClicked.emit(r, 5); idle()
win = page.incoming
check("... and a click on it opens the window again", win is not None and win.isVisible() and "Draft 3 is missing" in win.title.text())
from skqt import docdetails
dd = docdetails.Details(page, page.lib.doc(doc))
check("... as does Details, from the keyboard", "See What Is Missing..." in dd.doors, dd.doors); dd.deleteLater()

files = [page.lib.path_of(v) for v in page.lib.doc(doc)["versions"]]
shas = [hashlib.sha256(open(p, "rb").read()).hexdigest() for p in files]
win.main.click(); idle()
copy = IN.copy_of(w.ws, page.lib.doc(doc))
check("Make a Word Copy makes it and says what is next", copy and win.main.text() == "Make It the Next Draft" and os.path.basename(copy) in win.next.text(), win.next.text())
check("... the drafts are as they were", shas == [hashlib.sha256(open(p, "rb").read()).hexdigest() for p in files])
folder = os.path.dirname(copy)
check("... no tool lists it", copy not in [p for _n, p in w.home_page.theme_drafts()] and copy != DVO.newest(folder)
      and copy not in [x["file"] for x in DVO.drafts(w.ws, None)]
      and not any(copy == x.path for t in ("techedit", "acronyms", "graphics", "format") for x in DC.rows(w.ws, t, folder)))
check("... Documents says the copy waits", page.table.item(row_of(), 5).text() == "2 lost edits, 1 old picture, in a Word copy", page.table.item(row_of(), 5).text())

lock = os.path.join(folder, "~$" + os.path.basename(copy)[2:]); open(lock, "w").close()
win.main.click(); idle()
check("open in Word: nothing is made, and it says to close it", len(page.lib.doc(doc)["versions"]) == 3 and "Close" in win.next.text(), win.next.text())
os.remove(lock)
asked = []
win.ask = lambda left: asked.append(left) and False
win.main.click(); idle()
check("edits still waiting in Word: it asks first, and Go Back makes nothing", asked and asked[0]["changes"] and asked[0]["comments"] and len(page.lib.doc(doc)["versions"]) == 3, asked)
win.ask = lambda left: True
win.main.click(); idle()
d = DV.Library(w.ws.p("documents")).load().doc(doc)
check("Make It the Next Draft: Draft 4, the only live one", len(d["versions"]) == 4 and d["versions"][-1]["label"] == "Draft 4"
      and [os.path.basename(x["file"]) for x in DVO.drafts(w.ws, None)] == [d["versions"][-1]["file"]], [v["label"] for v in d["versions"]])
check("... and the reminder to send it to the editor", win.title.text() == "Draft 4 is the live draft now" and "Send Draft 4 to the editor" in win.next.text(), win.next.text())
check("... with the way to its file", win.main.text() == "Show in Folder")
win.b_close.click()
check("... the row is quiet", "lost" not in page.table.item(row_of(), 5).text(), page.table.item(row_of(), 5).text())

page.incoming = None
add(with_pictures(sent, "Volume II d.docx", [V2], lines=swap(D3, ("every quarter", "every month"))), doc)
win = page.incoming
check("a later file made from the older draft is caught the same way", win is not None and win.title.text().startswith("Draft 5 is missing 2 edits"), win and win.title.text())
win.done_box.setChecked(True); win.b_close.click(); app.processEvents()
check("Don't show it again: settled without a copy", "lost" not in page.table.item(row_of(), 5).text(), page.table.item(row_of(), 5).text())

# ------------------------------------------------------------------ the same draft asked for again while it is being checked
late = with_pictures(sent, "Volume II x.docx", [V3], lines=swap(D3, ("every quarter", "every week"), ("a backup", "two backups")))
add(with_pictures(sent, "Volume II w.docx", [V3], lines=swap(D3, ("every quarter", "every week"), ("each morning", "each night"), ("a day ahead", "a week ahead"), ("four satellites", "five satellites"))), doc)
if page.incoming is not None:
    page.incoming.close()
add(late, doc)
first = page.incoming
check("a draft is checked once more for this part", first is not None and first.isVisible(), first)
first.close(); app.processEvents()
runs, whole = [], IN.arrived
IN.arrived = lambda ws, lib, d: (runs.append(d["id"]), time.sleep(0.3), whole(ws, lib, d))[-1]
opened, make = [], IW.Window.open
IW.Window.open = lambda self: (opened.append(self), make(self))[-1]
IW.see(page, doc); app.processEvents(); IW.see(page, doc); IW.see(page, doc); idle()
check("pressed again while it is being checked: checked once, one window", len(runs) == 1 and len(opened) == 1, (len(runs), len(opened)))
page.incoming.close(); idle()
check("... and closing it opens no second one", len(opened) == 1 and not page.incoming.isVisible(), len(opened))
runs.clear(); opened.clear()
IW._looker(page).look([doc]); app.processEvents(); IW._looker(page).look([doc]); idle()
check("filed again while it is being checked: looked at again, still one window", len(runs) == 2 and len(opened) == 1, (len(runs), len(opened)))
page.incoming.close(); idle()
check("... and closing it opens no second one", len(opened) == 1 and not page.incoming.isVisible(), len(opened))
IN.arrived, IW.Window.open = whole, make
IN.settle(w.ws, page.lib.doc(doc)); page.fill()

# ------------------------------------------------------------------ the other way in: a volume folder's file, filed from the line
vols = os.path.join(ED, "Their volumes"); os.makedirs(vols)
w.ws.set(DVO.KEY, {DVO.LOOSE: vols})
late = with_pictures(vols, "Volume II.docx", [V3], lines=swap(D1, ("each morning", "each evening")))
got = [o for o in DO.offers(w.ws, None)]
check("the volume folder's file is offered", [o["path"] for o in got] == [late], got)
page.incoming = None
before = IW.newest(w.ws)
DO.file_next(w.ws, got[0]); page.refresh(); IW.after_filed(w, before); idle()
check("filed from the offer line, as the same draft: the window opens too", page.incoming is not None and page.incoming.title.text().startswith("Draft 8 ") and "is missing" in page.incoming.title.text(), page.incoming and page.incoming.title.text())
page.incoming.close()
import inspect
from skqt import acrtoeffort, draftoffers, editedoffer
check("... every way a draft is filed looks", all("after_filed" in inspect.getsource(m) for m in (draftoffers, editedoffer, acrtoeffort)))

# ------------------------------------------------------------------ Graphics Review says the file's own number
import grnum
check("a version is called by the number in its file's name", [grnum.word(G.picture(st, pid), v["n"]) for v in G.picture(st, pid)["versions"]] == ["v2", "v3"])

if os.environ.get("SHOT"):
    r = IN.check(w.ws, page.lib, page.lib.doc(doc)); x = IW.Window(page, r); x.show(); app.processEvents(); x.grab().save(os.environ["SHOT"])

print(f"QT INCOMING {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
__import__("hangguard").end(0 if all(checks) else 1)
