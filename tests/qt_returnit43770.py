"""4.377.0 offscreen (steps CD-1 to CD-3 of claude/stationkeeper-documents-hub-direction.md, "A solicitation file that is also
our deliverable"; Nicholas's cards of 2026-12-30: "Keep theirs, work in a linked copy", "When adding, or later on
Documents"). We Return It in Add Documents and on Documents, our copy's row, and the customer's newer version.
Fictional (Heron)."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import hashlib, shutil
import deliverables as DL, delivnext as DN, docfolders as F, docintake as DI, docxw, effortfolders as EF, effortrec as RR, pdfmini, typemarks as T
from PySide6.QtCore import QMimeData, QUrl, Qt
from PySide6.QtGui import QDragEnterEvent, QDropEvent
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.Yes)
from skqt import addplan as AP, adddocs as AD, returnit as RI
from skqt import design as D
from skqt import doctree as DT
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


def wait(cond, secs=60):
    t0 = time.time()
    while time.time() - t0 < secs and not cond():
        app.processEvents(); time.sleep(0.02)
    return cond()


def pdf(path, lines):
    os.makedirs(os.path.dirname(path), exist_ok=True); pdfmini.write(path, [lines], size=9); return path


def docx(path, lines):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    d = docxw.Doc(); [d.para(x) for x in lines]; d.save(path); return path


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
LIST = os.path.join(tmp, "Efforts", "Heron", "Heron_Effort_List.xlsx")
w.settings_page.new_effort({"name": "Heron", "path": LIST, "first_use": "volume"}); app.processEvents()
root = EF.root(w.effort_path)
w.go("library"); app.processEvents()
pg = w.library_page; pg.refresh(); app.processEvents()
lib = pg.lib

import docversions as DV, ourcopy as OC
CUST = F.rel(lib, EF.folder(LIST, "customer", make=False))
IN = os.path.join(tmp, "inbox")
FORM = ["Past Performance Form", "The offeror shall enter the name of the contract below."]
P_FORM = docx(os.path.join(IN, "Heron Past Performance.docx"), FORM)
P_TPL = docx(os.path.join(IN, "Heron Volume Template.docx"), ["Volume template", "The offeror shall write the approach here."])
P_RFP = pdf(os.path.join(IN, "Heron RFP.pdf"), ["L.1 GENERAL", "The offeror shall submit two volumes."])
P_CERT = pdf(os.path.join(IN, "Heron Certificate.pdf"), ["Certificate", "The offeror shall return this certificate."])
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest().upper()    # noqa: E731
rec = lambda: RR.Record(w.ws.root)                                          # noqa: E731
r0 = rec(); d_form = DL.add(r0, "Past Performance Form", kind="Form"); DL.get(r0, d_form)["shred_kind"] = "form"; r0.save()


def window(paths, vols=("Volume I Technical", "Volume II Cost"), put_in=CUST):
    plan = DI.plan(pg.lib, list(paths), DI.read)
    return AD.AddDialog(pg, plan, pg.lib, pg.effort_rec(), put_in, vols, True), plan


def at(dlg, path):
    return next(i for i, e in enumerate(dlg.plan) if e["path"] == path)


def doc(name):
    return next(d for d in pg.lib.all if d["name"] == name)


def cells():
    return [(pg.table.item(r, 0).text(), pg.table.item(r, 5).text()) for r in range(pg.table.rowCount()) if pg.table.item(r, 5) is not None]


# ---- Add Documents
dlg, plan = window([P_FORM, P_TPL, P_RFP, P_CERT]); dlg.show(); app.processEvents()
f, t, r, c = (at(dlg, p) for p in (P_FORM, P_TPL, P_RFP, P_CERT))
for i in (f, t, r, c):
    dlg.rows[i]["typ"].pick("customer")
app.processEvents()
check("a Customer Doc's row asks We Return It, on No", not dlg.rows[f]["ret"].isHidden() and dlg.rows[f]["ret"].currentText() == "We Return It: No"
      and [dlg.rows[f]["ret"].itemText(k) for k in range(1, 5)] == ["Fill It In", "Write from It", "Redline It", "Send As Is"])
dlg.rows[r]["typ"].pick("reference")
check("any other type does not", dlg.rows[r]["ret"].isHidden())
dlg.rows[r]["typ"].pick("customer")
dlg.check_rows([f, c]); dlg.all_ret.pick("fill"); app.processEvents()
check("the line above sets the checked files", [dlg.returns(i) for i in (f, t, r, c)] == ["fill", "", "", "fill"])
dlg.check_rows([f, c], False)
check("Fill It In asks the deliverable, and suggests the one Shred found", not dlg.rows[f]["deliv"].isHidden() and dlg.rows[f]["deliv"].currentData() == d_form)
dlg.rows[t]["ret"].pick("draft"); app.processEvents()
check("Write from It asks Draft Of, and Add waits for it", not dlg.rows[t]["vol"].isHidden() and not dlg.ok.isEnabled())
dlg.rows[t]["vol"].setCurrentIndex(dlg.rows[t]["vol"].findData("Volume I Technical")); app.processEvents()
dlg.rows[c]["ret"].pick("draft"); app.processEvents()
check("a PDF cannot be written from, and its row says so", any("We Return It" in p for p in dlg.problems()))
dlg.rows[c]["ret"].pick("submit"); app.processEvents()
keep = dlg.answers()
dlg2, plan2 = window([P_FORM, P_TPL, P_RFP, P_CERT]); dlg2.restore(keep)
check("the answers are there when the table is made again", [dlg2.returns(at(dlg2, p)) for p in (P_FORM, P_TPL, P_RFP, P_CERT)] == ["fill", "draft", "", "submit"]
      and dlg2.rows[at(dlg2, P_TPL)]["vol"].currentData() == "Volume I Technical")
check("nothing holds Add", dlg.ok.isEnabled() and dlg.ready())
dlg.hide()
AP.run(pg, dlg.result_plan()); wait(lambda: pg.worker is None or not pg.worker.isRunning()); wait(lambda: len(pg.lib.all) == 7, 30); app.processEvents()
form, tpl = doc("Heron Past Performance"), doc("Heron Volume Template")
o1, o2, o3 = (OC.copy_of(pg.lib, x["id"]) for x in (form, tpl, doc("Heron Certificate")))
check("after the add each has a copy that is ours, of its type", [T.of(pg.lib, x) for x in (o1, o2, o3)] == [["fill"], ["draft"], ["submit"]] and o2["volume"] == "Volume I Technical", [x["name"] for x in pg.lib.all])
check("the customer's files are Customer Docs, in their folder, as received", all(T.of(pg.lib, x) == ["customer"] and F.place_of(pg.lib, x) == CUST for x in (form, tpl))
      and sha(pg.lib.path_of(form["versions"][0])) == sha(P_FORM))
check("the RFP has none", OC.copy_of(pg.lib, doc("Heron RFP")["id"]) is None)
x = DL.get(rec(), d_form)
check("the deliverable Shred found holds both files", x["doc_id"] == form["id"] and x["our_doc"] == o1["id"], x)
check("one deliverable for the certificate, none twice", sum(1 for y in DL.items(rec()) if y.get("our_doc") == o3["id"]) == 1 and len(DL.items(rec())) == 2, DL.items(rec()))

# ---- its row
pg.fill(); app.processEvents()
rows = cells(); names = [n for n, _s in rows]
k = next(i for i, n in enumerate(names) if n.startswith("Heron Past Performance"))
check("our copy is under the customer's file, indented, and says where it stands", names[k + 1] == "\u21b3 Ours: Heron Past Performance" and rows[k + 1][1] == "Same as Received", rows)
docx(pg.lib.path_of(o1["versions"][-1]), FORM + ["Contract name: Kestrel relay"])
pg.fill(); app.processEvents()
check("filled in, it is In Work", cells()[k + 1][1] == "In Work, made from Final RFP", cells())
nx = DN.next_of(DL.get(rec(), d_form), pg.lib, "")
check("the deliverable says In Work, and Open the form opens ours", nx["state"] == "In Work" and nx["action"] == "form" and nx["path"] == pg.lib.path_of(o1["versions"][-1]), nx)

# ---- the customer's amended form
v2 = docx(os.path.join(IN, "amended", "Heron Past Performance.docx"), FORM + ["The offeror shall state the contract value."])
dlg, plan = window([v2]); dlg.rows[0]["typ"].pick("customer"); app.processEvents()
box = dlg.rows[0]["what"]; words = [box.itemText(i) for i in range(box.count())]
check("an amended form is offered as a version of the customer's file, never of our copy", "Version of Heron Past Performance" in words and not any("Ours:" in s for s in words), words)
dlg.close()
sents = DI.read(v2); dest = os.path.join(F.path(pg.lib, CUST), "Heron Past Performance A1.docx"); shutil.copy2(v2, dest)
pg.lib.add(dest, sents, doc_id=form["id"], label="Amendment 1"); pg.refresh(); app.processEvents()
form, o1 = pg.lib.doc(form["id"]), pg.lib.doc(o1["id"]); mine = sha(pg.lib.path_of(o1["versions"][-1]))
line = next(s for n, s in cells() if n.startswith("\u21b3 Ours: Heron Past"))
check("our copy says a newer one came, and nothing in it has changed", line == "Amendment 1 is newer; made from Final RFP" and sha(pg.lib.path_of(o1["versions"][-1])) == mine, line)
done = docx(os.path.join(IN, "back", "Heron Past Performance.docx"), FORM + ["Contract name: Kestrel relay", "Period: five years"])
dlg, plan = window([done], put_in=""); words = [dlg.rows[0]["what"].itemText(i) for i in range(dlg.rows[0]["what"].count())]; dlg.close()
check("a completed form from outside is offered first as a version of ours", next(s for s in words if s.startswith("Version of")) == "Version of Ours: Heron Past Performance", words)
check("the status click compares the customer's two versions", RI.status_clicked(pg, o1, RI.COMPARE) == "versions" and w.compare_page.sel == (form["id"], form["versions"][0]["id"], form["versions"][1]["id"]), w.compare_page.sel)
w.go("library"); app.processEvents(); o1 = pg.lib.doc(o1["id"])
check("... or starts a fresh copy, as a new version of ours", RI.status_clicked(pg, o1, RI.FRESH) == "fresh" and len(pg.lib.doc(o1["id"])["versions"]) == 2
      and OC.line(pg.lib, pg.lib.doc(o1["id"]))[0] == "Same as Received" and sha(pg.lib.path_of(o1["versions"][0])) == mine)

# ---- later, on Documents
said = []; _st = w.status; w.status = lambda t, *a, **k: (said.append(t), _st(t, *a, **k))
from PySide6.QtWidgets import QMenu
rfp = doc("Heron RFP"); m = QMenu(pg); sub = RI.menu(pg, m, [rfp["id"]])
check("a Customer Doc's right-click has We Return It, on No", [(a.text(), a.isChecked()) for a in sub.actions()][:2] == [("No", True), ("Fill It In", False)])
check("our copy's does not", RI.menu(pg, m, [o1["id"]]) is None and RI.menu(pg, m, [rfp["id"], o1["id"]]) is None)
check("Fill It In makes our copy and its deliverable", RI.set_how(pg, "fill", [rfp["id"]], deliverable="new") == 1 and OC.copy_of(pg.lib, rfp["id"]) is not None and len(DL.items(rec())) == 3)
cp = OC.copy_of(pg.lib, rfp["id"])
check("Send As Is after it changes the copy's type, not the copy", RI.set_how(pg, "submit", [rfp["id"]]) == 1 and OC.copy_of(pg.lib, rfp["id"])["id"] == cp["id"]
      and DN.kind_key(OC.held(rec(), cp)) == "file" and len(DL.items(rec())) == 3, (T.of(pg.lib, OC.copy_of(pg.lib, rfp["id"])), OC.held(rec(), cp), said))
check("back to No keeps our copy as a file of ours", RI.set_how(pg, "", [rfp["id"]], keep=RI.KEEP) == 1 and pg.lib.doc(cp["id"]) is not None and not OC.link(pg.lib.doc(cp["id"])))
p = pg.lib.path_of(pg.lib.doc(tpl["id"])["versions"][0]); p2 = pg.lib.path_of(o2["versions"][-1])
check("... or moves it to the Trash, and the customer's file stays", RI.set_how(pg, "", [tpl["id"]], keep=RI.TRASH) == 1 and pg.lib.doc(o2["id"]) is None
      and not os.path.exists(p2) and os.path.isfile(p) and pg.lib.doc(tpl["id"]) is not None, pg.lib.doc(o2["id"]))
check("Redline It makes no copy", RI.set_how(pg, "redline", [tpl["id"]], deliverable="new") == 1 and OC.copy_of(pg.lib, tpl["id"]) is None and T.of(pg.lib, pg.lib.doc(tpl["id"])) == ["customer", "redline"])
n = len(DL.items(rec()))
check("Write from It after it: the redline's deliverable goes", RI.set_how(pg, "draft", [tpl["id"]], volume="Volume II Cost") == 1 and len(DL.items(rec())) == n - 1
      and T.of(pg.lib, pg.lib.doc(tpl["id"])) == ["customer"])

# ---- an effort from before: the form was filled in in place
P_OLD = docx(os.path.join(IN, "Heron Old Form.docx"), ["Old form", "The offeror shall state its size."])
dest = os.path.join(F.path(pg.lib, CUST), "Heron Old Form.docx"); shutil.copy2(P_OLD, dest)
old = pg.lib.add(dest, DI.read(dest), doc_name="Heron Old Form")[0]; pg.lib.set_returns(old["id"], ["fill"])
import docreturn as DR
DR.sync(rec(), pg.lib); pg.fill(); app.processEvents()
from skqt import docfocus as DF
check("a file marked both ways is left as it is, with one line", T.of(pg.lib, old) == ["customer", "fill"] and DF.needs(pg, old) == (DF.OFFER, "warn"), DF.needs(pg, old))
r_ = next(i for i in range(pg.table.rowCount()) if pg.table.item(i, 0).text().startswith("Heron RFP")); n0 = len(pg.lib.all)
from skqt import dochub as DHB
DHB._clicked(pg, r_, DHB.STATUS); check("a click on an empty status does nothing", len(pg.lib.all) == n0)
docx(dest, ["Old form", "The offeror shall state its size.", "Size: small"]); pg.fill()
check("filled in where it was, its line is still the offer, not read it again", DF.needs(pg, old) == (DF.OFFER, "warn"), DF.needs(pg, old))
_n = DF.needs; DF.needs = lambda *a: ("Changes to review", "warn"); pg.fill(); DF.needs = _n
r_ = next(i for i in range(pg.table.rowCount()) if pg.table.item(i, 0).text().startswith("Heron Old Form"))
DHB._clicked(pg, r_, DHB.STATUS); check("a click on another status makes no copy", OC.copy_of(pg.lib, old["id"]) is None); pg.fill()
filled = sha(dest); n = len(DL.items(rec()))
check("its blank is gone: Cancel changes nothing", RI.set_how(pg, "fill", [old["id"]], blank="", deliverable="new") == 0 and OC.copy_of(pg.lib, old["id"]) is None and sha(dest) == filled)
tid = DR.tile_of(rec(), old["id"], "fill")["id"]
check("the blank added again: what was filled in is ours, and the customer's file is itself", RI.set_how(pg, "fill", [old["id"]], blank=P_OLD, deliverable=tid) == 1
      and sha(dest) == sha(P_OLD) and sha(pg.lib.path_of(OC.copy_of(pg.lib, old["id"])["versions"][0])) == filled and len(DL.items(rec())) == n, len(DL.items(rec())))
cert = pg.lib.doc(doc("Heron Certificate")["id"])
check("the type Form to Fill In, ticked on a Customer Doc, is given to our copy", T.of(pg.lib, cert) == ["customer"] and __import__("skqt.typetags", fromlist=["x"]).set_type(pg, "fill", [cert["id"]], deliverable="new") == 1
      and T.of(pg.lib, pg.lib.doc(cert["id"])) == ["customer"] and T.of(pg.lib, OC.copy_of(pg.lib, cert["id"])) == ["fill"])

# ---- to another effort: both go, and are linked there
# Add New Version on the customer's file: the row starts as that document's version, never as one of our copy
from skqt import docstatus as DS3
seen, _win = [], AD.window


class _Shut:
    more = None

    def exec(self):
        return QDialog.Rejected


def _look(page, plan):
    d_ = AD.AddDialog(page, plan, page.lib, page.effort_rec(), None, ("Volume I Technical",), True)
    seen.append((d_.kind(0), (d_.doc_of(0) or {}).get("id"), d_.is_customer(0))); d_.deleteLater()
    return _Shut()


AD.window = _look
P_TPL2 = docx(os.path.join(IN, "v2", "Heron Volume Template.docx"), ["Volume template", "The offeror shall write the approach here.", "The offeror shall number each page."])
for d_ in [x for x in pg.lib.all if x["name"] == "Heron Volume Template" and not OC.link(x)][:1]:
    tpl_, was_ours = d_["id"], OC.copy_of(pg.lib, d_["id"]) is not None
    DS3.newer_version(pg, d_, P_TPL2); wait(lambda: bool(seen) and not pg.running())
AD.window = _win
check("Add New Version on the customer's file starts as its next version", was_ours and seen == [("version", tpl_, True)], (was_ours, seen))
from skqt import movedoc as MD
L2 = os.path.join(tmp, "Efforts", "Osprey", "Osprey_Effort_List.xlsx")
w.settings_page.new_effort({"name": "Osprey", "path": L2, "first_use": "volume"}); app.processEvents()
w.open_effort("Heron"); app.processEvents(); w.go("library"); pg.refresh(); app.processEvents()
mv = MD.MoveTo(pg, [pg.lib.doc(cert["id"])]); mv.to.setCurrentIndex(mv.to.findData("Osprey"))
check("Move To says our copy goes too", "Ours: Heron Certificate goes too" in mv.what.text(), mv.what.text())
own_at = F.place_of(pg.lib, OC.copy_of(pg.lib, cert["id"]))
check("both are moved", MD.run(pg, [cert["id"]], {"into": "Osprey", "place": CUST, "terms": False}) == 2)
l2 = MD._lib_at(w, "Osprey"); a = next(d for d in l2.all if d["name"] == "Heron Certificate"); b = OC.copy_of(l2, a["id"])
check("... and linked there, each in a folder of its side", b is not None and F.place_of(l2, a) == CUST and F.place_of(l2, b) != CUST, [(d["name"], F.place_of(l2, d)) for d in l2.all])
check("... and ours is in the folder it had here", F.place_of(l2, b) == own_at, (F.place_of(l2, b), own_at))
# a move that stops partway: what went is still linked there
w.open_effort("Osprey"); app.processEvents(); w.go("library"); pg.refresh(); app.processEvents()
a, b = pg.lib.doc(a["id"]), OC.copy_of(pg.lib, a["id"])
said_, _st9 = [], w.status
from skqt import docfocus as DF2, docstatus as DS2
_c = DS2._changes; DS2._changes = lambda _p, d_: (3, 2) if d_["id"] == b["id"] else None
got = DF2.needs(pg, b); DS2._changes = _c
check("our copy with changes to review says so", got[0].startswith("Changes to review"), got)
extra = next((d_ for d_ in pg.lib.all if d_["id"] not in (a["id"], b["id"])), None)
real = MD._one
if extra is None:
    ids_ = [a["id"], b["id"], "gone"]; tog = OC.together; OC.together = lambda _l, i: ids_
MD._one = lambda h, i, *k: real(h, i, *k) if i in (a["id"], b["id"]) else {"ok": False, "why": "It could not be read."}
n_ = MD.run(pg, [a["id"], b["id"]] + ([extra["id"]] if extra else []), {"into": "Heron", "place": CUST, "terms": False}); MD._one = real
if extra is None:
    OC.together = tog
_mv = OC.moved; OC.moved = lambda *_a: (_ for _ in ()).throw(OSError("in use")); w.status = lambda t, *a_, **k_: said_.append(str(t))
w.open_effort("Heron"); app.processEvents(); w.go("library"); pg.refresh(); app.processEvents()
f_ = next(d_ for d_ in pg.lib.all if d_["name"] == "Heron Volume Template")
MD.run(pg, [f_["id"]], {"into": "Osprey", "place": CUST, "terms": False}); OC.moved = _mv; w.status = _st9
check("a link that could not be made there is said", any("could not be linked" in t for t in said_), said_[-3:])
lh = MD._lib_at(w, "Heron"); a2 = next(d_ for d_ in lh.all if d_["name"] == "Heron Certificate" and not OC.link(d_))
check("a move that stops partway leaves the two that went linked", n_ == 2 and OC.copy_of(lh, a2["id"]) is not None, (n_, [(d_["name"], OC.link(d_).get("doc")) for d_ in lh.all]))
print(f"RETURN IT {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
__import__("hangguard").end(0 if all(checks) else 1)
