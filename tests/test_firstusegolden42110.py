"""4.211.0: the first-use golden document. His words 2026-12-16 15:27 MT: "First use didn't catch everything..need a
robust test to verify [it all] working". One made-up Kestrel proposal volume holds every first-use case the design
names (claude/stationkeeper-acronyms-direction.md, "First use: front matter, headings, an export, and one set of
answers", FUD1 to FUD4) and the ways Word writes text that hid a first use, each with the answer it must give. Then the
fixes are written as tracked changes and the copy is read again: it must come back clean.

Fictional content only (house rule 4)."""
import os, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
os.environ["SK_DATA_DIR"] = os.path.join(tempfile.mkdtemp(), "Stationkeeper Data")
import acrfix as F
from docx import Document
from docx.oxml import parse_xml

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


tmp = tempfile.mkdtemp()
WNS = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'


def raw(d, xml):
    body = d.element.body
    sect = body.find("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}sectPr")
    (sect.addprevious if sect is not None else body.append)(parse_xml(xml))


def runs(d, *parts):
    """A paragraph from raw run pieces (text, or <w:br/>, <w:noBreakHyphen/>, ...)."""
    body = "".join(p if p.startswith("<") else f'<w:r><w:t xml:space="preserve">{p}</w:t></w:r>' for p in parts)
    raw(d, f"<w:p {WNS}>{body}</w:p>")


def inrun(*parts):
    return "<w:r>" + "".join(p if p.startswith("<") else f'<w:t xml:space="preserve">{p}</w:t>' for p in parts) + "</w:r>"


def toc(d, lines):
    for i, ln in enumerate(lines):
        begin = ('<w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> TOC \\o "1-3" \\h '
                 '</w:instrText></w:r><w:r><w:fldChar w:fldCharType="separate"/></w:r>') if i == 0 else ""
        end = '<w:r><w:fldChar w:fldCharType="end"/></w:r>' if i == len(lines) - 1 else ""
        raw(d, f'<w:p {WNS}><w:pPr><w:pStyle w:val="TOC1"/></w:pPr>{begin}<w:r><w:t>{ln}</w:t></w:r>{end}</w:p>')


def caption(d, words):
    raw(d, f'<w:p {WNS}><w:pPr><w:pStyle w:val="Caption"/></w:pPr><w:r><w:t xml:space="preserve">Figure </w:t></w:r>'
           f'<w:fldSimple w:instr=" SEQ Figure \\* ARABIC "><w:r><w:t>1</w:t></w:r></w:fldSimple>'
           f'<w:r><w:t xml:space="preserve"> {words}</w:t></w:r></w:p>')


def box(d, words):
    raw(d, f'<w:p {WNS}><w:r><w:pict><w:txbxContent><w:p><w:r><w:t>{words}</w:t></w:r></w:p></w:txbxContent></w:pict></w:r></w:p>')


# ---------------------------------------------------------------- the effort list (Type Acronym unless said)
LIST = [("KGS", "Kestrel Ground Station"), ("KPO", "Kestrel Program Office"), ("QRV", "Quick Response Vehicle"),
        ("TLM", "Telemetry Link Monitor"), ("RFP", "Request for Proposal"), ("SOW", "Statement of Work"),
        ("MRO", "Mission Readiness Office"), ("ConMon", "Continuous Monitoring"), ("DoD", "Department of Defense"),
        ("CDRL", "Contract Data Requirements List"), ("COTS", "Commercial Off The Shelf"), ("NBS", ""),
        ("IMS", "Integrated Master Schedule"), ("ATO", "Authority to Operate"), ("PWS", "Performance Work Statement"),
        ("Kbps", "kilobits per second"), ("FSO", "Field Support Office"), ("OPS", "Operations Planning System")]
ACR = {t for t, _d in LIST} - {"Kbps"}                       # Kbps is a Unit: listed, never held to first use

d = Document()
d.sections[0].header.paragraphs[0].text = "Kestrel Field Support Office (FSO) proposal, KPO use only"
d.sections[0].footer.paragraphs[0].text = "Operations Planning System (OPS) data"
d.add_paragraph("Kestrel Ground Station (KGS) Proposal", style="Title")                  # cover
d.add_paragraph("Prepared for the Kestrel Program Office (KPO) under the RFP.")
t = d.add_table(rows=3, cols=2)                                                           # the front list of acronyms
for r, (a, b) in enumerate([("Acronym", "Meaning"), ("KGS", "Kestrel Ground Station"), ("IMS", "Integrated Master Schedule")]):
    t.cell(r, 0).text, t.cell(r, 1).text = a, b
d.add_paragraph("Contents", style="TOC Heading")
toc(d, ["1.0 The KGS\t3", "2.0 The QRV fleet\t4"])
d.add_heading("1.0 The KGS", 1)                                                           # counting starts here
d.add_heading("1.1 The QRV fleet", 2)
caption(d, "Kestrel Ground Station (KGS) layout")
box(d, "Quick Response Vehicle (QRV) in a text box")
t = d.add_table(rows=1, cols=1); t.cell(0, 0).text = "The KPO signs the PWS."
d.add_paragraph("The Kestrel Ground Station (KGS) runs all week. The KGS links each site.")            # KGS: right
d.add_paragraph("The KPO reviews each plan.", style="List Bullet")                                     # KPO: before
d.add_paragraph("The Kestrel Program Office (KPO) leads the work.")
d.add_paragraph("A Quick Response Vehicle (QRV) moves spares. Each Quick Response Vehicle (QRV) is fueled.")  # QRV: again
d.add_paragraph("Each Telemetry Link Monitor (TLM) report is read daily.")                                  # TLM: once
d.add_paragraph("We read the RFPs closely.")                                                              # RFP: plural first
d.add_paragraph("The Request for Proposal (RFP) asks for a plan.")
d.add_paragraph("The Statements of Work (SOWs) name each task. Each SOW is priced.")                       # SOW: plural spelled
runs(d, inrun("The MRO", "<w:noBreakHyphen/>", "led reviews start soon."))                                # MRO: non-breaking hyphen
d.add_paragraph("The Mission Readiness Office (MRO) sets the dates.")
d.add_paragraph("Our ConMon plan runs daily.")                                                            # ConMon: mixed case
d.add_paragraph("Continuous Monitoring (ConMon) covers each site.")
d.add_paragraph("The DoD’s goals guide us.")                                                         # DoD: possessive
d.add_paragraph("The Department of Defense (DoD) sets them.")
runs(d, inrun("Each Contract Data", "<w:br/>", "Requirements List (CDRL) is listed."))                    # CDRL: a line break
d.add_paragraph("Each CDRL is due monthly.")
d.add_paragraph("We use commercial off-the-shelf (COTS) parts. COTS parts are cheaper.")                 # COTS: other wording
d.add_paragraph("The NBS carries each message.")                                                         # NBS: no meaning listed
d.add_paragraph("The Network Bridge Service (NBS) is ours.")
raw(d, f'<w:p {WNS}><w:hyperlink w:anchor="ims"><w:r><w:t>The IMS dates</w:t></w:r></w:hyperlink>'  # IMS: a link
       '<w:r><w:t xml:space="preserve"> are set.</w:t></w:r></w:p>')
d.add_paragraph("The Integrated Master Schedule (IMS) is weekly.")
raw(d, f'<w:p {WNS}><w:moveFrom w:id="901" w:author="Kestrel" w:date="2026-12-01T00:00:00Z"><w:r><w:t>Each ATO is'  # ATO: moved
       ' renewed.</w:t></w:r></w:moveFrom></w:p>')
d.add_paragraph("The Authority to Operate (ATO) is granted.")
raw(d, f'<w:p {WNS}><w:moveTo w:id="902" w:author="Kestrel" w:date="2026-12-01T00:00:00Z"><w:r><w:t>Each ATO is'
       ' renewed.</w:t></w:r></w:moveTo></w:p>')
d.add_paragraph("Links run at 64 Kbps.")                                                                # a unit: never held
golden = os.path.join(tmp, "Kestrel_VolI_golden.docx")
d.save(golden)

EXPECT = {                       # term: the findings it must give, in order of kind
    "KGS": [], "KPO": ["before"], "QRV": ["again"], "TLM": ["once"], "RFP": ["before"], "SOW": [], "MRO": ["before"],
    "ConMon": ["before"], "DoD": ["before"], "CDRL": [], "COTS": [], "NBS": ["before"], "IMS": ["before"], "ATO": [],
    "PWS": ["once"], "Kbps": [],          # PWS: used once, in a table (UO-A, 4.207.0: every place counts)
    "FSO": [], "OPS": [],
}
rep = F.check(golden, LIST, None, ACR)
got = {}
for f in rep["findings"]:
    got.setdefault(f["term"], []).append(f["kind"])
for term, want in EXPECT.items():
    check(f"{term}: {want or 'no finding'}", sorted(got.get(term, [])) == sorted(want), got.get(term))
check("no other finding (nothing unlisted, nothing extra)", set(got) <= set(EXPECT), sorted(set(got) - set(EXPECT)))
check("the count starts at the first Heading 1", rep["start"].get("how") == "heading1" and rep["start"]["words"] == "1.0 The KGS",
      rep["start"])

# where each first use was found
def first_of(term, kind="before"):
    return next((f for f in rep["findings"] if f["term"] == term and f["kind"] == kind), None)


check("RFP's first use is the plural in running text", "read the RFPs" in (first_of("RFP") or {}).get("where", ""), first_of("RFP"))
check("MRO's first use is the one joined by a non-breaking hyphen", "MRO-led" in (first_of("MRO") or {}).get("where", ""),
      first_of("MRO"))
check("KPO's first use is the bullet, not the table or the header", "reviews each plan" in (first_of("KPO") or {}).get("where", ""),
      first_of("KPO"))
nbs = first_of("NBS") or {}
check("NBS, listed with no meaning, takes the meaning the draft spells out", nbs.get("definition") == "Network Bridge Service", nbs)

# uses: every place but the front acronym table counts, a move counts once, a plural is a use
use = rep["use"]
check("RFP's uses hold the cover's, the plural and the spelled-out one", use.get("RFP") == 3, use)
check("SOW's uses hold the plural spelled-out one", use.get("SOW") == 2, use)
check("a moved sentence counts once (its old place is not read)", use.get("ATO") == 2, use)
check("a header or footer use is counted, never a first use", use.get("FSO") == 1 and use.get("OPS") == 1, use)
check("TLM is used once in the text (the caption is not running text)", got.get("TLM") == ["once"], got.get("TLM"))

# ---------------------------------------------------------------- the fixes, then read again: clean
fixed = F.fix(golden, os.path.join(tmp, "Kestrel_VolI_golden_fixed.docx"),
              [f for f in rep["findings"] if f["kind"] in ("before", "again")])
again = F.check(fixed, LIST, None, ACR)
left = [(f["term"], f["kind"]) for f in again["findings"] if f["kind"] in ("before", "again")]
check("after the fixes are written, reading the copy again finds nothing used before it is spelled out", left == [], left)
text = F.draft_text(fixed)
check("... the plural first use reads as written out", "Request for Proposals (RFPs)" in text or "Request for Proposal (RFPs)"
      in text, [ln for ln in text.split("\n") if "RFP" in ln])
check("... and the later spelled-out RFP keeps the acronym alone", "The RFP asks" in text, [ln for ln in text.split("\n")
                                                                                          if "asks" in ln])
check("... the draft itself is untouched", "We read the RFPs closely." in F.draft_text(golden))

# the edits the Word macro applies find their words again
for f in rep["findings"]:
    for e in f["edits"]:
        ok = e["context"][e["at"]:e["at"] + len(e["find"])] == e["find"] and e["find"]
        if not ok:
            check(f"{f['term']} {f['kind']}: an edit's words sit where it says", False, e)
check("every edit the Word form applies finds its own words", all(
    e["context"][e["at"]:e["at"] + len(e["find"])] == e["find"] for f in rep["findings"] for e in f["edits"]))

# ---------------------------------------------------------------- a plural that is a listed term of its own
d = Document()
d.add_heading("1.0 Scope", 1)
d.add_paragraph("The Kestrel Orbit Tracker (KOT) is new. The Kestrel Orbit Tracker Set (KOTs) holds four.")
d.add_paragraph("Each KOT and the KOTs report daily.")
kots = os.path.join(tmp, "kots.docx")
d.save(kots)
two = F.check(kots, [("KOT", "Kestrel Orbit Tracker"), ("KOTs", "Kestrel Orbit Tracker Set")], None, {"KOT", "KOTs"})
check("when the plural is listed as a term of its own, each is counted on its own", two["use"] == {"KOT": 2, "KOTs": 2}
      and not two["findings"], (two["use"], two["findings"]))

print(f"\n{sum(checks)}/{len(checks)} passed")
sys.exit(0 if all(checks) else 1)
