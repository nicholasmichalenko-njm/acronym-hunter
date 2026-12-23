"""4.299.0 (BD-B): Formatting's lines (formatlines.py): an Audit's findings by line; the customer's own fonts, sizes, line
spacing and margins checked in the body and in tables; pages against the limit from the last Submission Check.
Fictional content."""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from docx import Document
from docx.shared import Inches, Pt
import donelist as DL, finalcheck as FC, formatlines as FL, prodfix as PF, workrecord as WR

checks, tmp = [], tempfile.mkdtemp()


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


def make(name, body=12, table=10, font="Arial", margin=1.0, spacing=1.0, tab_spacing=None, after=6):
    d = Document()
    st = d.styles["Normal"]; st.font.name, st.font.size = font, Pt(12); st.paragraph_format.line_spacing = spacing
    s = d.sections[0]; s.left_margin = s.right_margin = s.top_margin = s.bottom_margin = Inches(margin)
    r = d.add_paragraph().add_run("The Kestrel team flies the payload."); r.font.size = Pt(body)
    d.add_paragraph().add_run("The payload reaches orbit in an hour.").font.size = Pt(12)
    t = d.add_table(1, 1); r = t.cell(0, 0).paragraphs[0].add_run("Payload mass"); r.font.size = Pt(table)
    t.cell(0, 0).paragraphs[0].paragraph_format.line_spacing = tab_spacing
    st.paragraph_format.space_after = Pt(after)
    p = os.path.join(tmp, name + ".docx"); d.save(p); return p


ROWS = [{"kind": "Format", "subject": "Font", "value": "12 point Arial"},
        {"kind": "Format", "subject": "Font in tables and figures", "value": "10 point"},
        {"kind": "Format", "subject": "Margins", "value": "1 inch"},
        {"kind": "Format", "subject": "Line spacing", "value": "single-spaced"}]
kinds = lambda p, rows=ROWS: sorted({(f["scope"], f["what"]) for f in FL.customer(p, rows)})
check("meets every rule", kinds(make("ok")) == [], kinds(make("ok")))
check("larger than the smallest allowed is fine", kinds(make("big", 13, 11)) == [])
check("body text too small", kinds(make("small", body=11)) == [("body", "size")], kinds(make("small", body=11)))
check("table text too small, by the table's own rule", kinds(make("tab", table=9)) == [("table", "size")], kinds(make("tab", table=9)))
got = kinds(make("face", font="Calibri"))
check("another font", ("body", "font") in got, got)
check("margins narrower than the customer's", kinds(make("m", margin=0.75)) == [("page", "margins")], kinds(make("m", margin=0.75)))
check("wider margins are fine", kinds(make("w", margin=1.25)) == [], kinds(make("w", margin=1.25)))
check("lines closer than the customer's", kinds(make("l", spacing=0.9)) == [("body", "line spacing")], kinds(make("l", spacing=0.9)))
more = ROWS + [{"kind": "Format", "subject": "Line spacing in tables and figures", "value": "single-spaced"},
               {"kind": "Format", "subject": "Space between paragraphs", "value": "6 points"}]
check("the tables' own line spacing, only when the customer gave one", kinds(make("t", tab_spacing=0.8)) == []
      and kinds(make("t2", tab_spacing=0.8), more) == [("table", "line spacing")], kinds(make("t2", tab_spacing=0.8), more))
check("paragraphs closer than the customer's", kinds(make("p", after=3), more) == [("body", "space between paragraphs")], kinds(make("p", after=3), more))
import subreq as SR
got = [SR.find(x) if hasattr(SR, "find") else [] for x in ("Tables may be single-spaced.", "Use at least 6 points between paragraphs.", "Paragraph spacing shall be 6 pt.")]
check("read from the customer's words, the points never read as a type size", [[x[1:] for x in g] for g in got] == [[x] for x in [("Line spacing in tables and figures", "single-spaced"),
      ("Space between paragraphs", "6 points"), ("Space between paragraphs", "6 points")]], got)
f = FL.customer(make("say", body=11), ROWS)[0]
check("says the size, how much text and the customer's words", "11 pt" in f["says"] and "12 point Arial" in f["says"], f)
check("no customer rule: the line does not apply", FL.customer(make("n"), []) is None)
bad = os.path.join(tmp, "bad.docx"); open(bad, "w").write("no")
try:
    FL.customer(bad, ROWS); ok = False
except Exception:  # noqa: BLE001
    ok = True
check("a file that cannot be read is an error, never a pass", ok)

# an Audit's findings by line
chk = PF.Check("Kestrel.docx")
for rule in ("S1", "F1", "S2", "C1", "X1", "P6", "RU3", "T4", "R5", "W1"):
    chk.findings.append({"rule": rule, "area": "x", "severity": "error", "what": "", "where": 0, "fix": ""})
n = {k: v["left"] for k, v in FL.lines(chk).items()}
check("each finding is on its own line; tables and terms on none", n == {"styles": 2, "captions": 1, "xrefs": 1, "headers": 1, "numbering": 1, "toc": 1}, n)
lineof = [r for rules in FL.RULES.values() for r in rules]
check("no rule is on two lines, and every rule is a real one", len(lineof) == len(set(lineof)) and set(lineof) <= set(PF.RULE_TEXT) | {"RU1", "RU3", "RU7"}, set(lineof) - set(PF.RULE_TEXT))
chk.error = "Fonts could not be read"
check("a part that could not be read leaves its lines not known", "styles" not in FL.lines(chk) and "captions" in FL.lines(chk) or FL.lines(chk) == {}, FL.lines(chk))

# pages against the limit
rows = [{"kind": "Page limit", "subject": "Volume I", "value": "50 pages"}]


class WS:
    def __init__(self, last):
        self.last = last

    def get(self, k, d=None):
        return self.last if k == "final_last" else d


def last(path, status, detail):
    return FC.stamp([{"volume": "Volume I Technical", "docx": path, "pdf": "", "counts": {}, "lines": [
        {"section": "Page limits", "check": "Pages against the limit", "status": status, "detail": detail}]}])


v = make("Volume I Technical")
check("no limit for this volume: does not apply", FL.pages(WS(None), v, []) == {"none": "No page limit"})
check("a limit, not counted yet", FL.pages(WS(None), v, rows) == {"left": 1, "detail": "Limit 50, not counted yet"}, FL.pages(WS(None), v, rows))
got = FL.pages(WS(last(v, FC.PASS, "48 of 52 pages counted, leaving out x; the limit is 50 (Volume I).")), v, rows)
check("counted, within", got == {"left": 0, "detail": "48 of 50 pages"}, got)
got = FL.pages(WS(last(v, FC.FAIL, "53 of 53 pages counted, every page counted; the limit is 50 (Volume I): 3 over.")), v, rows)
check("over", got == {"left": 3, "detail": "3 over: 53 of 50 pages"}, got)
w = WS(last(v, FC.PASS, "48 of 52 pages counted; the limit is 50 (Volume I).")); os.utime(v, (1, 1))
check("the file was saved since: count again", FL.pages(w, v, rows)["left"] == 1, FL.pages(w, v, rows))
# a document read before 4.299.0: its saved results are worked out again, so the new customer values appear
import json as _J, tempfile as _T, docversions as _DV
_d = os.path.join(_T.mkdtemp(), "documents"); _lib = _DV.Library(_d)
_x = "Tables shall be single-spaced. Use at least 6 points between paragraphs."
_src = os.path.join(os.path.dirname(_d), "Section L.txt"); open(_src, "w").write(_x)
_doc, _v = _lib.add(_src, [{"x": t} for t in _x.split(". ")], role="matrix")
os.makedirs(os.path.join(_d, "found"), exist_ok=True)
_p = os.path.join(_d, "found", _v["id"] + ".json")
_J.dump({"rules": 1, "sha": _v.get("sha256", ""), "found": {}}, open(_p, "w"))
SR._FOUND.clear(); SR._BUILT.clear()
_got = {k[1] for k in (tuple(x[:2]) for x in SR._found_for(_lib, _v).values())}
check("results saved by the older rules are read again", {SR.LINES_TABLES, SR.BETWEEN} == _got, _got)
check("... and kept under the new number", _J.load(open(_p))["rules"] == SR.RULES > 1)
print(f"{sum(checks)}/{len(checks)}"); sys.exit(0 if all(checks) else 1)
