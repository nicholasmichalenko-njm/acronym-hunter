"""4.149.1 (Nicholas's card of 2026-12-07, "Yes, only those marked drafts"): a Word file moved into an effort from the
Acronym Finder as "One of our drafts" is marked a draft in Documents, and Drafts reads it (with or without a response
structure); a file filed as a Reference is not read. Fictional content only."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
import effort as E, workspace as W, docxw, draftvols as DV, acrcarry as AC, docversions as DVS

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


tmp = tempfile.mkdtemp()
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
ws = W.Workspace(W.data_dir_for(LIST), "Kestrel")


def doc(name, head):
    d = docxw.Doc(); d.heading(head, 1); d.rich([("kestrel " * 30, None)])
    p = os.path.join(tmp, name); d.save(p)
    return p


ours = doc("Thermal draft.docx", "Thermal Approach")
ref = doc("Old proposal.docx", "Past Performance")
check("no drafts before anything is filed", DV.marked(ws) == [])
AC.add_documents({"path": LIST}, [ours], what="ours")
AC.add_documents({"path": LIST}, [ref], what="reference")
lib = DVS.Library(ws.p("documents")).load()
check("both files are in Documents", len(lib.all) == 2, len(lib.all))
check("only the one filed as one of our drafts is marked", sorted(bool(d.get("draft")) for d in lib.all) == [False, True])
got = DV.marked(ws)
check("Drafts finds the marked file, as the effort keeps it", len(got) == 1 and os.path.isfile(got[0])
      and got[0].lower().endswith(".docx"), got)
rows = DV.drafts(ws, None)
check("with no response structure it is a draft row, named by the file", [r["volume"] for r in rows if r["file"]]
      == [os.path.splitext(os.path.basename(got[0]))[0]], rows)
rd = DV.read_all(None, ws)
check("... and it is read by its own headings", rd[0]["rep"] and rd[0]["rep"].get("own")
      and rd[0]["rep"]["sections"][0]["section"] == "Thermal Approach", rd[0]["said"])
AC.add_documents({"path": LIST}, [ours], what="ours")
check("the same file again: still one draft", len(DV.marked(ws)) == 1)
n = sum(checks)
print(f"DRAFT MARKED 41491 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
