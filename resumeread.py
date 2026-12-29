"""A resume read by the headings of the team's blank template (4.369.0, RP-1 of claude/stationkeeper-tool-gaps-direction.md,
"Resumes and past performance check", open item 301; Nicholas's cards of 2026-12-28: "From your blank resume template", "The app
shows it, you decide"). It finds the text under each heading and never says whether that text is good enough.

lines(path) -> [Line]            the words of a Word file or a PDF, in reading order; CannotRead says why not
headings_in(lines) -> [(text, sure)]   what reads like a heading in a blank template, for him to correct
cells(lines, heads, renamed) -> {"top": [text], "cells": {heading id: {"st", "text", "maybe", "under"}}}
    heads: [{"id", "name"}]; renamed: {heading id: the words this one file has instead}
    st: TEXT, EMPTY (the heading with nothing under it) or MISSING (no such heading); maybe: a heading of the file that is close
    to a missing one, with the text under it. It is offered, never taken.
    top: what stands above the first heading (who it is, most often)
A heading stands on a line of its own, or before a colon, a tab, a dash or a wide gap; in a table it is a cell, with its text to the
right or, for a row of headings, below. Tracked changes are read as accepted. Text not yet filled in (Word's "Click or tap here")
is nothing. Page headers and footers are not read. No Qt; rules only (No AI); no file is changed and nothing leaves the PC."""
import collections
import difflib
import io
import os
import re
import unicodedata
import zipfile

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
MC = "{http://schemas.openxmlformats.org/markup-compatibility/2006}"
WORD, PDF = (".docx", ".docm", ".dotx", ".dotm"), (".pdf",)
READS = WORD + PDF
TEXT, EMPTY, MISSING = "text", "empty", "missing"
STYLE, BOLD, PLAIN = 3, 2, 0

# look: STYLE (a heading style), BOLD (all of a short line) or PLAIN; kind: what it looks like, to tell two lines alike; lead: the
# bold words a line starts with; box: the text boxes it is in; cell: (table, row, column) or None; title: a Title or Subtitle style
Line = collections.namedtuple("Line", "text look kind lead box cell title")
_SPLIT = re.compile(r"\t|:\s*|\s+[\u2013\u2014-]\s+")
_FILL = re.compile(r"^\W*$|^[\[<{(\u00ab].*[\]>})\u00bb]$|_{3,}")


class CannotRead(Exception):
    """The reason, in words for the page."""


def norm(text):
    """The words as compared: capitals, punctuation, a number in front and (continued) do not count."""
    t = unicodedata.normalize("NFKC", text or "").casefold().replace("&", " and ")
    t = re.sub(r"\(?\bcont(?:inued|'d|d)?\b\.?\)?\s*:?\s*$", "", t)
    t = re.sub(r"^\s*(?:\d+(?:\.\d+)*|[a-z])[.)]\s+", "", t)
    return " ".join(re.findall(r"[^\W_]+", t))


def _short(text):
    t = text.strip()
    return 0 < len(t) <= 70 and len(t.split()) <= 9 and not t.endswith((".", ",", ";"))


# ------------------------------------------------------------------ a Word file
def _on(el):
    return el is not None and (el.get(W + "val") or "true").lower() not in ("0", "false", "off", "none")


def _xml(data):
    from lxml import etree
    return etree.fromstring(data, etree.XMLParser(resolve_entities=False, no_network=True, huge_tree=True))


class _Word:
    def __init__(self, data):
        z = zipfile.ZipFile(io.BytesIO(data))
        names = set(z.namelist())
        self.styles = {}
        if "word/styles.xml" in names:
            for s in _xml(z.read("word/styles.xml")).iter(W + "style"):
                self.styles[s.get(W + "styleId")] = s
        self._seen, self.out, self.tables, self.boxes = {}, [], 0, 0
        self.body(_xml(z.read("word/document.xml")).find(W + "body"), (), None)

    def style(self, sid):
        """(a heading, a title, bold) of a style, with what it is based on."""
        if sid not in self._seen:
            self._seen[sid] = (False, False, False)                 # a style based on itself ends here
            s = self.styles.get(sid)
            if s is not None:
                up = s.find(W + "basedOn")
                h, t, b = self.style(up.get(W + "val")) if up is not None else (False, False, False)
                name = (s.find(W + "name").get(W + "val") or "").casefold() if s.find(W + "name") is not None else ""
                lvl, bold = s.find(f"{W}pPr/{W}outlineLvl"), s.find(f"{W}rPr/{W}b")
                h = (h if lvl is None else lvl.get(W + "val") != "9") or bool(re.match(r"heading \d", name))
                self._seen[sid] = (h, t or name in ("title", "subtitle"), b if bold is None else _on(bold))
        return self._seen[sid]

    def body(self, el, box, cell):
        for c in el:
            if c.tag == W + "p":
                self.para(c, box, cell)
            elif c.tag == W + "tbl":
                self.table(c, box)
            elif c.tag == W + "sdt":
                if not _on(c.find(f"{W}sdtPr/{W}showingPlcHdr")) and c.find(W + "sdtContent") is not None:
                    self.body(c.find(W + "sdtContent"), box, cell)
            elif c.tag in (W + "ins", W + "moveTo", W + "customXml", W + "smartTag"):
                self.body(c, box, cell)

    def _through(self, el, tag):
        for c in el:
            if c.tag == tag:
                yield c
            elif c.tag in (W + "sdt", W + "sdtContent", W + "customXml", W + "ins", W + "moveTo"):
                yield from self._through(c, tag)

    def table(self, tbl, box):
        self.tables += 1
        n, r = self.tables, -1
        for tr in self._through(tbl, W + "tr"):
            if tr.find(f"{W}trPr/{W}del") is not None:
                continue
            r += 1
            before = tr.find(f"{W}trPr/{W}gridBefore")
            col = int(before.get(W + "val") or 0) if before is not None else 0
            for tc in self._through(tr, W + "tc"):
                self.body(tc, box, (n, r, col))
                span = tc.find(f"{W}tcPr/{W}gridSpan")
                col += int(span.get(W + "val") or 1) if span is not None else 1

    def para(self, p, box, cell):
        ppr = p.find(W + "pPr")
        sid = ppr.find(W + "pStyle").get(W + "val") if ppr is not None and ppr.find(W + "pStyle") is not None else ""
        head, title, bold = self.style(sid)
        lvl = ppr.find(W + "outlineLvl") if ppr is not None else None
        head = head if lvl is None else lvl.get(W + "val") != "9"
        got, boxes = [], []
        self.words(p, bold, got, boxes)
        rows = [[]]
        for t, b in got:
            for i, part in enumerate(t.split("\n")):
                if i:
                    rows.append([])
                rows[-1].append((part, b))
        for row in rows:
            text = "".join(t for t, _b in row)
            if not text.strip():
                continue
            lead = ""
            for t, b in row:
                if t.strip() and not b:
                    break
                lead += t
            whole = lead.strip() == text.strip()
            look = STYLE if head else BOLD if whole and _short(text) else PLAIN
            self.out.append(Line(re.sub(r"[^\S\t]+", " ", text).strip(), look, (sid, whole), "" if whole else re.sub(r"[^\S\t]+", " ", lead).strip(), box, cell, title))
        for b in boxes:
            self.boxes += 1
            self.body(b, box + (self.boxes,), None)

    def words(self, el, bold, got, boxes):
        for c in el:
            if not isinstance(c.tag, str) or c.tag in (W + "del", W + "moveFrom", W + "pPr", W + "rPr", W + "instrText", W + "delText"):
                continue
            if c.tag == W + "r":
                rpr = c.find(W + "rPr")
                b = bold
                if rpr is not None:
                    if _on(rpr.find(W + "vanish")):
                        continue
                    if rpr.find(W + "rStyle") is not None:
                        b = b or self.style(rpr.find(W + "rStyle").get(W + "val"))[2]
                    if rpr.find(W + "b") is not None:
                        b = _on(rpr.find(W + "b"))
                self.words(c, b, got, boxes)
            elif c.tag == W + "t":
                got.append((c.text or "", bold))
            elif c.tag in (W + "tab", W + "ptab"):
                got.append(("\t", bold))
            elif c.tag in (W + "br", W + "cr"):
                got.append(("\n", bold))
            elif c.tag == W + "noBreakHyphen":
                got.append(("-", bold))
            elif c.tag == W + "txbxContent":
                boxes.append(c)
            elif c.tag == MC + "AlternateContent":                  # Word keeps an older copy of a text box: one of them
                pick = c.find(MC + "Choice")
                self.words(pick if pick is not None and pick.find(".//" + W + "t") is not None else c.find(MC + "Fallback") if c.find(MC + "Fallback") is not None else (), bold, got, boxes)
            elif c.tag == W + "sdt" and _on(c.find(f"{W}sdtPr/{W}showingPlcHdr")):
                continue
            else:
                self.words(c, bold, got, boxes)


# ------------------------------------------------------------------ a PDF
_BULLET = re.compile(r"^\s*(?:[-\u2013\u2014*\u2022\u25aa\u25cf\u25e6\u2023\u00b7\u27a2\uf0b7\uf0a7]|\(?(?:\d{1,2}|[a-z])[.)])\s", re.I)


def _wrapped(up, ln, width, left):
    """4.372.0 (D96): whether a line of a page goes on from the one above it: that one ran so far across the page that the next
    word had no room before the right margin (taken as wide as the left one), and this one is set the same way, right below it."""
    if len(up["segs"]) != 1 or len(ln["segs"]) != 1 or up["bold"] != ln["bold"] or abs(up["size"] - ln["size"]) > 0.5 or _BULLET.match(ln["text"]):
        return False
    a, b, high = up["box"], ln["box"], max(up["size"], 6)
    if not 0 < b[3] - a[3] <= 1.7 * high or not -0.5 * high <= b[0] - a[0] <= 3 * high:
        return False                                                # not the next line down, or set further to the left
    text = " ".join(ln["text"].split())
    if text.endswith(":") or _short(text) and (text.isupper() or text[:1].isupper()):
        return False                                                # it may be a heading in plain type: better a line too many than a heading lost
    word = (b[2] - b[0]) * len(text.split(" ")[0]) / max(1, len(text))
    return a[2] + 0.25 * high + word > width - left - 0.1 * high


def _pdf(path):
    import pagesent as PS
    doc = PS.read(path)
    furniture = PS.running(doc)
    said = collections.Counter(PS._norm(doc["pages"][i]["lines"][k]["text"]) for i, k in furniture)
    out = []
    for i, p in enumerate(doc["pages"]):
        up, left = None, min((ln["box"][0] for k, ln in enumerate(p["lines"]) if (i, k) not in furniture), default=0)
        for k, ln in enumerate(p["lines"]):
            text = "\t".join(s[2] for s in ln["segs"]) or " ".join(ln["text"].split())
            if (i, k) in furniture and (said[PS._norm(ln["text"])] > 1 or PS._PAGE_NO.match(ln["text"].strip())):
                continue                                            # a name standing alone at the top of page 1 is no page header
            if up is not None and _wrapped(up, ln, p["w"], left):
                text = out[-1].text + ("" if out[-1].text.endswith("-") else " ") + text
                out[-1] = out[-1]._replace(text=text, look=BOLD if ln["bold"] and _short(text) else PLAIN)
            else:
                out.append(Line(text, BOLD if ln["bold"] and _short(text) else PLAIN, (ln["bold"], round(ln["size"])), "", (), None, False))
            up = ln
    return out


def lines(path):
    ext = os.path.splitext(path)[1].lower()
    if ext == ".doc":
        raise CannotRead("It is a Word 97 to 2003 file. Save it as .docx in Word, then add that one.")
    if ext not in READS:
        raise CannotRead("Only Word files and PDFs are read here.")
    try:
        if ext in PDF:
            out = _pdf(path)
            if not out:
                raise CannotRead("It is a scan: a picture of a page with no words in it. Add the Word file, or a PDF made from it.")
            return out
        with open(path, "rb") as f:
            data = f.read()
        if data[:4] == b"\xd0\xcf\x11\xe0":
            raise CannotRead("It has a password. Take the password off in Word, then read it again.")
        return _Word(data).out
    except CannotRead:
        raise
    except FileNotFoundError:
        raise CannotRead("The file is not there any more.") from None
    except PermissionError:
        raise CannotRead("Another program has it open. Close it there, then read it again.") from None
    except Exception as e:  # noqa: BLE001  a damaged file: said on its row, the others are read
        raise CannotRead("It could not be opened. Open it in Word, save it and read it again.") from e


# ------------------------------------------------------------------ a blank template
def _label(ln, ls_at):
    """The words of a line that may be a heading, and how sure: 3 a heading style, 2 bold, 1 a table's label, 0 plain capitals or
    words before a colon; None when it is not one."""
    t = ln.text.split("\t")[0].strip()
    if ln.title or _FILL.search(t) or not re.search(r"[^\W\d_]{2}", t):
        return None
    if ln.look == STYLE:
        return t.rstrip(": "), 3
    if ln.look == BOLD:
        return t.rstrip(": "), 2
    if ln.lead and _short(ln.lead) and (ln.lead.endswith(":") or ln.text[len(ln.lead):len(ln.lead) + 1] in "\t:"):
        return ln.lead.rstrip(": \t"), 2
    if ln.cell and _short(t) and ln.cell[2] == 0 and len(ls_at[ln.cell]) == 1 and any(k[:2] == ln.cell[:2] and k[2] > 0 for k in ls_at):
        return t.rstrip(": "), 1
    if _short(t) and (t.isupper() or t.endswith(":")):
        return t.rstrip(": "), 0
    return None


def _by_cell(ls):
    at = {}
    for ln in ls:
        if ln.cell:
            at.setdefault(ln.cell, []).append(ln)
    return at


def headings_in(ls):
    at, got = _by_cell(ls), []
    for ln in ls:
        x = _label(ln, at)
        if x and norm(x[0]) and norm(x[0]) not in {norm(t) for t, _s in got}:
            got.append(x)
    best = max((s for _t, s in got), default=0)
    return [(t, s == best) for t, s in got]


# ------------------------------------------------------------------ a resume
def _match(ln, names):
    """(heading id, the words after it on the line) or None. names: {the words compared: heading id}."""
    if ln.title and ln.look != STYLE:
        return None
    hid = names.get(norm(ln.text))
    if hid:
        return hid, ""
    if ln.lead and names.get(norm(ln.lead)):
        return names[norm(ln.lead)], ln.text[len(ln.lead):].strip(" \t:\u2013\u2014-")
    m = _SPLIT.search(ln.text)
    hid = names.get(norm(ln.text[:m.start()])) if m else None
    return (hid, ln.text[m.end():].strip()) if hid else None


_SMALL = {"and", "of", "the", "or", "a", "in", "for", "to", "with"}


def _close(a, b):
    """How near two headings are, 0 when they are not."""
    wa, wb = ({w[:6] for w in norm(x).split() if w not in _SMALL} for x in (a, b))
    if not wa or not wb:
        return 0
    share = len(wa & wb) / min(len(wa), len(wb))
    like = difflib.SequenceMatcher(None, norm(a), norm(b)).ratio()
    best = max(share if share >= 0.5 else 0, like if like >= 0.75 else 0)
    return best + like / 100 if best else 0


def cells(ls, heads, renamed=None):
    renamed = {k: v for k, v in (renamed or {}).items() if v}
    names = {norm(h["name"]): h["id"] for h in heads if norm(h["name"])}
    names.update({norm(v): k for k, v in renamed.items() if any(h["id"] == k for h in heads) and norm(v) not in names})
    hit = [_match(ln, names) for ln in ls]
    looks = {}
    for ln, h in zip(ls, hit):
        if h:
            looks[h[0]] = max(looks.get(h[0], 0), ln.look)
    hit = [h if h and (ln.look or ln.lead or ln.cell or looks[h[0]] == PLAIN) else None for ln, h in zip(ls, hit)]     # a heading's word alone in the text
    at = _by_cell(ls)
    # a missing heading's near ones
    found, close = {h[0] for h in hit if h}, {}
    kinds = {ln.kind for ln, h in zip(ls, hit) if h}
    for i, ln in enumerate(ls):
        x = None if hit[i] else _label(ln, at)
        if not x:
            continue
        for h in heads:
            n = _close(x[0], h["name"]) if h["id"] not in found else 0
            if n:
                close.setdefault(h["id"], []).append((n, -i, x[0]))
    offers, taken = {}, set()
    for hid, xs in sorted(close.items(), key=lambda kv: -max(kv[1])[0]):
        best = next((x for x in sorted(xs, reverse=True) if x[1] not in taken), None)
        if best:
            taken.add(best[1]); offers[-best[1]] = (hid, best[2])
    # a row of headings: the text is below each
    across, by_row = {}, {}
    for ln, h in zip(ls, hit):
        if ln.cell:
            by_row.setdefault(ln.cell[:2], []).append((ln, h))
    for row, xs in by_row.items():
        if len(xs) > 1 and all(h and not h[1] and len(at[ln.cell]) == 1 for ln, h in xs):
            across[row] = {ln.cell[2]: h[0] for ln, h in xs}
    under, top, now, cols = {h: [] for h in found}, [], {}, {}
    offered = {hid: [] for hid, _t in offers.values()}

    def where(box):
        while box not in now and box:
            box = box[:-1]
        return now.get(box)
    any_yet = False
    for i, (ln, h) in enumerate(zip(ls, hit)):
        t = ln.cell[0] if ln.cell else None
        if ln.cell and ln.cell[:2] in across:
            cols[t] = across[ln.cell[:2]]
            now[ln.box] = (h[0], None); any_yet = True
            continue
        if h:
            cols.pop(t, None); any_yet = True
            now[ln.box] = (h[0], None)
            if h[1]:
                under[h[0]].append(h[1])
            continue
        if i in offers:
            hid, words = offers[i]
            was = where(ln.box)
            rest = ln.text[len(words):].strip(" \t:")
            if ln.kind in kinds or was is None or was[0] is None:          # it looks like the file's other headings: the text above ends here
                now[ln.box] = (None, hid); any_yet = True
            else:
                under[was[0]].append(ln.text)
                now[ln.box] = (was[0], hid)
            if rest:
                offered[hid].append(rest)
            continue
        if t in cols:
            c = max((c for c in cols[t] if c <= ln.cell[2]), default=None)
            if c is not None:
                under[cols[t][c]].append(ln.text)
                continue
        w = where(ln.box)
        if w is None:
            if not any_yet:
                top.append(ln.text)
            continue
        if w[0]:
            under[w[0]].append(ln.text)
        if w[1]:
            offered[w[1]].append(ln.text)
    out = {}
    maybe = {hid: words for hid, words in offers.values()}
    for h in heads:
        i = h["id"]
        text = "\n".join(x.replace("\t", "  ") for x in under.get(i, []) if x.strip()).strip()
        out[i] = {"st": (TEXT if text else EMPTY) if i in found else MISSING, "text": text, "maybe": maybe.get(i, ""), "under": "\n".join(offered.get(i, []))}
    return {"top": [x.replace("\t", "  ") for x in top[:8]], "cells": out}
