"""4.356.0 (D57): terms the reading missed, and words it took for terms. Isp, Ka-band, IPv6, a unit in μ with no number
and p.m. are found; a hidden zero-width space or a hyphen that does not break hides nothing; MUST and NOTE in capitals
are words, and STD of a standard's number is not a term by itself. In our draft too, where COTS was taken for the word
"cots". Fictional (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
os.environ.setdefault("SK_DATA_DIR", os.path.join(tempfile.mkdtemp(), "data"))
import acrfix, docxw
import app_gui as A
import draftvols as DV

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else ascii(info))


def scan(*texts):
    f, m = {}, A.build_matcher()
    A.match_chunks(f, [(f"D.docx (para {i})", t) for i, t in enumerate(texts, 1)], m); A.finalize_symbols(f, m)
    return {t for t, d in f.items() if not d.get("excluded")}


def finds(name, text, *want, no=()):
    got = scan(text)
    check(name, set(want) <= got and not set(no) & got, sorted(got))


finds("Isp", "The engine reaches an Isp of 320 s.", "Isp")
finds("Ka-band, and before a hyphen", "Ka-band links and Ku-Band-capable sets run at 26 GHz.", "Ka-band", "Ku-Band", "GHz")
finds("IPv6 and TLSv1", "The router ran IPv6 and TLSv1 on IPv4-only links.", "IPv6", "IPv4", "TLSv1")
finds("a unit in micro with no number before it", "Budgets are given in \u03bcm and \u00b5s.", "\u03bcm", "\u03bcs")
finds("p.m. whole, its p not a unit", "No later than 2:00 p.m. on Friday, and at 9 a.m. too.", "p.m.", "a.m.", no=("p", "a"))
finds("a zero-width space hides nothing", "The C\u200b2RS vehicle and the G\u2060N\ufeffSS set.", "C2RS", "GNSS", no=("2RS",))
finds("a hyphen that does not break", "The TT\u2011C link is up.", "TT-C", no=("TT",))
finds("a plain word before one letter is not one", "See PART-B and TYPE-A.", no=("PART-B", "TYPE-A"))
finds("STD of a standard's number is no term, the agency is", "NASA-STD-5009 and MIL-HDBK-217 apply.", "NASA-STD-5009", "NASA", no=("STD", "HDBK"))
finds("... STD alone is", "The STD is drawn.", "STD")
finds("emphasis is not a term", "NOTE: the vendor MUST respond and SHALL NOT wait.", no=("NOTE", "MUST", "SHALL", "NOT"))
finds("... unless the text gives it a meaning", "The Mission Unit Support Team (MUST) leads.", "MUST")
finds("small words with a number are left alone", "The CDRs2 file, the Kay-band and iPad8.", no=("CDRs2", "Kay-band"))

d = docxw.Doc(); d.heading("Volume I", 1)
for t in ("We leverage COTS parts with an Isp of 310 s over a Ka-band link.", "The DESIGN is sound and the design is HIGH in merit, a high mark.",
          "Our ConMon plan follows DoD rules on IPv6. The team MUST act.", "SCOPE"):
    d.rich([(t, None)])
p = os.path.join(tempfile.mkdtemp(), "Tech.docx"); d.save(p)
rep = acrfix.check(p, [("KPO", "Kestrel Program Office")])
un = {f["term"]: f for f in rep["findings"] if f["kind"] == "unlisted"}
check("our draft: the same terms are sent", {"COTS", "Isp", "Ka-band", "IPv6", "ConMon", "DoD"} <= set(un), sorted(un))
from types import SimpleNamespace
s = SimpleNamespace(results={}, manual_items={}, save=lambda: None)
import acrmore as AM
keep = AM.add_manual
AM.add_manual = lambda s, t, *a, **k: s.results.setdefault(t, {})
try:
    DV.send_unlisted(s, "Volume I", rep, path=p)
finally:
    AM.add_manual = keep
check("... and come to Decide", {"COTS", "Isp", "Ka-band", "IPv6"} <= set(s.results), sorted(s.results))
check("... a word the draft also writes small, or a heading's, does not", not {"DESIGN", "HIGH", "SCOPE", "MUST"} & set(s.results), sorted(s.results))
check("... each with its place in the draft", bool(DV.places_sent(p, "Volume I", rep).get("COTS")))
print(f"{sum(checks)}/{len(checks)}")
sys.exit(0 if all(checks) else 1)
