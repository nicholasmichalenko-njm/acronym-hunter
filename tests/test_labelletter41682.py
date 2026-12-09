"""4.168.2 (LB1; Nicholas 2026-12-09 10:44 MT: "it found F but it was Appendix F in the text. F.is otherwise farenheight
which is true but not in that found instance"; card T16: "The reader leaves it out"). A letter, or a letter and a
number, right after a label word (Appendix F, Sections L and M, Table C, Figure A-1, Attachment J-2) is not a find in
that place, whether or not the letter is in the database; the same letter elsewhere (72 F) is still found.
Fictional content."""
import csv, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
os.environ.setdefault("SK_DATA_DIR", os.path.join(tempfile.mkdtemp(), "data"))
from docx import Document
import app_gui as A
import labelref as LB

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  ({info})"))


os.makedirs(os.path.dirname(A.DB_FILE), exist_ok=True)
with open(A.DB_FILE, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Term", "Definition", "Category", "Action"])
    for t, d, c in (("F", "Fahrenheit", "Unit"), ("L", "liter", "Unit"), ("M", "mega", "Unit"), ("C", "Celsius", "Unit"),
                    ("V", "volt", "Unit"), ("J", "joule", "Unit"), ("K", "kelvin", "Unit")):
        w.writerow([t, d, c, "Include"])


def scan(lines):
    tmp = tempfile.mkdtemp()
    p = os.path.join(tmp, "Kestrel_labels.docx")
    d = Document()
    for ln in lines:
        d.add_paragraph(ln)
    d.save(p)
    return A.analyze_batch([p], lambda *a, **k: None)


r = scan(["The Kestrel antenna plan is in Appendix F of this volume.",
          "Sections L and M give the instructions; see Table C and Attachment J-2.",
          "The Kestrel Ground Station (KGS) is described in Figure K-1."])
got = set(r)
check("a letter after a label word is not a find: Appendix F", "F" not in got, sorted(got))
check("... nor each letter of a list after a plural label: Sections L and M", not ({"L", "M"} & got), sorted(got))
check("... nor a letter, or a letter and number, after Table, Attachment, Figure", not ({"C", "J", "J-2", "K", "K-1"} & got), sorted(got))
check("a term in the same text is still found: KGS", "KGS" in got, sorted(got))

r = scan(["The Kestrel antenna plan is in Appendix F of this volume.", "The shelter is held at 72 F in summer and draws 28 V."])
check("the same letter elsewhere is still found: 72 F", "F" in r and r["F"]["count"] == 1, r.get("F"))
check("a unit that follows no label is found: 28 V", "V" in r, sorted(r))

sp = lambda t: [t[a:b] for a, b in LB.spans(t)]
check("the place of each label letter: Appendix F", sp("see Appendix F.") == ["F"], sp("see Appendix F."))
check("... a letter and number: Figure A-1, Attachment J-2, Section L.4.2", sp("Figure A-1, Attachment J-2 and Section L.4.2") == ["A-1", "J-2", "L.4.2"],
      sp("Figure A-1, Attachment J-2 and Section L.4.2"))
check("... a list: Sections L, M and C", sp("Sections L, M and C apply") == ["L", "M", "C"], sp("Sections L, M and C apply"))
check("... capitals too: APPENDIX F", sp("APPENDIX F") == ["F"], sp("APPENDIX F"))
check("... Revision B, Amendment A, Addendum C (label words the reader's lists did not have)", sp("Revision B. Amendment A and Addendum C") == ["B", "A", "C"],
      sp("Revision B. Amendment A and Addendum C"))
check("a letter that starts a longer term is not a label letter: section V&V, table K-band, type N/A, section U.S.",
      sp("in this section V&V is done; see table K-band and type N/A and section U.S. law") == [], sp("in this section V&V is done; see table K-band and type N/A and section U.S. law"))
check("a term of two letters or more is not a label letter: Table KGS, Section LM", sp("Table KGS and Section LM") == [], sp("Table KGS and Section LM"))
check("a letter after a full stop is not one: in the table. A plan", sp("in the table. A plan") == [], sp("in the table. A plan"))
check("a letter after a word that is no label is not one: at 72 F, about F", sp("at 72 F, about F") == [])
check("the rule is said in plain words for Finding rules", "Appendix" in LB.RULE and "not a find" in LB.RULE, LB.RULE)
n = sum(checks)
print(f"TEST LABELLETTER 41682 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
