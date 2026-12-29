"""4.334.0 offscreen (TS-3 of claude/stationkeeper-template-sets-direction.md; his cards of 2026-12-22): each value of a set
is a dropdown of what the other sets hold, with New Value and where it comes from; Take when that set changed; the same
for a style and a Quick Part; Make a Global Set from This on an effort's card. Fictional (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ.update(QT_QPA_PLATFORM="offscreen", AH_TEST="1", SK_SANDBOX_TEMP="temp_qt", SK_THEME="light")
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import effort as E, effortformat as EFM, effortset as ES, globalsets as GSS, prodrules as PRL, setvalues as SV
import stylehistory as SH, templatelib as TL
from PySide6.QtWidgets import QApplication
from skqt import design as theme, mainwin as MW, setplace as SP, setvaluesview as SVV

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
reg = E.Registry(os.path.join(cfg, "efforts.json"))
d = os.path.join(tmp, "Kestrel"); os.makedirs(d); p = os.path.join(d, "Kestrel_Effort_List.xlsx")
L = E.EffortList(p, "Kestrel"); L.pending = True; L.save(); reg.put("Kestrel", path=p)
lib = TL.Library(cfg); lib.add("style", "Kestrel Body", {"font": "Georgia", "size": 12.0}, summary="Georgia, 12 pt")
lib.add("quickpart", "Kestrel Callout", {"entry": "Kestrel Callout", "sha": "one"})
GSS.ensure(cfg); GSS.start(cfg, p, "efforts")
app = QApplication([]); theme.apply(app)
w = MW.MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show(); app.processEvents()
bar, vis = w.std_bar, lambda b: b.isVisibleTo(w)
pump = lambda: [app.processEvents() for _ in range(4)]
items = lambda box: [box.itemText(i) for i in range(box.count())]


def put(sid, key, v):
    with ES.as_set(sid):
        d = PRL.load(cfg); d["company"]["variables"][key] = v; PRL.save(cfg, d)


# ------------------------------------------------------------------ an effort's Formatting
w.open_effort("Kestrel"); pump(); w.rail_go("prodstd"); pump()
pg = w.effortfmt_page; r = pg.rows["body_font"]
font = PRL.load(cfg)["company"]["variables"]["body_font"]
check("Formatting shows three cards, in his order", [c.title.text() for c in pg.table.cards.values()] == ["Text", "Tables and Captions", "Page Layout"])
check("a value is a dropdown: Kestrel, New Value, then what each Global set holds, by name", items(r.pick) == ["Kestrel", "New Value...", "Use the Value From",
      f"{font} (Efforts)", f"{font} (Page-Limited Efforts)", f"{font} (Programs)"], items(r.pick))
check("... the one in use, and where it comes from", r.pick.currentText() == f"{font} (Efforts)" and r.came.text() == "Efforts" and not vis(r.take), (r.pick.currentText(), r.came.text()))
check("a group's name cannot be picked", not r.pick.model().item(0).isEnabled() and not r.pick.model().item(2).isEnabled())
r.pick.setCurrentIndex(1); r.picked(); pump()
check("New Value opens a box in its place, with Save and Cancel", vis(r.input) and vis(r.b_save) and not vis(r.pick))
r.input.setEditText("Arial"); r.b_save.click(); pump()
check("... Save: it is Kestrel's own", EFM.get(cfg, w.ws, "body_font")["shown"] == "Arial" and r.pick.currentText() == "Arial (Kestrel)" and r.came.text() == "Set for Kestrel" and vis(r.pick),
      (r.pick.currentText(), r.came.text()))
r.open_new(); pump(); r.edit.layout().itemAt(r.edit.layout().count() - 1).widget().click(); pump()
check("Cancel leaves it", vis(r.pick) and r.edit is None and r.pick.currentText() == "Arial (Kestrel)")
i = items(r.pick).index(f"{font} (Programs)"); r.pick.setCurrentIndex(i); r.picked(); pump()
check("another set's value", EFM.get(cfg, w.ws, "body_font")["shown"] == font and r.came.text() == "Programs", r.came.text())
s = pg.rows["body_size"]; was = EFM.get(cfg, w.ws, "body_size")["shown"]
put("", "body_size", 14); pg.refresh(); pump()
check("Efforts changed since: said, and offered; Kestrel is as it was", s.came.text() == "Efforts is now 14 pt" and vis(s.take) and s.take.text() == "Take 14 pt"
      and EFM.get(cfg, w.ws, "body_size")["shown"] == was, (s.came.text(), s.take.text()))
s.take.click(); pump()
check("Take", EFM.get(cfg, w.ws, "body_size")["shown"] == 14 and s.came.text() == "Efforts" and not vis(s.take))
from skqt.custdocs import Ctx
Ctx(w).reg.add("Format", "Font", "12-point Arial"); pg.refresh(); pump()
check("the customer's rule in red where the value breaks it", r.bad and "The customer requires Arial" in r.came.text(), r.came.text())
pg.edited("body_font", pg.rfp_map["body_font"][0]); pump()
check("... and said to be why, once taken", not r.bad and r.came.text() == "The customer requires it", r.came.text())
pg.table.put("caption_font", "Verdana"); pump()
m = pg.table.menu("caption_font")
check("a right click puts it back, or in a Global set", [a.text() for a in m.actions()] == ["Back to What the Set Gives", "Put This Value in a Global Set"], [a.text() for a in m.actions()])
e = pg.table.give("caption_font", "limited"); pump()
with ES.as_set("limited"):
    lim = PRL.load(cfg)["company"]["variables"]["caption_font"]
check("... into the one picked, and only that one", lim == "Verdana" and e["set_name"] == "Page-Limited Efforts" and pg.rows["caption_font"].came.text() == "Page-Limited Efforts" and vis(pg.b_undo), lim)
pg.undo_keep(); pump()
with ES.as_set("limited"):
    lim = PRL.load(cfg)["company"]["variables"]["caption_font"]
check("... Undo", lim != "Verdana" and not vis(pg.b_undo), lim)
vol = pg.scope.itemData(1); pg.scope.setCurrentIndex(1); pg.fill(); pump()
pg.table.put("table_size", 7.0); pump()
check("one volume's own value", EFM.get(cfg, w.ws, "table_size", vol)["effort"] == 7.0 and EFM.get(cfg, w.ws, "table_size")["effort"] is None and pg.rows["table_size"].came.text() == "Set for Kestrel")
pg.scope.setCurrentIndex(0); pg.fill(); pump()

# ------------------------------------------------------------------ Styles and Quick Parts
lib = TL.Library(cfg)
with ES.as_set(""):
    g = TL.Library(cfg); SH.save(g, next(i["id"] for i in g.items if i["kind"] == "style"), {"font": "Georgia", "size": 15.0})
    g.add("style", "Kestrel Quote", {"font": "Arial", "size": 9.0}, summary="Arial, 9 pt")
w.rail_go("styles"); pump(); sp = w.styles_page
check("with no style selected there is no strip", not vis(sp.strip))
sp.select(sp.row_ids[0]); pump()
check("a style selected: its name, a dropdown, and the set it came from changed since", vis(sp.strip) and sp.strip.name.text() == "Kestrel Body"
      and sp.strip.came.text() == "Efforts changed since" and vis(sp.strip.take), (sp.strip.name.text(), sp.strip.came.text(), items(sp.strip.pick)))
sp.strip.take.click(); pump()
check("Take It: the new version is in the list, and stays selected", sp.lib.values(sp.lib.get(sp.cur_item()))["size"] == 15.0 and sp.strip.came.text() == "Efforts" and not vis(sp.strip.take))
dl = SVV.bring_others(sp, "style", run=False)
check("Bring in from Another Set lists what this set lacks", [dl.list.item(i).text() for i in range(dl.list.count())] == ["Kestrel Quote (Efforts)"])
check("... it comes in", SVV.bring_others(sp, "style", keys=[("style:kestrel quote", "efforts")]) == 1 and len(sp.row_ids) == 2)
w.rail_go("designs"); pump(); qp = w.designs_page
qp.pick_kind("quick"); pump()
check("a Quick Part says where it comes from too", vis(qp.strip) and qp.strip.name.text() == "Kestrel Callout" and qp.strip.came.text() == "Efforts", (qp.strip.name.text(), qp.strip.came.text(), qp.row_ids))

# ------------------------------------------------------------------ a Global set
SP.open_set(w, "limited"); pump()
sf = w.pages["setfmt"]
check("a Global set's Formatting is the same dropdowns", w.stack.currentWidget() is sf and w.page_title.text() == "Page-Limited Efforts" and bar.tabs["prodstd"].isChecked()
      and w.step_btns["tplsets"].isChecked() and vis(bar.b_every) and vis(bar.b_layout) and not vis(bar.b_back), w.page_title.text())
f = sf.rows["body_font"]
check("... never its own set among the others", items(f.pick) == ["Page-Limited Efforts", "New Value...", "Use the Value From", f"{font} (Efforts)", f"{font} (Programs)"], items(f.pick))
sf.table.put("body_size", 10.0); pump()
with ES.as_set("limited"):
    check("a value typed there is that set's", PRL.load(cfg)["company"]["variables"]["body_size"] == 10.0 and sf.rows["body_size"].came.text() == "Its own value")
check("... and no other's", PRL.load(cfg)["company"]["variables"]["body_size"] == 10.0 and SV.held(cfg, "", SV.FMT)["fmt:body_size"]["at"] == 14)
bar.b_every.click(); pump()
check("Every Setting is the full editor on this set, with a way back", w.stack.currentWidget() is w.prodstd_page and vis(bar.b_back) and ES.set_here() == "limited")
bar.b_back.click(); pump()
check("... Back to Formatting", w.stack.currentWidget() is sf and ES.set_here() == "limited")

# ------------------------------------------------------------------ a Global set from an effort
w.rail_go("tplsets"); pump(); tp = w.tplsets_page; c = tp.effort_cards["Kestrel"]
check("the effort's card says how far it is from its set", c.own.text() == "1 value of its own, 1 the customer requires.", c.own.text())
c.b_make.click(); pump()
check("Make a Global Set from This asks a name, and leaves out the customer's unless unticked", vis(tp.form) and tp.form.title.text() == "Make a Global Set from Kestrel"
      and vis(tp.f_leave) and tp.f_leave.isChecked() and not vis(tp.f_from))
tp.f_name.setText("Coast Efforts"); n = tp.create(); pump()
h = SV.held(cfg, n["id"], SV.FMT)
check("... it holds Kestrel's own, not the customer's font", h["fmt:caption_font"]["at"] == "Verdana" and h["fmt:body_font"]["at"] == font and w.page_title.text() == "Coast Efforts", (h["fmt:caption_font"], h["fmt:body_font"]))
w.rail_go("tplsets"); pump(); tp.b_new.click(); pump()
check("New Set asks where its values start, as before", vis(tp.f_from) and not vis(tp.f_leave))
w.close()
print(f"QT SETVALUES 43340 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
