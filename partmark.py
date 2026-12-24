"""How a placed Quick Part remembers which one it is (QP-4 and QP-6, open item 269; his pick of 2026-12-23, "Remember it,
ask when unknown"). Every Quick Part a template gets carries one hidden bookmark, _SKP_<part>_<look>: <part> stays the
same through a rename, <look> changes when the part changes. A hidden bookmark goes into the document with the part, is
not in Word's bookmark list unless hidden ones are shown, and is not read by a screen reader. In a table part it stands
in the first cell, so the words can change; round everything else it holds the whole part, so the part can be replaced.

  mark(pkg, part, body)      the look of a Quick Part, as eight characters
  stamp(body, pid, look)     puts the bookmark in, in place of one already there
  tidy(path)                 a bookmark name is used once in a document: the second gets _2 after it
Nothing leaves the PC."""
import copy, hashlib, os, re, zipfile

from lxml import etree

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PREFIX = "_SKP_"
FULL = re.compile(r"^_SKP_([0-9a-f]{8})_([0-9a-f]{8})(?:_\d+)?$")
_q = lambda t: f"{{{W}}}{t}"


def short(text):
    return hashlib.sha256(str(text).encode("utf-8")).hexdigest()[:8]


def name(pid, look):
    return f"{PREFIX}{short(pid)}_{look}"


def _out(body):
    """Takes our bookmarks out of a part."""
    ids = set()
    for b in list(body.iter(_q("bookmarkStart"))):
        if (b.get(_q("name")) or "").startswith(PREFIX):
            ids.add(b.get(_q("id"))); b.getparent().remove(b)
    for b in list(body.iter(_q("bookmarkEnd"))):
        if b.get(_q("id")) in ids:
            b.getparent().remove(b)


def mark(pkg, part, body):
    """The same for the same content: Word's own save marks and our bookmark do not count, a picture counts by its file."""
    body = copy.deepcopy(body)
    _out(body)
    rels, pics = pkg.rels_of(part) if part else {}, []
    for el in body.iter():
        if not isinstance(el.tag, str):
            continue
        for a in list(el.attrib):
            if re.search(r"\}(rsid\w*|paraId|textId)$", a):
                del el.attrib[a]
            elif a.startswith(f"{{{R}}}"):
                _t, tgt, mode = rels.get(el.get(a), ("", "", ""))
                pics.append(tgt if mode == "External" else hashlib.sha256(pkg.raw.get(tgt) or b"").hexdigest())
                el.set(a, "")
    for el in list(body.iter(_q("lastRenderedPageBreak"), _q("proofErr"))):
        el.getparent().remove(el)
    return hashlib.sha256(etree.tostring(body, method="c14n") + "|".join(pics).encode()).hexdigest()[:8]


def stamp(body, pid, look, table=False):
    """table: the part is a table, so the bookmark stands in its first cell. Returns the bookmark's name, "" when the
    part has nowhere for one."""
    _out(body)
    ids = [int(b.get(_q("id"))) for b in body.iter(_q("bookmarkStart")) if (b.get(_q("id")) or "").isdigit()]
    n = str(max(ids, default=int(short(pid), 16) % 100000) + 1)
    a, z = etree.Element(_q("bookmarkStart")), etree.Element(_q("bookmarkEnd"))
    a.set(_q("id"), n); a.set(_q("name"), name(pid, look)); z.set(_q("id"), n)
    if table:
        t = body.find(f".//{_q('tbl')}")
        p = t.find(f".//{_q('p')}") if t is not None else None
        if p is None:
            return ""
        at = 1 if p.find(_q("pPr")) is not None else 0
        p.insert(at, a); p.insert(at + 1, z)
        return a.get(_q("name"))
    paras = [c for c in body if c.tag != _q("sectPr")]
    if not paras:
        return ""
    paras[0].addprevious(a); paras[-1].addnext(z)
    return a.get(_q("name"))


def read(xml):
    """[(part, look)] of the Quick Parts placed in a document part's xml."""
    out = []
    for n in re.findall(rb'w:name="(_SKP_[^"]*)"', xml):
        m = FULL.match(n.decode("ascii", "replace"))
        if m:
            out.append((m.group(1), m.group(2)))
    return out


def tidy(path):
    """Word keeps one bookmark of a name: every one after the first in the document, its headers and its footers gets a
    number of its own. Returns how many were renamed."""
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        want = [n for n in names if re.fullmatch(r"word/(document|header\d*|footer\d*)\.xml", n)]
        data = {n: z.read(n) for n in want}
    if sum(b.count(PREFIX.encode()) for b in data.values()) < 2:
        return 0
    seen, done, new = set(), 0, {}

    def one(m):
        nonlocal done
        whole = m.group(1).decode("ascii")
        got = FULL.match(whole)
        if not got:
            return m.group(0)
        base, k = PREFIX + got.group(1) + "_" + got.group(2), 1
        nm = whole
        while nm in seen:
            k += 1
            nm = f"{base}_{k}"
        seen.add(nm)
        done += nm != whole
        return b'w:name="' + nm.encode() + b'"'
    for n in sorted(want, key=lambda n: (n != "word/document.xml", n)):
        b = re.sub(rb'w:name="(_SKP_[^"]*)"', one, data[n])
        if b != data[n]:
            new[n] = b
    if new:
        tmp = path + ".part"
        try:
            with zipfile.ZipFile(path) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as out:
                for i in zin.infolist():
                    out.writestr(i, new.get(i.filename) or zin.read(i.filename))
            os.replace(tmp, path)
        finally:
            if os.path.exists(tmp):                    # stopped part-way: no half file left
                os.remove(tmp)
    return done
