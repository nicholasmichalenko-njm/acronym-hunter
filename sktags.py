"""Stationkeeper's own hidden tags in a Word file (HT-1, open item 274; claude/stationkeeper-hidden-tags-direction.md): the
hidden bookmarks whose names start with _SK, and the template's name in the file's properties. They help while the volume
is written and must not go out with it, so the delivery copy has none and Leftovers lists the ones still there. Word's own
bookmarks (_Toc for the contents, _Ref for cross-references) are never touched.

  found(path)   {bookmark name: how many}, every part of the file
  say(names)    a line for each kind of tag, for Leftovers
  strip(root)   takes them out of one part; returns how many
  PROPERTY      the names of the file properties that are ours
The macros take out the same ones (SKW_Output, Metadata Clean Copy). Nothing leaves the PC."""
import re
import zipfile

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
PREFIX = "_SK"
PROPERTY = re.compile(r"^(?:Stationkeeper|SK Template)")
KINDS = (("_SKP_", "which Quick Part a table, header, footer or cover came from"),
         ("_SKA", "that a table's row roles are set"),
         ("_SKH", "which section of our outline a heading is"),
         (PREFIX, "something Stationkeeper keeps track of"))            # last: any other name of ours


def found(path):
    from lxml import etree
    out = {}
    with zipfile.ZipFile(path) as z:
        for n in z.namelist():
            if not re.match(r"word/.*\.xml$", n):
                continue
            data = z.read(n)
            if PREFIX.encode() not in data:
                continue
            try:
                root = etree.fromstring(data, parser=etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False, huge_tree=False))
            except etree.XMLSyntaxError:                       # a damaged part: the others are still read
                continue
            for b in root.iter(W + "bookmarkStart"):
                nm = b.get(W + "name") or ""
                if nm.startswith(PREFIX):
                    out[nm] = out.get(nm, 0) + 1
    return out


def say(names):
    left, out = dict(names), []
    for start, what in KINDS:
        mine = [k for k in left if k.startswith(start)]
        n = sum(left.pop(k) for k in mine)
        if n:
            out.append(f"{n} hidden tag{'s' if n != 1 else ''} that say{'s' if n == 1 else ''} {what}")
    return out


def strip(root):
    n, open_ = 0, []                                    # open_: the ids of ours that have started and not ended
    for b in list(root.iter(W + "bookmarkStart", W + "bookmarkEnd")):
        i = b.get(W + "id")
        if b.tag == W + "bookmarkStart":
            if not (b.get(W + "name") or "").startswith(PREFIX):
                continue
            open_.append(i); n += 1
        elif i in open_:                                # another bookmark may have the same id: ours is the one that started
            open_.remove(i)
        else:
            continue
        b.getparent().remove(b)
    return n
