"""4.169.0 (his answer on the card, 2026-12-09: "Tables do NOT count for first use: body text only"). A term used in a
table before a paragraph spells it out is not its first use: the drafts' first-use review (acrfix.check, which writes
the fixes for the Word macro) judges first use, spelled out again and never used again in the paragraphs only. A use
in a table is still a use (the counts, Found in, the volume's Acronyms table), a term in a table that is not in the list
is still found, and a place in a table is never taken as a first use set by hand. Fictional content (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
os.environ["SK_DATA_DIR"] = os.path.join(tempfile.mkdtemp(), "Stationkeeper Data")
import acrfix, firstuse
from docx import Document

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


tmp = tempfile.mkdtemp()
LIST = [("KGS", "Kestrel Ground Station"), ("KPO", "Kestrel Program Office"), ("QRV", "Quick Response Vehicle")]


def draft(name, build):
    d = Document(); build(d)
    p = os.path.join(tmp, name); d.save(p)
    return p


def table(d, rows):
    t = d.add_table(rows=len(rows), cols=len(rows[0]))
    for i, r in enumerate(rows):
        for j, c in enumerate(r):
            t.cell(i, j).text = c
    return t


def kinds(rep, term):
    return sorted(f["kind"] for f in rep["findings"] if f["term"] == term)


# a table uses KGS before the paragraph that spells it out
def one(d):
    d.add_heading("1.1 Technical Approach", 2)
    table(d, [["Site", "Role"], ["North", "KGS relay"]])
    d.add_paragraph("The Kestrel Ground Station (KGS) is staffed all week. The KGS links each site.")
rep = acrfix.check(draft("a.docx", one), LIST, None, {"KGS", "KPO", "QRV"})
check("used in a table first, then spelled out in a paragraph: not a first-use finding", kinds(rep, "KGS") == [], rep["findings"])
check("... and the use in the table is still counted", rep["use"].get("KGS") == 3, rep["use"])
check("... its first use is the paragraph, not the table", rep["first_at"]["KGS"]["para"] == 6, rep["first_at"])


# the table spells it out; the paragraph after uses it bare: the paragraph is the first use, and it is not spelled out
def two(d):
    table(d, [["Office", "Lead"], ["Kestrel Program Office (KPO)", "One"]])
    d.add_paragraph("The KPO meets weekly.")
    d.add_paragraph("The KPO reports monthly.")
rep = acrfix.check(draft("b.docx", two), LIST, None, {"KGS", "KPO", "QRV"})
f = [x for x in rep["findings"] if x["term"] == "KPO"]
check("spelled out only in a table: the first paragraph use is used before it is spelled out", [x["kind"] for x in f] == ["before"]
      and "meets weekly" in f[0]["where"] and not f[0]["spelled"], f)


# spelled out in a paragraph and again in a table: the table is not "spelled out again"
def three(d):
    d.add_paragraph("The Quick Response Vehicle (QRV) is on call. The QRV carries spares.")
    table(d, [["Item", "Note"], ["Quick Response Vehicle (QRV)", "two"]])
rep = acrfix.check(draft("c.docx", three), LIST, None, {"KGS", "KPO", "QRV"})
check("spelled out again only in a table: no finding", kinds(rep, "QRV") == [], rep["findings"])


# spelled out once in a paragraph, used again only in a table: it is used again, so not "never used again"
def four(d):
    d.add_paragraph("The Quick Response Vehicle (QRV) is on call.")
    table(d, [["Item", "Note"], ["QRV", "two"]])
rep = acrfix.check(draft("d.docx", four), LIST, None, {"KGS", "KPO", "QRV"})
check("used again in a table: not said as never used again", kinds(rep, "QRV") == [], rep["findings"])


# only ever in a table: used, no first-use finding; a term not in the list in a table is still found
def five(d):
    d.add_paragraph("The site plan follows.")
    table(d, [["Site", "Role"], ["North", "KGS relay with the ZQT link"]])
rep = acrfix.check(draft("e.docx", five), LIST, None, {"KGS", "KPO", "QRV"})
# UO-A (4.206.0): a single use, even in a table, is Used once (every place counts); nothing to hold to first use
check("only in a table: counted as used, only Used once", rep["use"].get("KGS") == 1 and kinds(rep, "KGS") == ["once"], rep)
check("a term in a table that is not in the list is still found", kinds(rep, "ZQT") == ["unlisted"], rep["findings"])

# a place in a table is not taken as a first use set by hand
res = {"KGS": {"first_use": {}}}
n = firstuse.apply(res, {"KGS": {"a.docx": "a.docx (section '1.1 Technical Approach', table, para 3-3)"}}, lambda _f: os.path.join(tmp, "a.docx"))
check("a table place set by hand is left", n == 0 and not res["KGS"]["first_use"], (n, res))

print(f"TEST FIRSTUSETABLE41690 {'OK' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
