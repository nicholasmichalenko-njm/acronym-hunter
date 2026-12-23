"""4.328.0 (OS-3; his card 2026-12-23 13:33 MT, "Author files and Submission Check"): an author's file says the contract
type, the period and place of performance and the security clearance; Submission Check asks a person to confirm Submit To
and Deliver To. An empty fact is left out of the file; an empty Submit To is a line to fill in, never a fail. Fictional
content (Kestrel)."""
import os, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
import authorpacket as AP, custinfo as CI, effortrec as R, finalcheck as FC

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


tmp = tempfile.mkdtemp()
rec = R.Record(tmp)


def packet():
    p = os.path.join(tmp, "a.docx")
    AP.write(p, rec, None, "Dana Reyes", {"lead": [], "with": []}, effort="Kestrel")
    return zipfile.ZipFile(p).read("word/document.xml").decode("utf-8")


check("nothing filled in: the file has no empty rows", not any(x in packet() for x in CI.PACKET))
CI.set_fact(rec, "Contract type", "Firm fixed price"); CI.set_fact(rec, "Security clearance", "Secret, R&D area")
CI.set_fact(rec, "Period of performance", "Five years")
x = packet()
check("the file says the ones there are, in the profile's order", 0 < x.find("Contract type") < x.find("Firm fixed price") < x.find("Period of performance") < x.find("Security clearance"))
check("... and leaves out the empty one", "Place of performance" not in x and "Secret, R&amp;D area" in x)

said = lambda: [(y["check"], y["status"], y["detail"], y["open"]) for y in FC.whole({"delivery": CI.delivery(rec)})["lines"]]
check("Submit To empty: a line to fill in, not a fail; an empty Deliver To is no line", said() ==
      [("Submit to", FC.HUMAN, "Not filled in. Usually: SF 33 block 8, Section L.", "custinfo")], said())
CI.set_fact(rec, "Submit to", "NOIA proposal portal.", "captured", source={"doc": "Kestrel RFP", "page": 12}); CI.set_fact(rec, "Deliver to", "Kestrel Range, Bldg 4")
got = said()
check("filled in: a person confirms it, with where it came from", got[0][:3] == ("Submit to", FC.HUMAN, "NOIA proposal portal (Kestrel RFP, page 12). Confirm this is where the proposal goes."), got)
check("... and Deliver To", got[1][:2] == ("Deliver to", FC.HUMAN) and got[1][2].startswith("Kestrel Range, Bldg 4 (typed") and got[1][2].endswith("Confirm this is where the work is delivered."), got)
check("nothing fails, and both open the Customer tab", all(g[1] == FC.HUMAN and FC.OPENS[g[3]] == "Customer" for g in got))
check("with no effort's facts given, no line", not FC.whole({})["lines"])
check("the profile's tags name the new readers", all("uthor files" in CI.USES[y] for y in CI.PACKET) and CI.USES["Submit to"] == CI.USES["Deliver to"] == "Submission Check")

# 4.312.0 (G3) has one due date on every page: the documents' own until somebody sets one. The profile says it too.
import docversions as DV
root = os.path.join(tmp, "Kestrel"); os.makedirs(root); r2 = R.Record(root)
due = lambda: next((r for _t, rs in CI.profile(r2)["sections"] for r in rs if r["label"] == "Proposal due"), None)
gone = lambda: any(r["label"] == "Proposal due" for r in CI.profile(r2)["missing"])
check("no date anywhere: Proposal due is one of the facts not filled in", due() is None and gone())
f1 = os.path.join(tmp, "rfp.docx"); open(f1, "wb").write(b"one")
DV.Library(os.path.join(root, "documents")).load().add(f1, [{"s": "", "t": "", "l": "para 1", "x":
    "Proposals are due no later than January 15, 2027, 2:00 p.m. Mountain Time."}], doc_name="Kestrel RFP", when="2026-10-02T09:00")
check("a date only the documents give is on the profile, with its document, not confirmed", due() is not None and not gone()
      and (due()["value"], due()["from"]) == ("Jan 15, 2027, 2:00 p.m. MT", "Kestrel RFP, read, not confirmed"), due())
check("... and nothing was written by looking", not r2.data.get("due"))
r2.set_due("2027-01-20T14:00", "MT")
check("once somebody sets a date, that one shows", due()["value"].startswith("Jan 20, 2027") and "not confirmed" not in due()["from"], due())
print(f"CUSTFACTS 43280 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
