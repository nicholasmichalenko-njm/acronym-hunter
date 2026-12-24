"""The look in Word at Quick Parts and the template link (QP-1, QP-2). Run on a PC with Word, in two steps, since the app's
Python has no pywin32: the app's Python makes the files, then any Python with pywin32 asks Word (it needs nothing of ours):
    python tools/word_parts_gate.py FOLDER --make-only
    OTHER\\python tools/word_parts_gate.py FOLDER --look-only
With one Python that has both, FOLDER alone does the two.

Makes a template with the app's own maker from made-up Kestrel parts (one renamed, moved to another category and given
another caption separator), and documents attached to it, then asks Word what each one sees: the attached template, the
Quick Parts it holds, and what the renamed part looks like put into the document. Also asked, because it decides what an
author on another PC sees: a document whose template is no longer at the address but lies beside it, or in a Templates
folder beside it, or nowhere. Word is started for this alone, hidden, and closed. Prints one line per check and
WORD_PARTS_OK or WORD_PARTS_FAIL; the lines marked LOOK are findings, not pass or fail."""
import json, os, shutil, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tests")); sys.path.insert(0, ROOT)
os.environ.setdefault("AH_TEST", "1")
os.environ["SK_DATA_DIR"] = tempfile.mkdtemp()

NAME, CATEGORY = "Kestrel Hours Table", "03 Tables"


def make(out):
    """The template and the documents. Returns {what: path}."""
    import docxw
    import partlib as PLB, prodparts as PP, prodquickparts as QP, prodrules as PRL, prodtemplate as PT, stylelib as SL
    import templatelib as TL, templatelink as TK, templatesets as TS
    from _qpfixture import part
    from _partsfixture import fld, put, st, t, table_part
    cfg = os.path.join(out, "cfg"); os.makedirs(cfg)
    src = os.path.join(out, "source.docx")
    cap = t("Table ") + fld(r"STYLEREF 1 \s", "3") + t("-") + fld(r"SEQ Table \* ARABIC \s 1", "2") + t(". Labor by site")
    put(src, [table_part("Labor table", "Tables", "tbls", "A1111111-1111-1111-1111-111111111111", cap),
              part("Page footer", "Footers", "ftrs", "Kestrel footer", "A2222222-2222-2222-2222-222222222222")],
        [st("Cap7", "caption"), st("TT9", "Table Text", '<w:rPr><w:sz w:val="16"/></w:rPr>')])
    lib = TL.Library(cfg)
    k, ids = lib.keep_file(src, "source.docx"), {}
    for e in QP.read(src):
        ids[e["name"]] = lib.add("quickpart", e["name"], {"entry": e["name"], "category": e["category"], "gallery": e["gallery"],
                                                          "source": k, "source_sha": k}, source="source.docx")[0]["id"]
    lib.rename(ids["Labor table"], NAME); lib.set_menu(ids["Labor table"], CATEGORY, "docParts")
    std = PRL.for_effort(tempfile.mkdtemp())
    std["_parts_dir"], std["_template_name"], std["_template_version"] = PP.parts_dir(cfg), "Kestrel Volume I", 1
    for c in std["captions"]:
        if c["label"] == "Table" and c["part"] == "body":
            c["separator"], c["after_number"], c["chapter_level"] = ".", "colon_space", 1
    ps = SL.new_set(lib, "Kestrel parts", kind="part")
    PLB.add_to_set(cfg, lib, ps["id"], ["q:" + i for i in ids.values()])
    TS.set_recipe(std, part_set=ps["id"])
    tpl = PT.make(std, os.path.join(out, "Templates")).copy
    import setuptemplate as ST

    def doc(folder, link):
        os.makedirs(folder, exist_ok=True)
        p = os.path.join(folder, "Kestrel setup.docx")
        body = docxw.Doc(); body.heading("Technical Approach", 1); body.para("Made-up text.")
        ST.write(tpl, p, body, None, ST.options(None), None, {"SK Template": "Kestrel Volume I"})
        if link:
            TK.link(p, link)
        return p
    away = os.path.join(out, "gone"); os.makedirs(away)
    old = os.path.join(away, os.path.basename(tpl)); shutil.copyfile(tpl, old)
    got = {"template": tpl, "attached": doc(os.path.join(out, "attached"), tpl), "not attached": doc(os.path.join(out, "plain"), ""),
           "template moved, a copy beside it": doc(os.path.join(out, "beside"), old),
           "template moved, a copy in Templates beside it": doc(os.path.join(out, "sub"), old),
           "template gone": doc(os.path.join(out, "lost"), old)}
    shutil.copyfile(tpl, os.path.join(out, "beside", os.path.basename(tpl)))
    os.makedirs(os.path.join(out, "sub", "Templates")); shutil.copyfile(tpl, os.path.join(out, "sub", "Templates", os.path.basename(tpl)))
    shutil.rmtree(away)
    return got


def look(word, path):
    """What Word says of one document: (attached template's path, [(name, category, menu)])."""
    d = word.Documents.Open(path, False, True, False)
    try:
        a = d.AttachedTemplate
        b = a.BuildingBlockEntries
        return a.FullName, [(b.Item(i).Name, b.Item(i).Category.Name, b.Item(i).Type.Name) for i in range(1, b.Count + 1)]
    finally:
        d.Close(False)


def main():
    out = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else tempfile.mkdtemp(prefix="sk_word_parts_")
    made, bad = os.path.join(out, "made.json"), []
    if "--look-only" in sys.argv:
        with open(made, encoding="utf-8") as f:
            got = json.load(f)
    else:
        if os.path.isdir(out) and os.listdir(out):
            print("Pick an empty or a new folder."); return 2
        os.makedirs(out, exist_ok=True)
        got = make(out)
        with open(made, "w", encoding="utf-8") as f:
            json.dump(got, f, indent=1)

    def check(name, ok, info=""):
        print("PASS" if ok else "FAIL", name, "" if ok else info)
        if not ok:
            bad.append(name)
    if "--make-only" in sys.argv:
        print("\n".join(f"{k}: {v}" for k, v in got.items())); return 0
    import win32com.client
    word = win32com.client.DispatchEx("Word.Application")
    try:
        word.Visible, word.DisplayAlerts = False, 0
        at, parts = look(word, got["attached"])
        check("Word opens the setup attached to its template", os.path.normcase(at) == os.path.normcase(got["template"]), at)
        check("its author sees the effort's Quick Parts", {NAME, "Page footer"} <= {p[0] for p in parts}, parts)
        check("the renamed part has its new name and category", any(p[:2] == (NAME, CATEGORY) for p in parts), parts)
        check("its old name is gone", not any(p[0] == "Labor table" for p in parts), parts)
        for k in ("not attached", "template moved, a copy beside it", "template moved, a copy in Templates beside it", "template gone"):
            at, parts = look(word, got[k])
            print("LOOK", k + ":", os.path.basename(at), "at", os.path.dirname(at), "| Quick Parts:", ", ".join(p[0] for p in parts) or "none")
        d = word.Documents.Open(got["attached"], False, False, False)
        try:
            r = d.Content; r.InsertParagraphAfter(); r.Collapse(0)
            b = d.AttachedTemplate.BuildingBlockEntries
            hit = next(b.Item(i) for i in range(1, b.Count + 1) if b.Item(i).Name == NAME)
            hit.Insert(r, True)
            d.Fields.Update()
            tb = d.Tables(d.Tables.Count)
            said = tb.Range.Paragraphs(1).Range.Text.strip("\r\x07 ")
            check("put into the document, its caption is numbered by Formatting", said.startswith("Table 1.1:"), said)
            check("its caption has the template's Caption style", str(tb.Range.Paragraphs(1).Style) == "Caption", str(tb.Range.Paragraphs(1).Style))
            check("the merged caption row and its fill are kept", tb.Rows(1).Cells.Count == 1 and tb.Cell(1, 1).Shading.BackgroundPatternColor == 0x64381F,
                  (tb.Rows(1).Cells.Count, hex(tb.Cell(1, 1).Shading.BackgroundPatternColor)))
            names = [s.NameLocal for s in d.Styles]
            check("no style is in the document twice", len(names) == len(set(names)) and not any(n.startswith(("Table Text1", "Caption1")) for n in names))
        finally:
            d.Close(False)
    finally:
        word.Quit(False)
    print("WORD_PARTS_FAIL: " + "; ".join(bad) if bad else "WORD_PARTS_OK", "in", out)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
