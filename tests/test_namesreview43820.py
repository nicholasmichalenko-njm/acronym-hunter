"""4.382.0 (NC-1, open item 313), without Qt: People's names in Copy Review. Where the right spellings come from (Resumes, Customer
contacts, the Response Team, the Author List; never a resume's file name), the finding and its rule, text boxes read once, headers,
footers and footnotes, the edited copy, names kept as right (from the app and from Word), and the list written for Word.
Every person is made up (Kestrel)."""
import json, os, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["AH_TEST"] = "1"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import authorlist as AL, effort as E, effortdata as ED, effortrec as R, formats as F, peoplenames as PN, resumecheck as RC, ruleset as RS
import techedit as T, techeditdocx as TD, techsheet as TS, techword as TW, workspace as W, worklines as WL

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("ok  " if ok else "FAIL", name, "" if ok else f" ({info})")


# ------------------------------------------------------------------ where the names come from
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
home = os.path.join(tmp, "Kestrel"); os.makedirs(home)
LIST = os.path.join(home, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
ws = W.Workspace(os.path.join(home, "ws"), "Kestrel")
st = RC.Store(ws)
for doc, name, top in (("d1", "Tanner resume.docx", ["Robert Tanner", "Program Manager"]), ("d2", "Kestrel Crew Resume.docx", []),
                       ("d3", "x.docx", ["Key Personnel", "Priya Raghunathan, PMP", "Chief Engineer"]), ("d4", "y.docx", ["Senior Systems Engineer"])):
    f = st.add(doc, name) or st.of(doc)
    f["read"] = {"version": "v1", "label": "Draft 1", "at": "", "heads": {}, "top": top, "cells": {}}
typed = st.add("d5", "z.docx") or st.of("d5"); typed["who"] = "Dana Okafor"
st.save()
rec = R.Record(ws.root)
rec.data.setdefault("contacts", []).append({"id": "c1", "name": "Mary Smith-Jones", "role": "Contracting Officer", "email": [{"value": "mary@example.test"}], "phone": [{"value": "555 0100"}]})
rec.data["contacts"].append({"id": "c2", "name": "Contracts Office", "role": ""})
rec.data.setdefault("team", []).append({"name": "robert tanner", "role": "Lead"})
rec.data["team"].append({"name": "Dana Okafor", "role": "Writer"})
rec.save()
al = AL.load(cfg); al.add("Joan Whitlock"); al.add("Lee Voss", ["Heron"]); al.add("Dana Okafor", ["Kestrel"]); al.save()
people = PN.rows(cfg, ws, "Kestrel")
names = {p["name"]: p["from"] for p in people}
check("every name the effort has, and where it is from", names.get("Robert Tanner") == "Resumes" and names.get("Priya Raghunathan") == "Resumes"
      and names.get("Mary Smith-Jones") == "Customer contacts" and names.get("Joan Whitlock") == "the Author List", names)
check("a name on several lists names each, once", names.get("Dana Okafor") == "Resumes, the Response Team and the Author List", names)
check("a resume with no name on it gives none, nor does a job title or an office", not any(x in " ".join(names) for x in ("Crew", "Engineer", "Office")), names)
check("a name that shows only in another effort is left out", "Lee Voss" not in names, names)
check("only the name and where it is from: no e-mail, phone or role", all(set(p) == {"name", "from"} for p in people) and "555" not in json.dumps(people) and "@" not in json.dumps(people))
check("no effort open: no names", PN.rows(cfg, None, "") == [])

# ------------------------------------------------------------------ a Word draft with a text box, a header, a footer and a footnote
NS = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" '
      'xmlns:wps="http://schemas.microsoft.com/office/word/2010/wordprocessingShape" xmlns:v="urn:schemas-microsoft-com:vml" '
      'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"')
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"


def para(t, style=""):
    return "<w:p>" + (f'<w:pPr><w:pStyle w:val="{style}"/></w:pPr>' if style else "") + f'<w:r><w:t xml:space="preserve">{t}</w:t></w:r></w:p>'


BOX = para("Robret Tanner signs here.")
BODY = (para("2.1 Kestrel Operations", "Heading2") + para("Robert Taner leads the crew for the whole effort.")
        + '<w:p><w:r><w:t xml:space="preserve">A box: </w:t></w:r><w:r><mc:AlternateContent><mc:Choice Requires="wps"><w:drawing><wps:txbx><w:txbxContent>'
        + BOX + '</w:txbxContent></wps:txbx></w:drawing></mc:Choice><mc:Fallback><w:pict><v:textbox><w:txbxContent>' + BOX
        + '</w:txbxContent></v:textbox></w:pict></mc:Fallback></mc:AlternateContent></w:r></w:p>'
        + "<w:tbl><w:tr><w:tc>" + para("Joan Whitlok") + "</w:tc></w:tr></w:tbl>"
        + para("The customer wrote Robert Taner here.", "SKCustomerText"))


def draft(path, body=BODY):
    with zipfile.ZipFile(path, "w") as z:
        kinds = (("header1", "header", "hdr", "Priya Raghunatan, Kestrel"), ("footer1", "footer", "ftr", "Dana Okaffor"), ("footnotes", "footnotes", "footnotes", ""))
        z.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                   '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/></Types>')
        z.writestr("_rels/.rels", f'<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="{REL}/officeDocument" Target="word/document.xml"/></Relationships>')
        z.writestr("word/_rels/document.xml.rels", '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   + "".join(f'<Relationship Id="rId{n}" Type="{REL}/{k}" Target="{f}.xml"/>' for n, (f, k, _r, _t) in enumerate(kinds, 1)) + "</Relationships>")
        z.writestr("word/document.xml", f'<?xml version="1.0" encoding="UTF-8"?><w:document {NS}><w:body>{body}</w:body></w:document>')
        for f, _k, root, t in kinds:
            inner = para(t) if t else '<w:footnote w:id="0" w:type="separator">' + para("") + '</w:footnote><w:footnote w:id="2">' + para("See Mary Smith Jones.") + "</w:footnote>"
            z.writestr(f"word/{f}.xml", f'<?xml version="1.0" encoding="UTF-8"?><w:{root} {NS}>{inner}</w:{root}>')
    return path


src = draft(os.path.join(tmp, "Kestrel Volume II.docx"))
refs = {"people": people}
mine = lambda fs: [f for f in fs if f["rule"] == "names"]                                                              # noqa: E731
fs = mine(T.review(src, "full", {}, refs))
got = [(f["hit"], f["fix"], f["section"]) for f in fs]
check("text, a text box once, a table, a header, a footer and a footnote", sorted(got) == sorted([
    ("Robert Taner", "Robert Tanner", "2.1 Kestrel Operations"), ("Robret Tanner", "Robert Tanner", "2.1 Kestrel Operations"),
    ("Joan Whitlok", "Joan Whitlock", "2.1 Kestrel Operations"), ("Priya Raghunatan", "Priya Raghunathan", "Header"), ("Dana Okaffor", "Dana Okafor", "Footer"),
    ("Mary Smith Jones", "Mary Smith-Jones", "Footnote")]), got)
check("each says which list has the name", fs and fs[0]["why"] == "Robert Tanner is on Resumes.", fs[0]["why"] if fs else "")
check("keys are its own", len({f["key"] for f in fs}) == len(fs) == 6, [f["key"] for f in fs])
check("the last look leaves it out, the consistency check has it", not mine(T.review(src, "last", {}, refs)) and len(mine(T.review(src, "consistency", {}, refs))) == 6)
check("off on Rules: none", not mine(T.review(src, "full", {"off": ["names"]}, refs)))
check("a misspelled last name is not also a capital to lower", not [f for f in T.review(src, "full", {}, refs) if f["rule"] == "capitals" and f["hit"] in ("Taner", "Whitlok")])
check("This Is Right: none at any place", [f["hit"] for f in mine(T.review(src, "full", {"names_right": [{"name": "Joan Whitlok", "from": TS.ADDED}]}, refs))].count("Joan Whitlok") == 0)

two = draft(os.path.join(tmp, "two.docx"), para("Bob Tanner leads the crew, and Robert Tanner signs for it."))
pick = mine(T.review(two, "full", {}, {"people": [{"name": "Robert Tanner", "from": "Resumes"}, {"name": "Bob Tanner", "from": "the Response Team"}]}))
body = [f for f in pick if f["hit"].endswith("Tanner")]
check("more than one right form: it asks which", body and all(f["choices"] == ["Robert Tanner", "Bob Tanner"] and f["fix"] == "Pick one: Robert Tanner or Bob Tanner" and not TD.replaces(f) for f in body), body)

# ------------------------------------------------------------------ the edited copy
out = os.path.join(tmp, "copy.docx")
done = TD.write(src, fs, out)
check("every place is changed in the copy", done["changes"] == 6 and done["skipped"] == 0, done)
with zipfile.ZipFile(out) as z:
    parts = {n: z.read(n).decode("utf-8") for n in z.namelist()}
check("... a comment where Word takes one, none in a header, footer or footnote", parts["word/document.xml"].count("<w:commentRangeStart") == 3
      and parts["word/comments.xml"].count("<w:comment ") == 3 and not any("comment" in parts[f"word/{x}.xml"] for x in ("header1", "footer1", "footnotes")))
check("... tracked in the header", "<w:delText xml:space=\"preserve\">Priya Raghunatan</w:delText>" in parts["word/header1.xml"] and ">Priya Raghunathan<" in parts["word/header1.xml"], parts["word/header1.xml"][-600:])
hurt = os.path.join(tmp, "Kestrel hurt.docx")
with zipfile.ZipFile(src) as zi, zipfile.ZipFile(hurt, "w") as zo:
    for n in zi.namelist():
        zo.writestr(n, b"<w:hdr broken" if n == "word/header1.xml" else zi.read(n))
check("a header that can't be read: the footer and the notes still are", {p["where"] for p in T.part_paras(hurt)} == {"Footer", "Footnote"})
check("... and read again, the copy has none left", not mine(T.review(out, "full", {}, refs)), [(f["hit"], f["section"]) for f in mine(T.review(out, "full", {}, refs))])

# ------------------------------------------------------------------ the rule
row = next(r for r in RS.writing(cfg, ws) if r["id"] == "names")
check("on Rules it is ours and starts on", "names" not in RS.writing_off(cfg, ws) and RS.BASIS["names"].startswith("Ours.") and RS.WRITING_META["names"][0] == RS.SWITCH and RS.WRITING_META["names"][1] == "", row)
check("Word's window fixes it, so it is not sent there by hand", "names" in TW.FIXES and TW.LINE["names"] == ("techedit", "one_way"))

# ------------------------------------------------------------------ This Is Right, here and in Word
s = TS.sheet(ws)
check("kept with the effort", TS.add_right(s, ["Joan  Whitlok"]) == ["Joan Whitlok"] and s["names_right"] == [{"name": "Joan Whitlok", "from": "Added"}] and TS.add_right(s, ["joan whitlok"]) == [], s["names_right"])
TS.save(ws, s)
folder = ED.folder(LIST); os.makedirs(folder, exist_ok=True)


def word(rows, **more):
    with open(os.path.join(folder, TS.NAMES_FILE), "w", encoding="utf-8-sig") as fh:
        json.dump(dict({"format": 1, "added": rows}, **more), fh)


word([{"name": "Jon Alvarez", "document": "Kestrel Volume II.docx", "at": "2027-01-01T10:00:00"}])
check("from Word, marked Added from Macro", TS.take_in_names(ws, folder) == ["Jon Alvarez"] and {"name": "Jon Alvarez", "from": "Added from Macro"} in TS.sheet(ws)["names_right"], TS.sheet(ws)["names_right"])
s = TS.sheet(ws); s["names_right"] = [x for x in s["names_right"] if x["name"] != "Jon Alvarez"]; TS.save(ws, s)
check("one taken out here is not brought back", TS.take_in_names(ws, folder) == [] and len(TS.sheet(ws)["names_right"]) == 1)
word([{"name": "Ana Reyes", "at": "2027-01-02T10:00:00"}], format=2)
check("a newer file is left alone", TS.take_in_names(ws, folder) == [])
with open(os.path.join(folder, TS.NAMES_FILE), "w") as fh:
    fh.write("{broken")
check("a damaged file is left alone", TS.take_in_names(ws, folder) == [])
check("its format has a number", F.number("names kept as right in Word") == TS.NAMES_FORMAT == 1)

# ------------------------------------------------------------------ the list for Word
r = ED.rules(cfg, ws, LIST, effort_name="Kestrel")
check("Word gets each name and where it is from", r["people"] == people and len(people) >= 5, r.get("people"))
check("... the names kept as right, and up to when Word's own are in", r["names_right"] == [{"name": "Joan Whitlok"}] and r["settings"]["NamesTakenIn"] == "2027-01-01T10:00:00", (r.get("names_right"), r["settings"].get("NamesTakenIn")))
schema = json.load(open(ED.schema_path(), encoding="utf-8"))
check("... in the shape the schema says", {"people", "names_right"} <= set(schema["properties"]) and "NamesTakenIn" in schema["properties"]["settings"]["properties"])


class Host:
    config_dir, effort_path = cfg, LIST


Host.ws = ws
a = ED._inputs_stamp(Host); st.files[0]["who"] = "Robert Tanner"; st.save()
b = ED._inputs_stamp(Host); al.add("Ana Reyes"); al.save()
c = ED._inputs_stamp(Host); s = TS.sheet(ws); TS.add_right(s, ["Lee Vos"]); TS.save(ws, s)
check("a change to Resumes, the Author List or This Is Right is written for Word", len({a, b, c, ED._inputs_stamp(Host)}) == 4)
print(f"{sum(checks)}/{len(checks)} checks passed"); sys.exit(0 if all(checks) else 1)
