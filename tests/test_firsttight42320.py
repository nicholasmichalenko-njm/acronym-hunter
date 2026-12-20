"""FT-A (open item 198; claude/stationkeeper-acronyms-direction.md, "First use tightened"). His answers 2026-12-18:
FT1 "Loose match, flag real differences" (19:38 MT), FT2 "A Not counted list with Show links" (20:04 MT), FT3 "Effort
setting, default 3, per volume" (20:05 MT). His words (19:49 MT): "if it's only used once in the body text, it does not
need to be defined at all. It wouldn't even need to be an acronym in the list unless it appears in a graphic or a table."

1. The draft's meaning matches the list's when they differ only by capitals, & and "and", commas and other marks,
   hyphens and plurals. Any other "Words (TERM)" is Spelled out differently ("differs"), never a second meaning.
2. need (the body-use number): at or above it, first use as before; below it and only in the body text, each body use
   is written out ("once" for one use, "few" for more); below it and also in a table, picture or heading, no finding
   (report["no_first_use"]).
3. report["not_counted"]: the parts left out of first use, each with a count.
Fictional content (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
os.environ["SK_DATA_DIR"] = os.path.join(tempfile.mkdtemp(), "Stationkeeper Data")
import acrfix
from docx import Document
from docx.oxml import parse_xml

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


tmp = tempfile.mkdtemp()
W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
LIST = [("KOM", "Kestrel Operations and Maintenance"), ("KCC", "Kestrel Command, Control and Communications"),
        ("KGS", "Kestrel Ground Station"), ("KPO", "Kestrel Program Office"), ("QRV", "Quick Response Vehicle"),
        ("KLS", "Kestrel Launch Site")]
ACR = {t for t, _d in LIST}


def draft(name, build):
    d = Document(); build(d)
    p = os.path.join(tmp, name); d.save(p)
    return p


def table(d, rows):
    t = d.add_table(rows=len(rows), cols=len(rows[0]))
    for i, r in enumerate(rows):
        for j, c in enumerate(r):
            t.cell(i, j).text = c


def styled(d, words, style):
    p = d.add_paragraph(words)
    p._p.get_or_add_pPr().append(parse_xml(f'<w:pStyle {W} w:val="{style}"/>'))


def of(rep, term):
    return [f for f in rep["findings"] if f["term"] == term]


def kinds(rep, term):
    return sorted(f["kind"] for f in of(rep, term))


# 1. the same meaning written a little differently
def loose(d):
    d.add_heading("1 Approach", 1)
    d.add_paragraph("Kestrel Operations & Maintenance (KOM) runs the sites. KOM reports weekly. KOM staffs the desk.")
    d.add_paragraph("The Kestrel Command Control, and Communications (KCC) cell plans. KCC briefs. KCC decides.")
    d.add_paragraph("Two Kestrel ground-stations (KGSs) link. Each KGS is staffed. A KGS hands over.")
rep = acrfix.check(draft("loose.docx", loose), LIST, None, ACR, need=3)
check("& and 'and' are the same meaning: no finding", kinds(rep, "KOM") == [], of(rep, "KOM"))
check("a comma more or less is the same meaning: no finding", kinds(rep, "KCC") == [], of(rep, "KCC"))
check("capitals, hyphens and plurals are the same meaning: no finding", kinds(rep, "KGS") == [], of(rep, "KGS"))
check("the loose match holds with no number too (need None)",
      not [f for f in acrfix.check(draft("loose2.docx", loose), LIST, None, ACR)["findings"] if f["kind"] != "unlisted"],
      acrfix.check(draft("loose3.docx", loose), LIST, None, ACR)["findings"])
check("same(): & / and, commas, capitals", acrfix.same_meaning("Operations & Maintenance", "operations and maintenance")
      and acrfix.same_meaning("Command, Control, and Communications", "Command Control and Communications"))
check("same(): small words still count", not acrfix.same_meaning("Department Defense", "Department of Defense"))


# 2. a real difference: Spelled out differently, never a second meaning
def differs(d):
    d.add_heading("1 Approach", 1)
    d.add_paragraph("The Kestrel Ground Site (KGS) is staffed. The KGS links. The KGS hands over.")
rep = acrfix.check(draft("differs.docx", differs), LIST, None, ACR, need=3)
f = of(rep, "KGS")
check("other words before (KGS): one finding, Spelled out differently", kinds(rep, "KGS") == ["differs"], rep["findings"])
check("... it names the draft's words", f and f[0].get("draft_words") == "Kestrel Ground Site", f)
check("... its fix puts the list's words in place of the draft's",
      f and [(e["find"], e["replace"]) for e in f[0]["edits"]] == [("Kestrel Ground Site", "Kestrel Ground Station")],
      f and f[0]["edits"])
src = draft("differs2.docx", differs)
out = acrfix.fix(src, os.path.join(tmp, "differs_out.docx"), of(acrfix.check(src, LIST, None, ACR, need=3), "KGS"))
txt = acrfix.draft_text(out) if hasattr(acrfix, "draft_text") else ""
import zipfile
with zipfile.ZipFile(out) as z:
    x = z.read("word/document.xml").decode("utf-8")
check("... the copy deletes Site and inserts Station, once", x.count("Kestrel Ground Station") <= 1 and "<w:ins " in x
      and "Station (Kestrel" not in x, x[-1200:])


# 3. the body-use number
def twice(d):
    d.add_heading("1 Approach", 1)
    d.add_paragraph("The KPO signs each plan. Later the Kestrel Program Office (KPO) reviews it.")
rep = acrfix.check(draft("twice.docx", twice), LIST, None, ACR, need=3)
check("used 2 times in the body, number 3: no first use, each place a write-it-out finding",
      kinds(rep, "KPO") == ["few", "few"], rep["findings"])
check("... each place is written out (the meaning alone)",
      sorted((e["find"], e["replace"]) for f in of(rep, "KPO") for e in f["edits"])
      == [("KPO", "Kestrel Program Office"), ("Kestrel Program Office (KPO)", "Kestrel Program Office")],
      [f["edits"] for f in of(rep, "KPO")])
check("... the report keeps the number", rep.get("need") == 3, rep.get("need"))
rep = acrfix.check(draft("twice2.docx", twice), LIST, None, ACR, need=2)
check("used 2 times, number 2: first use as before", kinds(rep, "KPO") == ["before"], rep["findings"])


def twice_and_table(d):
    d.add_heading("1 Approach", 1)
    d.add_paragraph("The KPO signs each plan. The KPO reviews it.")
    table(d, [["Office", "Lead"], ["KPO", "One"]])
rep = acrfix.check(draft("twtab.docx", twice_and_table), LIST, None, ACR, need=3)
check("used 2 times in the body and in a table, number 3: no finding", kinds(rep, "KPO") == [], rep["findings"])
check("... named as on the list with no first use, with its body uses", rep.get("no_first_use", {}).get("KPO") == 2,
      rep.get("no_first_use"))



def table_only(d):                      # code review: his rule, "unless it appears in a graphic or a table"
    d.add_heading("1 Approach", 1)
    d.add_paragraph("The plan is signed each week.")
    table(d, [["Office"], ["KPO"]])
rep = acrfix.check(draft("tabonly.docx", table_only), LIST, None, ACR, need=3)
check("used once, only in a table, number 3: no finding (it stays on the list)", kinds(rep, "KPO") == [], rep["findings"])

def thrice(d):
    d.add_heading("1 Approach", 1)
    d.add_paragraph("The KPO signs. The KPO reviews. The KPO files.")
    table(d, [["Office"], ["KPO"]])
rep = acrfix.check(draft("thrice.docx", thrice), LIST, None, ACR, need=3)
check("used 3 times in the body, number 3: first use (a table use never counts toward it)", kinds(rep, "KPO") == ["before"],
      rep["findings"])


def once(d):
    d.add_heading("1 Approach", 1)
    d.add_paragraph("The QRV is on call.")
rep = acrfix.check(draft("once.docx", once), LIST, None, ACR, need=3)
check("used once in the body only: Used once (UO-A) as before", kinds(rep, "QRV") == ["once"], rep["findings"])
rep = acrfix.check(draft("once1.docx", once), LIST, None, ACR, need=1)
check("number 1: used once is held to first use", kinds(rep, "QRV") == ["before"], rep["findings"])


def once_and_heading(d):
    d.add_heading("1 QRV Approach", 1)
    d.add_paragraph("The QRV is on call.")
rep = acrfix.check(draft("onceh.docx", once_and_heading), LIST, None, ACR, need=3)
check("once in the body and once in a heading, number 3: no finding, on the list", kinds(rep, "QRV") == []
      and rep.get("no_first_use", {}).get("QRV") == 1, (rep["findings"], rep.get("no_first_use")))

rep = acrfix.check(draft("twice3.docx", twice), LIST, None, ACR, need=3)
rep["figures"] = {"use": {"KPO": 1}, "where": {"KPO": ["Figure 2-1"]}}
acrfix.settle_once(rep)
check("below the number and used in a figure: no finding, on the list", kinds(rep, "KPO") == []
      and rep.get("no_first_use", {}).get("KPO") == 2, (rep["findings"], rep.get("no_first_use")))


# 4. Not counted
def parts(d):
    d.add_paragraph("Kestrel Proposal")                        # the cover
    d.add_paragraph("Volume 1")
    styled(d, "1 Approach\t3", "TOC1")
    table(d, [["Acronym", "Definition"], ["KLS", "Kestrel Launch Site"]])
    d.add_heading("1 Approach", 1)
    d.add_paragraph("The KLS is ready.")
    d.add_heading("1.1 Detail", 2)
    styled(d, "Figure 1-1. The KLS", "Caption")
    table(d, [["Site"], ["KLS"]])
    d.sections[0].header.paragraphs[0].text = "Kestrel"
rep = acrfix.check(draft("parts.docx", parts), LIST, None, ACR, need=3)
nc = {p["part"]: p for p in rep.get("not_counted") or []}
check("Not counted names the cover and title pages (before the first Heading 1)", nc.get("Cover and title pages", {}).get("count") == 2,
      list(nc.items()))
check("... the table of contents", nc.get("Table of contents", {}).get("count") == 1, nc.get("Table of contents"))
check("... the Acronyms list", nc.get("Acronyms list", {}).get("count") == 1, nc.get("Acronyms list"))
check("... headings (the first Heading 1 is the start, not a heading left out)", nc.get("Headings", {}).get("count") == 1,
      nc.get("Headings"))
check("... captions", nc.get("Captions", {}).get("count") == 1, nc.get("Captions"))
check("... tables", nc.get("Tables", {}).get("count") == 1, nc.get("Tables"))
check("... headers and footers", "Headers and footers" in nc, list(nc))
check("... each part says which paragraphs, for Show", all(isinstance(p.get("paras"), list) for p in nc.values()), nc)

print(f"{sum(checks)}/{len(checks)} passed")
sys.exit(0 if all(checks) else 1)
