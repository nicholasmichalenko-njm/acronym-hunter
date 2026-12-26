"""The link between a document and the template it was made from (QP-2; open item 269).

A document made here used to be a copy of its template's content with nothing pointing back, so Word showed its author
the Normal template's Quick Parts and not the effort's. The link is Word's own: the attached template, an address outside
the file that the settings point at. The template's name goes in the file too (SK Template), because the address alone
stops meaning anything once the template is moved, and the name alone stays behind when someone attaches another
template: a tool that updates a document asks for both.

Word is not told to update the document's styles when it opens (linkStyles stays out): a document keeps its own.

  target, path_of   the address Word writes for a path, and back
  link              attaches a template to a document
  beside            a copy of the template in the document's folder, where Word looks when the address is not there
  attach            both, for a setup just written
  linked            the template a document is attached to
  name_in, name_of  the template name a document carries; the name a template goes by
Nothing leaves the PC."""
import filecmp, os, re, shutil, zipfile
from urllib.parse import quote, unquote
from xml.sax.saxutils import escape, unescape

from lxml import etree

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PR = "http://schemas.openxmlformats.org/package/2006/relationships"
KIND = R + "/attachedTemplate"
SETTINGS, RELS = "word/settings.xml", "word/_rels/settings.xml.rels"
TEMPLATES = (".dotx", ".dotm", ".dot")
NAME, VERSION = "SK Template", "SK Template Version"
# what Word's order puts before the attached template in the settings
BEFORE = ("writeProtection", "view", "zoom", "removePersonalInformation", "removeDateAndTime", "doNotDisplayPageBoundaries",
          "displayBackgroundShape", "printPostScriptOverText", "printFractionalCharacterWidth", "printFormsData", "embedTrueTypeFonts",
          "embedSystemFonts", "saveSubsetFonts", "saveFormsData", "mirrorMargins", "alignBordersAndEdges", "bordersDoNotSurroundHeader",
          "bordersDoNotSurroundFooter", "gutterAtTop", "hideSpellingErrors", "hideGrammaticalErrors", "activeWritingStyle", "proofState",
          "formsDesign")


def target(path):
    """The address Word writes for a template's path: file:///C:\\A%20B\\t.dotx."""
    return "file:///" + quote(path, safe="\\/:()!$&'+,;=@~-_.")


def path_of(address):
    s = str(address or "")
    return unquote(s[8:] if s.lower().startswith("file:///") else s)


def _parser():
    return etree.XMLParser(resolve_entities=False, no_network=True)


def _read(path, *names):
    try:
        with zipfile.ZipFile(path) as z:
            have = set(z.namelist())
            return [z.read(n) if n in have else b"" for n in names]
    except (OSError, zipfile.BadZipFile):
        return [b""] * len(names)


def linked(path):
    """The path of the template a document is attached to; "" when it has none."""
    s, rels = _read(path, SETTINGS, RELS)
    if not s or not rels:
        return ""
    el = etree.fromstring(s, _parser()).find(f"{{{W}}}attachedTemplate")
    rid = el.get(f"{{{R}}}id") if el is not None else None
    for r in etree.fromstring(rels, _parser()) if rid else ():
        if r.get("Id") == rid:
            return path_of(r.get("Target"))
    return ""


def _property(path, name):
    m = re.search(rf'name="{re.escape(name)}"[^>]*>\s*<vt:lpwstr>([^<]*)</vt:lpwstr>', _read(path, "docProps/custom.xml")[0].decode("utf-8", "replace"))
    return unescape(m.group(1)).strip() if m else ""


def name_in(path):
    """The template name a document carries ("" for none)."""
    return _property(path, NAME)


def name_of(template):
    """The name a template goes by: the one Stationkeeper gave it, else its file name."""
    return _property(template, NAME) or os.path.splitext(os.path.basename(template))[0]


def _attach(settings, rels, address):
    s = etree.fromstring(settings, _parser()) if settings else etree.Element(f"{{{W}}}settings", nsmap={"w": W, "r": R})
    x = etree.fromstring(rels, _parser()) if rels else etree.Element(f"{{{PR}}}Relationships", nsmap={None: PR})
    for el in s.findall(f"{{{W}}}attachedTemplate"):
        s.remove(el)
    for r in list(x):
        if r.get("Type") == KIND:
            x.remove(r)
    ids, n = {r.get("Id") for r in x}, 1
    while f"rId{n}" in ids:
        n += 1
    etree.SubElement(x, f"{{{PR}}}Relationship", Id=f"rId{n}", Type=KIND, Target=address, TargetMode="External")
    el = etree.Element(f"{{{W}}}attachedTemplate", nsmap={"r": R})
    el.set(f"{{{R}}}id", f"rId{n}")
    at = 0
    for i, c in enumerate(s):
        if isinstance(c.tag, str) and etree.QName(c).localname in BEFORE:
            at = i + 1
    s.insert(at, el)
    return [etree.tostring(t, xml_declaration=True, encoding="UTF-8", standalone=True) for t in (s, x)]


def _spare(path):
    """An empty file of ours beside this one, under a name nothing there has."""
    fd, tmp = __import__("workspace").temp_file(os.path.dirname(os.path.abspath(path)), "~sk", ".part")
    os.close(fd)
    return tmp


def link(path, template, version=None):
    """Attaches the template to the document and puts its name in the file. False, with nothing written, when the
    template is not there or is not a Word template (Word attaches .dotx, .dotm and .dot only)."""
    import prodtemplate as PT
    if os.path.splitext(template)[1].lower() not in TEMPLATES or not os.path.isfile(template):
        return False
    template = os.path.abspath(template)
    import partmark
    partmark.tidy(path)                                # QP-4: the same Quick Part in two sections is remembered in both
    settings, rels, ct = _read(path, SETTINGS, RELS, "[Content_Types].xml")
    if not ct or not settings:                         # not a Word file, or one with no settings part: left as it is
        return False
    new = dict(zip((SETTINGS, RELS), _attach(settings, rels, target(template))))
    tmp = _spare(path)
    try:
        with zipfile.ZipFile(path) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
            for i in zin.infolist():
                z.writestr(i, new.pop(i.filename, None) or zin.read(i.filename))
            for n, b in new.items():
                z.writestr(n, b)
        props = {NAME: name_of(template)}
        v = version if version is not None else _property(template, VERSION)
        if v:
            props[VERSION] = str(v)
        with open(tmp, "rb") as f:
            data = PT.with_properties(f.read(), props)
        with open(tmp, "wb") as f:
            f.write(data)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):                        # stopped part-way: no half file beside the document
            os.remove(tmp)
    return True


def beside(path, template):
    """A copy of the template in the document's own folder. Word looks there, and in no folder below it, when the
    template is not at its address: on another author's PC the synced folder has another path (seen in Word 2026-12-24).
    Returns the copy's path; "" when it could not be made. A different file of that name is never written over."""
    if os.path.splitext(template)[1].lower() not in TEMPLATES or not os.path.isfile(template):
        return ""                                      # a Word document is not attached, so a copy would do nothing
    to = os.path.join(os.path.dirname(os.path.abspath(path)), os.path.basename(template))
    tmp = ""
    try:
        if os.path.exists(to):
            return to if os.path.samefile(to, template) or filecmp.cmp(to, template, shallow=False) else ""
        tmp = _spare(to)
        shutil.copyfile(template, tmp)
        os.replace(tmp, to)
        return to
    except OSError:                                    # the setup itself is whole and attached
        import diag
        diag.swallowed()
        return ""
    finally:
        if tmp and os.path.exists(tmp):
            os.remove(tmp)


def attach(path, template, version=None):
    """link and beside, for a setup just written. A link that fails leaves the setup whole and not attached; it does not
    stop the run, which would lose the record of the setups already made."""
    try:
        done = link(path, template, version)
    except Exception:  # noqa: BLE001
        import diag
        diag.swallowed()
        done = False
    beside(path, template)
    return done
