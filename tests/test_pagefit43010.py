"""4.301.0 (PL-1 of "Fit to the page limit", claude/stationkeeper-where-things-stand-direction.md): what the app sends Word for
the Page Limit window: which pages each volume's limit leaves out, each size and spacing with the customer's rule beside
the page-limited value on Rules, and each section's page budget; and the customer's space between paragraphs and table
line spacing on Rules. Never a value tighter than the customer allows. Fictional (Kestrel)."""
import json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import _minischema as MS
import compliance as C, docversions as DV, effort as E, effortdata as ED, effortrec as ER, pagebudget as PB, pagefit as PF
import partplan as PP, ruleguard as RG, ruleset as RS, subreq as SR, workspace as W

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  ({info})"))


def F(subject, value, **k):
    return dict({"kind": "Format", "subject": subject, "value": value, "doc": "Kestrel RFP", "loc": "p. 4"}, **k)


cfg = A.CONFIG_DIR
ROWS = [F("Font", "11 point"), F("Line spacing", "single-spaced"), F("Space between paragraphs", "4 points"),
        F("Font in tables and figures", "8 point"), F("Margins", "1-inch margins")]
fit = {r["item"]: r for r in PF.fit_rows(cfg, ROWS)}
check("body size: down to the customer's smallest, with the customer's words and where", fit["body size"]["to"] == "11"
      and fit["body size"]["least"] == "11" and "11 point" in fit["body size"]["says"] and "p. 4" in fit["body size"]["where"], fit["body size"])
check("space between paragraphs: Rules' 6, since the customer allows 4", (fit["body after"]["to"], fit["body after"]["least"], fit["body after"]["tight"]) == ("6", "4", "6"), fit["body after"])
check("... the customer's when Rules is tighter", {r["item"]: r for r in PF.fit_rows(cfg, [F("Space between paragraphs", "8 points")])}["body after"]["to"] == "8")
check("no customer rule: Rules' value, and nothing said for the customer", fit["heading before"]["to"] == "6" and fit["heading before"]["least"] == ""
      and fit["heading before"]["says"] == "", fit["heading before"])
check("line spacing as lines; tables follow the general rule when they have none", fit["body lines"]["to"] == "1" and fit["table lines"]["least"] == "1", fit["table lines"])
gen = {r["item"]: r for r in PF.fit_rows(cfg, [F("Font", "12 point Arial")])}
check("only a general font rule: tables and captions are held to it too", gen["table size"]["to"] == "12" and gen["caption size"]["to"] == "12"
      and gen["table font"]["least"] == "Arial", (gen["table size"], gen["caption size"]))
bare = {r["item"]: r for r in PF.fit_rows(cfg, [])}
check("nothing from the customer or Rules: body and table size are not offered", bare["body size"]["to"] == "" and bare["table size"]["to"] == "", bare["body size"])
odd = {r["item"]: r for r in PF.fit_rows(cfg, [F("Line spacing", "six lines per inch")])}
check("a rule that cannot be read as a number is shown and never offered", odd["body lines"]["to"] == "" and "six lines" in odd["body lines"]["says"], odd["body lines"])
check("margins: the customer's, each side; none without a rule", fit["margin left"]["to"] == "1" and bare["margin left"]["to"] == "")
RS.set_preset(cfg, "space_after_body", 3)
check("the page-limited value changed on Rules is the one sent", {r["item"]: r for r in PF.fit_rows(cfg, [])}["body after"]["to"] == "3")
RS.set_preset(cfg, "space_after_body", 6)

# which pages count
plans = {"Volume I Technical": [PP.part("Cover", "Cover", counts="Does not count"), PP.part("Front", "Front matter", counts="Does not count"),
                                PP.part("Body", "Body", paper="11x17", foldout=2)]}
got = PF.counts("Volume I", {}, plans)
check("the parts that do not count, from Sections and numbering", got == {"leaves_out": "cover, toc, acronyms, dividers", "foldout": 2,
      "counted_from": "Sections and numbering"}, got)
got = PF.counts("Volume I", {r"C:\K\Volume I Technical.docx": ["cover", "resumes"]}, plans)
check("Submission Check's ticks win, as they do there", got["leaves_out"] == "cover, resumes" and got["counted_from"] == "Submission Check", got)
got = PF.counts("Volume II", {}, plans)
check("another volume: nothing left out, and it says no one set it", got["leaves_out"] == "" and got["counted_from"] == "", got)

# Rules shows the two customer values
D = os.path.join(tmp, "Kestrel"); os.makedirs(D)
LIST = os.path.join(D, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
ws = W.Workspace(W.data_dir_for(LIST), "Kestrel")
RS.sync_effort(ws, [F("Space between paragraphs", "8 points")], True)
r = RS.get(cfg, "L-space_after_body", ws)
check("Rules: 6 pt between paragraphs breaks the customer's 8, with Fit to 8", r.get("breaks") and r["fit"] == 8 and "8 points" in r["limit_said"], r)
row = next((x for x in RG.submission(cfg, ws, [F("Line spacing in tables and figures", "single-spaced")]) if x["id"] == "S-table_lines"), None)
check("Rules: the customer's line spacing in tables, read from Shred", row and row["shown_value"] == "single-spaced" and row["read_from"] == "Shred", row)
check("... none found says so", next(x for x in RG.submission(cfg, ws, []) if x["id"] == "S-table_lines")["shown_value"] == "No rule found in Shred")

# the effort's own files, all the way to rules.json
lib = DV.Library(ws.p("documents")).load(); reg = SR.Register(lib)
reg.state["manual"] = []
for kind, subj, val in (("Page limit", "Volume I", "50 pages"), ("Format", "Font", "11 point")):
    reg.add(kind, subj, val)
rec = ER.Record(ws.root); rec.data["part_plans"] = plans; rec.save()
mp = os.path.join(D, "Kestrel_Compliance_Matrix.xlsx")
M = C.Matrix(mp, "Kestrel")
M.outline = [{"num": "1", "title": "Technical Approach", "level": 1}, {"num": "2", "title": "Management", "level": 1}]
labs = [C.outline_label(o) for o in M.outline]
PB.set_pages(M, labs[0], 30); PB.set_pages(M, labs[1], 20); M.save()
ws.set("compliance_path", mp)
rules = ED.rules(cfg, ws, LIST)
check("rules.json: the limit with what it leaves out", rules["page_limits"] == [{"heading": "Volume I", "max_pages": 50,
      "leaves_out": "cover, toc, acronyms, dividers", "foldout": 2, "counted_from": "Sections and numbering"}], rules.get("page_limits"))
check("... each size and spacing", next(x for x in rules["page_fit"] if x["item"] == "body size")["to"] == "11", rules.get("page_fit"))
check("... each section's pages", [(b["heading"], b["pages"]) for b in rules["page_budgets"]] == [(labs[0], 30), (labs[1], 20)], rules.get("page_budgets"))
rules["manifest_revision"] = 1                                # publish writes it
schema = json.load(open(ED.schema_path(), encoding="utf-8"))
check("... and it follows the schema", not MS.errors(rules, schema) and {"page_fit", "page_budgets"} <= set(schema["properties"])
      and "leaves_out" in schema["properties"]["page_limits"]["items"]["properties"], MS.errors(rules, schema)[:3])


class Win:
    pass


w = Win(); w.ws, w.effort_path, w.config_dir = ws, LIST, cfg
one = ED._inputs_stamp(w)
reg.add("Format", "Line spacing in tables and figures", "single-spaced")
two = ED._inputs_stamp(w)
ws.set("final_exclude", {"Volume I.docx": ["cover"]})
three = ED._inputs_stamp(w)
M.pending = True; PB.set_pages(M, labs[1], 10); M.save()
four = ED._inputs_stamp(w)
check("a rule typed on Shred, a tick on Submission Check and a section's pages each publish again", len({one, two, three, four}) == 4)

# a document read before 4.299.0 is read again for the two new values
lib2 = type("Lib", (), {"folder": os.path.join(tmp, "old"), "text": lambda s, v: [{"x": "Use at least 6 points between paragraphs.", "l": "p. 1"}]})()
os.makedirs(os.path.join(lib2.folder, "found"))
W.write_json(os.path.join(lib2.folder, "found", "v1.json"), {"rules": 1, "sha": "a", "found": {}})
check("results saved before the new rules are worked out again", any("Space between paragraphs" in k for k in SR._found_for(lib2, {"id": "v1", "sha256": "a"})))

print(f"\n{sum(checks)}/{len(checks)} checks passed")
sys.exit(0 if all(checks) else 1)
