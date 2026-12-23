"""4.321.0 (QA-2): the customer's Q&A file is read: a sheet or a table with a question column and an answer column (Excel, Word, PDF,
over several pages), or questions and answers written one after the other. A list inside an answer stays in it; a question with
no answer is counted, not listed; a file with no questions and answers gives none. Fictional (Kestrel, test_samples/qa)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
import app_gui  # noqa: F401  (as the app: PDFium's lock)
import qaread as QR

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


D = os.path.join(os.path.dirname(HERE), "test_samples", "qa")
Q3 = "Should the Integrated Master Schedule be delivered in Microsoft Project format?"
A3 = "Yes. Deliver the native file and a PDF. The following apply: 1. The native file is read only. 2. The PDF is letter size."
for name, n, ref in (("qa_set.xlsx", 6, True), ("qa_table.docx", 21, True), ("qa_table.pdf", 21, True), ("qa_text.docx", 6, False),
                     ("qa_text.pdf", 6, False), ("qa_short.docx", 6, False), ("qa_listed.docx", 6, False), ("qa_listed.pdf", 6, False)):
    rows = [r for r in QR.read(os.path.join(D, name)) if r["answer"]]
    check(f"{name}: every question that has an answer", len(rows) == n, (len(rows), [(r["no"], r["question"][:40], r["answer"][:30]) for r in rows]))
    if len(rows) != n:
        continue
    check(f"{name}: the first", rows[0]["question"] == "Will the Government accept a 25-page Volume II?" and rows[0]["answer"] == "No. Volume II remains at 20 pages.", rows[0])
    check(f"{name}: a list inside an answer stays in it", rows[2]["question"] == Q3 and rows[2]["answer"] == A3, rows[2])
    check(f"{name}: a long answer is whole", rows[5]["answer"].endswith("alternate site annex.") and rows[5]["answer"].count("Offerors may propose") == 3
          and "Amendment 0001 Attachment" not in rows[5]["answer"] and "Page " not in rows[5]["answer"], rows[5])
    check(f"{name}: the number" + (" and where in the RFP" if ref else ""), name.startswith("qa_listed.d") or (rows[4]["no"] == "5" and (not ref or rows[4]["ref"] == "M.2")), rows[4])
rows = QR.read(os.path.join(D, "qa_set.xlsx"))
check("a question with no answer yet is read as one", [r["question"] for r in rows if not r["answer"]] == ["When will the site visit be held?"], rows[-1])
rows = QR.read(os.path.join(D, "qa_table.pdf"))
check("a PDF table over several pages: nothing lost or cut where a page ends", [r["no"] for r in rows] == [str(k) for k in range(1, 22)]
      and all(r["answer"].count("months from award.") == 4 for r in rows[6:]), [(r["no"], r["answer"]) for r in rows[6:] if r["answer"].count("months from award.") != 4])
check("text already read (a scanned file)", [(r["no"], r["question"], r["answer"]) for r in QR.of_text(["Q1: Is it due Monday?", "A1: No.", "It is due Tuesday.", "Q2: Is it", "in color?", "A2: Yes."])]
      == [("1", "Is it due Monday?", "No. It is due Tuesday."), ("2", "Is it in color?", "Yes.")])
check("words with no questions and answers give none", QR.of_text(["1. The offeror shall deliver a plan.", "2. The plan is due monthly.", "A. Scope"]) == [])
tmp = tempfile.mkdtemp()
bad = os.path.join(tmp, "x.pdf"); open(bad, "wb").write(b"not a pdf")
try:
    QR.read(bad); said = ""
except ValueError as e:
    said = str(e)
check("a file that cannot be opened says so", "could not be opened" in said, said)
import docxw
p = os.path.join(tmp, "plain.docx"); d = docxw.Doc(); d.table(["Name", "Value"], [["a", "b"]], [3000, 3000]); d.save(p)
check("a file of another kind gives none", QR.read(p) == [])
import openpyxl
p = os.path.join(tmp, "two.xlsx"); wb = openpyxl.Workbook(); w = wb.active
for r in (["Q&A Number", "Date Received", "Question", "Answer Date", "Answer"], [1, "11/02/2026", "Is a teaming list needed?", "11/09/2026", "No."], [None, None, None, None, "Submit one only if asked."],
          [2, "11/03/2026", "Is color printing allowed in Volume I?", "11/09/2026", "Yes."]):
    w.append(r)
wb.save(p)
rows = QR.read(p)
check("two columns that could be the answer: the one with the words; a row with an answer only goes on with the one above",
      [(r["no"], r["answer"]) for r in rows] == [("1", "No. Submit one only if asked."), ("2", "Yes.")], rows)
print(f"TEST QAREAD 43210 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
