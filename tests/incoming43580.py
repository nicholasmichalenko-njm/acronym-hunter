"""What the 4.358.0 tests share: Word drafts written from short lines. Fictional (Kestrel)."""
import docxw

W_R = '<w:r><w:t xml:space="preserve">%s</w:t></w:r>'


def ref(shown, code="REF _Ref1 \\h"):
    """A live cross-reference showing `shown`, as Word writes it."""
    return ('<w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> %s </w:instrText></w:r>'
            '<w:r><w:fldChar w:fldCharType="separate"/></w:r>%s<w:r><w:fldChar w:fldCharType="end"/></w:r>') % (code, W_R % shown)


def draft(path, lines):
    """'# ' a heading; '|a|b' a table row (rows together are one table); '<' raw Word XML; else a paragraph."""
    d, rows = docxw.Doc(), []

    def flush():
        if rows:
            d.table(rows[0], rows[1:], [3000] * len(rows[0]))
            rows.clear()
    for x in lines:
        if x.startswith("|"):
            rows.append(x[1:].split("|"))
            continue
        flush()
        if x.startswith("#"):
            n = len(x) - len(x.lstrip("#"))
            d.heading(x[n:].strip(), n)
        elif x.startswith("<"):
            d.body.append(x)
        else:
            d.para(x)
    flush()
    d.save(path)
    return path


D1 = ["# 2 Technical Approach",
      "The Kestrel ground station tracks four satellites at once. Each pass is planned a day ahead. The team keeps a log of every pass.",
      "## 2.1 Operations",
      "Two operators staff the console on every shift. A supervisor reviews the log each morning.",
      "Spare parts are kept on site for ninety days.",
      "## 2.2 Reliability",
      "The antenna controller has a backup. Faults are cleared within eight hours.",
      "|Item|Hours", "|Controller|8", "|Receiver|12",
      "The plan is reviewed every quarter by the program manager."]


def swap(lines, *pairs):
    out = list(lines)
    for a, b in pairs:
        n = sum(a in x for x in out)
        assert n == 1, (a, n)
        out = [x.replace(a, b) for x in out]
    return [x for x in out if x]
