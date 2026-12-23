"""4.311.0 (WP-C): First use's findings found on the draft's page copy (firstuseplaces). acrfix counts a text box's older
copy (mc:Fallback) and keeps tabs and line breaks; the scan's count does not: each finding still lands on its own words.
Fictional content only."""
import os, sys, tempfile, zipfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import firstuseplaces as FP, acrfix as F, wordplace as WP
checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
P = lambda inner: f"<w:p>{inner}</w:p>"                                      # noqa: E731
R = lambda t: f'<w:r><w:t xml:space="preserve">{t}</w:t></w:r>'             # noqa: E731
BOX = "<w:txbxContent>" + P(R("Boxed KPO text")) + "</w:txbxContent>"
BODY = [P(R("Opening words.")),
        P(R("Before the box ") + '<w:r><mc:AlternateContent xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006">'
          f"<mc:Choice Requires=\"wps\"><w:drawing>{BOX}</w:drawing></mc:Choice><mc:Fallback><w:pict>{BOX}</w:pict></mc:Fallback>"
          "</mc:AlternateContent></w:r>"),
        P('<w:r><w:tab/><w:tab/></w:r>' + R("The KPO  leads the Kestrel") + "<w:r><w:br/></w:r>" + R("Program Office (KPO) and the KPO.")),
        P(R("KPO")), P(R(""))]
tmp = tempfile.mkdtemp(); path = os.path.join(tmp, "Kestrel_draft.docx")
with zipfile.ZipFile(path, "w") as z:
    z.writestr("word/document.xml", f"<w:document {W}><w:body>{''.join(BODY)}</w:body></w:document>")

texts, at = FP.paragraph_map(path)
scan = {p["n"]: p["text"] for p in WP.paragraphs(path)}
check("acrfix counts the text box's older copy, the scan does not", len(texts) == len(scan) + 1, (len(texts), len(scan)))
i = next(k for k, t in enumerate(texts) if "leads" in t)
check("a paragraph after the box: its number as the scan counts, the same words",
      scan[at[i]].split() == texts[i].split() and at[i] != i + 1, (i, at[i]))
gone = [k for k in range(len(texts)) if k not in at]
check("the older copy itself has no place", len(gone) == 1 and texts[gone[0]] == "Boxed KPO text", gone)
t, s = texts[i], scan[at[i]]
last = t.rindex("KPO")
a, b = FP._across(t, last, last + 3, s)
check("the third KPO of the paragraph stays the third", (a, b) == (s.rindex("KPO"), s.rindex("KPO") + 3), (a, b))
a0 = t.index("Kestrel"); b0 = t.index("(KPO)") + 5
a, b = FP._across(t, a0, b0, s)
check("a spelled-out place across a line break", s[a:b].startswith("Kestrel Program Office (KPO"), s[a:b])
check("words the other reading lacks: no place, no fault", FP._across(t, last, last + 3, "Other words") is None)

f = {"kind": "before", "first": (4, 0, 3), "spelled": [(6, 0, 9), (7, 0, 9)]}
check("Used before it is spelled out: the first use, then where it is spelled out", FP.spots(f) == [(4, 0, 3), (6, 0, 9)])
check("Spelled out again: every later place", FP.spots(dict(f, kind="again")) == [(6, 0, 9), (7, 0, 9)])
check("Spelled out differently: the draft's words", FP.spots(dict(f, kind="differs", spelled=[(6, 0, 9)])) == [(6, 0, 9)])
check("Used once, bare: its one place", FP.spots(dict(f, kind="once", spelled=[])) == [(4, 0, 3)])
check("in a figure: no place", FP.spots({"kind": "once", "figure": "Figure 2", "first": (10 ** 6, 0, 0), "spelled": []}) == [])
print(f"FIRSTUSEPLACES 43110 {'OK' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
