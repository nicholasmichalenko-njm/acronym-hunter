"""3.38.1 every saved file still writes the format number formats.py lists, so a format change cannot slip in without
raising the number, adding the step that reads the old one and a golden set (see formats.py)."""
import json, os, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "data")
import app_gui as A  # noqa: F401
import formats as F, prodrules as PRL, rulebook as RB, templatelib as TL, authorlist as AL, effortpkg as P, teamdata as TD
import teampack as TP, updatepack as UP, effortrec as R

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
PRL.save(cfg, PRL.load(cfg))
check("production standards", json.load(open(os.path.join(cfg, PRL.FILE)))["version"] == F.number("production standards"))
RB.set_on(cfg, 3, False)
check("rules", json.load(open(os.path.join(cfg, RB.FILE)))["format"] == F.number("rules") == RB.FORMAT)
lib = TL.Library(cfg); lib.save()
idx = next(os.path.join(d, f) for d, _ds, fs in os.walk(cfg) for f in fs if f == "index.json")
check("template library", json.load(open(idx))["format"] == F.number("template library"))
check("author list", AL.FORMAT == F.number("author list"))
check("effort package", P.FORMAT == F.number("effort package"))
check("team pack", TP.FORMAT == F.number("team pack"))
check("Stationkeeper Data file", TD.FORMAT == F.number("Stationkeeper Data file"))
import standardsbook as SB, teamlib as TLB, openpyxl                     # 4.7.0
bk = os.path.join(tmp, "Company Standards.xlsx"); SB.write(bk, PRL.load(cfg)["company"], [])
about = {r[0]: r[1] for r in openpyxl.load_workbook(bk)["Read me"].iter_rows(values_only=True) if r}   # 4.59.0: Read me
check("Company Standards workbook", about.get("Format") == F.number("Company Standards workbook") == SB.FORMAT, about)
TLB.mark_dirty(cfg)
check("team library state", json.load(open(os.path.join(cfg, TLB.STATE)))["format"] == F.number("team library state"))
check("update pack", UP.FORMAT == F.number("update pack"))
rec = R.Record(os.path.join(tmp, "eff")); os.makedirs(rec.folder, exist_ok=True); rec.save()
check("effort record", json.load(open(rec.path))["v"] == F.number("effort record"))
import docversions as DVS                                  # 4.193.0 (DV2): an effort's Documents
_dl = DVS.Library(os.path.join(tmp, "eff_docs", "documents")); os.makedirs(_dl.folder, exist_ok=True); _dl.save()
check("effort documents", json.load(open(_dl.index_path))["v"] == F.number("effort documents") == DVS.INDEX_FORMAT)
import effort as E, openpyxl
L = E.EffortList(os.path.join(tmp, "Kestrel_Effort_List.xlsx"), "Kestrel"); L.add_or_update("KTV", Definition="Kestrel Test Vehicle"); L.save()
_wb = openpyxl.load_workbook(L.path, read_only=True)       # read-only books hold the file on Windows until closed
ab = {r[0]: r[1] for r in _wb["About"].iter_rows(values_only=True) if r}
_wb.close()
check("effort acronym list", ab.get("Format") == F.number("effort acronym list") == E.FORMAT, ab)
# format 2 (3.52.0 to 3.75.0) had Approver and Approved on, and four statuses; format 1 wrote SS Approver
wb = openpyxl.load_workbook(L.path); ws = wb["Effort List"]
hd = [c.value for c in ws[1]]
ncol = len(hd) + 1
ws.cell(row=1, column=ncol).value = "SS Approver"; ws.cell(row=2, column=ncol).value = "R. Diaz"
ws.cell(row=2, column=hd.index("Status") + 1).value = "Approved"; wb.save(L.path); wb.close()
old = E.EffortList(L.path, "Kestrel").load()
check("an older list reads: Approved is In the list", old.rows["KTV"]["Status"] == "In the list", old.rows.get("KTV"))
check("... and its approver moves into the history", any("R. Diaz" in " ".join(h) for h in old.history), old.history)
old.save()
_wb = openpyxl.load_workbook(L.path, read_only=True)
hdr = [c.value for c in _wb["Effort List"][1]]
_wb.close()
check("... and the next save has no approval columns", "Approver" not in hdr and "SS Approver" not in hdr, hdr)
import effortbook as EBK, workspace as _W                   # 4.177.0 (ER1): the effort's own workbook and what it last agreed
_ews = _W.Workspace(os.path.join(tmp, "eff_ws"), "Kestrel"); os.makedirs(_ews.root, exist_ok=True)
EBK.tick(_ews, L.path, "Kestrel")
_wb = openpyxl.load_workbook(EBK.book_path(L.path, "Kestrel"), read_only=True)
ab = {r[0]: r[1] for r in _wb["Read me"].iter_rows(values_only=True) if r}
_wb.close()
check("effort record workbook", ab.get("Format") == F.number("effort record workbook") == EBK.FORMAT, ab)
check("effort record base", json.load(open(_ews.p(EBK.BASE), encoding="utf-8"))["format"] == F.number("effort record base"))
import effortrelink as ER                                  # 3.68.0: the marker in an effort's folder
mk = ER.write_marker(L.path, "Kestrel")
check("effort marker", json.load(open(mk, encoding="utf-8"))["format"] == F.number("effort marker"))
import outlinelayouts as OLY                               # 3.73.0: outline layouts set ahead of time
OLY.save(cfg, OLY.load(cfg))
check("outline layouts", json.load(open(os.path.join(cfg, OLY.FILE), encoding="utf-8"))["format"] == F.number("outline layouts") == OLY.FORMAT)
import pagelayouts as PGL                                  # 4.42.0: named page layouts and numbering
PGL.save(cfg, PGL.load(cfg))
check("named layouts", json.load(open(os.path.join(cfg, PGL.FILE), encoding="utf-8"))["format"] == F.number("named layouts") == PGL.FORMAT)
from skqt import usage as UG                                # 3.74.0: button use on this PC
UG.save(cfg, UG.load(cfg))
check("button use", json.load(open(os.path.join(cfg, UG.FILE), encoding="utf-8"))["format"] == F.number("button use") == UG.FORMAT)
import efftrain as ETR                                      # 3.76.0: the effort's training samples
import secure as _SEC, sensitivity as _SN
_SEC.EFFORT_LEVEL = _SN.CUI                                  # 4.159.0 (D27): kept only for an effort at most CUI
class _S: pass
_s = _S(); _s.ws = type("W", (), {"root": cfg})(); _s.effort = object()
ETR.add(_s, "misread", "KSF", "KSE", ["Kestrel_Large_Diagram.png"])
check("training samples", json.load(open(ETR.path_of(cfg), encoding="utf-8"))["format"] == F.number("training samples") == ETR.FORMAT)
import picreadings as PRD                                     # 3.80.0: the pictures' readings with the effort
PRD.use(cfg); PRD.put("k1", [((1, 2, 30, 12), "KTV", 0.91, "read")]); PRD.flush()
check("picture readings", json.load(open(os.path.join(cfg, PRD.FILE), encoding="utf-8"))["format"] == F.number("picture readings") == PRD.FORMAT)
import pictext as PTX                                         # 4.119.0: each picture's text, kept between checks
PTX.put("k1", "sig1", "KTV"); PTX.flush()
check("picture text", json.load(open(os.path.join(cfg, PTX.FILE), encoding="utf-8"))["format"] == F.number("picture text") == PTX.FORMAT)
PRD.use(None)
import acrchecks as ACK                                       # 4.123.0: each check of a volume's draft, kept (AC3)
ACK.add(type("WS", (), {"root": cfg})(), "Volume I", ACK.snapshot({"use": {"KTV": 1}}, "Tech.docx"))
check("acronym checks", json.load(open(os.path.join(cfg, ACK.FILE), encoding="utf-8"))["format"] == F.number("acronym checks") == ACK.FORMAT)
import acrflags as AFL                                        # 4.137.0: a flag on one place (FL1)
AFL.add(type("WS", (), {"root": cfg})(), "KTV", "Tech.docx (para 3-9)", "Other", "a note")
check("acronym flags", json.load(open(os.path.join(cfg, AFL.FILE), encoding="utf-8"))["format"] == F.number("acronym flags") == AFL.FORMAT)
import programdocs as PDX                                     # 4.295.0: a program document's own list (PB-B)
PDX._keep_nots(type("WS", (), {"root": cfg})(), {"KTV": ["d1"]})
check("program not terms", json.load(open(os.path.join(cfg, PDX.FOLDER, PDX.NOTS), encoding="utf-8"))["format"] == F.number("program not terms") == PDX.FORMAT)
check("program document", F.number("program document") == PDX.FORMAT)
import acrskip as ASK                                         # 4.139.0: Left out always (SK1)
ASK.add("RE", "REVIEW", folder=cfg)                            # 4.188.0: the file keeps Part of a word rules (EL1)
check("acronym skips", json.load(open(ASK.path(cfg), encoding="utf-8"))["format"] == F.number("acronym skips") == ASK.FORMAT)
import exclusionlists as XLS                                  # 4.188.0: Exclusion Lists.xlsx (EL1)
ASK.add("Dr.", folder=cfg)
import openpyxl as _OX
_rm = {r[0].value: r[1].value for r in _OX.load_workbook(XLS.path(cfg))[XLS.README].iter_rows(min_row=1, max_row=5)}
check("exclusion lists workbook", _rm.get("Format") == F.number("exclusion lists workbook") == XLS.FORMAT, _rm)
import teamsheet as TSHT                                     # 4.248.0: the team Style Sheet
TSHT.add("PoP", ["POP"], folder=cfg)
_rm = {r[0].value: r[1].value for r in _OX.load_workbook(TSHT.path(cfg))[TSHT.README].iter_rows(min_row=1, max_row=5)}
check("global wall of truth workbook", _rm.get("Format") == F.number("global wall of truth workbook") == TSHT.FORMAT, _rm)
XLS.carry_database([("KQX", "KQX", "")], folder=cfg)
check("exclusion carried", json.load(open(os.path.join(cfg, XLS.CARRIED), encoding="utf-8"))["format"] == F.number("exclusion carried") == 1)
import notterms as NTM                                        # 4.167.0: Not a term across efforts (LR4)
NTM.note(["KQZ"], "Kestrel", folder=cfg)
check("acronym not terms", json.load(open(NTM.path(cfg), encoding="utf-8"))["format"] == F.number("acronym not terms") == NTM.FORMAT)
import verifystate as VS, verifyroles as VRO, ocrpdf as OCP     # 3.84.0: Verify's decisions, its menu, scan readings
vs = VS.Store(cfg); vs.set_role("Kestrel SOW.pdf", ["1:0"], "h1")
check("verify", json.load(open(os.path.join(cfg, VS.FILE), encoding="utf-8"))["format"] == F.number("verify") == VS.FORMAT)
VRO.save_team(cfg, VRO.defaults())
check("verify menu", json.load(open(os.path.join(cfg, VRO.TEAM_FILE), encoding="utf-8"))["format"] == F.number("verify menu") == VRO.FORMAT)
OCP.save_readings(os.path.join(cfg, "copy.pdf"), {"1": []})
check("scan readings", json.load(open(OCP.readings_path(os.path.join(cfg, "copy.pdf")), encoding="utf-8"))["format"]
      == F.number("scan readings") == OCP.READINGS_FORMAT)
import sectiondesigns as SDZ                                   # 3.87.0: the Section designs library
SDZ._save(cfg, {"designs": []})
check("section designs", json.load(open(os.path.join(cfg, SDZ.FOLDER, "index.json"), encoding="utf-8"))["format"]
      == F.number("section designs") == SDZ.FORMAT)
import shredtypes as STY, reshred as RSH                       # 4.1.0: the piece types, the re-shred queue
STY.save(cfg, STY.load(None))
check("piece types", json.load(open(os.path.join(cfg, STY.FILE), encoding="utf-8"))["format"] == F.number("piece types") == STY.FORMAT)
rq = RSH.Queue(cfg); rq.add("a>b", "k1", "Section L", "A0001", "old words", "new words")
check("re-shred queue", json.load(open(rq.path, encoding="utf-8"))["format"] == F.number("re-shred queue") == RSH.FORMAT)
import redlinecopy as RCP                                                   # 4.8.0
rcp = RCP.build(os.path.join(os.path.dirname(HERE), "test_samples", "rfp_walk", "Section_L_print.pdf"), os.path.join(tmp, "copy.docx"))
check("redline copy", json.load(open(rcp["path"] + RCP.SIDE, encoding="utf-8"))["format"] == F.number("redline copy") == RCP.FORMAT)
check("effort data", __import__("effortdata").SCHEMA_VERSION == F.number("effort data"))       # 4.9.0
import suggestrules as SRL                                                   # 4.10.0: the suggestion rules' counts
class _W:
    root = os.path.join(tmp, "effort-scores")
    def get(self, k): return {"suggestions": {"s1": {"cat": "L", "rule": "is limited to", "state": "accepted"}}}.get(k)
TLB.sync_scores(cfg, _W(), {"team_library": os.path.join(tmp, "teamlib")})
check("suggestion scores", json.load(open(os.path.join(cfg, "suggestion_scores.json")))["format"] == F.number("suggestion scores") == TLB.SCORES_FORMAT
      and all(json.load(open(os.path.join(d, f)))["format"] == F.number("suggestion scores")
              for d, _ds, fs in os.walk(os.path.join(tmp, "teamlib")) for f in fs if f.endswith(".json")))
import globalstd as GS                                                   # 4.30.0
GS.take(cfg, 1, GS.DRAFT)
check("global standards", json.load(open(os.path.join(cfg, GS.FILE)))["format"] == F.number("global standards") == GS.FORMAT)
import globalfolder as GF                                                # 4.31.0
with open(os.path.join(cfg, "rules.json"), "w") as f:
    f.write('{"format": 1, "rules": []}')
gsf = os.path.join(tmp, "gs"); os.makedirs(gsf)
man = GF.update(cfg, gsf)
check("global standards version", man["format"] == json.load(open(os.path.join(gsf, "current.json")))["format"]
      == json.load(open(os.path.join(gsf, "v0001", "manifest.json")))["format"] == F.number("global standards version") == GF.FORMAT)
import effortset as _ES                                                     # 4.32.0: the effort's own set
check("effort standards", _ES.start(cfg_es := os.path.join(tmp, "es_cfg"), os.path.join(tmp, "es_work"))["format"] == F.number("effort standards") == _ES.FORMAT)
import globalfile as _GX                                                    # 4.33.0: what a version changed on this PC
_gx = os.path.join(tmp, "gx_cfg"); os.makedirs(_gx, exist_ok=True); _GX._keep(_gx, {"version": 1}, [], {})
check("global standards notice", json.load(open(os.path.join(_gx, _GX.NOTICE)))["format"] == F.number("global standards notice") == _GX.FORMAT)
import datumvalues as _DV                                                   # 4.48.0: the values the code carried, kept in the Production Datum
_dv = os.path.join(tmp, "dv_cfg"); _DV.keep(_dv)
check("datum values", json.load(open(os.path.join(_dv, _DV.FILE), encoding="utf-8"))["format"] == F.number("datum values") == _DV.FORMAT)
import homefolders as _HO                                                   # 4.184.0 (ER4): where Efforts and Global Standards are
_hb, _hd = os.path.join(tmp, "ho", "Stationkeeper"), os.path.join(tmp, "ho", "Stationkeeper Data")
os.makedirs(_hb); os.makedirs(os.path.join(_hd, "config")); _HO.setup(_hb, _hd, "beside", {}, os.path.join(_hd, "config"))
check("home folders", json.load(open(os.path.join(_hd, _HO.FILE), encoding="utf-8"))["format"] == F.number("home folders") == _HO.FORMAT)
import matrixlive as _ML                                                    # 4.185.0 (ER5): the matrix workbook's cells as last read
_md = os.path.join(tmp, "matrixbase"); _ML._save_base(_md, {}, [])
check("matrix base", json.load(open(os.path.join(_md, _ML.BASE), encoding="utf-8"))["format"] == F.number("matrix base") == _ML.FORMAT)
import outsidematrix as _OUM                                             # 4.366.0 (OX-1)
_OUM.remember(cfg, {"heads": {0: "Requirement"}}, {0: "requirement"})
check("outside matrix columns", json.load(open(os.path.join(cfg, _OUM.FILE), encoding="utf-8"))["format"] == F.number("outside matrix columns") == _OUM.FORMAT)
import overanswers as _OVA                                              # 4.370.0 (MO-1)
_ow = type("W", (), {"p": lambda _s, *a: os.path.join(tmp, "over", *a)})(); _OVA.Answers(_ow).say("a", "b", "yes")
check("matrix answers", json.load(open(_ow.p(_OVA.FILE), encoding="utf-8"))["format"] == F.number("matrix answers") == _OVA.FORMAT)
import grmodel as GRM                                       # GR1: Graphics Review's effort file, its settings and its packs
import grstore as GRS
check("review file", GRM.FORMAT == GRS.g.FORMAT == F.number("review file"))
check("review settings", GRS.SETTINGS_FORMAT == F.number("review settings"))
check("review pack", GRS.PACK_FORMAT == F.number("review pack"))
import grhere as GRH                                       # 4.360.0: the send folder and what still needs a look, on this PC
_gh = os.path.join(tempfile.mkdtemp(), GRH.FILE); GRH.Here(_gh).set_folder("e1", "C:\\Reviews")
check("review here", json.load(open(_gh, encoding="utf-8"))["format"] == F.number("review here") == GRH.FORMAT)
import firstusefix as _FX                                                   # 4.197.0 (FU4): every finding and its answer
_fe = os.path.join(tempfile.mkdtemp(), "Kestrel"); _fp = _FX.write_shared(_fe, None, "V", "V.docx", [])
check("first use answers", json.load(open(_fp, encoding="utf-8"))["format"] == F.number("first use answers") == _FX.FORMAT)
import folderplan as FPL                                   # DF1: the folder plan, with a type and a color per folder
FPL.save(cfg, FPL.default())
_fp = json.load(open(os.path.join(cfg, FPL.FILE), encoding="utf-8"))
check("folder plan", _fp["format"] == F.number("folder plan") == FPL.FORMAT and all("type" in t and "color" in t for t in _fp["tree"]), _fp.get("format"))
import xrefreview as _XR                                                   # 4.253.0 (XR3): the cross-reference fixes for Word
_xp = _XR.write_fixes(tempfile.mkdtemp(), "Kestrel.docx", "", [])
check("cross-reference fixes", json.load(open(_xp, encoding="utf-8"))["format"] == F.number("cross-reference fixes") == _XR.FORMAT)
import techword as _TW                                                   # 4.341.0 (TW-3): Copy Review's open findings for Word
_td = tempfile.mkdtemp(); _TW.write_open(_td, "Kestrel.docx", {"draft": "v1"}, "full", [], {})
check("technical edit for Word", json.load(open(os.path.join(_td, _TW.OPEN), encoding="utf-8"))["format"] == F.number("technical edit for Word") == _TW.FORMAT)
import techsheet as _TS                                                  # 4.382.0 (NC-1): Word writes it, take_in_names reads it
check("names kept as right in Word", F.number("names kept as right in Word") == _TS.NAMES_FORMAT == 1)
import partdata as _PD                                                   # 4.344.0 (QP-4): what the macros read about Quick Parts
check("Quick Parts for Word", _PD.build("", {})["schema_version"] == F.number("Quick Parts for Word"))
import acrdbs as ADB                                     # 4.252.0 (AM2): the acronym databases
ADB.PATH = os.path.join(cfg, "acronym_databases.json"); ADB.add([os.path.join(cfg, "Kestrel team database.csv")])
_ad = json.load(open(ADB.PATH, encoding="utf-8"))
check("acronym databases", _ad["format"] == F.number("acronym databases") == ADB.FORMAT and _ad["mine"] is True and len(_ad["more"]) == 1, _ad)
import roleaccess as RAC                                                    # 4.283.0 (PR-A)
_rcfg = os.path.join(tmp, "rolescfg"); os.makedirs(_rcfg); RAC.roles_path = lambda c: os.path.join(_rcfg, RAC.ROLES_FILE)
RAC.set_tools(_rcfg, "Author", {"library"})
check("team roles", json.load(open(RAC.roles_path(_rcfg)))["format"] == F.number("team roles") == RAC.ROLES_FORMAT)
RAC.reset(_rcfg, "Author")
import rolelock as RLK                                                      # 4.284.0 (PR-B)
RLK.path = lambda c: os.path.join(_rcfg, RLK.LOCK_FILE)
RLK.set_lock(_rcfg, "kestrel-pass", "R. Diaz")
check("roles lock", json.load(open(RLK.path(_rcfg)))["format"] == F.number("roles lock") == RLK.FORMAT)
RLK.take_off(_rcfg)
import workrecord as WRC                                                    # 4.298.0 (BD-A)
_wr = WRC.Record(type("W", (), {"p": lambda self, *a: os.path.join(_rcfg, *a)})())
_wr.tick("techedit", {"doc": "d", "name": "Kestrel", "draft": "v", "label": "Draft 1", "file": "k.docx", "order": [], "ids": {}, "loose": "file:k"}, "read", who="R. Diaz")
check("work record", json.load(open(_wr.path, encoding="utf-8"))["format"] == F.number("work record") == WRC.FORMAT)
import docxw, onpurpose as ONP                                                     # 4.315.0 (BD-E)
_od = docxw.Doc(); _od.para("The KPO leads."); _op = os.path.join(_rcfg, "k.docx"); _od.save(_op)
_os = ONP.write_shared(os.path.join(_rcfg, "Kestrel_Effort_List.xlsx"), None, "Volume I", _op)
check("choices made on purpose", json.load(open(_os, encoding="utf-8"))["format"] == F.number("choices made on purpose") == ONP.FORMAT)
import notetopics as NTO                                                             # 4.330.0 (NT-1)
NTO.add_shared(_rcfg, "Range")
check("note topics", json.load(open(os.path.join(_rcfg, NTO.FILE), encoding="utf-8"))["format"] == F.number("note topics") == NTO.FORMAT)
import globalsets as GSS                                                              # 4.332.0 (TS-1)
GSS.ensure(_gsc := os.path.join(tmp, "gs_cfg"))
check("template sets", json.load(open(os.path.join(_gsc, GSS.FILE), encoding="utf-8"))["format"] == F.number("template sets") == GSS.FORMAT)
import redlinesbook as RLB, redlinework as RLW, workspace as WKS                    # 4.354.0 (RL-A)
_rk = RLW.Keeper(os.path.join(tmp, "Kestrel Effort Redlines.xlsx"), "Kestrel", WKS.Workspace(os.path.join(tmp, "rl"), "Kestrel"), "A")
_row = {RLB.ID: "RL1-a-0-0-1-00000000-0", RLB.DOC: "SOW", RLB.VERSION: 1, RLB.MARK: "Strike"}
_rk.change([_row])
_rm = {r[0]: r[1] for r in _OX.load_workbook(_rk.path)["Read me"].iter_rows(values_only=True) if r and len(r) > 1}
check("effort redlines workbook", _rm.get("Format") == F.number("effort redlines workbook") == RLB.FORMAT, _rm)
_was = RLB.write
RLB.write = lambda *a, **k: (_ for _ in ()).throw(RLB.Locked())
_rk.change([_row]); RLB.write = _was
check("redlines waiting", json.load(open(_rk.ws.p(RLW.WAIT), encoding="utf-8"))["format"] == F.number("redlines waiting"))
import resumecheck as RCK, resumeheads as RHD                                         # 4.369.0 (RP-1)
RHD.save(_rcfg, RHD.with_ids([], ["Education"]))
check("resume headings", json.load(open(os.path.join(_rcfg, RHD.FILE), encoding="utf-8"))["format"] == F.number("resume headings") == RHD.FORMAT)
_rs = RCK.Store(WKS.Workspace(os.path.join(tmp, "rsm"), "Kestrel")); _rs.add("d1", "Resume A")
check("resume check", json.load(open(_rs.path, encoding="utf-8"))["format"] == F.number("resume check") == RCK.FORMAT)
check("every kind is checked here", len(F.FORMATS) == 73, len(F.FORMATS))   # 4.382.0: names kept as right in Word; 4.370.0: the answers about a matrix laid over the solicitation; 4.369.0: the resume headings, and an effort's resumes; 4.366.0: the columns of a matrix made outside; 4.360.0: what this PC remembers for Graphics Review; 4.354.0: the effort's redlines and those waiting; 4.344.0: Quick Parts for Word; 4.341.0: the technical edit for Word; 4.337.0: own document types; 4.332.0: the template sets; 4.330.0: note topics; 4.315.0: choices made on purpose; 4.298.0: the work record; 4.295.0: a program document and its not terms; 4.284.0: the roles lock; 4.283.0: the team roles; 4.253.0: the cross-reference fixes; 4.252.0: the acronym databases; 4.248.0: the team Style Sheet; 4.233.0: the Ordinary Words workbook; 4.205.0: the review window (qt_winfit42050); DF1: the folder plan; 4.197.0: the first use answers; 4.193.0: the effort documents; GR1: the review file, its settings and the review pack; 4.188.0 and before: see git history
n = sum(checks)
print(f"FORMATS {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
