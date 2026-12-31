"""4.376.0 offscreen (SF-1; decision 214: in a folder with its own layout the app makes nothing but its own data, "asks once
where a kind of file it saves goes"). An effort in his own folders: the first export asks for a folder, the answer is
kept, and Effort Settings changes it; its package carries his documents in his folders. Fictional (Kestrel, Heron)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ.update(QT_QPA_PLATFORM="offscreen", AH_TEST="1", SK_SANDBOX_TEMP="temp_qt")
tmp = tempfile.mkdtemp(); os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import hangguard
import docintake as DI, docversions as DV, effortfolders as EF, effortlib as EL, effortpkg as P, keepsafe as K, startplace as SP, workspace as W
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D, ownplaces as OP
from skqt.mainwin import MainWindow
checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.show()
R = os.path.join(tmp, "Kestrel RFP")
for rel, text in (("Section L.txt", "The offeror shall submit two volumes."), ("Forms/Price.txt", "Enter each price."), ("Staffing/Price.txt", "Name each person.")):
    p = os.path.join(R, *rel.split("/")); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w").write(text)
LIST = SP.list_path(R, "Kestrel")
w.settings_page.new_effort({"name": "Kestrel", "path": LIST, "own_layout": True}); app.processEvents()
lp = w.library_page; w.go("library"); lp.refresh()
files = [(p, r) for p, r in SP.gather([R])["files"] if p.endswith(".txt")]
plan = DI.plan(lp.lib, [p for p, _r in files], DI.read)
for e in plan:
    e.update(category="ours", role="not_needed", place=os.path.relpath(os.path.dirname(e["path"]), R).replace(os.sep, "/").strip("."))
DI.apply(lp.lib, plan); lp.refresh()

asked = []
OP.ask = lambda host, kind, places: asked.append((kind, list(places))) or "Forms"
OP.ON = True
p1 = w.out_path("audit"); p2 = w.out_path("matrix_export")
check("the first export asks where exports go, offering his folders", len(asked) == 1 and asked[0][0] == "exports" and asked[0][1] == ["", "Forms", "Staffing"], asked)
check("... and it goes there, that one and the next", os.path.dirname(p1) == os.path.dirname(p2) == os.path.join(R, "Forms"), (p1, p2))
OP.ask = lambda host, kind, places: asked.append((kind, [])) or "Setup Files"
p3 = w.out_path("setup_documents")
check("another kind of file is asked for on its own, and a new folder is made when one is typed", len(asked) == 2 and p3 == os.path.join(R, "Setup Files") and os.path.isdir(p3), p3)
OP.ask = lambda host, kind, places: asked.append((kind, [])) or None
from skqt import redlinepage as RPG
check("looking at Redlining asks nothing", RPG.folder(w) == R and len(asked) == 2, asked)
OP.once(w, "redlines"); OP.once(w, "redlines")
check("closing the question keeps the effort's folder, and it is not asked again", len(asked) == 3 and EF.folder(LIST, "redlines") == R, asked)
rp = w.pages["record"] if "record" in getattr(w, "pages", {}) else w.record_page
rp.refresh() if hasattr(rp, "refresh") else None
check("Effort Settings shows Where Files Go... for this effort", not rp.places_btn.isHidden())
dlg = OP.Places(w); dlg.boxes["exports"].setCurrentIndex(dlg.boxes["exports"].findData("Staffing")); dlg.accept()
check("... and changes it", EF.own_places(LIST)["exports"] == "Staffing" and os.path.dirname(w.out_path("audit")) == os.path.join(R, "Staffing"))
import shutil
shutil.rmtree(os.path.join(R, "Setup Files")); was = dict(EF.own_places(LIST)); wrote = []
_keep, OP.keep = OP.keep, lambda h, k, p: (wrote.append(k), _keep(h, k, p))[1]
dlg = OP.Places(w); dlg.boxes["exports"].setCurrentIndex(0); dlg.accept(); OP.keep = _keep
check("a folder that was moved away stays the answer until it is changed: Save writes only what was changed", wrote == ["exports"]
      and EF.own_places(LIST)["setup"] == was["setup"] == "Setup Files" and not os.path.isdir(os.path.join(R, "Setup Files")), (wrote, EF.own_places(LIST)))
dlg = OP.Places(w); check("... and the window shows it, not the effort's folder", dlg.boxes["setup"].currentData() == "Setup Files"); dlg.reject()

# ---- the package
a = rp._package_args() if hasattr(rp, "_package_args") else {}
pk = os.path.join(tmp, "k.skpkg"); P.save(pk, "Kestrel", LIST, w.ws.root, info=a.get("info"), customer_dir="", volumes_dir="")
to = os.path.join(tmp, "there"); got = P.unpack(pk, to, W.data_dir_for)
P.repoint(got["data"], got["customer_dir"], got["matrix"], got["moved"])
back = EL.attach(DV.Library(os.path.join(got["data"], "documents")).load(), got["list"])
at = sorted(os.path.relpath(back.path_of(d["versions"][-1]), to).replace(os.sep, "/") for d in back.all)
check("its package holds his documents, and they come out in the same folders", at == ["Forms/Price.txt", "Section L.txt", "Staffing/Price.txt"]
      and all(back.has_original(d["versions"][-1]) for d in back.all), at)
check("... and the copy is still an effort in his own folders", EF.own_layout(got["list"]))
from skqt import pkgimport as PI
into = os.path.join(tmp, "Imported"); os.makedirs(into); PI.import_package(w, path=pk, dest=into, mode="both"); app.processEvents()
mine = os.path.join(into, os.listdir(into)[0]) if os.listdir(into) else into
check("imported into the app it keeps his folders, and Customer Documents is not made", w.effort_path.startswith(mine) and EF.own_layout(w.effort_path)
      and os.path.isfile(os.path.join(mine, "Forms", "Price.txt")) and not os.path.isdir(os.path.join(mine, "Customer Documents")), sorted(os.listdir(mine)))
w.open_effort("Kestrel"); app.processEvents()
lb = EL.attach(DV.Library(w.ws.p("documents")).load(), LIST); dr = lb.all[0]; dr["category"], dr["draft"] = "volume", True
for d in lb.all[1:]:
    d["category"] = "volume"; d.pop("draft", None)
lb.save(); names = [n for n, _p in P.plan(LIST, w.ws.root, library="customer")[0] if n.startswith("own/")]
check("the backup carries its drafts, as it does for any effort, and not the other documents", names == ["own/" + lb.latest(dr)["erel"]], names)
w.close_effort()

LIST2 = os.path.join(tmp, "Efforts", "Heron", "Heron_Effort_List.xlsx")
w.settings_page.new_effort({"name": "Heron", "path": LIST2}); app.processEvents()
n = len(asked); w.out_path("audit"); rp.refresh() if hasattr(rp, "refresh") else None
check("an effort with the default folders is asked nothing, and its settings do not offer it", len(asked) == n and rp.places_btn.isHidden())
print(f"{sum(checks)} of {len(checks)}"); print("QT OWN PLACES OK" if all(checks) else "QT OWN PLACES FAILED"); hangguard.end(0 if all(checks) else 1)
