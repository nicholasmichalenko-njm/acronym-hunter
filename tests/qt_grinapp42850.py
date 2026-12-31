"""4.285.0 (GI-A, claude/stationkeeper-roles-direction.md; his words 2026-12-21 17:33 MT): Graphics Review inside
Stationkeeper. A menu entry after Technical Editing (call c); with no effort open it says what it is for; with one open
it shows the review of that effort, kept beside the effort; the person reviews under their Stationkeeper name; Graphic
designer, Production, Proposal Manager and Admin are the Designer side (resolve a thread, upload a new version; call b),
Author and Reviewer mark up; a Review Pack from the Author edition comes back into the open effort."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
os.environ["SK_THEME"] = "light"
import app_gui as A
tmp = tempfile.mkdtemp()
A.CONFIG_DIR = os.path.join(tmp, "appconfig"); os.makedirs(A.CONFIG_DIR)
A.SETTINGS_FILE = os.path.join(tmp, "settings.json"); A.CHOICES_FILE = os.path.join(tmp, "choices.json")
import branding as BR, effort as E, grmodel as M, grstore, roleaccess as RA, workspace as W, office_pdf as OP
OP.available = lambda: False
from PySide6.QtGui import QColor, QImage
from PySide6.QtWidgets import QApplication, QMessageBox, QLabel
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D, modes as MO
from skqt.mainwin import MainWindow, RAIL
from skqt.grwin import ReviewWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


def picture(name, color):
    img = QImage(160, 100, QImage.Format_ARGB32); img.fill(QColor(color))
    p = os.path.join(tmp, name); img.save(p)
    return p


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
W.Workspace(W.data_dir_for(LIST), "Kestrel")
MO.save(my_name="R. Diaz", home_layout={}, hide_other_roles=False, rail_collapsed=[])
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()

entries = [k for k, _t in RAIL[0][1]]
check("Graphics Review is a menu entry after Technical Editing and Rules, before the line above Drafts",
      entries[entries.index("techedit") + 1:][:2] == ["rules", "graphicsreview"] and entries.index("graphicsreview") < entries.index("drafts")
      and "graphicsreview" in w.step_btns)
check("Drafts, Redlining and Submit stay in the menu after it, in that order",
      entries[entries.index("drafts"):] == ["drafts", "redline", "deliverables"] and "redline" in w.step_btns, entries)
w.go("graphicsreview"); app.processEvents()
check("with no effort open it says what it is for and offers the way in", w.stack.currentWidget() is w.noeffort_page
      and "Graphics Review" in w.noeffort_page.say.text())

w.open_effort("Kestrel"); app.processEvents()
w.go("graphicsreview"); app.processEvents()
pg = w.graphicsreview_page
rw = pg.win
check("with Kestrel open, the review of Kestrel opens as the page", w.stack.currentWidget() is pg and isinstance(rw, ReviewWindow)
      and rw.edition == "app" and rw.st["effort"]["name"] == "Kestrel" and w.page_title.text() == "Graphics Review")
check("... kept beside the effort, in its working folder", rw.store.home == os.path.join(w.ws.root, "graphics_review")
      and [e["name"] for e in rw.store.efforts()] == ["Kestrel"])
check("... the person is the one at this PC; the proposal manager (no role set) is the Designer side", rw.me == "R. Diaz"
      and M.role_of(rw.st, "R. Diaz") == "Designer")
fm = {a.text(): a.menu() for a in rw.menuBar().actions()}
ftexts = [a.text() for a in fm["File"].actions()]
check("... no effort switching, new effort, roles or Close: the effort and the person are Stationkeeper's",
      not rw.effort_btn.isVisibleTo(w) and "New effort..." not in ftexts and "Edit roles..." not in ftexts and "Close" not in ftexts
      and "Switch effort" not in [a.menu().title() for a in fm["File"].actions() if a.menu()] and not rw.person_btn.isEnabled()
      and "People and roles..." not in [a.text() for a in fm["Edit"].actions()])
rw.upload([picture("kestrel_orbit.png", "#1f5fad")]); app.processEvents()
pid = rw.pid
rw.drawn("box", [10, 10, 40, 20]); mid = rw.version()["marks"][0]["id"]
rw.bus.post.emit(mid, "Label the orbit")
rw.bus.resolve.emit(mid); app.processEvents()
check("the Designer side resolves a thread, and its file card offers Upload new version", M.is_resolved(rw.version()["marks"][0])
      and rw.files.card_of[pid].upload.isVisibleTo(w))
rw.upload_version(pid, picture("kestrel_orbit_v2.png", "#2b8a3e")); app.processEvents()
check("... v2 uploaded", M.newest(M.picture(rw.st, pid))["n"] == 2)

# an author in the Author edition: export from the app, mark up there, and back
packs = rw.export_packs(tmp, [rw.eid])
zstore = grstore.Store(os.path.join(tmp, "zip_author")); zstore.set_me("M. Chen")
zw = ReviewWindow(zstore, "", edition="author")
zw.open_pack(packs[0]); app.processEvents()
zw.drawn("circle", [5, 5, 30, 30]); zmid = zw.version()["marks"][-1]["id"]
zw.bus.post.emit(zmid, "Wrong color on the arrow")
zpacks = zw.export_packs(os.path.join(tmp, "out"), [zw.eid]) if os.makedirs(os.path.join(tmp, "out")) is None else []
rw.open_pack(zpacks[0]); app.processEvents()
v = M.newest(M.picture(rw.st, pid))
check("an author's Review Pack comes back into the open effort (its marks and comments)", len(rw.store.efforts()) == 1
      and any(c["text"] == "Wrong color on the arrow" for m in v["marks"] for c in m["comments"]))

# review findings (4.287.0): a pack from another effort asks first; a renamed effort keeps its review
from skqt import grdialogs as GD
ostore = grstore.Store(os.path.join(tmp, "osprey")); ostore.set_me("M. Chen")
ow = ReviewWindow(ostore, "", edition="author"); ow.store.rename_effort(ow.eid, "Osprey"); ow.open_effort(ow.eid)
ow.upload([picture("osprey_mast.png", "#f08c00")])
os.makedirs(os.path.join(tmp, "osp"))
opack = ow.export_packs(os.path.join(tmp, "osp"), [ow.eid])[0]
asked = []
GD.ask = lambda *a, **k: asked.append(a[2]) or None
n_pics = len(rw.st["pics"])
rw.open_pack(opack); app.processEvents()
check("a Review Pack from another effort asks before it is merged; Cancel leaves the effort as it was",
      asked and "Osprey" in asked[0] and len(rw.st["pics"]) == n_pics, asked)
GD.ask = lambda *a, **k: a[3][0]
rw.open_pack(opack); app.processEvents()
check("... and merges into the open effort when the person says so", len(rw.st["pics"]) == n_pics + 1
      and [e["name"] for e in rw.store.efforts()] == ["Kestrel"])
renamed = pg.store_for(w.ws, "Kestrel Phase 2")
check("a renamed effort keeps its review (the one in its folder takes the new name)",
      [e["name"] for e in renamed.efforts()] == ["Kestrel Phase 2"] and len(renamed.load(renamed.current())["pics"]) == n_pics + 1)
pg.store_for(w.ws, "Kestrel"); pg.key = None; w.go("graphicsreview"); app.processEvents(); rw = pg.win

# review: two PCs on the same effort's folder keep each other's work; an unreadable file is never saved over
other = ReviewWindow(pg.store_for(w.ws, "Kestrel"), "", edition="app", me="M. Chen", designer=False)
other.pick_picture(pid); other.drawn("box", [50, 50, 70, 70]); chen = other.version()["marks"][-1]["id"]
rw.pick_picture(pid); rw.drawn("circle", [80, 20, 100, 40]); diaz = rw.version()["marks"][-1]["id"]
on_disk = rw.store.read_saved(rw.eid)
ids = {m["id"] for p in on_disk["pics"] for v in p["versions"] for m in v["marks"]}
check("two people on the same effort's review keep each other's marks (the second save folds in the first)",
      chen in ids and diaz in ids, (chen, diaz))
rj = os.path.join(rw.store.folder(rw.eid), "review.json"); good = open(rj, "rb").read()
open(rj, "w").write("{broken")
rw.drawn("box", [1, 1, 9, 9]); app.processEvents()
check("... and a review file that cannot be read is not saved over", open(rj).read() == "{broken"
      and "Not saved" in rw.saved.text(), rw.saved.text())
open(rj, "wb").write(good); other.close()
pg.key = None; w.go("graphicsreview"); app.processEvents(); rw = pg.win

# an Author in Stationkeeper marks up but neither resolves nor uploads a new version
w.home_page.customize({"role": "Author", "order": BR.preset("Author")["order"], "hidden": BR.preset("Author")["hidden"]})
w.refresh_access(); w.go("graphicsreview"); app.processEvents()
aw = pg.win
check("an Author opens it too (to mark up), as the Author side", w.stack.currentWidget() is pg and aw is not rw
      and M.role_of(aw.st, "R. Diaz") == "Author")
aw.pick_version(pid, 2)
open_mark = next(m for m in aw.version()["marks"] if not M.is_resolved(m))
aw.bus.resolve.emit(open_mark["id"]); app.processEvents()
check("... no Upload new version on its card", not aw.files.card_of[pid].upload.isVisibleTo(w))
check("... cannot resolve a thread", not M.is_resolved(next(m for m in aw.version()["marks"] if m["id"] == open_mark["id"])))
n_before = M.newest(M.picture(aw.st, pid))["n"]
aw.upload_version(pid, picture("kestrel_orbit_v3.png", "#c2255c")); app.processEvents()
check("... cannot upload a new version (refused, said why)", M.newest(M.picture(aw.st, pid))["n"] == n_before
      and "Designer" in aw.statusBar().currentMessage())
w.home_page.customize({"role": RA.DESIGNER, "order": BR.preset(RA.DESIGNER)["order"], "hidden": BR.preset(RA.DESIGNER)["hidden"]})
w.refresh_access(); w.go("graphicsreview"); app.processEvents()
check("a Graphic designer is the Designer side", M.role_of(pg.win.st, "R. Diaz") == "Designer"
      and not w.step_btns["graphicsreview"].property("offrole"))
w.home_page.customize({"role": "Capture", "order": BR.preset("Capture")["order"], "hidden": BR.preset("Capture")["hidden"]})
w.refresh_access(); app.processEvents()
check("Capture does not have it by default (greyed)", w.step_btns["graphicsreview"].property("offrole"))

# 4.356.0 (open item D58, 9): light, the page's own theme: names on the cards and the Decision List's bar
from skqt import grstyle as GS
for name, T in (("light", D.LIGHT), ("dark", D.DARK)):
    GS.use(T)
    low = [(c, bg) for c in M.COLORS for bg in (T["surface2"], T["rail"]) if D.contrast(GS.readable(c, bg), bg) < 4.5]
    check(f"every person's name reads on a card and on Files, {name}", not low, low)
GS.use(D.tokens())
from skqt.grfiles import DecisionList
D.apply(app, "light"); dl = DecisionList(); dl.resize(280, 60); dl.show(); app.processEvents()
at = dl.head.grab().toImage().pixelColor(dl.head.width() - 12, dl.head.height() // 2 - 2)
check("the Decision List's bar is not white behind its white words", D.contrast(at.name(), "#ffffff") >= 4.5, at.name())
dl.resize(250, 300); dl.fill({"people": []}, [{"by": "Samantha Kestrel-Ortiz", "d": max(GS.DECISION_TEXT, key=len), "at": ""}]); app.processEvents()
who = dl.findChild(QLabel, "dlName")
check("a long name beside the longest decision takes a second line and shows whole (4.378.0, D76)",
      who.height() >= who.heightForWidth(who.width()) > who.fontMetrics().height() * 1.5, (who.size(), who.heightForWidth(who.width())))
dl.deleteLater()

# 4.356.0 (E33): words typed in a comment and not posted, when the app closes
from skqt import grdialogs as GD
g = w.graphicsreview_page.refresh(); said = []
if g is not None and g.pid:
    g.drawn("box", [5, 5, 60, 60]); mid = g.version()["marks"][-1]["id"]; g.comments.cards[mid].reply.setText("Typed here.")
    was, GD.ask = GD.ask, lambda _p, t, x, b, danger=None: said.append(x)
    from skqt import saveask as SVA
    check("closing asks about a comment typed and not posted, and Go Back stays", not SVA.may_leave(w) and len(said) == 1
          and "Typed here." in said[0] and g.comments.cards[mid].reply.text() == "Typed here.", said)
    GD.ask = lambda _p, t, x, b, danger=None: b[0]
    check("... Post It posts it and goes on", SVA.may_leave(w) and g.version()["marks"][-1]["comments"][-1]["text"] == "Typed here.")
    GD.ask = was
else:
    check("Graphics Review has a picture to type on", False, (g, getattr(g, "pid", None)))

MO.save(my_name="", home_layout={}, hide_other_roles=False, rail_collapsed=[])
n = sum(checks)
print(f"QT GRAPHICS REVIEW IN THE APP 4.285.0 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
