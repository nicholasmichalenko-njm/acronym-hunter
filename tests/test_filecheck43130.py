"""4.313.0 (UF-2, G9): filecheck names why a file cannot be read: empty, locked, damaged, or another kind under a wrong
ending. A file that opens is never named. Fictional content, made here."""
import os, shutil, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import compliance_read as CR, docintake as DI, docversions as DV, docxw, filecheck as FC, pdfmini

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


def put(name, data):
    p = os.path.join(tmp, name)
    with open(p, "wb") as f:
        f.write(data)
    return p


def bytes_of(p):
    with open(p, "rb") as f:
        return f.read()


good = os.path.join(tmp, "Kestrel SOW.docx"); d = docxw.Doc(); d.para("The Offeror shall describe its approach."); d.save(good)
pdf = os.path.join(tmp, "Kestrel Section M.pdf"); pdfmini.write(pdf, [["Factor 1 Technical"]], size=9)
check("a Word file and a PDF that open are not named", FC.why(good) == "" and FC.why(pdf) == "", (FC.why(good), FC.why(pdf)))
check("an empty file", FC.why(put("e.docx", b"")) == FC.EMPTY and FC.why(put("e.pdf", b"")) == FC.EMPTY and FC.why(put("e.txt", b"")) == FC.EMPTY)
data = bytes_of(good)
cut = put("cut.docx", data[:len(data) // 2])
check("a Word file cut short", FC.why(cut) == FC.DAMAGED, FC.why(cut))
check("a PDF that is not one", FC.why(put("noise.pdf", bytes(range(255, 0, -1)) * 20)) == FC.DAMAGED)
lock = put("locked.docx", b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\0" * 1500 + "EncryptedPackage".encode("utf-16-le") + b"\0" * 400)
check("a locked Word file asks for its password", FC.why(lock) == FC.LOCKED, FC.why(lock))
old = put("old.docx", b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\0" * 1500)
check("an old Word file under a new ending", ".doc" in FC.why(old) and "password" not in FC.why(old), FC.why(old))
a = os.path.join(tmp, "a.docx"); shutil.copy(pdf, a); b = os.path.join(tmp, "b.pdf"); shutil.copy(good, b)
check("the wrong ending is named with the right one", FC.why(a).endswith(".pdf") and FC.why(b).endswith(".docx"), (FC.why(a), FC.why(b)))
check("a kind it does not look at is not named", FC.why(put("list.csv", b"Term;Def")) == "")
check("a file that is gone", "not there" in FC.why(os.path.join(tmp, "gone.docx")))
check("no code name is ever said", not any(x in FC.unread(p, ValueError("x")) for p in (good, cut, lock) for x in ("Error", "BadZip", "Pdfium")))
lib = DV.Library(os.path.join(tmp, "lib"))
plan = DI.plan(lib, [good, cut])
check("the plan carries it to the add window", [e["cannot"] for e in plan] == ["", FC.DAMAGED], [e["cannot"] for e in plan])
check("Shred's failed read says it too", CR.ReadFailed("cut.docx", ValueError("x"), cut).why == FC.DAMAGED)

print(f"FILE CHECK 43130 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
