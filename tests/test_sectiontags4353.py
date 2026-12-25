"""4.353.0, HT-2 (open item 274): Make the Setup tags every heading with a hidden bookmark that holds the outline heading's own
ID, and remembers its words; Submission Check finds a section by its tag first, then by its words as before. Fictional files."""
import os, re, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
os.environ["SK_DATA_DIR"] = tempfile.mkdtemp()
import compliance as C, leftovers as LO, outlinelive as OL, sectiontags as ST, setupdoc as SD, setupread as SR, setupstrip as SS
import subsections as SUB

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


tmp = tempfile.mkdtemp()


def matrix(text):
    M = C.Matrix(os.path.join(tmp, "Kestrel_Matrix.xlsx"), "Kestrel")
    M.outline = C.parse_outline(text)
    return M


def rewrite(src, name, change):
    """A copy of a Word file with its text changed as an author would."""
    out = os.path.join(tmp, name)
    with zipfile.ZipFile(src) as z, zipfile.ZipFile(out, "w") as o:
        for i in z.infolist():
            b = z.read(i.filename)
            o.writestr(i, change(b.decode("utf-8")).encode("utf-8") if i.filename == "word/document.xml" else b)
    return out


def part(path, name):
    with zipfile.ZipFile(path) as z:
        return z.read(name).decode("utf-8") if name in z.namelist() else ""


def heading(text, tag=""):
    a, b = (f'<w:bookmarkStart w:id="900" w:name="{tag}"/>', '<w:bookmarkEnd w:id="900"/>') if tag else ("", "")
    return f'<w:p><w:pPr><w:pStyle w:val="Heading2"/></w:pPr>{a}<w:r><w:t>{text}</w:t></w:r>{b}</w:p>'


def before(xml, words, new):
    """new put in front of the paragraph that holds words."""
    at = xml.rindex("<w:p>", 0, xml.index(words))
    return xml[:at] + new + xml[at:]


def say(path, M, n=1):
    return SUB.outline_lines({"name": "Volume I Technical", "docx": path}, {"matrix": M, "n_volumes": n})[0]


M = matrix("Volume I Technical\n1 Technical Approach\n1.1 Thermal Design\n2 Management\n2.1 Risk Management\n2.2 Staffing")
out = os.path.join(tmp, "out"); os.makedirs(out)
made = SD.export(M, out)[0]
ids = {C.outline_label(o): o["oid"] for o in M.outline}
risk = ids["2.1 Risk Management"]
xml = part(made, "word/document.xml")

# ---- Make the Setup
names = re.findall(r'<w:bookmarkStart[^>]*w:name="([^"]*)"', xml)
check("every heading has one tag with its own ID", sorted(names) == sorted("_SK" + i for i in ids.values()), names)
check("the tag never holds the heading's words", not any("risk" in n.lower() for n in names))
nums = re.findall(r'<w:bookmarkStart[^>]*w:id="(\d+)"', xml)
check("each tag has a number of its own, and ends", len(set(nums)) == len(names) and sorted(nums) == sorted(re.findall(r'<w:bookmarkEnd w:id="(\d+)"', xml)), nums)
check("the tag covers the heading's paragraph mark too, so typing over the words leaves it (tried in Word 2026-12-25)",
      all(re.search(r'w:name="_SK' + i + r'"/>(?:(?!</w:p>).)*</w:p><w:bookmarkEnd ', xml, re.S) for i in ids.values()))
check("the words are remembered", ST.kept(made).get(risk) == "Risk Management" and len(ST.kept(made)) == len(ids), ST.kept(made))
check("the settings part is one Word finds", "/word/settings.xml" in part(made, "[Content_Types].xml") and "settings.xml" in part(made, "word/_rels/document.xml.rels"))
check("the outline is saved with IDs it did not have before", M.pending)
got = [p["tag"] for p in SR.paragraphs(made)[0] if p["text"] == "2.1 Risk Management"]
check("a heading's tag is read back", got == [risk], got)
check("as made: a pass", say(made, M)["status"] == SUB.PASS, say(made, M))

# ---- reworded, with a section added before it
worse = rewrite(made, "reworded.docx", lambda x: before(x.replace("2.1 Risk Management", "2.2 How We Retire Surprises"), "2.2 How We", heading("2.1 Overview")))
ln = say(worse, M)
check("the check names the right heading", "Renamed: 2.1 Risk Management reads \u201c2.2 How We Retire Surprises\u201d" in ln["detail"], ln["detail"])
check("the added section is said as added", "Not in our outline: 2.1 Overview" in ln["detail"] and "Not in the volume" not in ln["detail"], ln["detail"])
renum = rewrite(made, "renumbered.docx", lambda x: x.replace("2.1 Risk Management", "2.4 Risk Management"))
check("a new number alone is not a rename", say(renum, M)["status"] == SUB.PASS, say(renum, M)["detail"])

# ---- a tag that is not ours to use
other = rewrite(made, "other.docx", lambda x: before(x, "2.2 Staffing", heading("Heritage", "_SKHffffffff")))
check("a tag from another effort is ignored: not in our outline", "Not in our outline: Heritage" in say(other, M)["detail"], say(other, M)["detail"])
split = rewrite(made, "split.docx", lambda x: before(x, "2.2 Staffing", heading("Risk Management")))
check("a split section: the second heading is not in our outline", say(split, M)["detail"] == "Not in our outline: Risk Management.", say(split, M)["detail"])
swap = rewrite(made, "taken.docx", lambda x: before(x.replace("2.1 Risk Management", "Surprises"), "Surprises", heading("Risk Management")))
check("the tag wins over the same words somewhere else", "reads \u201cSurprises\u201d" in say(swap, M)["detail"], say(swap, M)["detail"])

# ---- no tag: by words, as before
bare = rewrite(made, "bare.docx", lambda x: re.sub(r"<w:bookmark(?:Start|End)[^>]*/>", "", x))
check("a file with no tags is matched by its words", say(bare, M)["status"] == SUB.PASS)

# ---- where the tag starts and ends
empty = rewrite(made, "above.docx", lambda x: x.replace(f'<w:bookmarkStart w:id="{nums[names.index("_SK" + risk)]}" w:name="_SK{risk}"/>', "").replace(
    '<w:p><w:pPr><w:pStyle w:val="Heading2"/></w:pPr><w:r><w:t xml:space="preserve">2.1 Risk', f'<w:p><w:bookmarkStart w:id="{nums[names.index("_SK" + risk)]}" w:name="_SK{risk}"/></w:p>'
    '<w:p><w:pPr><w:pStyle w:val="Heading2"/></w:pPr><w:r><w:t xml:space="preserve">2.1 Risk'))
got = [p["text"] for p in SR.paragraphs(empty)[0] if p["tag"] == risk]
check("a tag that starts on an empty line above is the heading's", got == ["2.1 Risk Management"], got)


def covering(name, inside):
    """The volume as made, with risk's tag around these paragraphs."""
    def change(x):
        x = re.sub(r"<w:bookmark(?:Start|End)[^>]*/>", "", x)
        at = x.rindex("<w:p>", 0, x.index("2.1 Risk Management")); end = x.index("</w:p>", at) + 6
        return x[:at] + f'<w:bookmarkStart w:id="900" w:name="_SK{risk}"/>' + inside(x[at:end]) + x[end:].replace("<w:p>", '<w:p><w:bookmarkEnd w:id="900"/>', 1)
    p = rewrite(made, name, change)
    return p, [q["text"] for q in SR.paragraphs(p)[0] if q["tag"] == risk]


front, got = covering("front.docx", lambda p: heading("Overview") + p)
check("Enter at a heading's start, and a new heading typed there: the tag is still the old one's", got == ["2.1 Risk Management"], got)
check("... and the new one is the one we don't have", say(front, M)["detail"] == "Not in our outline: Overview.", say(front, M)["detail"])
both, got = covering("both.docx", lambda p: heading("Management Overview") + heading("How We Retire Surprises"))
ln = say(both, M)
check("neither has the words: the tag is on neither, because it could be the wrong one", got == [], got)
check("... the check says it is not sure, and names both", ln["detail"] == "Not sure which heading is ours: 2.1 Risk Management is \u201cManagement Overview\u201d or \u201cHow We Retire Surprises\u201d.", ln["detail"])
check("... with nothing to accept", not ln.get("sections"), ln)
near, _got = covering("near.docx", lambda p: heading("Risk Managements") + heading("2.1 Surprises"))
check("... not guessed from nearly the same words or the number either", "Not sure which heading is ours" in say(near, M)["detail"] and not say(near, M).get("sections"), say(near, M)["detail"])
M3 = matrix("Volume I Technical\n1 Technical Approach\n1.1 Thermal Design\n2 Management\n2.1 How We Retire Surprises\n2.2 Staffing")
for a_, b_ in zip(M3.outline, M.outline):
    a_["oid"] = b_["oid"]
check("... and renaming ours to the right one settles it", say(both, M3)["detail"] == "Not in our outline: Management Overview.", say(both, M3)["detail"])
plain = '<w:p><w:r><w:t>A line of the section above.</w:t></w:r></w:p>'
line, _got = covering("line.docx", lambda p: plain + heading("Retiring Surprises"))
check("a line of text typed in front is no heading: the heading keeps the tag", say(line, M)["detail"] == "Renamed: 2.1 Risk Management reads \u201cRetiring Surprises\u201d.", say(line, M)["detail"])
theirs, _got = covering("theirs.docx", lambda p: heading("Heritage", "_SKHffffffff").replace('w:id="900"', 'w:id="901"') + heading("Retiring Surprises"))
check("a heading that has a tag of its own is not a choice", "Renamed: 2.1 Risk Management reads \u201cRetiring Surprises\u201d" in say(theirs, M)["detail"], say(theirs, M)["detail"])
_p, got = covering("gone.docx", lambda p: heading(""))
check("a heading with its words taken out gives its tag to nothing", got == [], got)
moved = rewrite(bare, "moved.docx", lambda x: before(x, "1 Technical Approach", heading("Risk Management").replace("<w:r>", "<w:moveTo w:id='5' w:author='Kestrel'><w:r>").replace("</w:r>", "</w:r></w:moveTo>")).replace(
    '<w:r><w:t xml:space="preserve">2.1 Risk Management</w:t></w:r>', f'<w:bookmarkStart w:id="900" w:name="_SK{risk}"/><w:moveFrom w:id="6" w:author="Kestrel"><w:r><w:t>2.1 Risk Management</w:t></w:r></w:moveFrom><w:bookmarkEnd w:id="900"/>'))
got = [p["tag"] for p in SR.paragraphs(moved)[0] if "Risk Management" in p["text"]]
check("a tracked move: the heading is read once, where it went", got == [""], got)

# ---- the delivery copy
said = [i["text"] for i in LO.check(made)["items"] if i["kind"] == LO.PROPS]
check("Leftovers lists the section tags, counted, and what is remembered", any("6 hidden tags" in t and "which section" in t for t in said)
      and any("words of the headings" in t for t in said), said)
r = SS.strip(made, os.path.join(tmp, "clean.docx"))
check("Strip Setup takes both out", "_SK" not in part(r["out"], "word/document.xml") and not ST.kept(r["out"]) and "SK Sections" not in part(r["out"], "word/settings.xml"))
check("and the headings stay", say(r["out"], M)["status"] == SUB.PASS)

# ---- on a template, with an appendix and front matter
import prodrules as PRL, setuptemplate as TPL
cfg = tempfile.mkdtemp()
M2 = matrix("Volume I Technical\n1 Technical Approach\n1.1 Thermal Design\nAppendix A Resumes")
M2.outline[-1]["part"] = "appendix"
OL.ensure_ids(M2)
one = TPL.make_all(M2, os.path.join(tmp, "tpl"), cfg, effort_name="Kestrel")[0]["setup"]
x2 = part(one, "word/document.xml")
have = {p["tag"]: p["text"] for p in SR.paragraphs(one)[0] if p["tag"]}
check("on a template every heading keeps its tag", set(have) == {o["oid"] for o in M2.outline}, have)
allids = re.findall(r'<w:bookmarkStart[^>]*w:id="(\d+)"', x2)
check("no two bookmarks share a number", len(allids) == len(set(allids)), allids)
check("and the words are remembered there", ST.kept(one).get(M2.outline[1]["oid"]) == "Technical Approach", ST.kept(one))
import templatelink as TK
check("the link to the template is still there", bool(TK.linked(one)))

print(f"{sum(checks)}/{len(checks)}")
sys.exit(0 if all(checks) else 1)
