"""4.248.0 (WT2, TF-A and the team Style Sheet of claude/stationkeeper-acronyms-direction.md; his card 2026-12-20 09:31 MT:
"A team-level Style Sheet"), without screens: Style Sheet.xlsx beside Global Standards (add, add wrong forms to a row,
read again when changed, remove); a row reaches an effort's Wall of Truth only when found (in the finds or a draft's
text); the reason worked out (Incorrect letter case, Misspelling); a find that is a wrong form; his database corrected in
place (LEOPs to LEOps) and kept when his file is loaded again; the effort list row renamed. Invented terms."""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import teamsheet as TSH, acrwrong as WR, walloftruth as WT, effortrec as R, acrdb, master_db as MD, effort as E

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info)


lib = os.path.join(tmp, "lib"); os.makedirs(lib)
check("no workbook yet: no rows", TSH.rows(lib) == [])
check("add a right form with its wrong form", TSH.add("PoP", ["POP"], "Acronym", added_from="Kestrel", folder=lib) == "added")
check("the workbook is beside the others, with a Read me", os.path.isfile(os.path.join(lib, "Global Wall of Truth.xlsx")))
check("adding the same again changes nothing", TSH.add("PoP", ["POP"], folder=lib) == "same")
check("another wrong form goes on the same row", TSH.add("PoP", ["P.O.P."], folder=lib) == "changed"
      and TSH.find("PoP", lib)["wrong"] == ["POP", "P.O.P."], TSH.rows(lib))
TSH.add("LEOps", ["LEOPs"], folder=lib); TSH.add("Kestrel Thermal Subsystem", ["Kestrel Thermal System"], "Name", folder=lib)
check("three rows, read back", [r["right"] for r in TSH.rows(lib)] == ["PoP", "LEOps", "Kestrel Thermal Subsystem"])
import openpyxl
p = os.path.join(lib, "Global Wall of Truth.xlsx"); wb = openpyxl.load_workbook(p); ws = wb["Terms"]
ws.append(["CDRL", "CDLR", "Acronym", "typed in Excel", "", ""]); wb.save(p)
os.utime(p, (os.path.getmtime(p) + 5, os.path.getmtime(p) + 5))
check("a row typed in Excel is read at once", TSH.find("CDRL", lib) is not None and TSH.find("CDRL", lib)["wrong"] == ["CDLR"])
check("remove takes the row off", TSH.remove("CDRL", lib) and TSH.find("CDRL", lib) is None)
# found
check("found as written: POP is a wrong form of PoP; pop is not", [r["right"] for r in TSH.found_rows({"POP", "pop"}, lib)] == ["PoP"]
      and TSH.found_rows({"pop"}, lib) == [])
check("found: the right form alone counts too", [r["right"] for r in TSH.found_rows({"LEOps"}, lib)] == ["LEOps"])
check("found in a draft's text, whole words", [r["right"] for r in TSH.found_in_text("The Kestrel Thermal System and the PoP.", lib)]
      == ["PoP", "Kestrel Thermal Subsystem"] and TSH.found_in_text("PoPcorn", lib) == [])
rec = R.Record(os.path.join(tmp, "e")); os.makedirs(rec.folder)
check("onto the wall only what was found", TSH.onto_wall(rec, TSH.found_rows({"POP"}, lib)) == ["PoP"]
      and [(t["value"], t["wrong"], t["kind"], t["source"]) for t in WT.items(rec)] == [("PoP", ["POP", "P.O.P."], "Term", "Global Wall of Truth")])
check("found again: the wall is not changed", TSH.onto_wall(rec, TSH.found_rows({"POP", "PoP"}, lib)) == [] and len(WT.items(rec)) == 1)
# the rules and the reason
check("reason: letter case or misspelling", WR.reason("POP", "PoP") == WR.CASE and WR.reason("CDLR", "CDRL") == WR.SPELL)
rules = WR.rules(rec)
check("rules from the wall", rules == [("PoP", ["POP", "P.O.P."])], rules)
check("a find that is a wrong form, as written", WR.wrong_of("POP", rules) == "PoP" and WR.wrong_of("PoP", rules) is None
      and WR.wrong_of("Pop", rules) is None and WR.wrong_of("p.o.p.", rules) == "PoP")
said = WR.mark(rec, "CDRL", "CDLR", team=True, kind="Acronym", added_from="Kestrel") if False else None
TSH_path = TSH.path
TSH.path = lambda folder=None: TSH_path(folder or lib)
said = WR.mark(rec, "CDRL", "CDLR", team=True, kind="Acronym", added_from="Kestrel")
check("Wrong form of...: on the wall and the team sheet", "Global Wall of Truth" in said and TSH.find("CDRL") is not None
      and ("CDRL", ["CDLR"]) in WR.rules(rec), said)
WR.mark(rec, "SoW", "SOW")
check("... or this effort's wall only", TSH.find("SoW") is None and ("SoW", ["SOW"]) in WR.rules(rec))
# 4.249.0 (code review): a row taken off the team sheet ends its rule on the wall; this effort's own rule stays
WR.mark(rec, "LEOps", "LEOPs")                          # LEOps was not on this wall: this effort's own, not the sheet's
TSH.onto_wall(rec, TSH.found_rows({"Kestrel Thermal System"}))
check("off the sheet: nothing goes while the rows are there", TSH.off_wall(rec) == [])
TSH.remove("PoP"); TSH.remove("Kestrel Thermal Subsystem"); TSH.remove("LEOps")
check("a row removed from the team sheet ends its rule on the wall (the Read me: Delete a row to end the rule)",
      sorted(TSH.off_wall(rec)) == ["Kestrel Thermal Subsystem", "PoP"] and not any(r[0] == "PoP" for r in WR.rules(rec)), WR.rules(rec))
check("... this effort's own rules stay", {"SoW", "LEOps"} <= {r[0] for r in WR.rules(rec)}, WR.rules(rec))
TSH.add("PoP", ["POP"]); TSH.onto_wall(rec, TSH.found_rows({"POP"}))
WR.mark(rec, "PoP", "Pop")                               # this effort adds its own wrong form to the sheet's rule
TSH.remove("PoP")
check("... a sheet rule this effort added to is its own then: kept", TSH.off_wall(rec) == [] and ("PoP", ["POP", "Pop"]) in WR.rules(rec), WR.rules(rec))
# a right form made only from its wrong forms goes when the rule goes (code review: no lasting phantom row)
import acrsession, types
ses = types.SimpleNamespace(FORM="Form of", results={"ZQPP": {"count": 2, "locations": ["Kestrel Vol 1.docx (p. 2)"], "status": "Needs Review"}},
                            forms={}, manual_items={}, ws=types.SimpleNamespace(root=os.path.join(tmp, "e2")))
os.makedirs(ses.ws.root)
ses.apply_forms = types.MethodType(acrsession.AcronymSession.apply_forms, ses)
r2 = R.Record(ses.ws.root)
WR.mark(r2, "ZQP", "ZQPP")
WR.apply(ses)
check("a wrong form found alone: its right form is a row made from it", ses.results["ZQPP"].get("wrong_of") == "ZQP"
      and ses.results.get("ZQP", {}).get("from_forms") and "ZQP" in ses.manual_items)
WT.remove(r2, next(t["id"] for t in WT.items(r2) if t["value"] == "ZQP"))
WR.apply(ses)
check("... the rule gone: untied, and the made row goes too", ses.results["ZQPP"].get("wrong_of") is None
      and "ZQP" not in ses.results and "ZQP" not in ses.manual_items and ses.wrong_auto == {}, sorted(ses.results))
_tp = TSH.path
TSH.path = lambda folder=None: os.path.join(tmp, "nowhere", "Style Sheet.xlsx")
check("... a missing sheet takes nothing off", TSH.off_wall(rec) == [])
TSH.path = _tp
TSH.path = TSH_path
# his database: LEOPs corrected to LEOps
A.DB_FILE = os.path.join(tmp, "db.csv")
open(A.DB_FILE, "w", encoding="utf-8").write("Term,Category,Definition,Action\nLEOPs,Acronym,Launch and Early Orbit Phases,Include\n"
                                            "GSE,Acronym,Ground Support Equipment,Include\n")
check("the database has LEOPs", acrdb.has_term("LEOPs") and not acrdb.has_term("LEOps"))
check("corrected in place", acrdb.correct_term("LEOPs", "LEOps") == "changed")
rows = A.read_db_rows()
r = next(x for x in rows if x[0] == "LEOps")
check("... one row, same meaning, Term corrected from kept", len(rows) == 2 and r[2] == "Launch and Early Orbit Phases"
      and r[4].get("Term corrected from") == "LEOPs" and not acrdb.has_term("LEOPs"), rows)
check("correcting what is not there", acrdb.correct_term("ZZQ", "ZZR") == "missing" and acrdb.correct_term("GSE", "GSE") == "same")
got = MD.merge_master([["LEOPs", "Acronym", "Launch and Early Orbit Phases", "Include", {}],
                       ["GSE", "Acronym", "Ground Support Equipment", "Include", {}]])
rows = A.read_db_rows()
check("loading his file again keeps LEOps; LEOPs does not come back", [x[0] for x in rows].count("LEOps") == 1
      and not any(x[0] == "LEOPs" for x in rows), (got, [x[0] for x in rows]))
open(A.DB_FILE, "a", encoding="utf-8").write("LEOPz,Acronym,Launch and Early Orbit Phases,Include,\n")
check("a twin with the same meaning: merged into one row", acrdb.correct_term("LEOPz", "LEOps") == "merged"
      and [x[0] for x in A.read_db_rows()].count("LEOps") == 1 and not acrdb.has_term("LEOPz"))
# the effort list row
L = E.EffortList(os.path.join(tmp, "Kestrel_Effort_List.xlsx"), "Kestrel")
L.add_or_update("LEOPs", Definition="Launch and Early Orbit Phases", Status=E.IN)
L.add_or_update("GSE", Definition="Ground Support Equipment", Status=E.IN)
check("the effort list row is renamed in place", L.rename("LEOPs", "LEOps") and L.order == ["LEOps", "GSE"]
      and L.rows["LEOps"]["Definition"] == "Launch and Early Orbit Phases" and L.rows["LEOps"]["Term"] == "LEOps")
check("renaming onto a row there: the old one goes", L.rename("GSE", "LEOps") and L.order == ["LEOps"])
print(f"{sum(checks)}/{len(checks)} passed")
sys.exit(0 if all(checks) else 1)
