"""4.378.0 offscreen: his card answers of 2026-12-31 (open item 311: D105, D107, D103, D95, D81). Fictional (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ.update(QT_QPA_PLATFORM="offscreen", AH_TEST="1", SK_SANDBOX_TEMP="temp_qt")
tmp = tempfile.mkdtemp(); os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
import effort as E, effortrec as R, myname
from skqt import design as D, modes, yourname as YN
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


def pump(n=3):
    for _ in range(n):
        app.processEvents()


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
app = QApplication([]); D.apply(app)
modes.save(my_name="", my_name_asked=False)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1440, 900); w.show()
login = myname.who()
w.settings_page.new_effort({"name": "Kestrel", "path": os.path.join(tmp, "Kestrel", "Kestrel_Effort_List.xlsx"), "first_use": "volume"}); pump()
rec = lambda: R.Record(w.ws.root)      # noqa: E731

# ---------------------------------------------------------------- D105 and D103 (7): Your Name
card = w.settings_page.name_card
check("D105: with no name set, Settings says the login is written", login in card.note.text() and card.note.isVisibleTo(card))
check("D105: Not Now keeps no name, and it is not asked again", YN.ask(w, "") == "" and YN.ask(w, "Pat Lee") == "" and not modes.settings().get("my_name"))
modes.save(my_name_asked=False)
check("D105: the first time a name is needed it is asked, and kept", YN.ask(w, "Pat  Lee") == "Pat Lee" and YN.ask(w, "Someone Else") == "Pat Lee" and myname.who() == "Pat Lee")
w.go("settings"); w.settings_page.refresh(); pump()
check("D105: Settings shows it", card.name.currentText() == "Pat Lee" and not card.note.isVisibleTo(card))
card.name.setCurrentText("Dana Ruiz"); card.btn.click(); pump()
check("D105: Settings changes it", modes.settings()["my_name"] == "Dana Ruiz" and myname.who() == "Dana Ruiz")
r = rec(); r.log("task", "Kestrel task added"); r.save()
L = E.EffortList(w.effort_path, "Kestrel").load(); L._hist("TERM", "added"); hist = L.history[-1] if L.history else ["", ""]
check("D103 (7): what is written carries the name, not the login", (rec().data["timeline"][-1]["who"], hist[1]) == ("Dana Ruiz", "Dana Ruiz"), (rec().data["timeline"][-1], hist))
import sincelast as SL
got = SL.changes(rec(), None, "2020-01-01T00:00")
check("D105: my own work is not listed as someone else's", not got or "Dana Ruiz" not in got["people"], got)

# ---------------------------------------------------------------- D107 (1): settings put back from a backup
import json, keepsafe as K, settingsback as SB
from skqt import settingsbackview as SV
bdir = os.path.join(tmp, "Backups"); os.makedirs(bdir)
put = lambda p, t: open(p, "w", encoding="utf-8").write(t)      # noqa: E731
read = lambda p: open(p, encoding="utf-8").read()      # noqa: E731
C2, ST = os.path.join(tmp, "there", "config"), os.path.join(tmp, "there", "settings.json"); os.makedirs(C2)
DBF = os.path.join(tmp, "there", "acronym_database.csv"); lst = os.path.join(tmp, "Heron.xlsx"); put(lst, "x")
put(DBF, "KSAT,then"); put(os.path.join(C2, "banned_words.csv"), "then"); put(os.path.join(C2, "choices.json"), "{}")
put(os.path.join(C2, "efforts.json"), json.dumps({"current": "", "efforts": {"Heron": {"path": lst}, "Gone": {"path": lst + "x"}}}))
put(ST, json.dumps({"my_name": "Pat Lee", "size": 125, "backup_dir": "old"}))
z = K.zip_settings(os.path.join(bdir, f"{K.SETTINGS_ZIP} 2026-12-30.zip"), C2, ST)
check("D107 (1): the same as here: nothing to put back", SB.plan(z, C2, ST)["parts"] == [], SB.plan(z, C2, ST))
put(DBF, "KSAT,now"); put(os.path.join(C2, "banned_words.csv"), "now"); put(ST, json.dumps({"my_name": "Dana Ruiz", "size": 100, "backup_dir": bdir}))
put(os.path.join(C2, "efforts.json"), json.dumps({"current": "Kestrel", "efforts": {"Kestrel": {"path": lst}}}))
dlg = SV.SettingsBackDialog(w.settings_page, bdir, C2, ST)
rows = [(dlg.tree.topLevelItem(i).text(0), dlg.tree.topLevelItem(i).text(1)) for i in range(dlg.tree.topLevelItemCount())]
check("D107 (1): it says what will change, and names the efforts it brings back", [r[0] for r in rows] == ["This PC's settings", "Efforts missing from the list here", "Acronym database", "Banned and avoided phrases"]
      and rows[1][1] == "Heron" and dlg.go.isEnabled(), rows)
check("D107 (1): on a PC linked to a Global folder the Global lists stay out", [p["key"] for p in SB.plan(z, C2, ST, linked=True)["parts"]] == ["own", "efforts"] and "linked" in SB.plan(z, C2, ST, linked=True)["stays"][0])
from PySide6.QtCore import Qt
dlg.tree.topLevelItem(3).setCheckState(0, Qt.Unchecked); again = []
got = SV.run(w.settings_page, dlg, lambda: again.append(1))
check("D107 (1): the ticked parts are back, the rest as it was, the efforts here kept", again == [1] and read(DBF) == "KSAT,then" and read(os.path.join(C2, "banned_words.csv")) == "now"
      and sorted(json.loads(read(os.path.join(C2, "efforts.json")))["efforts"]) == ["Heron", "Kestrel"] and json.loads(read(ST)) == {"my_name": "Pat Lee", "size": 125, "backup_dir": bdir}, read(ST))
kept = SB.backups(bdir)
check("D107 (1): what was here is kept first, and can be put back the same way", len(kept) == 2 and kept[0][2] and "KSAT,now" in __import__("zipfile").ZipFile(got["kept"]).read("app data/acronym_database.csv").decode()
      and "acronyms" in [p["key"] for p in SB.plan(got["kept"], C2, ST)["parts"]], kept)
put(os.path.join(bdir, "x.zip"), "no"); dlg = SV.SettingsBackDialog(w.settings_page, bdir, C2, ST); dlg.choose(os.path.join(bdir, "x.zip"))
check("D107 (1): a file that is no backup says so and offers nothing", "could not be read" in dlg.said.text() and not dlg.go.isEnabled(), dlg.said.text())

# ---------------------------------------------------------------- D103 (2): one number; (4) section leads from the Response Team
import effortbookfile as F, prodrules as PRL
from skqt import effortbookview as EBV, people as PE
rp = w.record_page
no = lambda: (E.EffortList(w.effort_path, "Kestrel").load().internal_no or "", rec().data.get("opportunity") or "")      # noqa: E731
w.go("record"); pump(); rp.refresh(); rp.internal.setText("A-1042"); rp.save_details(); pump()
check("D103 (2): typed as the A number, it is the Opportunity number too", no() == ("A-1042", "A-1042") and not rp.other_no.isVisibleTo(rp), no())
std = PRL.for_effort(w.config_dir, w.ws)
from prodengine.pe import hf as HF
runs = HF._slot_runs("{a_number}", std, {}, [])
check("D103 (2): headers and footers use it", std["variables"]["a_number"] == "A-1042" and "A-1042" in "".join("".join(r.itertext()) for r in runs))
EBV._putter(w)({F.OPP: "OPP-7"}); r = rec(); r.data["opportunity"] = "OPP-7"; r.save()
check("D103 (2): typed in the workbook, it is the A number too", no() == ("OPP-7", "OPP-7") and w.efforts.get("Kestrel")["internal_no"] == "OPP-7", no())
r = rec(); r.data["opportunity"] = "OPP-9"; r.save(); w.close_effort(); w.open_effort("Kestrel"); pump(); w.go("record"); rp.refresh(); pump()
check("D103 (2): two different ones from before: neither is written over, both are shown", no() == ("OPP-7", "OPP-9") and rp.other_no.isVisibleTo(rp) and "OPP-9" in rp.use_other.text() and "OPP-7" in rp.keep_this.text(), no())
rp.use_other.click(); pump()
check("D103 (2): the one picked is both", no() == ("OPP-9", "OPP-9") and not rp.other_no.isVisibleTo(rp) and rp.internal.text() == "OPP-9", no())
L = E.EffortList(w.effort_path, "Kestrel").load(); L.internal_no = ""; L.pending = True; L.save(); w.close_effort(); w.open_effort("Kestrel"); pump()
check("D103 (2): an empty one is filled from the other as the effort opens", no() == ("OPP-9", "OPP-9"), no())

r = rec(); r.add_member("Robin Vale", "Volume Lead"); r.save()
cb = PE.name_combo(w); i = cb.findData("Robin Vale")
check("D103 (4): a person on the Response Team is offered as a lead", i > 0 and not w.authors.find("Robin Vale"))
cb.setCurrentIndex(i); cb.activated.emit(i)
check("D103 (4): ... and picking one puts the name on the author list, once", w.authors.for_effort("Kestrel").count("Robin Vale") == 1 and PE.on_team(w) == [] and PE.name_combo(w).findData("Robin Vale") > 0)
r = rec(); r.add_member("Kim Sato", "Author"); r.save()
check("D103 (4): Choose Names offers them the same way", PE.pick_names(w, [], answer=["Kim Sato"]) == ["Kim Sato"] and w.authors.on_list("Kim Sato"))
r = rec(); r.add_member("Ito, Mara", "Author"); r.add_member("Lee Park, PhD", "Author"); r.add_member("Sato, Kim", "Author"); r.save()
check("D103 (4): a name with a comma is one person, and one already on the list is not offered twice", PE.on_team(w) == ["Lee Park", "Mara Ito"], PE.on_team(w))
before = set(w.authors.names()); PE.pick_names(w, [], answer=["Mara Ito"])
check("D103 (4): ... picking it adds that one name", set(w.authors.names()) - before == {"Mara Ito"}, set(w.authors.names()) - before)

# ---------------------------------------------------------------- D95 (3): the Acronyms tabs in a narrow window
w.go("acronyms"); w.acr_topline  # noqa: B018
bar = w.page_tabs


def tabs_at(wide, words=("Decide (128)", "Lists (3)", "First Use (12)")):
    w.resize(wide, 720); pump(6)
    for i, t in enumerate(words):
        bar.setTabText(i, t)
    TL.fit(w); pump(4)
    return bar.width() >= bar.sizeHint().width(), bool(bar.property("closer"))


from skqt import acrtopline as TL
check("D95 (3): at 1,024 wide with counts every tab is in sight, the tabs closer", tabs_at(1024) == (True, True), (bar.width(), bar.sizeHint().width()))
check("D95 (3): a wider window looks the same as before", tabs_at(1440) == (True, False))
for wide in (0, 900, 960, 1080):                             # Size 150% and 125% on his screen: 843 to 960 wide, as the app counts
    got = tabs_at(wide)
    check(f"D95 (3): every tab in sight at {w.width()} wide, and the lists still named", got[0] and w.acr_topline.cust.text().startswith("Customer's")
          and w.acr_topline.db.text().startswith("Databases"), (bar.width(), bar.sizeHint().width(), w.width()))
was = w.effort_name; w.effort_name = "A Very Long Name of an Effort for Ground Stations"
check("D95 (3): ... a long effort name gives way, whole in its tip", tabs_at(960)[0] and w.effort_tag.toolTip() == w.effort_name, w.effort_tag.text())
w.effort_name = was
check("D95 (3): with room again the numbers and the name are back", tabs_at(1440) == (True, False) and " of " in w.acr_topline.db.text() and w.effort_tag.text() == "In: Kestrel", w.effort_tag.text())
tabs_at(1024); w.go("record"); pump()
check("D95 (3): other pages' tabs are never closer", not bar.property("closer"))

# ---------------------------------------------------------------- Settings in a narrow window (found on his PC at Size 150%)
S = w.settings_page; w.go("settings"); pump(4)
for wide in (860, 960, 1440, 960):
    w.resize(wide, 620); pump(4); past = []
    for i, sc in enumerate(S.scrolls):
        S.section_list.setCurrentRow(i); pump(4)
        if sc.horizontalScrollBar().maximum():
            past.append((S.section_list.item(i).text(), sc.horizontalScrollBar().maximum()))
    check(f"Settings at {wide} wide: no section goes past the right edge", not past, past)
    under = [c.property("under") for sc in S.scrolls for c in sc.widget().findChildren(D.Card)]
    if wide == 1440:
        check("Settings: with room, every card's buttons are beside its title", not any(under))

from PySide6.QtWidgets import QLabel
LONG = "C:\\Users\\Kestrel\\" + "KestrelProposalEfforts" * 4 + "\\Shared\\Stationkeeper Data"
w.resize(843, 620); pump(6); past = []                       # the narrowest at Size 150% on his screen
for i, sc in enumerate(S.scrolls):                           # a path is one long word, and it can come after the page is laid out
    S.section_list.setCurrentRow(i); pump(4)
    for x in [x for x in sc.widget().findChildren(QLabel) if x.wordWrap() and ("Your data is in" in x.text() or "Team library" in x.text())]:
        old = x.text(); x.setText(f"Your data is in {LONG}."); pump(4)
        past.append((sc.horizontalScrollBar().maximum(), x.text().replace("\u200b", "") == f"Your data is in {LONG}."))
        w.resize(1900, 620); pump(6); w.resize(843, 620); pump(6); past.append((sc.horizontalScrollBar().maximum(), True)); x.setText(old)
check(f"Settings at {w.width()} wide: a long folder path takes more lines", len(past) > 3 and all(p == (0, True) for p in past), past)

# ---------------------------------------------------------------- D107 (1): the real close, which writes today's backup again (found on his PC)
from skqt import winfit as WF
cfg_, st_ = SV._places(); os.makedirs(cfg_, exist_ok=True); banned = os.path.join(cfg_, "banned_words.csv"); d2 = os.path.join(tmp, "Backups 2"); os.makedirs(d2)
w.safety.test_dir = d2
put(banned, "then"); w.safety.backup_now(wait=True, force=True); today = SB.backups(d2)[0][0]
put(banned, "now"); r = rec(); r.log("task", "Kestrel work since the backup"); r.save(); dlg = SV.SettingsBackDialog(w.settings_page, d2)
gone, WF.go_again = [], lambda: gone.append(1)
SV.SettingsBackDialog, real = (lambda *_a: dlg), SV.SettingsBackDialog
dlg.exec = lambda: 1
got = SV.run(w.settings_page)
import zipfile
check("D107 (1): put back from today's backup, which closing the app writes again: the words of the backup are here", gone == [1] and not w.isVisible() and read(banned) == "then", (gone, w.isVisible(), read(banned)))
check("D107 (1): ... and what was here is kept", bool(got) and zipfile.ZipFile(got["kept"]).read("banned_words.csv") == b"now", got)
rewritten = zipfile.ZipFile(today).read("banned_words.csv")
check("(the close did write today's backup again)", rewritten == b"now", rewritten)

print(("ANSWERS QT 43780 PASS" if all(checks) else "ANSWERS QT 43780 FAIL"), f"({sum(checks)}/{len(checks)})", flush=True)
from hangguard import end
end(0 if all(checks) else 1)
