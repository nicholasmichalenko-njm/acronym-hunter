"""4.196.0 (FU3; claude/stationkeeper-acronyms-direction.md, "First use: ...", design 7; his answer FUD4 of 2026-12-14
20:54 MT, "One workbook, two tabs"). First use (Excel): tab Acronyms, one row per acronym per volume in reading order
(Term, Meaning, Volume, Section, Page, Sentence, Status); tab Units and symbols (Term, Type, Meaning, Volume, Uses, First
found, Sentence). Units and symbols are never held to first use. Nothing in the file is a live link. Fictional (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
os.environ["SK_DATA_DIR"] = os.path.join(tempfile.mkdtemp(), "Stationkeeper Data")
import openpyxl
import firstuseexport as X
from docx import Document

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


tmp = tempfile.mkdtemp()
LIST = [("KGS", "Kestrel Ground Station"), ("KPO", "Kestrel Program Office"), ("QRV", "Quick Response Vehicle"),
        ("TLM", "Telemetry Link Monitor"), ("ZNT", "Zenith Tracker"), ("dBW", "decibel watts"), ("kg", "kilogram")]
TYPES = {"KGS": "Acronym", "KPO": "Acronym", "QRV": "Acronym", "TLM": "Acronym", "ZNT": "Acronym", "dBW": "Unit", "kg": "Unit"}
ACR = {t for t, k in TYPES.items() if k == "Acronym"}

d = Document()
d.add_paragraph("Kestrel Ground Station (KGS) cover")
d.add_heading("1.0 Introduction", 1)
d.add_heading("1.1 Ground Segment", 2)
d.add_paragraph("The KPO leads each review. The Kestrel Ground Station (KGS) is staffed all week.")
d.add_paragraph("The KGS links each site. The Kestrel Program Office (KPO) meets weekly at 3 dBW.")
d.add_heading("1.2 Vehicles", 2)
d.add_paragraph("The Quick Response Vehicle (QRV) weighs 40 kg.")
d.add_paragraph("Each Telemetry Link Monitor (TLM) report is read. The Telemetry Link Monitor (TLM) flags a fault. The TLM logs it.")
t = d.add_table(rows=1, cols=1); t.cell(0, 0).text = "ZNT relay"
v1 = os.path.join(tmp, "Tech.docx"); d.save(v1)
d = Document()
d.add_heading("2.0 Management", 1)
d.add_paragraph("The KGS staff report to the Kestrel Program Office (KPO). The KPO signs off.")
v2 = os.path.join(tmp, "Mgmt.docx"); d.save(v2)

answers = {"Volume I": {}}
acr, units = X.build([("Volume I", v1, None), ("Volume II", v2, None)], LIST, TYPES, lambda v: answers.get(v, {}))
by = {(r["Volume"], r["Term"]): r for r in acr}
check("one row per acronym per volume, units never on the Acronyms tab", sorted(by) == sorted([
    ("Volume I", "KGS"), ("Volume I", "KPO"), ("Volume I", "QRV"), ("Volume I", "TLM"), ("Volume I", "ZNT"),
    ("Volume II", "KGS"), ("Volume II", "KPO")]), sorted(by))
check("in reading order within a volume", [r["Term"] for r in acr if r["Volume"] == "Volume I"] == ["KPO", "KGS", "QRV", "TLM", "ZNT"],
      [r["Term"] for r in acr])
check("used before it is spelled out, with its section and the sentence of its first use in the text",
      by[("Volume I", "KPO")]["Status"] == "Used before it is spelled out" and by[("Volume I", "KPO")]["Section"] == "1.1 Ground Segment"
      and by[("Volume I", "KPO")]["Sentence"] == "The KPO leads each review." and by[("Volume I", "KPO")]["Meaning"] == "Kestrel Program Office",
      by[("Volume I", "KPO")])
check("spelled out at first use (the cover never counts)", by[("Volume I", "KGS")]["Status"] == "Spelled out at first use"
      and by[("Volume I", "KGS")]["Sentence"] == "The Kestrel Ground Station (KGS) is staffed all week.", by[("Volume I", "KGS")])
check("spelled out, never used again: Used once (UO-A)", by[("Volume I", "QRV")]["Status"] == "Used once: waiting", by[("Volume I", "QRV")])   # 4.216.0 (UO-B)
check("spelled out again", by[("Volume I", "TLM")]["Status"] == "Spelled out again", by[("Volume I", "TLM")])
check("used only outside the text (a table), once: Used once there too (4.216.0)", by[("Volume I", "ZNT")]["Status"] == "Used only outside the text; Used once: waiting"
      and by[("Volume I", "ZNT")]["Section"] == "", by[("Volume I", "ZNT")])
check("each volume on its own: Volume II's KGS, used there once and bare, is Used once (UO-A)", by[("Volume II", "KGS")]["Status"]
      == "Used once: waiting" and by[("Volume II", "KPO")]["Status"] == "Spelled out at first use", by)

# the answers given on First use
import acrfix as F, firstusefix as FX
rep = F.check(v1, LIST, None, ACR)
kpo = next(f for f in rep["findings"] if f["term"] == "KPO")
qrv = next(f for f in rep["findings"] if f["term"] == "QRV")
answers["Volume I"] = {FX.key(kpo): FX.FIX, FX.key(qrv): FX.LEAVE}
acr, units = X.build([("Volume I", v1, None)], LIST, TYPES, lambda v: answers.get(v, {}))
by = {r["Term"]: r for r in acr}
check("the answer joins the status: Fix waiting, Left as it is", by["KPO"]["Status"] == "Used before it is spelled out; Fix waiting"
      and by["QRV"]["Status"] == "Used once: acronym kept", (by["KPO"]["Status"], by["QRV"]["Status"]))

ub = {(r["Volume"], r["Term"]): r for r in units}
check("units listed on their own tab: type, meaning, uses, first found, sentence", sorted(ub) == [("Volume I", "dBW"), ("Volume I", "kg")]
      and ub[("Volume I", "dBW")]["Type"] == "Unit" and ub[("Volume I", "dBW")]["Uses"] == 1
      and ub[("Volume I", "dBW")]["First found"] == "1.1 Ground Segment"
      and ub[("Volume I", "kg")]["Sentence"] == "The Quick Response Vehicle (QRV) weighs 40 kg.", units)

out = os.path.join(tmp, "First use.xlsx")
n = X.write(out, acr, units)
wb = openpyxl.load_workbook(out)
check("one workbook, two tabs", wb.sheetnames == ["Acronyms", "Units and symbols"], wb.sheetnames)
head = [c.value for c in wb["Acronyms"][1]]
check("the Acronyms tab's columns", head == ["Term", "Meaning", "Volume", "Section", "Page", "Sentence", "Status"], head)
check("the Units and symbols tab's columns", [c.value for c in wb["Units and symbols"][1]]
      == ["Term", "Type", "Meaning", "Volume", "Uses", "First found", "Sentence"])
check("every row written, values only (no formulas, no links)", n == (len(acr), len(units)) and wb["Acronyms"].max_row == len(acr) + 1
      and not any(isinstance(c.value, str) and c.value.startswith("=") for row in wb["Acronyms"].iter_rows() for c in row)
      and not any(c.hyperlink for row in wb["Acronyms"].iter_rows() for c in row))

check("4.197.0 (FU4): an answer given on the Word form reads Fixed in Word", X.ANSWER.get("fixed") == "Fixed in Word")
print(f"\n{sum(checks)}/{len(checks)} passed")
sys.exit(0 if all(checks) else 1)
