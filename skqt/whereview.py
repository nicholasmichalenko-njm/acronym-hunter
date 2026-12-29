"""Where a term was found, zoomed in (2.86.0): the spot on the page in the term's card, so the reviewer sees how the term
is used before deciding. A PDF shows a picture of the lines around the term with the term outlined; a Word file shows
the paragraph before, the paragraph with the term highlighted, and the paragraph after. Previous and Next step through
every place it was found. Files are only read. Rules only (No AI); nothing leaves the PC."""
import html, re, zipfile
from . import design as D

PAGE = re.compile(r"\(p\.(\d+)")
PARA = re.compile(r"\bpara (\d+)")                       # 3.34.1: a section title with brackets of its own


NAME = re.compile(r"^(.+?\.[A-Za-z0-9]{2,5})(?=\s+\(|$)")


def parse_loc(loc):
    """'Section L.pdf (p.3)' -> ('Section L.pdf', 3, None); 'Vol I.docx (para 12)' -> ('Vol I.docx', None, 12).
    3.34.1: a file name with brackets of its own ('Section L (1).pdf (p.3)') keeps them: the name runs to its extension."""
    if (loc or "").startswith("From our drafts: "):          # 4.186.1: a draft's term, kept by its volume's whole name
        name, _s, inner = loc.strip().partition(" | ")    # 4.187.7: and its place in the draft (draftvols.places)
        n = PARA.search(inner)
        return name, None, (int(n.group(1)) if n else None)
    m0 = NAME.match((loc or "").strip())
    name = m0.group(1).strip() if m0 else (loc or "").split(" (")[0].strip()
    m, n = PAGE.search(loc or ""), PARA.search(loc or "")
    return name, (int(m.group(1)) if m else None), (int(n.group(1)) if n else None)


def _docx_paras(path):
    with zipfile.ZipFile(path) as z:
        xml = z.read("word/document.xml").decode("utf-8", "replace")
    out = []
    for p in re.findall(r"<w:p[ >].*?</w:p>", xml, flags=re.S):
        out.append(html.unescape("".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", p))))
    return [x for x in out if x.strip()]


def docx_snippet(path, para, term):
    """HTML: the paragraph with the term highlighted, and the ones either side; None if the term is not there."""
    paras = _docx_paras(path)
    idx = None
    if para and 0 < para <= len(paras) and term in paras[para - 1]:
        idx = para - 1
    if idx is None:
        idx = next((k for k, x in enumerate(paras) if re.search(r"(?<![\w-])" + re.escape(term) + r"(?![\w-])", x)), None)
    if idx is None:
        return None
    t = D.tokens()
    mark = lambda s: re.sub(r"(?<![\w-])(" + re.escape(term) + r")(?![\w-])",                      # noqa: E731
                            rf"<span style='background:{t['warn_soft']};outline:2px solid {t['warn']};font-weight:700'>\1</span>",
                            html.escape(s))
    parts = []
    if idx > 0:
        parts.append(f"<p style='color:{t['muted']}'>{html.escape(paras[idx - 1][:400])}</p>")
    parts.append(f"<p>{mark(paras[idx][:900])}</p>")
    if idx + 1 < len(paras):
        parts.append(f"<p style='color:{t['muted']}'>{html.escape(paras[idx + 1][:400])}</p>")
    return "".join(parts)
