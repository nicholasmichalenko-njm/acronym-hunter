"""4.305.0 (SF-3): What the Customer Requires, one list for Shred, the effort's Formatting and the matrix: each rule with
what the effort uses, Met, Not met or Read, Not Confirmed; Use sets only the values that break it; nothing is written
unless a person chooses; one volume's rule never sets the whole proposal's. Fictional (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
import custreq as CR, docversions as DV, effortformat as EFM, formatread as FT, prodrules as PRL, subreq as SR, workspace as W

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


check("one volume's font carries the volume", FT.find("Text in Volume II shall be no smaller than 10-point Arial.") == [("Format", "Font (Volume II)", "10-point Arial")])
check("... its parts say where", FT.parts({"kind": "Format", "subject": "Font (Volume II)", "value": "10-point Arial", "sentence": "Text in Volume II shall be no smaller than 10-point Arial."})["where"] == "Volume II")
check("... and it sets no value for the whole proposal", not EFM.rfp([{"kind": "Format", "subject": "Font (Volume II)", "value": "10-point Arial"}]))
check("a page limit keeps its own subject", FT.find("Volume I shall not exceed 25 pages.") == [("Page limit", "Volume I", "25 pages")])

tmp = tempfile.mkdtemp(); cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
ws = W.Workspace(os.path.join(tmp, "Kestrel data"), "Kestrel")
S = ["Text shall be no smaller than 12-point Times New Roman.", "Margins shall be at least 1 inch.", "Volume I shall not exceed 25 pages.",
     "Text in Volume II shall be no smaller than 14-point.", "Fonts such as Courier shall not be used."]
lib = DV.Library(ws.p("documents")).load()
src = os.path.join(tmp, "Kestrel_L.txt"); open(src, "w").write("\n".join(S))
lib.add(src, DV.snapshot("Kestrel_L.txt", [("p. 3", t) for t in S]), doc_name="Section L", who="tester", when="2026-10-02T09:00")
EFM.set_value(cfg, ws, "body_size", 11); EFM.set_value(cfg, ws, "body_font", "Arial")


def rows(M=None):
    return {x["subject"]: x for x in CR.for_ws(cfg, ws, M)}


r = rows()
check("each rule is there once", set(r) >= {"Font", "Margins", "Volume I", "Font (Volume II)"}, list(r))
f = r["Font"]
check("what was read is Read, Not Confirmed, with what the effort uses", f["status"] == CR.READ and f["uses"] == "11 pt Arial" and f["requires"] == "at least 12-point Times New Roman", f)
check("... and what Use would set", f["want"] == "12 pt Times New Roman" and not f["met"], f["want"])
check("margins that already meet it need nothing", r["Margins"]["met"] and r["Margins"]["want"] == "", r["Margins"])
CR.settle(cfg, ws, [f], use=False); f = rows()["Font"]
check("Keep: confirmed, not met, and the effort's value is as it was", f["status"] == CR.NOT_MET and EFM.get(cfg, ws, "body_size")["shown"] == 11, f)
check("... what is not met leads the list", CR.for_ws(cfg, ws)[0]["subject"] == "Font")
CR.settle(cfg, ws, [f], use=True); f = rows()["Font"]
check("Use: the effort takes the customer's values, and it is met", f["status"] == CR.MET and f["uses"] == "12 pt Times New Roman" and f["want"] == "", f)
CR.settle(cfg, ws, [rows()["Volume I"]], use=True)
check("a page limit is confirmed; no value of the effort's changes", rows()["Volume I"]["status"] == CR.CONFIRMED and rows()["Volume I"]["setting"] == "Page limit, Volume I")


class Mx:
    outline = [{"num": "Volume I", "title": "Technical", "level": 1}, {"num": "Volume II", "title": "Management", "level": 1}]
    items = []
    setup = None


v = rows()["Font (Volume II)"]
check("a volume the app cannot match offers no value to use", v["want"] == "" and v["where"] == "Volume II", v)
v = rows(Mx())["Font (Volume II)"]
names = [PRL.type_of(PRL.load(cfg), t)["name"] for t in EFM.ids(cfg, ws)[3]]
if any(n.lower().startswith("manag") for n in names):
    check("Volume II Management is the Management profile", v["tid"] and v["want"].startswith("14 pt"), (v["tid"], v["want"], names))
    CR.settle(cfg, ws, [v], use=True)
    check("... Use sets it there, never for every volume", EFM.get(cfg, ws, "body_size", v["tid"])["shown"] == 14 and EFM.get(cfg, ws, "body_size")["shown"] == 12)
reg = SR.Register(DV.Library(ws.p("documents")).load())
reg.add("Format", "Page size", "8.5 x 11", source={"doc": "L.docx", "loc": "", "text": "Pages shall be 8.5 x 11.", "sid": "0007"})
check("a rule marked on its piece knows its piece", rows()["Page size"]["sid"] == "0007")
check("Take the Mark Off: the rule goes", CR.unmark(ws, "0007") == 1 and "Page size" not in rows())
check("a rule written in the menu", CR.typed("Page limit", "10", "Section 3") == ("Page limit", "Section 3", "10 pages")
      and CR.typed("Margins", "1 inch") == ("Format", "Margins", "1 inch") and CR.typed("Font", "10 pt", "volume ii") == ("Format", "Font (Volume II)", "10 pt"),
      CR.typed("Font", "10 pt", "volume ii"))
check("the count line", CR.counts(CR.for_ws(cfg, ws))["all"] == len(rows()))
print(f"CUSTREQ 43050 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
