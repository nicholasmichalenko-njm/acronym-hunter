"""4.377.0 (steps CD-1 to CD-3 of claude/stationkeeper-documents-hub-direction.md, "A solicitation file that is also our
deliverable"; Nicholas 2026-12-30: "lots of files are the effort solicition files at first but they turn into
deliverables. That doesnt change their status as a solicition file, though"). The customer's file stays as received; what
we return is a linked copy that is ours. The rules, without a window. Fictional (Heron)."""
import hashlib, json, os, shutil, stat, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
tmp = tempfile.mkdtemp(); os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import deliverables as DL, delivnext as DN, docfolders as F, docintake as DI, docmove as MV, docreturn as DR, docversions as DV
import docxw, effortfolders as EF, effortlib as EL, effortrec as RR, formats as FM, impact as IM, ourcopy as OC, pdfmini, subsections as SS
import docremove as RM, typemarks as T, watch as WA, workspace as W

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


def docx(path, lines):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    d = docxw.Doc(); [d.para(x) for x in lines]; d.save(path); return path


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest().upper()


def cannot(fn, kind=OC.Cannot):
    try:
        fn()
    except kind as e:
        return str(e)
    return ""


IN = os.path.join(tmp, "in")
FORM = ["Past Performance Form", "The offeror shall enter the name of the contract and the period of performance below.", "Contract name:", "Period of performance:"]


def effort(name):
    path = os.path.join(tmp, "Efforts", name, name + "_Effort_List.xlsx")
    data = W.data_dir_for(path); os.makedirs(data)
    open(path, "wb").close()
    EF.create_all(path)
    return path, EL.attach(DV.Library(os.path.join(data, "documents")).load(), path), RR.Record(data)


def add(lib, src, place, doc_id=None, **kw):
    dest = os.path.join(F.path(lib, place), os.path.basename(src)); os.makedirs(os.path.dirname(dest), exist_ok=True)
    shutil.copy2(src, dest)
    return lib.add(dest, DI.read(dest), doc_id=doc_id, category="customer", role="matrix", dtype="Attachment", **kw)[0]


path, lib, rec = effort("Heron")
CUST = next(iter(F.role_places(lib, ("customer",))))
VOLS = next(iter(F.role_places(lib, ("volumes",))))
f1 = docx(IN + "/Past Performance Form.docx", FORM)
os.chmod(f1, stat.S_IREAD)                                     # as it comes out of some archives
form = add(lib, f1, CUST)
v1 = form["versions"][0]; cpath = lib.path_of(v1); was = sha(cpath)

# ---- the copy
check("a Customer Doc can have a copy of ours; nothing is returned yet", OC.can(lib, form) and OC.choice(lib, form) == "" and OC.copy_of(lib, form["id"]) is None)
ours = OC.make(lib, form["id"], "fill")
opath = lib.path_of(ours["versions"][-1])
check("Fill It In makes a document of ours, linked to the customer's file and its version", ours["category"] == "ours" and T.of(lib, ours) == ["fill"]
      and OC.link(ours)["doc"] == form["id"] and OC.link(ours)["version"] == v1["id"], ours)
check("... named for it, with the customer's file name", ours["name"] == "Ours: " + form["name"] and os.path.basename(opath) == "Past Performance Form.docx", (ours["name"], opath))
check("... in 01_Proposal, as no folder gives its type", F.place_of(lib, ours) == VOLS, F.place_of(lib, ours))
check("the customer's file is still a Customer Doc and nothing else", T.of(lib, form) == ["customer"] and OC.choice(lib, form) == "fill" and OC.copy_of(lib, form["id"]) is ours)
check("a read-only file from the customer gives a copy that can be written", os.stat(opath).st_mode & stat.S_IWRITE)
check("it is the same as received", OC.state(lib, ours) == "same" and OC.line(lib, ours)[0] == "Same as Received", OC.line(lib, ours))
check("picking the choice again makes no second copy", OC.make(lib, form["id"], "fill") is ours and len(lib.all) == 2)
docx(opath, FORM + ["Contract name: Kestrel relay"])
check("filled in, it is In Work, and says what it was made from", OC.state(lib, ours) == "work" and OC.line(lib, ours)[0] == "In Work, made from the first issue", OC.line(lib, ours))
check("the customer's file is byte for byte as received", sha(cpath) == was == v1["sha256"])

# ---- names and folders
g = docx(IN + "/Rates.docx", ["Rates template", "The offeror shall fill in each labor category."])
rates = add(lib, g, CUST)
o2 = OC.make(lib, rates["id"], "submit", place=CUST)
check("in the customer's folder the copy says (Ours) at its end", os.path.basename(lib.path_of(o2["versions"][0])) == "Rates (Ours).docx" and T.of(lib, o2) == ["submit"])
h = docx(IN + "/Volume Template.docx", ["Volume template", "Write the approach here."])
tpl = add(lib, h, CUST)
other = docx(os.path.join(F.path(lib, VOLS), "Volume Template.docx"), ["Something else that is here already"]); osha = sha(other)
o3 = OC.make(lib, tpl["id"], "draft", volume="Volume I")
check("a file of that name already in the folder is left alone", sha(other) == osha and os.path.basename(lib.path_of(o3["versions"][0])) == "Volume Template (Ours).docx")
check("Write from It makes a Deliverable Draft of its volume", T.of(lib, o3) == ["draft"] and o3["volume"] == "Volume I" and o3["versions"][0]["label"] == "Draft 1", o3)
check("Redline It makes no copy", OC.make(lib, add(lib, docx(IN + "/Terms.docx", ["Terms and conditions of the subcontract"]), CUST)["id"], "redline") is None and len(lib.all) == 7)
terms = lib.doc_of_file("Terms.docx")
check("... and marks the customer's file to redline", T.of(lib, terms) == ["customer", "redline"] and OC.choice(lib, terms) == "redline")
pdf = os.path.join(IN, "Cert.pdf"); pdfmini.write(pdf, [["Certification", "Sign below."]], size=9)
cert = add(lib, pdf, CUST)
check("Write from It needs a Word file or a deck", "Word file" in cannot(lambda: OC.make(lib, cert["id"], "draft", volume="Volume I")) and OC.copy_of(lib, cert["id"]) is None)
o4 = OC.make(lib, cert["id"], "fill")
check("a PDF is copied as a PDF", lib.path_of(o4["versions"][0]).endswith("Cert.pdf"))
T.set_folder_type(lib, VOLS + "/Forms", "fill"); os.makedirs(F.path(lib, VOLS + "/Forms"), exist_ok=True)
check("a folder that gives the type is where the next one starts", OC.default_place(lib, "fill") == VOLS + "/Forms" and OC.default_place(lib, "submit") == VOLS, OC.default_place(lib, "fill"))
n = len(lib.all)
os.rename(cpath, cpath + ".away"); gone = add(lib, docx(IN + "/Gone.docx", ["Gone form"]), CUST); os.remove(lib.path_of(gone["versions"][0]))
check("the customer's file is not here: said, and nothing half made", "not on this PC" in cannot(lambda: OC.make(lib, gone["id"], "fill")) and len(lib.all) == n + 1)
os.rename(cpath + ".away", cpath)

# ---- the same bytes twice: the customer's file is never taken for ours, nor ours for it
blank = v1["sha256"]
check("looking a file up by its bytes finds the customer's", lib.find_sha(blank)[0] is form and lib.find_text(v1["text_sha"])[0] is form)
kept = lib.all.index(form); lib.all.remove(form)
e = DI.plan(lib, [f1])[0]
check("the customer's file deleted and added again is a new file, not Already Here", not e.get("dup") and e["choice"] == "new", e.get("dup"))
check("our copy says its source was deleted", "was deleted" in OC.line(lib, ours)[0] and OC.source(lib, ours) is None, OC.line(lib, ours))
lib.all.insert(kept, form)
check("put back, the two are linked again", OC.source(lib, ours) is form and "deleted" not in OC.line(lib, ours)[0])
done = docx(IN + "/Past Performance Form completed.docx", FORM + ["Contract name: Osprey ground station, five years of service. The contractor shall list each site."])
c = [d["id"] for d, _s, _h in DI.plan(lib, [done])[0]["cands"]]
check("a completed form from outside looks like ours first", c.index(ours["id"]) < c.index(form["id"]), c)

# ---- the deliverable holds both
t = OC.tile(rec, lib, ours)
check("the deliverable holds the customer's file and ours", t["doc_id"] == form["id"] and t["our_doc"] == ours["id"] and DN.kind_key(t) == "form" and t["name"] == form["name"], t)
nx = DN.next_of(t, lib)
check("Open the Form opens ours, and it is In Work", nx["action"] == "form" and nx["path"] == opath and nx["state"] == "In Work", nx)
n = len(DL.items(rec))
check("looking at the list again makes no other deliverable and marks no file", DR.sync(rec, lib)[1] == 0 and T.of(lib, form) == ["customer"]
      and [x for x in DL.items(rec) if ours["id"] in (x.get("doc_id"), x.get("our_doc"))] == [t], DL.items(rec))
t2 = OC.tile(rec, lib, o2)
nx = DN.next_of(t2, lib)
check("an untouched copy is the Same as Received, never File is here", nx["state"] == "Same as Received" and "File is here" not in nx["file_line"] and DN.kind_key(t2) == "file", nx)
check("Write from It goes on the deliverable of its volume, and makes none", OC.tile(rec, lib, o3) is None)
w = DL.get(rec, DL.add(rec, "Volume I Technical", kind="Volume"))
check("... which then holds both files", OC.tile(rec, lib, o3) is w and w["doc_id"] == tpl["id"] and w["our_doc"] == o3["id"] and DR.sync(rec, lib)[1] == 0 and T.of(lib, tpl) == ["customer"], w)
wanted = DL.add(rec, "Certification", kind="Form")
c2 = add(lib, docx(IN + "/Certification.docx", ["Certification of size", "The offeror shall state its size."]), CUST)
DN.attach(rec, lib, wanted, c2["id"])
o5 = OC.copy_of(lib, c2["id"])
check("a Customer Doc attached to a form on Deliverables gets our copy too", o5 is not None and DL.get(rec, wanted)["our_doc"] == o5["id"] and DL.get(rec, wanted)["doc_id"] == c2["id"] and T.of(lib, c2) == ["customer"])

# ---- changed, and back to No
OC.make(lib, rates["id"], "fill")
check("another choice changes our copy's type, and keeps the file", OC.copy_of(lib, rates["id"]) is o2 and T.of(lib, o2) == ["fill"] and OC.tile(rec, lib, o2) is t2 and DN.kind_key(t2) == "form", (T.of(lib, o2), t2))
OC.let_go(rec, lib, o2)
check("back to No, keeping our copy: a document of ours with no link", OC.choice(lib, rates) == "" and lib.doc(o2["id"]) is o2 and not OC.link(o2) and t2["our_doc"] == o2["id"] and not t2.get("doc_id"))
check("... and its deliverable still opens it", DN.next_of(t2, lib)["path"] == lib.path_of(o2["versions"][-1]) and DR.sync(rec, lib) == (0, 0), DN.next_of(t2, lib))

# ---- an older effort: one file marked both ways
old = add(lib, docx(IN + "/Resume Form.docx", ["Resume form", "Name:", "Years:"]), CUST); lib.set_returns(old["id"], ["fill"])
ot, _m = DR.ensure_tile(rec, lib, old, "fill")
check("a file marked both ways before is left as it is, and offered a copy", OC.both(lib, old) and OC.copy_of(lib, old["id"]) is None and DN.next_of(ot, lib)["action"] == "copy", DN.next_of(ot, lib))
p = lib.path_of(old["versions"][0]); docx(p, ["Resume form", "Name: A. Example", "Years: 12"]); filled = sha(p)
check("filled in already: the blank is gone, and it says so", "blank" in cannot(lambda: OC.make(lib, old["id"], "fill"), OC.Changed))
check("... another file is not taken for the blank", cannot(lambda: OC.make(lib, old["id"], "fill", blank=f1)) != "" and sha(p) == filled)
o6 = OC.make(lib, old["id"], "fill", blank=IN + "/Resume Form.docx")
check("the blank added again: what was filled in is ours, and the customer's is as received", sha(lib.path_of(o6["versions"][0])) == filled and sha(p) == old["versions"][0]["sha256"]
      and OC.state(lib, o6) == "work" and T.of(lib, old) == ["customer"] and not OC.both(lib, old))
check("... on the deliverable it had", OC.tile(rec, lib, o6) is ot and ot["our_doc"] == o6["id"])

# ---- CD-3: the customer's newer version
f2 = docx(IN + "/v2/Past Performance Form.docx", FORM + ["The offeror shall state the contract value."])
ohash = sha(opath)
d2 = os.path.join(F.path(lib, CUST), "Past Performance Form Amd 1.docx"); shutil.copy2(f2, d2)
v2 = lib.add(d2, DI.read(d2), doc_id=form["id"])[1]
check("a newer form: our copy says so, and nothing in it changed", OC.line(lib, ours) == ("Made from the first issue; Amendment 1 is newer", "warn") and sha(opath) == ohash, OC.line(lib, ours))
st = DL.state(t, (), lib, (), rec)
check("... and so does the deliverable", any("Amendment 1" in x and "our copy" in x for x in st["changed"]) and st["form"]["newer"], st["changed"])
why = [x["why"] for x in IM.deliverables(rec, (), lib, form, v2)[0]]
check("... and the impact list", any("our copy" in x for w_ in why for x in w_), why)
s = SS._one(t, lib, "", [], "")
check("Submission Check reads our copy, and says a newer one came", "newer" in str(s) and "Past Performance Form.docx" in str(s), s)
fv = OC.fresh(lib, ours)
check("a fresh copy is a new version of ours, from the newest; the one filled in stays", len(ours["versions"]) == 2 and fv is ours["versions"][-1] and sha(opath) == ohash
      and sha(lib.path_of(fv)) == v2["sha256"] and OC.newer(lib, ours) is None and OC.line(lib, ours)[0] == "Same as Received", OC.line(lib, ours))
OC.tile(rec, lib, ours)
check("... and the deliverable follows", not DL.state(t, (), lib, (), rec)["changed"] and DN.next_of(t, lib)["state"] == "Same as Received")
check("Submission Check: as it arrived, nothing filled in", "nothing is filled in" in str(SS._one(t, lib, "", [], "")), SS._one(t, lib, "", [], ""))

# ---- the folder check
lib.save()
data = lib.data_dir; cdir = F.path(lib, CUST); root = lib.effort_root
WA.check(lib, data, cdir, effort_root=root)
docx(lib.path_of(fv), FORM + ["Contract value: 12"])
got = WA.check(lib, data, cdir, effort_root=root)
check("our copy filled in is not offered as a changed file", not [1 for _p, d, _v in got["changed"] if d["id"] == ours["id"]], got["changed"])
o4p = lib.path_of(o4["versions"][0]); cp = lib.path_of(cert["versions"][0]); os.makedirs(cdir + "/sub"); os.makedirs(os.path.dirname(o4p) + "/zz")
os.rename(o4p, os.path.dirname(o4p) + "/zz/Cert.pdf"); os.rename(cp, cdir + "/sub/Cert.pdf")
mv = {d["id"]: p for p, d, _v, _w in WA.check(lib, data, cdir, effort_root=root)["moved"]}
check("both files moved in Explorer: each document follows its own", os.path.join("sub", "Cert.pdf") in mv.get(cert["id"], "") and os.path.join("zz", "Cert.pdf") in mv.get(o4["id"], ""), mv)

# ---- saved, read, moved
lib.save()
saved = json.load(open(lib.index_path, encoding="utf-8"))
check("the documents file is format 5", saved["v"] == 5 == DV.INDEX_FORMAT == FM.number("effort documents"))
saved["v"] = 4; [x.pop("made_from", None) for x in saved["docs"]]
json.dump(saved, open(lib.index_path, "w", encoding="utf-8"))
check("a format 4 file opens as it was", len(DV.Library(lib.folder).load().all) == len(lib.all))
lib.save()
path2, lib2, rec2 = effort("Osprey")
reg = {"Heron": {"path": path}, "Osprey": {"path": path2}}
x = OC.make(lib, c2["id"], "fill")
check("either one is moved with the other", OC.together(lib, [c2["id"]]) == [c2["id"], x["id"]] == OC.together(lib, [x["id"]]))
ends = {}
for i in OC.together(lib, [x["id"]]):
    tdoc, ids, *_r = MV._documents(lib, lib2, lib.doc(i), reg["Osprey"])
    ends[i] = (tdoc["id"], ids)
OC.moved(lib2, ends)
lib2 = EL.attach(DV.Library(lib2.folder).load(), path2)
a, b = lib2.doc(ends[c2["id"]][0]), lib2.doc(ends[x["id"]][0])
check("in the other effort they are two documents, two files, linked again", a["id"] != b["id"] and lib2.path_of(a["versions"][0]) != lib2.path_of(b["versions"][0])
      and OC.source(lib2, b) is a and OC.link(b)["version"] == a["versions"][0]["id"], (a, b))
check("a program has no Customer Docs, so no copies", not OC.can(type("L", (), {"folder": os.path.join(tmp, "x")})(), {"versions": []}))
# ---- the code review of 4.377.0
import quickcarry as QC, newestdraft as ND, editednext as EN
p3, l3, r3 = effort("Tern")
qf = docx(IN + "/tern/Size Form.docx", ["Size form", "The offeror shall state its size."]); qd = add(l3, qf, CUST); qo = OC.make(l3, qd["id"], "fill"); l3.save()
t3 = OC.tile(r3, l3, qo)
l3.set_returns(qo["id"], []); DR.sync(r3, l3)
check("a deliverable put back with Undo gives our copy its type again, and the customer's file none", T.of(l3, qo) == ["fill"] and T.of(l3, qd) == ["customer"], (T.of(l3, qo), T.of(l3, qd)))
p4, l4, r4 = effort("Plover")
import effortmerge as EMG
EMG.merge_documents({"data": W.data_dir_for(p3), "name": "Tern"}, {"path": p4})
l4 = EL.attach(DV.Library(l4.folder).load(), p4); a4 = next(d for d in l4.all if d["name"] == "Size Form"); b4 = OC.copy_of(l4, a4["id"])
check("efforts put together: two documents, linked", len(l4.all) == 2 and b4 is not None and b4["id"] != a4["id"], [d["name"] for d in l4.all])
mk = next(n for n in dir(QC) if n != "doc_maps" and callable(getattr(QC, n)) and "How a document goes back" in (getattr(QC, n).__doc__ or ""))
l4.set_returns(b4["id"], [])
getattr(QC, mk)(W.data_dir_for(p3), W.data_dir_for(p4)); l4 = DV.Library(l4.folder).load()
check("a mark carried over goes to our copy, never to the customer's file", l4.returns_of(l4.doc(b4["id"])) == ["fill"] and l4.returns_of(l4.doc(a4["id"])) == [], [(d["name"], d.get("returns")) for d in l4.all])
_f, idm, _p = QC.doc_maps(W.data_dir_for(p3), W.data_dir_for(p4))[:3]
check("... and each document's work to its own", b4["id"] in idm.values() and a4["id"] in idm.values() and idm.get(qo["id"]) == b4["id"], idm)
tp = add(l3, docx(IN + "/tern/Volume.docx", ["Volume", "The offeror shall write here."]), CUST); td = OC.make(l3, tp["id"], "draft", volume="Volume I")
check("an untouched draft is found as ours by its bytes when ours is asked for", l3.find_sha(tp["versions"][0]["sha256"], ours=True)[0] is td and l3.find_sha(tp["versions"][0]["sha256"])[0] is tp
      and ND._held(l3, l3.path_of(td["versions"][0]))[0] is td)
# a blank that cannot be put back leaves nothing behind
bl = docx(IN + "/tern/Bio.docx", ["Bio form", "The offeror shall name the manager."]); bd = add(l3, bl, CUST); bp = l3.path_of(bd["versions"][0]); docx(bp, ["Bio form", "The offeror shall name the manager.", "Lee"])
files = sorted(os.listdir(F.path(l3, VOLS))); _cf = shutil.copyfile
_rp = os.replace
def _held_open(a, b, **k):
    if os.path.abspath(b) == os.path.abspath(bp):
        raise PermissionError(13, "in use")
    return _rp(a, b, **k)
os.replace = _held_open
said = cannot(lambda: OC.make(l3, bd["id"], "fill", blank=bl)); os.replace = _rp
check("the customer's file open in Word: said, and no copy is left in the folder", "Close it" in said and sorted(os.listdir(F.path(l3, VOLS))) == files and OC.copy_of(l3, bd["id"]) is None, (said, os.listdir(F.path(l3, VOLS))))
# the disk fills while the blank is written back: what was filled in is still there, whole
was_ = open(bp, "rb").read(); beside_ = sorted(os.listdir(os.path.dirname(bp)))
def _full(a, b, **k):
    if os.path.abspath(a) == os.path.abspath(bl):
        open(b, "wb").write(b"half")
        raise OSError(28, "No space left on device")
    return _cf(a, b, **k)
shutil.copyfile = _full
said = cannot(lambda: OC.make(l3, bd["id"], "fill", blank=bl)); shutil.copyfile = _cf
check("the disk fills while the blank goes back: the filled-in file is as it was, and nothing half-written is left", said and open(bp, "rb").read() == was_
      and sorted(os.listdir(os.path.dirname(bp))) == beside_ and sorted(os.listdir(F.path(l3, VOLS))) == files, (said, os.listdir(os.path.dirname(bp))))
import tempfile
_oo, _mk, asked = os.open, tempfile.mkstemp, []


def _refused(p, *a_, **k_):                                       # Windows: a folder that takes no new files
    if os.path.dirname(os.path.abspath(str(p))) == os.path.dirname(os.path.abspath(bp)):
        raise PermissionError(13, "Permission denied", str(p))
    return _oo(p, *a_, **k_)


def _long(*a_, **k_):                                             # there mkstemp tries two billion names, and the window stops
    asked.append(k_.get("dir")); raise PermissionError(13, "Permission denied")


os.open, tempfile.mkstemp = _refused, _long
try:
    said = cannot(lambda: OC.make(l3, bd["id"], "fill", blank=bl))
finally:
    os.open, tempfile.mkstemp = _oo, _mk
check("the customer's folder takes no new files: it is said at once, and the filled-in file is as it was", said and not asked
      and open(bp, "rb").read() == was_ and sorted(os.listdir(os.path.dirname(bp))) == beside_ and sorted(os.listdir(F.path(l3, VOLS))) == files, (said, asked))
own_ = bp + ".part"; open(own_, "w").write("a file of the customer's own")
ob_ = OC.make(l3, bd["id"], "fill", blank=bl)
check("then it works: the blank is back whole, ours has what was filled in, and a file beside it named .part is not touched", open(bp, "rb").read() == open(bl, "rb").read()
      and open(l3.path_of(ob_["versions"][-1]), "rb").read() == was_ and os.path.isfile(own_) and open(own_).read() == "a file of the customer's own"
      and sorted(os.listdir(os.path.dirname(bp))) == sorted(beside_ + [os.path.basename(own_)]), os.listdir(os.path.dirname(bp)))
files = sorted(os.listdir(F.path(l3, VOLS)))
def _full2(a, b, **k):
    open(b, "wb").write(b"half"); raise OSError(28, "No space left on device")
nb = add(l3, docx(IN + "/tern/Tax.docx", ["Tax form", "The offeror shall state its number."]), CUST)
shutil.copyfile = _full2; said = cannot(lambda: OC.make(l3, nb["id"], "fill")); shutil.copyfile = _cf
check("... and while our copy is made: no half copy is left", "could not be copied" in said and sorted(os.listdir(F.path(l3, VOLS))) == files, (said, os.listdir(F.path(l3, VOLS))))
# a deliverable takes off, and gives back, only its own mark
l3.set_returns(qo["id"], ["fill", "submit"])
DR.unmark(l3, {"kind": "Attachment", "our_doc": qo["id"]})
check("a File We Submit deleted leaves the document's other mark", l3.returns_of(qo) == ["fill"], l3.returns_of(qo))
l3.set_returns(qo["id"], ["fill", "submit"]); DR.unmark(l3, {"kind": "Customer file", "returns": "fill", "our_doc": qo["id"], "doc_id": qd["id"]})
check("... and a form deleted leaves File to Submit", l3.returns_of(qo) == ["submit"], l3.returns_of(qo))
DR.sync(r3, l3)
check("what our copy says of itself is never overwritten by its deliverable", l3.returns_of(qo) == ["submit"], l3.returns_of(qo))
l3.set_returns(qo["id"], ["fill"])
_s = DV.sha256; DV.sha256 = lambda p: (_ for _ in ()).throw(PermissionError(13, "in use"))
said = cannot(lambda: OC.make(l3, nb["id"], "fill")); DV.sha256 = _s
check("a file that cannot be read is said", "could not be read" in said, said)
n = sum(checks)
print(f"OUR COPY {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
