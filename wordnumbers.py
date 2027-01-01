"""The section numbers Word makes by itself (4.381.0, open item D102): a heading or paragraph numbered by Word's own numbering
holds no number in its words, so a requirement under 4.3.1 had no section. of(z, items) works out the number each paragraph
shows (redlinelabels counts as Word does); carry(lines, numbers) hands them to the compliance reader (compliance.read_items)
beside the text, whose words stay as they are, so every other reader of a Word file reads what it always did.

Used: 4, 4.3.1, C.3, Section L on a heading; 4.3.1.1 on any paragraph. Left alone: bullets, (a), a list's own 1., a number in
a table. A number typed in the words wins. Rules only (No AI); nothing leaves the PC."""
import re

import diag
import redlinelabels as RL

W = RL.W
_NUMBER = re.compile(r"(?i:section\s+)?([A-M](?:\.\d+)+|\d+(?:\.\d+)*)[.):]?$")
_LETTER = re.compile(r"(?i:section)\s+([A-M])[.):]?$")


class Numbered(str):
    """A passage's text, with .numbers: {its line: the section number that starts there, or "" where a numbered section ends}."""
    numbers = {}


def section(label):
    """"4.3.1." -> "4.3.1", "SECTION L" -> "L"; "" for what is not a section's number: a bullet, (a), iv."""
    m = _NUMBER.match(label or "") or _LETTER.match(label or "")
    return m.group(1) if m else ""


def _taken_out(p, text):
    """A paragraph Track Changes took out: Word does not count it once the change is accepted."""
    return not text.strip() and p.find(f"{W}pPr/{W}rPr/{W}del") is not None


def _typed(text):
    import compliance as C
    return C._section_from_line(text, ("", ""))


def of(z, items, read):
    """{the paragraph's place in items: number}. z: the open .docx; items: app_gui.word_paragraph_items' rows; read(z, part):
    the part's XML. A heading Word gives no number, at or above the level of the numbered one before it, ends that section:
    its entry is the number of the section it stands in, or ""."""
    try:
        names = z.namelist()
        if "word/numbering.xml" not in names:
            return {}
        styles = read(z, "word/styles.xml") if "word/styles.xml" in names else None
        levels = RL.heading_levels(styles)
        at = [k for k, (el, text, _h, _k) in enumerate(items) if not _taken_out(el, text)]
        shown = RL.labels([items[k][0] for k in at], styles, read(z, "word/numbering.xml"))
    except Exception:  # noqa: BLE001  numbering the app cannot read: the file reads as it did without it
        diag.swallowed()
        return {}
    out, open_ = {}, []                                      # open_: [(level, number)] of the numbered headings around this place
    for n, k in enumerate(at):
        el, text, _heading, kind = items[k]
        if kind != "text" or not text.strip():
            continue
        level = levels.get(RL._val(el.find(W + "pPr"), "pStyle"))
        typed = _typed(text)
        if typed:
            if level:                                        # inside Word's numbered headings it is one of them; alone it is as typed
                open_ = [x for x in open_ if x[0] < level]
                open_ += [(level, typed[0])] if open_ else []
            continue
        num = section(shown.get(n, ""))
        if not level:
            if "." in num:
                out[k] = num
            continue
        ended = [x for x in open_ if x[0] >= level]
        open_ = [x for x in open_ if x[0] < level]
        if num:
            open_.append((level, num))
            out[k] = num
        elif ended:
            out[k] = open_[-1][1] if open_ else ""
    return out


def carry(lines, numbers):
    """The passage of these paragraphs (one line each), with the number of each that has one (None: none)."""
    text = "\n".join(lines)
    if all(n is None for n in numbers):
        return text
    out, at = {}, 0
    for line, n in zip(lines, numbers):
        if n is not None:
            out[at] = n
        at += max(1, len(line.splitlines()))
    text = Numbered(text)
    text.numbers = out
    return text
