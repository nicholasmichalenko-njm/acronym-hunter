"""4.203.0 (Nicholas 2026-12-16 9:28 MT: "Also adding a new draft of a doc automatically calls them Ammendments. They
are not Ammendments. They are drafts"): a new version's label in Documents follows what the document is.
  - one of our drafts: Draft 1, Draft 2, Draft 3 ... (never Amendment), whichever way it is filed;
  - the customer's document: Original, Amendment 1 ... as before (an amendment is the customer's);
  - any other document (a reference, a template): Original, Version 2 ...;
  - a draft filed before 4.203.0 reads Draft N on its next load where its label was the one given for it
    (Original, Amendment N); a label someone typed, or the release it arrived as, is kept.
Fictional content only."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
import docversions as DV, docxw, draftoffer as DO, workspace as W

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


tmp = tempfile.mkdtemp()


def f(name, text="kestrel thermal approach"):
    p = os.path.join(tmp, name)
    with open(p, "w", encoding="utf-8") as fh:
        fh.write(text + " " + name)
    return p


S = [{"s": "1", "t": "Approach", "x": "Kestrel keeps the thermal margin."}]
lib = DV.Library(os.path.join(tmp, "documents"))

# the customer's document: as before
c, v = lib.add(f("Kestrel_RFP.docx"), S, doc_name="Kestrel RFP")
_, v2 = lib.add(f("Kestrel_RFP_2.docx"), S, doc_id=c["id"])
check("the customer's document: Original, then Amendment 1", (v["label"], v2["label"]) == ("Original", "Amendment 1"),
      (v["label"], v2["label"]))

# one of our drafts, added straight to the library
d, a = lib.add(f("Thermal_draft.docx"), S, doc_name="Thermal draft", category="ours", draft=True)
d["draft"] = True
_, b = lib.add(f("Thermal_draft_b.docx"), S, doc_id=d["id"])
_, c3 = lib.add(f("Thermal_draft_c.docx"), S, doc_id=d["id"])
check("a draft's versions are Draft 1, Draft 2, Draft 3", [x["label"] for x in d["versions"]] == ["Draft 1", "Draft 2", "Draft 3"],
      [x["label"] for x in d["versions"]])
check("no draft version is called an amendment", not any("Amendment" in x["label"] for x in d["versions"]))

# a reference document of ours: neither an amendment nor a draft
r, r1 = lib.add(f("Old_proposal.docx"), S, doc_name="Old proposal", category="ours")
_, r2 = lib.add(f("Old_proposal_b.docx"), S, doc_id=r["id"])
check("another document: Original, then Version 2", (r1["label"], r2["label"]) == ("Original", "Version 2"),
      (r1["label"], r2["label"]))

# filed the way Drafts and the Acronym Finder file a draft (draftoffer.file_draft, through docintake)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
ws = W.Workspace(os.path.join(tmp, "data"), "Kestrel")
lib2 = DV.Library(ws.p("documents")).load()


def word(name, head):
    x = docxw.Doc(); x.heading(head, 1); x.rich([("kestrel " * 30, None)])
    p = os.path.join(tmp, name); x.save(p)
    return p


got = DO.file_draft(lib2, word("Mgmt draft.docx", "Management Approach"))
dd = got[0]
got2 = DO.file_draft(lib2, word("Mgmt draft v2.docx", "Management Approach Two"), dd["id"])
labels = [x["label"] for x in lib2.doc(dd["id"])["versions"]]
check("a draft filed twice reads Draft 1, Draft 2", got2 and got2[0]["id"] == dd["id"] and labels == ["Draft 1", "Draft 2"], labels)

# a draft filed before 4.203.0: its given labels read as drafts, what someone typed stays
old = DV.Library(os.path.join(tmp, "old")).load()
od, _ = old.add(f("Vol1.docx"), S, doc_name="Volume 1 draft", category="ours")
old.add(f("Vol1b.docx"), S, doc_id=od["id"])
old.add(f("Vol1c.docx"), S, doc_id=od["id"], label="Pink team")
old.add(f("Vol1d.docx"), S, doc_id=od["id"])
od["draft"] = True
od["versions"][1]["label"], od["versions"][3]["label"] = "Amendment 1", "Amendment 3"     # as 4.202.0 named them
cu, _ = old.add(f("RFP.docx"), S, doc_name="RFP")
old.add(f("RFP2.docx"), S, doc_id=cu["id"])
old.save()
again = DV.Library(os.path.join(tmp, "old")).load()
check("an older draft reads Draft 1, Draft 2, its typed name, Draft 4",
      [x["label"] for x in again.doc(od["id"])["versions"]] == ["Draft 1", "Draft 2", "Pink team", "Draft 4"],
      [x["label"] for x in again.doc(od["id"])["versions"]])
check("the customer's amendment is left as it was", [x["label"] for x in again.doc(cu["id"])["versions"]] == ["Original", "Amendment 1"])

n = sum(checks)
print(f"DRAFT LABELS 4203 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
