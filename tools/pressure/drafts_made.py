"""Drafts with known changes, made from the test files at run time, so a scenario knows exactly what the app should say.
Fictional words only. python-docx, already one of the app's own packages."""
import docx


def _body(d):
    """Paragraphs of plain running text, long enough to change without touching a term, a field or a heading."""
    out = []
    for p in d.paragraphs:
        if p.style.name.lower().startswith(("heading", "toc", "title", "caption")) or len(p.text) < 120 or len(p.runs) != 1:
            continue
        out.append(p)
    return out


def changed(src, out, n=10, section=True, find=None, put=None):
    """src with n passages reworded, one section added at the end and, when given, the words `find` turned to `put`.
    Returns what was changed: {"passages": [first words], "section": heading, "swapped": n}."""
    d = docx.Document(src)
    body = _body(d)
    pick = body[:: max(1, len(body) // n)][:n]
    said = []
    for i, p in enumerate(pick):
        said.append(p.text[:60])
        p.runs[0].text = p.runs[0].text.rstrip() + " The crew confirmed this at review number %d." % (i + 1)
    swaps = 0
    if find:
        for p in d.paragraphs:
            for r in p.runs:
                if find in r.text:
                    r.text = r.text.replace(find, put)
                    swaps += 1
    head = "Cold Storage Demonstration"
    if section:
        d.add_heading(head, 1)
        d.add_paragraph("The cold storage demonstration (CSD) shows that the pallet holds its temperature for nine days. "
                        "The QXB sensor reports every hour.")
    d.save(out)
    return {"passages": said, "section": head if section else "", "swapped": swaps}


def longer(src, out, pages=2):
    """src made about this many pages longer with plain fictional text."""
    d = docx.Document(src)
    for i in range(pages * 7):
        d.add_paragraph("The pallet is loaded, weighed and sealed before the hatch closes, and the team signs the record. " * 5)
    d.save(out)
    return out
