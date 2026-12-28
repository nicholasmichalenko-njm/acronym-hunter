"""4.358.0 (ID-1): the Word copy with the lost edits put back as tracked changes (putback.py): accepted, they are the edits;
rejected, the draft is as it was. Both drafts stay byte for byte. Fictional (Kestrel)."""
import hashlib, os, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
import draftlost as DL, putback as PB, setupcomments as SC
from incoming43580 import D1, answered, draft, ref, remarks, swap

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


tmp = tempfile.mkdtemp()
_n = [0]


def run(*drafts):
    """(the new draft's file, the copy, what was written, the findings)"""
    _n[0] += 1
    files = [draft(os.path.join(tmp, f"{_n[0]}_{i + 1}.docx"), x) for i, x in enumerate(drafts)]
    shas = [hashlib.sha256(open(f, "rb").read()).hexdigest() for f in files]
    reads = [DL.read(f) for f in files]
    g = DL.lost(reads)
    out = os.path.join(tmp, f"{_n[0]}_copy.docx")
    did = PB.write(files[-1], out, reads, g["edits"], [f"Draft {i + 1}" for i in range(len(files))])
    check(f"  ({_n[0]}) every draft is as it was", shas == [hashlib.sha256(open(f, "rb").read()).hexdigest() for f in files])
    with zipfile.ZipFile(out) as z:
        assert z.testzip() is None
    return files[-1], out, did, g


def words(lines):
    return [c.strip() for x in lines for c in (x[1:].split("|") if x.startswith("|") else [x.lstrip("#").strip()])]


D2 = swap(D1, ("four satellites", "six satellites"), ("eight hours", "four hours"), ("Two operators staff", "Three operators staff"))
D3 = swap(D1, ("ninety days", "one hundred twenty days"))
new, out, did, _g = run(D1, D2, D3)
want = swap(D2, ("ninety days", "one hundred twenty days"))
check("W18: accepted, the copy has both people's edits", answered(out) == words(want), answered(out))
check("... rejected, it is the new draft again", answered(out, False) == words(D3), answered(out, False))
check("... only the words that changed are marked", b">four<" in zipfile.ZipFile(out).read("word/document.xml") and did["put"] == 3 and did["said"] == 0, did)

both = swap(D1, ("four satellites", "eight satellites"), ("eight hours", "nine hours"))
new, out, did, _g = run(D1, swap(D1, ("four satellites", "six satellites"), ("Two operators", "Three operators")), both)
r = remarks(out)
check("a sentence both changed: a comment with both, and no edit", len(r) == 1 and "six satellites" in r[0][1] and "eight satellites" in r[0][1]
      and "Draft 2" in r[0][1] and "Draft 3" in r[0][1] and "satellites" in r[0][0], r)
check("... and its words stay", answered(out) == words(swap(both, ("Two operators", "Three operators"))), answered(out))
check("... the comment is Stationkeeper's, so it can be taken out", SC.count(out) == 1)

add = swap(D1, ("The team keeps a log of every pass.", "The team keeps a log of every pass. The log is kept for two years."), ("eight hours", "four hours"))
add.insert(6, "A second paragraph on tools. They are locked away at night.")
add.insert(7, "A third paragraph on training.")
new, out, did, _g = run(D1, add, D3)
want = swap(add, ("ninety days", "one hundred twenty days"))
check("added sentences and paragraphs come back in their places", answered(out) == words(want), answered(out))
check("... and go again when rejected", answered(out, False) == words(D3), answered(out, False))

front = swap(D1, ("Two operators staff", "Shifts are twelve hours. Two operators staff"), ("eight hours", "four hours"))
new, out, did, _g = run(D1, front, D3)
check("a sentence added first in its paragraph", answered(out) == words(swap(front, ("ninety days", "one hundred twenty days"))), answered(out))

cut = [x for x in swap(D1, (" Each pass is planned a day ahead.", ""), ("eight hours", "four hours")) if not x.startswith("Two operators")]
new, out, did, _g = run(D1, cut, D3)
check("cut words and a whole cut paragraph go again", answered(out) == words(swap(cut, ("ninety days", "one hundred twenty days"))), answered(out))
check("... and stay when rejected", answered(out, False) == words(D3), answered(out, False))

new, out, did, _g = run(D1, swap(D1, ("|Receiver|12", "|Receiver|24")), D3)
check("a table cell's number", answered(out) == words(swap(D3, ("|Receiver|12", "|Receiver|24"))) and answered(out, False) == words(D3), answered(out))
row = list(D1); row.insert(row.index("|Receiver|12") + 1, "|Transmitter|16")
new, out, did, _g = run(D1, row, D3)
r = remarks(out)
check("a lost table row is said in a comment, never built", answered(out) == words(D3) and any("Transmitter" in c for _p, c in r), (answered(out), r))

P = "<w:p>" + '<w:r><w:t xml:space="preserve">The %s layout is in Figure </w:t></w:r>%s<w:r><w:t xml:space="preserve"> and is kept %s.</w:t></w:r></w:p>'
new, out, did, _g = run(D1 + [P % ("rack", ref("2-1"), "current")], D1 + [P % ("cabinet", ref("2-2"), "current")], D3 + [P % ("rack", ref("2-3"), "current")])
got = answered(out)[-1]
check("a sentence with a live reference: the words change, the reference is left alone", got == "The cabinet layout is in Figure 2-3 and is kept current.", got)
xml = zipfile.ZipFile(out).read("word/document.xml").decode()
check("... still live", xml.count('fldCharType="begin"') == 1 and "delInstrText" not in xml)
Q = '<w:p><w:r><w:t xml:space="preserve">The rack layout is kept current.</w:t></w:r></w:p>'
new, out, did, _g = run(D1 + [P % ("rack", ref("2-1"), "current")], D1 + [Q], D3 + [P % ("rack", ref("2-1"), "current")])
check("an edit that would cut a live reference is a comment", answered(out) == words(D3) + ["The rack layout is in Figure 2-1 and is kept current."] and len(remarks(out)) == 1,
      (answered(out), remarks(out)))

RUNS = ('<w:p><w:r><w:rPr><w:b/></w:rPr><w:t xml:space="preserve">Crew </w:t></w:r><w:r><w:t>size</w:t></w:r><w:r><w:t xml:space="preserve"> is '
        'set at </w:t></w:r><w:r><w:rPr><w:i/></w:rPr><w:t>%s</w:t></w:r><w:r><w:t xml:space="preserve"> people for a night shift.</w:t></w:r></w:p>')
new, out, did, _g = run(D1 + [RUNS % "five"], D1 + [RUNS % "seven"], D3 + [RUNS % "five"])
xml = zipfile.ZipFile(out).read("word/document.xml").decode()
check("the words put back look like the words around them", answered(out)[-1] == "Crew size is set at seven people for a night shift."
      and "<w:rPr><w:i/></w:rPr><w:t xml:space=\"preserve\">seven" in xml, xml[-900:])

new, out, did, _g = run(D1, D2, D2)
check("nothing lost: the copy says nothing", did["put"] == did["said"] == 0)

print(f"PUT BACK {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
