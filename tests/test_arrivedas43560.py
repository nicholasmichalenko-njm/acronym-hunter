"""4.356.0 (D58, 4 to 6): the release files arrived as, and the names documents get. The final RFP after a draft one is the
Final RFP, not Amendment 0001; one file with "draft" in its name does not make a draft of the files added with it; a name
keeps the Draft or Copy it starts with. Fictional (Kestrel)."""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["AH_TEST"] = "1"
import docpackages as DP
import docversions as DV

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


def lib_with(*rels):
    lib = DV.Library(os.path.join(tempfile.mkdtemp(), "documents"))
    for i, (name, kind) in enumerate(rels):
        p = os.path.join(tempfile.mkdtemp(), name); open(p, "w").write(name)
        _d, v = lib.add(p, [{"x": name}])
        v.update(part_of=DP.PACKAGES[0], arrived_as=kind, arrived_on=f"2026-12-0{i + 1}")
    return lib


new = lib_with()
say = lambda lib, *names: DP.guess(lib, list(names))[1:]
check("the final RFP after a draft RFP is the Final RFP", say(lib_with(("Draft RFP Section L.docx", "Draft RFP 1")), "Section L.docx", "Attachment J-1 SOW.docx") == ("Final RFP", None),
      say(lib_with(("Draft RFP Section L.docx", "Draft RFP 1")), "Section L.docx"))
check("... and what comes after the final is an amendment", say(lib_with(("a.docx", "Draft RFP 1"), ("b.docx", "Final RFP")), "Section L.docx") == ("Amendment", 1))
check("... a second draft says so", say(lib_with(("a.docx", "Draft RFP 1")), "Draft RFP Section L.docx") == ("Draft RFP", 2))
check("one file with draft in its name does not make the rest a draft", say(new, "Section L.docx", "Section M.docx", "Draft DD 254.pdf") == ("Final RFP", None),
      say(new, "Section L.docx", "Section M.docx", "Draft DD 254.pdf"))
check("... it is one itself", DP.says_release("Draft DD 254.pdf") and say(new, "Draft DD 254.pdf") == ("Draft RFP", 1))
check("... a draft RFP and its attachment are both the draft", say(new, "Draft RFP Section L.docx", "Attachment J-1 SOW.docx") == ("Draft RFP", 1))
check("... and a named draft RFP takes its attachments along", say(new, "Draft RFP 2 cover.pdf", "J-1.docx", "J-2.docx", "J-3.docx") == ("Draft RFP", 2), say(new, "Draft RFP 2 cover.pdf", "J-1.docx", "J-2.docx", "J-3.docx"))
for f, want in (("Draft RFP Section L.docx", "RFP Section L"), ("Copy Editing Guide.docx", "Copy Editing Guide"), ("Draft_SOW_v2.docx", "Draft SOW"),
                ("Copy of Section L.docx", "Section L"), ("Section L - Copy.docx", "Section L"), ("Section L draft.docx", "Section L"), ("Final Acceptance Plan.docx", "Final Acceptance Plan"), ("Copy and edit restricted.pdf", "Copy and edit restricted"),
                ("Effort_RFP_CLM_Amd2 (1).docx", "Effort RFP CLM")):
    check(f"{f} is named {want}", DV.display_name(f) == want, DV.display_name(f))
check("... and still matches the final file", DV.name_similarity("Draft RFP Section L.docx", "RFP Section L.docx") == 1.0)
print(f"{sum(checks)}/{len(checks)}")
sys.exit(0 if all(checks) else 1)
