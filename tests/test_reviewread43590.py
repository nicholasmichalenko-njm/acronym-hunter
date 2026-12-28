"""4.359.0 (RL-C, open item 275): a reviewed copy read into comments: a PDF's (Acrobat's marks) and a Word file's (tracked
changes and comments). What the draft already had is not the reviewer's. Fictional (Kestrel)."""
import collections, json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
import redlinedoc as RD, reviewplace as PL, reviewread as RR
from _redlinekit import dele, docx, ins, p, r

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


tmp = tempfile.mkdtemp()
S = os.path.join(os.path.dirname(HERE), "test_samples", "comments")
texts = lambda path: [q.text() for q in RD.Doc(path).paras]   # noqa: E731

# ---- a PDF
got = RR.read(os.path.join(S, "C01_prose_commented.pdf"))
print({k: v for k, v in collections.Counter(x["kind"] for x in got["items"]).items()}, len(got["items"]))
for x in got["items"]:
    print("   ", x["kind"], "|", x["words"], "|", x["new"], "|", x["note"], "|", x["author"], x["date"], x["page"], x["near"])
truth = json.load(open(os.path.join(S, "comments_truth.json"), encoding="utf-8"))
check("a PDF's comments are read", got["kind"] == "PDF" and got["items"], got["kind"])
check("each has who, the date and its page", all(x["author"] and x["date"] and x["page"] for x in got["items"]))
check("a cross-out, a replacement, an insert and a note are all there", {x["kind"] for x in got["items"]} == set(RR.KINDS))
T = texts(os.path.join(S, "C01_prose.docx")); F = PL.Finder(T)
gone = [x for x in got["items"] if F.place(x) is None]
check("every one is found in the Word file the PDF was printed from", not gone, [(x["kind"], x["words"], x["before"][-20:]) for x in gone])
bad = [(x["words"], [T[n][s:e] for n, s, e in F.place(x) or []]) for x in got["items"] if x["words"]
       and PL.norm("".join(T[n][s:e] for n, s, e in F.place(x) or [])) != PL.norm(x["words"])]
check("... at its own words", not bad, bad)

# ---- a Word file
note = lambda i, who, text: f'<w:comment w:id="{i}" w:author="{who}" w:date="2026-12-21T09:00:00Z"><w:p>{r(text)}</w:p></w:comment>'   # noqa: E731
ON = lambda i, inner: f'<w:commentRangeStart w:id="{i}"/>{inner}<w:commentRangeEnd w:id="{i}"/><w:r><w:commentReference w:id="{i}"/></w:r>'   # noqa: E731
B, D = "Ben Carter", "Dana Whitlock"
base = [p("Our approach uses a proven bus. We believe this is the lowest risk."), p("Reports are ", dele("monthly", D, 1), ins(r("weekly"), D, 2), "."), p("Spares are held at the launch site.")]
DRAFT = docx(os.path.join(tmp, "Volume I.docx"), "".join(base))
BACK = docx(os.path.join(tmp, "Volume I BC.docx"), "".join([
    p(r("Our approach uses a proven bus. "), ON(10, dele("We believe this is the lowest risk.", B, 11))),
    base[1], p(ON(12, r("Spares")), r(" are "), dele("held", B, 13), ins(r("kept"), B, 14), r(" at the launch site"), ins(r(" in Florida"), B, 15), r("."))]),
    note(10, B, "Unsupported.") + note(12, B, "Which ones?"))
own = RD.Doc(DRAFT).found
got = RR.read(BACK, ours=own)
rows = [(x["kind"], x["words"], x["new"], x["note"]) for x in got["items"]]
check("a Word file's changes and comments, in page order; the draft's own changes are not the reviewer's",
      rows == [("Strike", "We believe this is the lowest risk.", "", "Unsupported."), ("Comment", "Spares", "", "Which ones?"),
               ("Replace", "held", "kept", ""), ("Insert", "", " in Florida", "")], rows)
check("... a comment on exactly the reviewer's own change is that change's note", got["items"][0]["note"] == "Unsupported.")
F = PL.Finder(texts(DRAFT))
check("... each found in our draft", [F.place(x) for x in got["items"]] == [[(0, 32, 67)], [(2, 0, 6)], [(2, 11, 15)], [(2, 34, 34)]], [F.place(x) for x in got["items"]])
check("the copy's own words are kept to compare", got["texts"] == texts(DRAFT), got["texts"])
two = docx(os.path.join(tmp, "two.docx"), p('<w:commentRangeStart w:id="1"/>', r("First one.")) + p(r("Second one."), '<w:commentRangeEnd w:id="1"/><w:r><w:commentReference w:id="1"/></w:r>'), note(1, B, "Swap these"))
one = RR.read(two)["items"]
check("a comment over two paragraphs is one comment", len(one) == 1 and one[0]["words"] == "First one.\nSecond one.", one)

torn = os.path.join(tmp, "damaged copy.pdf")
with open(torn, "wb") as fh:
    fh.write(b"%PDF-1.7\n1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\ncut short")
try:
    RR.read(torn); why = ""
except Exception as e:  # noqa: BLE001
    why = f"{type(e).__name__}: {e}"
check("a damaged PDF is named, with the reason (as Redlining does, 4.354.1)", why.startswith("Unreadable: damaged copy.pdf can't be used"), why)
for name, path, says in (("a file that is neither", os.path.join(tmp, "x.xlsx"), "Word file or a PDF"),):
    try:
        RR.read(path); check(name, False)
    except ValueError as e:
        check(f"{name} is refused in words", says in str(e), e)
check("a PDF or a Word file with no comments gives none", RR.read(DRAFT, ours=own)["items"] == [] and RR.read(os.path.join(S, "C01_prose.pdf"))["items"] == [])
print("TEST_REVIEWREAD43590", "OK" if all(checks) else "FAILED", f"({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
