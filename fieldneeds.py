"""Fields by what they do (4.347.0, RF-4 of open item 270; the design is claude/stationkeeper-cross-references-direction.md,
"References that hold, ranges, and fields by what they do", point 7; his pick 2026-12-23 22:39 MT, "Both, from one list").

NEEDS is the one list, in plain words. Each row: id, name, where (fieldrecipes.WHERE), note, asks, text, word_only.
  text   what it writes: words, and each field in { }. <key> is an answer: a style reads as its heading level (1) or its name
         in quotation marks, a level as its number; <key:id> is a count's name, <key-1> one less. text_from stands in for
         text when start is not 1.
  asks   {"key", "words", "kind", "options", "value"}; kind: style, level, label, word, number, property
text(id, answers) writes it, problem() says why it cannot, sample() shows it on fieldpreview's sample page. make() keeps one as a
Quick Part and a field recipe, on the open effort's lists or the Global ones. for_word(std) is the list the Word macros read, in
the effort data (partdata.py); a row with word_only needs a place in the open document. Nothing leaves the PC."""
import os
import re
import shutil
import tempfile

import fieldpreview as FP

LEVELS = tuple(f"Heading {n}" for n in range(1, 10))
LABELS = ("Table", "Figure", "Exhibit", "Equation")
PROPERTIES = ("Title", "Subject", "Company", "Author", "Manager", "Category", "Keywords")
CATEGORY = "Fields"


def _ask(key, words, kind, value, options=()):
    return {"key": key, "words": words, "kind": kind, "value": value, "options": list(options)}


def _need(nid, name, where, text, note="", asks=(), text_from="", word_only=False):
    return {"id": nid, "name": name, "where": where, "text": text, "text_from": text_from, "note": note, "asks": list(asks), "word_only": word_only}


NEEDS = (
    _need("page", "The page number", "Page number", "{ PAGE }", "It follows the page numbering of the section it is in."),
    _need("page_of_volume", "Page 3 of 12 for this volume", "Page number", "Page { PAGE } of { NUMPAGES }", "The total counts every page in the file."),
    _need("page_of_section", "Page 3 of 4 for this section", "Page number", "Page { PAGE } of { SECTIONPAGES }", "The total counts the pages of the Word section it is in."),
    _need("page_chapter", "Page number by chapter", "Page number", "{ STYLEREF <level> \\s }-{ PAGE }", "The heading level needs a number in the document.",
          [_ask("level", "Which heading starts a chapter?", "level", "Heading 1", LEVELS)]),
    _need("heading", "The heading this page is in", "Header or footer", "{ STYLEREF <style> }", "In a header or footer it shows the first one on the page, or the last one before it.",
          [_ask("style", "Which heading or style?", "style", "Heading 1", LEVELS)]),
    _need("heading_number", "The number and heading this page is in", "Header or footer", "{ STYLEREF <style> \\n } { STYLEREF <style> }",
          "The heading needs a number in the document.", [_ask("style", "Which heading or style?", "style", "Heading 1", LEVELS)]),
    _need("first_last", "First and last term on this page", "Header or footer", "{ STYLEREF <style> } \u2013 { STYLEREF <style> \\l }",
          "For a glossary or an index: the terms need a style of their own.", [_ask("style", "Which style are the terms in?", "style", "Heading 2", LEVELS)]),
    _need("caption_chapter", "Table number by chapter", "Caption", "<label> { STYLEREF <level> \\s }-{ SEQ <label:id> \\* ARABIC \\s <level> }",
          "The count starts again after each heading of that level.",
          [_ask("label", "What is it a number for?", "label", "Table", LABELS), _ask("level", "Which heading starts a chapter?", "level", "Heading 1", LEVELS)]),
    _need("count", "A number that counts up by itself", "Other", "<word> { SEQ <word:id> \\* ARABIC }", "Each one you put in is one more than the one before it.",
          [_ask("word", "What word goes before it?", "word", "Requirement"), _ask("start", "Which number does it start at?", "number", "1")],
          text_from="<word> { = <start-1> + { SEQ <word:id> } }"),
    _need("list_of", "A list of every table with its page", "Table of contents", '{ TOC \\h \\z \\c "<label:id>" }', "It reads the captions Word numbers.",
          [_ask("label", "A list of what?", "label", "Table", LABELS)]),
    _need("property", "A fact kept once for the whole file, such as its title", "Header or footer", '{ DOCPROPERTY "<property>" }',
          "Change it once in the file's properties and it changes everywhere.", [_ask("property", "Which one?", "property", "Title", PROPERTIES)]),
    _need("saved", "The date the file was last saved", "Header or footer", '{ SAVEDATE \\@ "MMMM d, yyyy" }', "It changes when the file is saved, not when it is opened."),
    _need("range", "A range of tables or figures, such as Tables 2-1 through 2-6", "Cross-reference", "", "Made in Word, where the tables are.", word_only=True),
    _need("ref_page", "A reference with its page, such as Figure 3-2 on page 14", "Cross-reference", "", "Made in Word, where the figure is.", word_only=True),
)
_BY = {r["id"]: r for r in NEEDS}


# ------------------------------------------------------------------ what it writes
def answers(nid, given=None):
    return {a["key"]: " ".join(str((given or {}).get(a["key"], a["value"])).split()) for a in _BY[nid]["asks"]}


def problem(nid, given=None):
    """Why these answers cannot be used, in words; "" when they can."""
    r, got = _BY[nid], answers(nid, given)
    if r["word_only"]:
        return "This one is made in Word."
    for a in r["asks"]:
        v = got[a["key"]]
        if a["kind"] in ("style", "property"):
            if not v:
                return "Pick a style." if a["kind"] == "style" else "Pick one, or type its name."
            if re.search(r'["\u201c\u201d{}\\]', v):
                return "A name cannot hold quotation marks, braces or a backslash."
        elif a["kind"] == "level" and v not in LEVELS:
            return "Pick a heading level."
        elif a["kind"] in ("label", "word") and not re.fullmatch(r"[^\W\d_][\w -]{0,39}", v):
            return "Use a word that starts with a letter and holds letters, numbers, spaces or hyphens."
        elif a["kind"] == "number" and not re.fullmatch(r"\d{1,6}", v):
            return "The first number is a whole number."
    return ""


def _fill(text, r, got):
    kinds = {a["key"]: a["kind"] for a in r["asks"]}

    def one(m):
        v, form = got[m.group(1)], m.group(2)
        if form == ":id":
            return re.sub(r"\W+", "_", v)
        if form == "-1":
            return str(int(v) - 1)
        if kinds[m.group(1)] in ("style", "level"):
            return v[-1] if v in LEVELS else f'"{v}"'
        return v
    return re.sub(r"<(\w+)(:id|-1)?>", one, text)


def text(nid, given=None):
    """What it writes with these answers: words, and each field in { }."""
    r = _BY[nid]
    got = {a["key"]: a["value"] for a in r["asks"]} if problem(nid, given) else answers(nid, given)
    return _fill(r["text_from"] if r["text_from"] and got.get("start", "1").lstrip("0") != "1" else r["text"], r, got)


def pieces(t):
    """The text as a list: words, and each field as a list of its own pieces."""
    top = []
    stack = [top]
    for m in re.finditer(r"\{ ?| ?\}|[^{} ]+| ", t):
        x = m.group(0)
        if x.strip() == "{":
            stack.append([])
        elif x.strip() == "}":
            f = stack.pop()
            stack[-1].append(f)
        elif stack[-1] and isinstance(stack[-1][-1], str):
            stack[-1][-1] += x
        else:
            stack[-1].append(x)
    return top


def code(piece):
    """A field's code as Word shows it, without its own braces."""
    return "".join(p if isinstance(p, str) else "{ " + code(p) + " }" for p in piece)


def _shown(piece, sample, seq):
    parts = [p if isinstance(p, str) else _shown(p, sample, seq) for p in piece]
    c = "".join(parts)
    if c.startswith("="):                                  # the one sum the list writes: a start and a count
        return str(sum(int(n) for n in re.findall(r"\d+", c)))
    if c.startswith("STYLEREF") and c.endswith("\\l"):
        return "Uplink" if '"' in c or not re.match(r"STYLEREF 1\b", c) else "Management Approach"
    return FP.one(c, sample, seq)[0]


def sample(t):
    """What it shows on the sample page (page 3 of 12, under "2 Technical Approach")."""
    named = {n: "Antenna" for n in re.findall(r'STYLEREF "([^"]+)"', t)}
    counts = {n: 0 for n in re.findall(r"SEQ (\w+)", t) if n not in FP.SAMPLE["seq_before"]}
    props = {n: n for n in re.findall(r'DOCPROPERTY "([^"]+)"', t)}
    s = dict(FP.SAMPLE, styles={**named, **FP.SAMPLE["styles"]}, seq_before={**FP.SAMPLE["seq_before"], **counts}, props={**props, **FP.SAMPLE["props"]})
    m = re.fullmatch(r'\{ TOC .*\\c "(\w+)" \}', t)
    if m:
        w = m.group(1).replace("_", " ").lower()
        return f"Each {w}'s caption with its page number"
    seq = {}
    return "".join(p if isinstance(p, str) else _shown(p, s, seq) for p in pieces(t))


# ------------------------------------------------------------------ kept in the app
def write_docx(path, t):
    """One paragraph holding it, each field a real one with its sample shown until Word updates it."""
    import docx
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    d = docx.Document()
    p = d.add_paragraph()

    def mark(kind):
        el = OxmlElement("w:fldChar"); el.set(qn("w:fldCharType"), kind); p.add_run()._r.append(el)

    def field(piece, shown):
        mark("begin")
        for x in piece:
            if isinstance(x, str):
                el = OxmlElement("w:instrText"); el.set(qn("xml:space"), "preserve"); el.text = f" {x} "; p.add_run()._r.append(el)
            else:
                field(x, "1")
        mark("separate"); p.add_run(shown); mark("end")
    for x in pieces(t):
        if isinstance(x, str):
            p.add_run(x)
        else:
            field(x, sample("{ " + code(x) + " }"))
    d.save(path)


def _recipe(r, t, name, got):
    """The field recipe the checks read; None when one like it is there by its codes is for the caller to say."""
    fields = [k for k, x in enumerate(pieces(t)) if not isinstance(x, str)]
    ps = pieces(t)
    between = ps[fields[0] + 1] if len(fields) > 1 and fields[1] == fields[0] + 2 else ""
    return {"name": name, "where": r["where"], "codes": [code(ps[k]) for k in fields], "between": between, "style": got.get("style") or got.get("level") or "", "note": r["note"]}


def _default_name(r, got):
    return sample(text(r["id"], got)) if r["id"] == "count" else r["name"] + (f": {got['style']}" if got.get("style", "Heading 1") != "Heading 1" else "") \
        if r["id"] != "caption_chapter" and r["id"] != "list_of" else r["name"].replace("Table", got["label"]).replace("table", got["label"].lower())


def make(config_dir, ws, nid, given=None, name="", label=""):
    """Kept as a Quick Part and a field recipe on the open effort's lists, or the Global ones. {"name", "had"}: had says it was
    there already. ValueError with the reason when it cannot be made."""
    import fieldrecipes as FR
    import partcapture as PC
    import prodrules as PRL
    import templatelib as TL
    why = problem(nid, given)
    if why:
        raise ValueError(why)
    r, got, t = _BY[nid], answers(nid, given), text(nid, given)
    name = " ".join(str(name or "").split())[:80] or _default_name(r, got)
    rec = _recipe(r, t, name, got)
    lib = TL.Library(config_dir)
    had = any(lib.base_of(i) == name for i in lib.shelf("quickpart")) and any(x["name"] == name and x["codes"] == rec["codes"] for x in FR.load(config_dir))
    if had:
        return {"name": name, "had": True}
    work = tempfile.mkdtemp(prefix="sk_field_")
    try:
        path = os.path.join(work, "field.docx")
        write_docx(path, t)
        data = PRL.load(config_dir)
        name = PC.add_new(config_dir, ws, lib, data["company"], path, work, name, CATEGORY, "docParts", source="Fields by what they do", label=label)
        if not name:
            raise ValueError("Word's file for it came out empty, so nothing was kept.")
        PRL.save(config_dir, data)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    if not any(FR.normal(" ".join(x["codes"])) == FR.normal(" ".join(rec["codes"])) and x["between"] == rec["between"] for x in FR.load(config_dir)):
        FR.add(config_dir, dict(rec, name=name))
    return {"name": name, "had": False}


# ------------------------------------------------------------------ for the page and for Word
def styles(std):
    """Heading 1 to 9, then the standard's own styles by name."""
    own = sorted({str(n) for n in (std or {}).get("style_defs") or {}} - set(LEVELS), key=str.casefold)
    return list(LEVELS) + own


def for_word(std):
    """The list as the Word macros read it, each with its sample and the styles to pick from."""
    out = []
    for r in NEEDS:
        asks = [dict(a, options=styles(std) if a["kind"] == "style" else a["options"]) for a in r["asks"]]
        out.append(dict(r, asks=asks, sample="" if r["word_only"] else sample(text(r["id"]))))
    return out
