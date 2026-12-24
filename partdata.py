"""What the Word macros need to know about an effort's Quick Parts (QP-4 to QP-6, open item 269): the part "designs" of
the effort data (effortdata.py), designs\\designs.json. Read from the effort's template as it was just made, so the names,
menus and styles are the ones Word has.

  templates       the names the effort's Word templates go by. The macros change a document only when its attached
                  template and the name in the file are both the same one of these (his rule, 2026-12-23 22:17 MT)
  quick_parts     name, was (its names before), category, gallery, kind, part and look (partmark), words (the first ones)
  table_designs   the table Quick Parts as designs (tabledesign)
  captions        how Formatting numbers captions: label, name of the count, chapter level, separators, style, place
  page_numbers    how Formatting numbers the pages of each part of a volume, and which style starts the part
  references      what the last filed drafts' cross-references point to (refmemory, 4.347.0)
  sections        our outline's headings by ID, so a section's lost tag goes back (sectiontags, 4.356.0)
  fields          fields by what they do: the one list the app and Word share (fieldneeds, 4.347.0)
Only what the effort's own files hold; nothing leaves the PC."""
import os
import re

import partmark as PM

KINDS = (("ftrs", "Footer"), ("hdrs", "Header"), ("coverPg", "Cover"), ("wmks", "Marking"))
WORDS = (("footer", "Footer"), ("header", "Header"), ("cover", "Cover"), ("marking", "Marking"), ("cui", "Marking"))


def template_names(ws=None):
    """The names of the templates an effort's documents are written on, each once."""
    import templatelink as TK
    import templatereg as TR
    out = []

    def add(n):
        n = TR.clean_name(n)
        if n and n.casefold() not in [x.casefold() for x in out]:
            out.append(n)
    if ws is not None:
        for x in ws.get("templates_used") or []:
            add(x.get("name") if isinstance(x, dict) else "")
        for x in (ws.get("volume_templates") or {}).values():
            add(x.get("name") if isinstance(x, dict) else "")
        for p in (ws.get("set_template") or {}).get("files") or []:
            if os.path.isfile(str(p)):
                add(TK.name_of(str(p)))
    return out


def kind(entry, table):
    if table:
        return "Table"
    g, c = entry.get("gallery") or "", ((entry.get("category") or "") + " " + (entry.get("name") or "")).casefold()
    return next((k for x, k in KINDS if g == x), None) or next((k for x, k in WORDS if x in c), "Text")


def _shown(name):
    """Word keeps some built-in styles in lower case in the file and shows them with capitals."""
    if name in ("caption", "header", "footer") or re.fullmatch(r"heading \d|toc \d", name):
        return "TOC " + name[4:] if name.startswith("toc ") else name.capitalize()
    return name


def of_template(path, entries=()):
    """(quick parts, table designs) of a made template. entries: the standard's, for the names a part had before."""
    import prodquickparts as QP
    import tabledesign as TD
    from lxml import etree
    from prodengine.engine.ops import glossary as G
    from prodengine.engine.ordered import q
    from prodengine.engine.pkg import NS, Package
    pkg = Package(path)
    g, sp = G.gloss_part(pkg), pkg.word_part("/styles")
    if not g:
        return [], []
    was = {e.get("name"): e.get("was") or [] for e in entries or []}
    styles = {}
    for part in [sp] + [v[1] for v in pkg.rels_of(g).values() if v[0].endswith("/styles")]:
        if part and pkg.has(part):
            for s in pkg.tree(part).findall("w:style", NS):
                styles.setdefault(s.get(q("styleId")), s)
    names = {k: _shown(s.find("w:name", NS).get(q("val")) if s.find("w:name", NS) is not None else k) for k, s in styles.items()}
    parts, designs = [], []
    for e in G.entries(pkg):
        got = PM.read(etree.tostring(e["el"]))
        if not e["name"] or not got:                   # put in by something else: the macros leave it alone
            continue
        table = QP.is_table(e)
        row = {"name": e["name"], "was": list(was.get(e["name"]) or []), "category": e["category"] or "", "gallery": e["gallery"] or "",
               "kind": kind(e, table), "part": got[0][0], "look": got[0][1], "words": " ".join((e["text"] or "").split())[:120]}
        parts.append(row)
        if table:
            tbl = e["el"].find("w:docPartBody", NS).find(".//w:tbl", NS)
            designs.append(dict({k: row[k] for k in ("name", "was", "part", "look")}, **TD.read(tbl, names, styles)))
    return parts, designs


def captions(std):
    """The caption rules as the macros read them; "after" is the text itself, a tab included."""
    from partfields import AFTER
    from prodengine.pe.fixes2 import caption_instrs
    out = []
    for r in std.get("captions") or []:
        if r.get("label") and r.get("identifier"):
            lvl = int(r.get("chapter_level") or 0)
            chap, num = caption_instrs(dict(r, chapter_level=lvl or None))
            out.append({"label": r["label"], "count": r["identifier"], "part": r.get("part") or "body", "chapter_level": lvl,
                        "chapter_field": chap or "", "number_field": num, "separator": r.get("separator", "-") if lvl else "", "after": AFTER.get(r.get("after_number") or "period_tab", ". "),
                        "style": r.get("style") or "Caption", "position": r.get("position") or ""})
    return out


def page_numbers(std):
    """Every part of a volume in order, with how to tell where it starts; format "" is a part with no page numbers."""
    out = []
    for p in ((std.get("pagination") or {}).get("parts")) or []:
        n, st = p.get("numbers") or {}, p.get("starts") or {}
        row = {"part": p.get("key") or "", "starts": "first" if st.get("first_section") else "last" if st.get("last_section") else "style",
               "styles": st.get("styles") or ([st["style"]] if st.get("style") else []), "chapter_style": p.get("chapter_style") or "", "format": ""}
        if n:
            row.update({"format": n.get("fmt") or "decimal", "chapter_level": int(n.get("chapter_level") or 0),
                        "separator": n.get("separator") or "hyphen", "restart": n.get("restart") or "", "start_at": int(n.get("start_at") or 1)})
        out.append(row)
    return out


def references_print(ws):
    import refmemory
    return refmemory.print_of(ws)


def build(path, std, ws=None, entries=()):
    parts, designs = of_template(path, entries) if path and os.path.isfile(path) else ([], [])
    return {"schema_version": "1.0", "templates": template_names(ws), "quick_parts": parts, "table_designs": designs,
            "captions": captions(std), "page_numbers": page_numbers(std), "fields": __import__("fieldneeds").for_word(std),
            "references": __import__("refmemory").for_word(ws),
            "sections": __import__("pagefit").sections(ws)}
