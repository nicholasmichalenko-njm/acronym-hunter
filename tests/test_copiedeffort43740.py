"""4.374.0 (D99) without a screen: an effort copied while the original is still there works in its own files. Its saved
paths go to the copy's own matrix, documents, deliverable files, watched files and unsaved work; the original is only
read. A copy that had been saving into the original (4.373.0 and before) is parted from it with what it last showed. An
effort in its place, one whose matrix is kept elsewhere, and one reached under another name are left alone. Fictional
content (Kestrel)."""
import os, shutil, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
import effort as E, effortrelink as ER, workspace as W

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


tmp = os.path.realpath(tempfile.mkdtemp())
j = os.path.join


def put(p, b=b"x"):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "wb") as f:
        f.write(b)
    return p


def read(p):
    with open(p, "rb") as f:
        return f.read()


def make(place, matrix=None, home=False):
    root = j(tmp, place, "Kestrel"); os.makedirs(root)
    lst = j(root, "Kestrel_Effort_List.xlsx")
    L = E.EffortList(lst, "Kestrel"); L.pending = True; L.save()
    data = W.data_dir_for(lst)
    rfp = put(j(root, "Customer Documents", "Kestrel RFP.pdf")); vol = put(j(root, "Volumes", "Kestrel_Volume_I.docx"))
    mat = put(matrix or j(root, "Kestrel_Compliance_Matrix.xlsx"), b"first")
    W.write_json(j(data, "documents", "index.json"), {"docs": [{"name": "RFP", "versions": [
        {"file": "Kestrel RFP.pdf", "path": rfp, "erel": "Customer Documents/Kestrel RFP.pdf"}]}]})
    W.write_json(j(data, "settings.json"), {"compliance_path": mat})
    W.write_json(j(data, "record.json"), {"deliverables": [{"name": "Volume I", "file": vol}]})
    W.write_json(j(data, "watch.json"), {"seen": {rfp: {"size": 1}}, "folders": [{"path": j(root, "Volumes")}]})
    if home:
        ER.remember(lst)
    return root, lst, data, mat


def copy(root, to):
    new = j(tmp, to, "Kestrel"); shutil.copytree(root, new)
    lst = j(new, "Kestrel_Effort_List.xlsx")
    return new, lst, W.data_dir_for(lst)


matrix_of = lambda data: W.read_json(j(data, "settings.json"))["compliance_path"]
tree = lambda r: {j(d, f): read(j(d, f)) for d, _s, fs in os.walk(r) for f in fs}

# ---- opened from its folder, the original still there (before and after an effort remembers its folder)
for home in (False, True):
    at = "remembered" if home else "not remembered"
    root, lst, data, mat = make(f"A{home}", home=home)
    W.write_json(j(data, "recovery", f"matrix_{W._key(mat)}.json"), {"kind": "matrix", "path": mat, "time": "2030-01-01T00:00:00", "stamp": time.time() + 99, "state": {"a": 1}})
    before = tree(root)
    new, nlst, nd = copy(root, f"A{home} copy")
    got = ER.relink(nlst)
    own = j(new, "Kestrel_Compliance_Matrix.xlsx")
    check(f"a copy's matrix is its own while the original is still there ({at})", matrix_of(nd) == own and got["matrix"] == own, matrix_of(nd))
    check("... its document and its deliverable's file too",
          W.read_json(j(nd, "documents", "index.json"))["docs"][0]["versions"][0]["path"] == j(new, "Customer Documents", "Kestrel RFP.pdf")
          and W.read_json(j(nd, "record.json"))["deliverables"][0]["file"] == j(new, "Volumes", "Kestrel_Volume_I.docx"))
    w = W.read_json(j(nd, "watch.json"))
    check("... and what the watched folders hold", list(w["seen"]) == [j(new, "Customer Documents", "Kestrel RFP.pdf")] and w["folders"][0]["path"] == j(new, "Volumes"), w)
    rec = W.Workspace(nd, "Kestrel").read_recovery("matrix", own)
    check("... and unsaved work copied with it is still found", rec and rec["state"] == {"a": 1} and rec["path"] == own, rec)
    check("... nothing the copy keeps names the original's folder", not any(root.encode() + os.sep.encode() in b for p, b in tree(new).items() if p.endswith(".json")))
    check("... and the original is as it was", tree(root) == before)
    check("opened again, it is at home", ER.came_from(nlst) == "" and ER.settle(nlst) == "" and matrix_of(nd) == own)
    check("... and so is the original", ER.settle(lst) == "" and matrix_of(data) == mat)

# ---- a copy that had been saving into the original until now
root, lst, data, mat = make("B")
new, nlst, nd = copy(root, "B copy"); own = j(new, "Kestrel_Compliance_Matrix.xlsx")
put(mat, b"worked in the copy"); os.utime(mat, (time.time() + 5, time.time() + 5))
kept = []
check("a copy that had been saving into the original is parted from it, and says which", ER.settle(nlst, lambda p: kept.append(read(p))) == root)
check("... it holds what it last showed, its older one was backed up, the original is as it was",
      read(own) == b"worked in the copy" and kept == [b"first"] and read(mat) == b"worked in the copy" and matrix_of(nd) == own, (read(own), kept))
check("... and it is said once", ER.settle(nlst) == "")
root, lst, data, mat = make("C"); new, nlst, nd = copy(root, "C copy")
check("one never worked in is parted without a word", ER.settle(nlst) == "" and matrix_of(nd) == j(new, "Kestrel_Compliance_Matrix.xlsx"))

# ---- a copy with no matrix of its own, a matrix kept outside the effort's folder
root, lst, data, mat = make("D"); new, nlst, nd = copy(root, "D copy"); os.remove(j(new, "Kestrel_Compliance_Matrix.xlsx"))
ER.relink(nlst)
check("a copy made without its matrix gets a copy of it, not the original's", matrix_of(nd) == j(new, "Kestrel_Compliance_Matrix.xlsx") and read(matrix_of(nd)) == b"first")
out = j(tmp, "Shelf", "Kestrel matrix.xlsx")
root, lst, data, mat = make("E", matrix=out, home=True)
check("an effort whose matrix is kept outside its folder keeps it there", ER.settle(lst) == "" and matrix_of(data) == out)
new, nlst, nd = copy(root, "E copy"); ER.relink(nlst)
check("... and a copy of that effort gets its own", matrix_of(nd) == j(new, "Kestrel matrix.xlsx") and matrix_of(data) == out, matrix_of(nd))
root, lst, data, mat = make("F", matrix=j(tmp, "Shelf F", "Kestrel matrix.xlsx"))
ER.relink(lst)
check("opened from its folder, with nothing to say it is a copy, a matrix kept outside stays", matrix_of(data) == mat, matrix_of(data))

# ---- one folder under two names; the lock the opening window holds
root, lst, data, mat = make("G", home=True)
try:
    os.symlink(j(tmp, "G"), j(tmp, "G drive"), target_is_directory=True)
    other = j(tmp, "G drive", "Kestrel", "Kestrel_Effort_List.xlsx")
    check("the same folder reached under another name is not a copy", ER.came_from(other) == "" and ER.settle(other) == "" and matrix_of(data) == mat)
except (OSError, NotImplementedError):
    print("SKIP: this PC does not let a test make a link")
new, nlst, nd = copy(root, "G copy"); ws = W.Workspace(nd, "Kestrel"); ws.acquire_lock(); ER.settle(nlst)
check("the window that opens the copy keeps its hold on it", os.path.isfile(j(nd, "lock.json")))
ws.release_lock()

# ---- a copy inside the original's folder; an effort moved
root, lst, data, mat = make("H", home=True)
shutil.copytree(root, j(tmp, "H tmp")); inner = j(root, "Trial"); shutil.move(j(tmp, "H tmp"), inner)
ilst = j(inner, "Kestrel_Effort_List.xlsx"); ER.relink(ilst)
check("a copy kept inside the original's folder works in its own", matrix_of(W.data_dir_for(ilst)) == j(inner, "Kestrel_Compliance_Matrix.xlsx"))
root, lst, data, mat = make("I", home=True); there = j(tmp, "I moved"); shutil.move(root, there)
mlst = j(there, "Kestrel_Effort_List.xlsx"); ER.settle(mlst)
check("a moved effort follows its folder when it opens", matrix_of(W.data_dir_for(mlst)) == j(there, "Kestrel_Compliance_Matrix.xlsx"))

print(f"COPIED EFFORT 43740 {'OK' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
