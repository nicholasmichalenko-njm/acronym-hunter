"""4.250.0 (AM5; his card 2026-12-20 09:24 MT, "Accept / Deny, Undo, Missing group"): First use (Excel) says the same
words as First use: Missing first use for a term used but never spelled out in the volume (C43), and the answers
Accepted and Denied (C41). Fictional (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
os.environ["SK_DATA_DIR"] = os.path.join(tempfile.mkdtemp(), "Stationkeeper Data")
import firstuseexport as X, acrfix as F, firstusefix as FX
from docx import Document

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


tmp = tempfile.mkdtemp()
LIST = [("KPO", "Kestrel Program Office"), ("QRV", "Quick Response Vehicle")]
TYPES = {"KPO": "Acronym", "QRV": "Acronym"}
d = Document()
d.add_heading("1.0 Introduction", 1)
d.add_paragraph("The KPO leads. The QRV moves. The KPO reviews.")
d.add_paragraph("The Quick Response Vehicle (QRV) docks. The QRV turns. The KPO signs.")
v1 = os.path.join(tmp, "Tech.docx"); d.save(v1)
answers = {}
acr, _u = X.build([("Volume I", v1, None)], LIST, TYPES, lambda v: answers)
by = {r["Term"]: r for r in acr}
check("never spelled out: Missing first use", by["KPO"]["Status"] == "Missing first use", by["KPO"]["Status"])
check("spelled out later: Used before it is spelled out", by["QRV"]["Status"] == "Used before it is spelled out", by["QRV"]["Status"])
rep = F.check(v1, LIST, None, {"KPO", "QRV"})
kpo = next(f for f in rep["findings"] if f["term"] == "KPO")
qrv = next(f for f in rep["findings"] if f["term"] == "QRV")
answers.update({FX.key(kpo): FX.FIX, FX.key(qrv): FX.LEAVE})
acr, _u = X.build([("Volume I", v1, None)], LIST, TYPES, lambda v: answers)
by = {r["Term"]: r for r in acr}
check("the answers read Accepted and Denied", by["KPO"]["Status"] == "Missing first use; Accepted"
      and by["QRV"]["Status"] == "Used before it is spelled out; Denied", (by["KPO"]["Status"], by["QRV"]["Status"]))
n = sum(checks)
print(f"AM5 FIRST USE 42500 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
