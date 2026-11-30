"""4.92.0 the Submission Check's three sections on the report, offscreen: Deliverables leads the report (one line per
deliverable under its kind), then The whole effort, then each volume, whose part leads with Outline and Template before
the eight sections; one failing line in each new section names where it is fixed and a double-click opens it; nothing
on the deliverables list is changed by the check; the last check is kept with the new parts and the export has a sheet
for Deliverables. SK_SHOT_DIR saves the offscreen pictures. Fictional content (Kestrel)."""
import os, sys, tempfile, time, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import hangguard
import effort as E
import compliance as C, deliverables as DL, docversions as DV, docxw, effortrec as RR, finalcheck as FC, namedtemplates as NT, setupdoc as SD
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow

checks = []
SHOT = os.environ.get("SK_SHOT_DIR")


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


def shot(name):
    if SHOT:
        w.toaster.hide()
        for _ in range(5):
            app.processEvents()
        w.grab().save(os.path.join(SHOT, name))


cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
ED = os.path.join(tmp, "Kestrel"); os.makedirs(ED)
LIST = os.path.join(ED, "Kestrel_Effort_List.xlsx"); L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
PDFS = [os.path.join(A.BASE_DIR, "test_samples", "rfp_walk", n) for n in ("Section_L_print.pdf", "SOW.pdf")]
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show(); app.processEvents()
w.open_effort("Kestrel"); app.processEvents()
w.read_page.read(PDFS, os.path.join(ED, "Kestrel_Compliance_Matrix.xlsx"))
t0 = time.time()
while not (w.review is not None and w.stack.currentWidget() is w.assign_page) and time.time() - t0 < 120:
    app.processEvents(); time.sleep(0.02)
M = w.review.M
fp = w.finalcheck_page

# ---- our outline: two volumes; a template picked for the first
M.outline = C.parse_outline("Volume I Technical\n1 Technical Approach\n1.1 Bus Design\n1.2 Payload\n2 Risk\nVolume II Management\n1 Management Approach\n2 Staffing")
SD.set_volumes(M, "several", heads=["Volume I Technical", "Volume II Management"])
check("our outline has two volumes", [n for n, _e in SD.volume_groups(M)] == ["Volume I Technical", "Volume II Management"], SD.volume_groups(M))
t = NT.new(cfg, "Kestrel RFP Volume")
NT.make(cfg, os.path.join(tmp, "Templates"), t["id"])
check("a template is picked for Volume I", NT.pick(M, w.ws, cfg, "Volume I Technical", t["id"], w.effort_path) is not None)

# ---- the volumes: Volume I has a heading renamed, one missing and a pasted style; Volume II is as our outline has it
d1 = docxw.Doc(); d1.heading("1 Technical Approach", 1); d1.para("The Kestrel bus carries the payload.")
d1.heading("1.1 Bus Layout", 2); d1.para("The bus is a hexagonal frame."); d1.heading("1.2 Payload", 2); d1.para("The payload is an imager.")
v1 = os.path.join(tmp, "Volume I Technical.docx"); d1.save(v1)
z = zipfile.ZipFile(v1); parts = {n: z.read(n) for n in z.namelist()}; z.close()
parts["word/styles.xml"] = parts["word/styles.xml"].replace(b"</w:styles>", b'<w:style w:type="paragraph" w:customStyle="1" w:styleId="Pasted"><w:name w:val="Pasted Body"/></w:style></w:styles>')
parts["word/document.xml"] = parts["word/document.xml"].replace(b"<w:p><w:r><w:t xml:space=\"preserve\">The bus is", b"<w:p><w:pPr><w:pStyle w:val=\"Pasted\"/></w:pPr><w:r><w:t xml:space=\"preserve\">The bus is", 1)
with zipfile.ZipFile(v1, "w") as z2:
    for n, b in parts.items():
        z2.writestr(n, b)
d2 = docxw.Doc(); d2.heading("1 Management Approach", 1); d2.para("The team meets weekly."); d2.heading("2 Staffing", 1); d2.para("Twelve people.")
v2 = os.path.join(tmp, "Volume II Management.docx"); d2.save(v2)

# ---- the deliverables list: one of each kind, and one with no file
lib = DV.Library(w.ws.p("documents")).load()
form_p = os.path.join(tmp, "Pricing Form.docx"); f = docxw.Doc(); f.heading("Pricing Form", 1); f.para("Unit price:"); f.save(form_p)
sow_w = os.path.join(tmp, "SOW for redline.docx"); s = docxw.Doc(); s.heading("Statement of Work", 1); s.para("The contractor shall deliver."); s.save(sow_w)
fd, _v = lib.add(form_p, [], doc_name="Pricing Form"); sd, _v = lib.add(sow_w, [], doc_name="SOW for redline"); lib.save()
rec = RR.Record(w.ws.root)
for name, kind, extra in (("Volume I Technical", "write", {}), ("Volume II Management", "write", {}), ("Volume III Cost", "write", {}),
                          ("Pricing Form", "form", {"doc_id": fd["id"], "returns": "fill"}), ("Redlined SOW", "redline", {"doc_id": sd["id"], "returns": "redline"}),
                          ("Small business plan", "file", {})):
    did = DL.add(rec, name)
    DL.get(rec, did).update(dict(extra, shred_kind=kind))
rec.save()
before = [dict(d) for d in DL.items(RR.Record(w.ws.root))]

w.go("finalcheck"); app.processEvents()
fp.add_volumes([v1, v2]); app.processEvents()
t0 = time.time()
got = fp.check(); app.processEvents()
took = time.time() - t0
print(f"INFO Check now took {took:.2f} s with two small volumes and six deliverables")
tops = [fp.tree.topLevelItem(i) for i in range(fp.tree.topLevelItemCount())]
check("the report's order: Deliverables, then each volume (the whole effort between them when it has lines)",
      [x.text(0) for x in tops][0] == "Deliverables" and [x.text(0) for x in tops][-2:] == ["Volume I Technical", "Volume II Management"]
      and (len(tops) == 3 or tops[1].text(0) == FC.WHOLE), [x.text(0) for x in tops])
dl = tops[0]
kinds = [dl.child(i).text(0) for i in range(dl.childCount())]
check("Deliverables is in its kinds", kinds == ["Document We Write", "Form We Fill In", "Redline We Return", "File We Submit"], kinds)
lines = {dl.child(i).child(j).text(0): dl.child(i).child(j) for i in range(dl.childCount()) for j in range(dl.child(i).childCount())}
check("one line per deliverable", len(lines) == 6 and set(lines) == {d["name"] for d in before}, list(lines))
check("a deliverable with no file is a fail that says so", lines["Small business plan"].text(1) == FC.FAIL and "No file yet" in lines["Small business plan"].text(2)
      and lines["Volume III Cost"].text(1) == FC.FAIL)
check("a volume we write that is in the report passes and says where", lines["Volume I Technical"].text(1) == FC.PASS and "Checked below as Volume I Technical" in lines["Volume I Technical"].text(2))
check("the form as it arrived and the redline with nothing marked need a person", lines["Pricing Form"].text(1) == FC.HUMAN and lines["Redlined SOW"].text(1) == FC.HUMAN,
      (lines["Pricing Form"].text(2), lines["Redlined SOW"].text(2)))
check("the Deliverables part says its fails first", dl.text(1) == "2 fail" and "2 need a person" in dl.text(2), (dl.text(1), dl.text(2)))
check("each line names Deliverables as where it is fixed", all(it.text(3) == "Deliverables" for it in lines.values()))
v1top, v2top = tops[-2], tops[-1]
secs1 = [v1top.child(i).text(0) for i in range(v1top.childCount())]
check("a volume's part leads with Outline and Template, then the eight", secs1[:2] == ["Outline", "Template"] and secs1[2:] == [s_ for s_ in FC.SECTIONS if s_ in secs1], secs1)
ol = v1top.child(0).child(0)
check("Outline: the renamed heading and the missing one are a fail, fixed on Outline", ol.text(1) == FC.FAIL and "Renamed: 1.1 Bus Design reads" in ol.text(2)
      and "Not in the volume: 2 Risk" in ol.text(2) and ol.text(3) == "Outline", ol.text(2))
tp = {v1top.child(1).child(j).text(0): v1top.child(1).child(j) for j in range(v1top.child(1).childCount())}
check("Template: the style the template does not have is a fail that names it", "Styles in use" in tp and tp["Styles in use"].text(1) == FC.FAIL
      and "Pasted Body" in tp["Styles in use"].text(2) and "Kestrel RFP Volume" in tp["Styles in use"].text(2), {k: (v.text(1), v.text(2)) for k, v in tp.items()})
o2 = v2top.child(0)
check("Volume II's headings match our outline: its Outline section is closed and says so", o2.text(0) == "Outline" and o2.text(1) == "Nothing to fix, as of the last check" and not o2.isExpanded())
t2 = v2top.child(1).child(0)
check("Volume II has no template picked: Needs a person, never a pass", t2.text(1) == FC.HUMAN and "No template is picked" in t2.text(2) and t2.text(3) == "Setup")
texts = " ".join(it.text(c) for tp_ in tops for s_ in [tp_.child(i) for i in range(tp_.childCount())] for it in [s_] + [s_.child(j) for j in range(s_.childCount())] for c in (0, 1, 2))
check("nothing says done", "done" not in texts.lower())
check("the check changed nothing on the deliverables list", [dict(d) for d in DL.items(RR.Record(w.ws.root))] == before)
shot("sc2_1_the_report_leads_with_deliverables.png")
fp.tree.scrollToItem(v1top.child(1), fp.tree.ScrollHint.PositionAtCenter); app.processEvents()
shot("sc2_2_outline_and_template_in_a_volume.png")

# ---- a line opens where it is fixed
fp.tree.itemDoubleClicked.emit(lines["Small business plan"], 0); app.processEvents()
check("a Deliverables line opens Deliverables", w.stack.currentWidget() is w.deliverables_page)
w.go("finalcheck"); app.processEvents()
fp.tree.itemDoubleClicked.emit(ol, 0); app.processEvents()
check("the Outline line opens Outline", w.stack.currentWidget() is w.outline_page)
w.go("finalcheck"); app.processEvents()
check("the counts above take the new parts in", fp.totals()[FC.FAIL] >= 4 and fp.p_fail.text() == f"{fp.totals()[FC.FAIL]} fail")

# ---- kept, and exported
last = w.ws.get("final_last")
check("the last check is kept with Deliverables in it", last and any(r.get("lead") for r in last["reports"]) and not FC.changed(last, fp.volumes()))
fp.reports = []; fp.last = None; fp.tree.clear(); fp.refresh(); app.processEvents()
check("after a restart Deliverables still leads", fp.tree.topLevelItem(0).text(0) == "Deliverables")
out = fp.export(os.path.join(tmp, "Submission Check.xlsx"))
import openpyxl
wb = openpyxl.load_workbook(out)
check("the export has a sheet for Deliverables, with where each line is fixed", "Deliverables" in wb.sheetnames and wb["Deliverables"]["E2"].value == "Deliverables"
      and [r[0].value for r in wb["Summary"].iter_rows(min_row=3)][:2] == ["Volume I Technical", "Volume II Management"])
w.close()
print(f"QT SUBMISSION SECTIONS 4920 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
