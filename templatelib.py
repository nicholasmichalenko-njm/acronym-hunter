"""The template library (3.22.0): everything collected from templates and Word documents that can inform a template,
kept as format data on this PC.

Collect reads a .dotx, .dotm (as XML only; macros never run) or .docx once, never writing it, and lists what it carries
as items on shelves: styles (each with its whole definition, hidden text included), page setups, headers and footers,
heading numbering, list numbering, table looks by row role, the TOC, covers, back covers, Quick
Parts and fonts. The person confirms, renames or skips each item and tags the lot (use case, proposal type, program
type, customer); what they keep is saved at once, so a collection can stop and resume.

An item is saved as its values (a style's definition, a page setup's margins) or, for page designs and Quick Parts, as
the kept source file with the part's name, so its fields, pictures and anchored tables stay whole. The same values
already in the library match without asking; the same name with other values is kept as a variant, tagged; nothing is
overwritten. Items go into a standard being edited (Use in this standard), and a standard's template is built from them.

Kept in <config>\\template_library (index.json, items\\<id>.json and sources\\ for kept files): the team's data, never
in the program folder or the code, and carried by the Our data file. Nothing leaves the PC."""
import contextlib, copy, datetime, getpass, hashlib, json, os, re, shutil, uuid
from counted import s as _pl
from libparts import PartNames

FOLDER = "template_library"
SHELVES = (("style", "Styles"), ("page_setup", "Page setups"), ("hf", "Headers and footers"), ("heading_numbering", "Heading numbering"),
           ("list_numbering", "List numbering"), ("table_style", "Word table styles"), ("table_look", "Table looks"),
           ("toc", "Table of contents"), ("cover", "Covers"), ("backer", "Back covers"), ("quickpart", "Quick Parts"), ("font", "Fonts"),
           ("theme", "Themes (colors and fonts)"), ("hf_design", "Header and footer designs (whole)"),
           ("variables", "Base fonts and sizes"), ("part", "Section designs"), ("pagination", "Pagination schemes"),   # 3.33.0
           ("title", "Title pages"), ("cover_design", "Cover layouts"),                                         # 3.34.0
           ("matrix_view", "Matrix views"),                                                                     # 3.35.0
           ("section", "Sections"),                                                                             # 3.44.0
           ("captions", "Captions"))                                                                            # 3.49.0
THEME_SLOTS = ("dk1", "lt1", "dk2", "lt2", "accent1", "accent2", "accent3", "accent4", "accent5", "accent6", "hlink", "folHlink")
THEME_NAMES = {"dk1": "Text dark 1", "lt1": "Background light 1", "dk2": "Text dark 2", "lt2": "Background light 2",
               "accent1": "Accent 1", "accent2": "Accent 2", "accent3": "Accent 3", "accent4": "Accent 4", "accent5": "Accent 5",
               "accent6": "Accent 6", "hlink": "Hyperlink", "folHlink": "Followed hyperlink"}
SHELF = dict(SHELVES)
USES = ("RFP", "Page-limited RFP", "RFI", "Program document", "Customer document")
NAMED_KINDS = ("style", "page_setup", "hf", "table_style")     # 3.49.0: kinds whose name is what they are for
STATUSES = (("draft", "Draft"), ("approved", "Approved"), ("retired", "Retired"))     # 3.49.0: an item's status


def folder(config_dir):
    return os.path.join(__import__("effortset").base(config_dir), FOLDER)


def _now():
    return datetime.datetime.now().isoformat(timespec="minutes")


def _hash(values):
    """What makes two items the same: their values, without where a copy is kept (a kept file is named by its content,
    and a page design and a Quick Part carry their content's fingerprint)."""
    v = {k: x for k, x in values.items() if not str(k).startswith("_") and k not in ("source", "file")} if isinstance(values, dict) else values
    return hashlib.sha256(json.dumps(v, sort_keys=True, default=str).encode("utf-8")).hexdigest()[:16]


def _no_mark(values):
    return _hash({k: v for k, v in values.items() if k != "qformat" or not v})


def _stamp(p):
    """3.83.0: the index's time to the nanosecond and its size, so a save within the same clock tick (Windows keeps
    coarse times) still reads as a change."""
    try:
        st = os.stat(p)
        return (st.st_mtime_ns, st.st_size)
    except OSError:
        return None


class Library(PartNames):
    def __init__(self, config_dir):
        self.config_dir = config_dir
        self._at = folder(config_dir)
        self.items = []
        self.kits = []
        self._tx = None                                 # 3.49.0: a transaction in progress (see transaction())
        self._mtime = None
        self.load()

    @property
    def root(self):
        """4.32.0: the library of the set in use (an effort's own while it is open); read again when that changes."""
        now = folder(self.config_dir)
        if now != self._at and self._tx is None:
            self._at = now; self.load()
        return self._at

    def load(self):
        try:
            p = os.path.join(self._at, "index.json")
            self._mtime = _stamp(p)
            with open(p, encoding="utf-8") as f:
                d = json.load(f) or {}
            self.items = [i for i in d.get("items", []) if isinstance(i, dict) and i.get("id") and i.get("kind")]
            self.kits = [k for k in d.get("kits", []) if isinstance(k, dict) and k.get("id") and k.get("name")]
        except (OSError, ValueError):
            self.items, self.kits = [], []
        self._families()
        if any(i.get("kind") == "style" and not i.get("x49") for i in self.items):
            try:                                        # 4.109.0 (FS3): a kept style gets the 18 values from its Word definition
                __import__("stylecells").fill_library(self)
            except OSError:
                pass
        return self

    # ------------------------------------------------------------ 3.33.0 versions
    def _families(self):
        """Every item belongs to a family of versions (3.33.0). Items kept before then are folded in: a variant ('Heading 1
        (2)') joins the family of the item it varies, numbered in the order they were kept. Names stay as they were."""
        by = {i["id"]: i for i in self.items}
        changed = False
        for i in self.items:
            if i.get("family"):
                continue
            root, seen = i, set()
            while root.get("variant_of") and root["variant_of"] in by and root["id"] not in seen:
                seen.add(root["id"])
                root = by[root["variant_of"]]
            i["family"] = root["id"]
            i.setdefault("base_name", re.sub(r" \(\d+\)$", "", root.get("base_name") or root["name"]))
            changed = True
        fams = {}
        for i in self.items:
            fams.setdefault(i["family"], []).append(i)
        for its in fams.values():
            if all(x.get("version") for x in its):
                continue
            for n, x in enumerate(sorted(its, key=lambda x: (x.get("at") or "", x["id"] != x["family"])), 1):
                x["version"] = n
            changed = True
        if changed and self.items:
            try:
                self.save()
            except OSError:
                pass

    def family(self, iid):
        """The versions of an item's family, newest first."""
        i = self.get(iid)
        if i is None:
            return []
        return sorted((x for x in self.items if x.get("family") == i.get("family")), key=lambda x: -int(x.get("version") or 0))

    def latest(self, iid):
        f = self.family(iid)
        return f[0] if f else None

    def base_of(self, item):
        return item.get("base_name") or re.sub(r" \(\d+\)$", "", item["name"])

    def shown_name(self, item):
        """'Heading 1 v2: 11 pt body' as the library lists it."""
        ver = int(item.get("version") or 1)
        if ver == 1 and not item.get("label") and sum(1 for x in self.items if x.get("family") == item.get("family")) == 1:
            return item["name"]                         # a family of one, unlabelled: just its name
        return f"{self.base_of(item)} v{ver}" + (f": {item['label']}" if item.get("label") else "")

    def save_version(self, iid, values, label="", note="", who=None):
        """A new version of an item's family with these values (never over another). The same values as a version
        already kept return that version. Returns (item, state)."""
        i = self.get(iid)
        if i is None:
            return None, "missing"
        same = next((x for x in self.family(iid) if x.get("hash") == _hash(values)), None)
        if same is not None:
            return same, "same"
        item, _st = self._new(i["kind"], self.base_of(i), values, i.get("tags"), i.get("source", ""), i.get("summary", ""), who,
                              family=i["family"], label=label, note=note)
        return item, "version"

    def set_label(self, iid, label="", note=None):
        i = self.get(iid)
        if i is None:
            return False
        i["label"] = " ".join(str(label or "").split())[:80]
        if note is not None:
            i["note"] = str(note)[:400]
        self.save()
        return True

    def compare(self, a_id, b_id):
        """[(what, value in a, value in b)] for every value that differs between two items, flattened ('size',
        'levels 2 text')."""
        def flat(v, pre=""):
            out = {}
            if isinstance(v, dict):
                for k, x in v.items():
                    if str(k).startswith("_"):
                        continue
                    out.update(flat(x, f"{pre} {k}".strip()))
            elif isinstance(v, list):
                for n, x in enumerate(v, 1):
                    out.update(flat(x, f"{pre} {n}".strip()))
            else:
                out[pre or "value"] = v
            return out
        a = flat(self.values(self.get(a_id)) or {}) if self.get(a_id) else {}
        b = flat(self.values(self.get(b_id)) or {}) if self.get(b_id) else {}
        return [(k, a.get(k), b.get(k)) for k in sorted(set(a) | set(b)) if a.get(k) != b.get(k)]

    def save(self):
        if self._tx is not None:                        # 3.49.0: inside a transaction the index is written once, at its end
            return
        os.makedirs(os.path.join(self.root, "items"), exist_ok=True)
        p = os.path.join(self.root, "index.json")
        with open(p + ".tmp", "w", encoding="utf-8") as f:
            json.dump({"format": 1, "items": self.items, "kits": self.kits}, f, indent=1, ensure_ascii=False)
        os.replace(p + ".tmp", p)
        self._mtime = _stamp(p)

    # ------------------------------------------------------------ 3.49.0 all or nothing; another window's changes
    @contextlib.contextmanager
    def transaction(self):
        """Every change inside is kept together or not at all: the index is written once at the end; when anything
        raises, the items, kits and every value file and kept file written inside go back to how they were, and the
        error goes on to the caller. Nested use joins the outer one."""
        if self._tx is not None:
            yield self
            return
        tx = self._tx = {"items": copy.deepcopy(self.items), "kits": copy.deepcopy(self.kits), "files": []}
        try:
            yield self
            self._tx = None
            self.save()                                  # 4.363.0: inside the try, so an index that can't be written puts it all back too
        except BaseException:
            self._tx = None
            self.items, self.kits = tx["items"], tx["kits"]
            for path, old in reversed(tx["files"]):
                try:
                    if old is None:
                        os.remove(path)
                    else:
                        with open(path, "wb") as f:
                            f.write(old)
                except OSError:
                    pass
            raise

    def _wrote(self, path):
        """Called before a file is written inside a transaction: what to put back if it fails."""
        if self._tx is not None and path not in {p for p, _o in self._tx["files"]}:
            old = open(path, "rb").read() if os.path.isfile(path) else None
            self._tx["files"].append((path, old))

    def _write_values(self, iid, values):
        os.makedirs(os.path.join(self.root, "items"), exist_ok=True)
        p = os.path.join(self.root, "items", iid + ".json")
        self._wrote(p)
        with open(p + ".tmp", "w", encoding="utf-8") as f:
            json.dump(values, f, indent=1, ensure_ascii=False)
        os.replace(p + ".tmp", p)

    def fresh(self):
        """Reads the library again when another window (or a background job) saved it since this one read it.
        Returns True when it did."""
        p = os.path.join(self.root, "index.json")
        m = _stamp(p)
        if m != self._mtime and self._tx is None:
            self.load()
            return True
        return False

    # ------------------------------------------------------------ items
    def values(self, item):
        try:
            with open(os.path.join(self.root, "items", item["id"] + ".json"), encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError):
            return None

    def get(self, iid):
        return next((i for i in self.items if i["id"] == iid), None)

    def shelf(self, kind, use=None):
        return [i for i in self.items if i["kind"] == kind and (use is None or use in (i.get("tags") or {}).get("use", []))]

    def match(self, kind, name, values):
        """('same', item) when the library holds these values already; ('variant', item) for the same name with other
        values; ('new', None) otherwise."""
        h = _hash(values)
        named = lambda i: (i["name"].casefold() == (name or "").casefold() or (i.get("base_name") or "").casefold() == (name or "").casefold())
        same = next((i for i in self.items if i["kind"] == kind and i.get("hash") == h and (kind not in NAMED_KINDS or named(i))), None)
        if same:                                        # 3.49.0: a style, page setup or header is the same only under its own name
            return "same", same
        fam = [i for i in self.items if i["kind"] == kind and named(i)]
        if not fam and kind == "quickpart":             # QP-1: one renamed here, met again under the name its file has
            fam = [i for i in self.items if i["kind"] == kind and (name or "").casefold() in [w.casefold() for w in i.get("was") or []]]
        var = max(fam, key=lambda i: int(i.get("version") or 0)) if fam else None      # 3.33.0: the family's newest version
        if var and kind == "style" and _no_mark(values) == _no_mark(self.values(var) or {}):
            return "same", var                          # 4.378.0 (D106): only the Styles gallery mark, which every style made here has
        return ("variant", var) if var else ("new", None)

    def add(self, kind, name, values, tags=None, source="", summary="", who=None):
        """Keeps an item, or returns the one already holding these values. A name taken with other values becomes a
        variant ('Heading 1 (2)'), tagged. Returns (item, state)."""
        state, hit = self.match(kind, name, values)
        if state == "same":
            t = hit.setdefault("tags", {})                      # the same item met again: its tags grow
            for k, v in (tags or {}).items():
                if isinstance(v, list):
                    t[k] = sorted(set(t.get(k, [])) | set(v))
                elif v and not t.get(k):
                    t[k] = v
            self.save()
            return hit, "same"
        if state == "variant":                                  # 3.33.0: another version of that family
            item, _st = self._new(kind, self.base_of(hit), values, tags, source, summary, who, family=hit["family"])
            item["variant_of"] = hit["id"]
            self.save()
            return item, "variant"
        return self._new(kind, name, values, tags, source, summary, who)

    def add_copy(self, kind, name, values, tags=None, summary="", who=None):
        """4.175.0: a new item that holds values another item may already hold (Add... on a standards page: a copy to change)."""
        return self._new(kind, name, values, tags, "", summary, who)[0]

    def _new(self, kind, name, values, tags=None, source="", summary="", who=None, family=None, label="", note=""):
        ver = 1 + max([int(i.get("version") or 0) for i in self.items if family and i.get("family") == family] or [0])
        shown = name if ver == 1 else f"{name} v{ver}"
        while ver > 1 and any(i["kind"] == kind and i["name"].casefold() == shown.casefold() for i in self.items):
            shown += "+"
        iid = uuid.uuid4().hex[:12]
        item = {"id": iid, "kind": kind, "name": shown, "base_name": name, "hash": _hash(values),
                "tags": copy.deepcopy(tags or {}), "source": os.path.basename(source or ""), "summary": (summary or "")[:300],
                "variant_of": "", "at": _now(), "by": who or getpass.getuser(),
                "family": family or iid, "version": ver, "label": " ".join(str(label or "").split())[:80], "note": str(note or "")[:400]}
        kin = next((i for i in self.items if family and i.get("family") == family and i.get("menu")), None)
        if kin is not None:
            item["menu"] = dict(kin["menu"])            # QP-1: a new version stays in the menu its family is in
        self._write_values(item["id"], values)
        self.items.append(item)
        self.save()
        return item, "new"

    def update(self, iid, values):
        """New values for an item (its edit); the item keeps its name, tags and id."""
        i = self.get(iid)
        if i is None or not isinstance(values, dict):
            return False
        self._write_values(iid, values)
        i["hash"] = _hash(values)
        i["edited"] = _now()
        if i["kind"] == "style":
            i["summary"] = _summary_style(values)
        self.save()
        return True

    def set_pages(self, iid, pages, how="typed"):
        """3.32.0: a Quick Part's pages, measured by Word on this PC or typed. Kept on the item (not its values, so the
        same Quick Part met again still matches). pages None takes them off."""
        i = self.get(iid)
        if i is None:
            return False
        if pages is None:
            for k in ("pages", "pages_how", "pages_at"):
                i.pop(k, None)
        else:
            i["pages"] = max(1, int(pages))
            i["pages_how"] = "measured" if how == "measured" else "typed"
            i["pages_at"] = _now()
        self.save()
        return True

    def pages_of(self, iid=None, name=None, kind="quickpart"):
        """The pages of a library item by id, or by name on its shelf; None when not measured or typed."""
        i = self.get(iid) if iid else next((x for x in self.items if x["kind"] == kind and x["name"].casefold() == str(name or "").casefold()), None)
        return int(i["pages"]) if i is not None and i.get("pages") else None

    def rename(self, iid, name):
        i = self.get(iid)
        if i is None or not " ".join(str(name).split()):
            return False
        new = " ".join(str(name).split())[:80]
        if i["kind"] == "quickpart":                    # QP-1: the whole family takes the name, the one Word shows
            if not self.rename_family(i, new):
                return False
        else:
            i["name"] = new
        self.save()
        return True

    def tag(self, iid, **tags):
        i = self.get(iid)
        if i is None:
            return False
        i.setdefault("tags", {}).update({k: v for k, v in tags.items()})
        self.save()
        return True

    def remove(self, iid):
        i = self.get(iid)
        if i is None:
            return False
        self.items.remove(i)
        for k in self.kits:
            k["items"] = [x for x in k["items"] if x != iid]
        if self._tx is None:                            # 3.49.0: inside a transaction the file stays until it is kept
            try:
                os.remove(os.path.join(self.root, "items", iid + ".json"))
            except OSError:
                pass
        self.save()
        return True

    # ------------------------------------------------------------ 3.23.0 kits
    def add_kit(self, name, item_ids, tags=None, categories=None):
        """A named set of items ("Space Force page-limited RFP"): start a standard from it and change only what the
        effort needs. categories: {Quick Part item id: category}. Returns the kit."""
        name = " ".join(str(name or "").split())[:80]
        ids = [i for i in item_ids if self.get(i)]
        if not name or not ids:
            return None
        k = next((x for x in self.kits if x["name"].casefold() == name.casefold()), None)
        if k is None:
            k = {"id": uuid.uuid4().hex[:12], "name": name, "items": [], "tags": {}, "categories": {}, "at": _now()}
            self.kits.append(k)
        k["items"] = list(dict.fromkeys(k["items"] + ids))
        k["tags"].update(tags or {})
        k["categories"].update({a: b for a, b in (categories or {}).items() if a in k["items"]})
        self.save()
        return k

    def kit(self, kid):
        return next((k for k in self.kits if k["id"] == kid), None)

    def remove_kit(self, kid):
        n = len(self.kits)
        self.kits = [k for k in self.kits if k["id"] != kid]
        self.save()
        return len(self.kits) < n

    def keep_file(self, path_or_bytes, name):
        """A kept copy of a source file or a page design (content-named, once). Returns its file name in sources."""
        b = path_or_bytes if isinstance(path_or_bytes, (bytes, bytearray)) else open(path_or_bytes, "rb").read()
        stem = re.sub(r"[^A-Za-z0-9_-]+", "_", os.path.splitext(name)[0])[:40] or "part"
        ext = os.path.splitext(name)[1].lower() or ".docx"
        fn = f"{stem}_{hashlib.sha256(b).hexdigest()[:10]}{ext}"
        d = os.path.join(self.root, "sources")
        os.makedirs(d, exist_ok=True)
        if not os.path.isfile(os.path.join(d, fn)):
            self._wrote(os.path.join(d, fn))
            with open(os.path.join(d, fn), "wb") as f:
                f.write(b)
        return fn

    def source_path(self, fn):
        return os.path.join(self.root, "sources", fn)


# ------------------------------------------------------------------ collecting from a file
def _summary_style(d):
    bits = []
    if d.get("font"):
        bits.append(str(d["font"]))
    if d.get("size"):
        bits.append(f"{d['size']:g} pt" if isinstance(d["size"], (int, float)) else f"{d['size']} pt")
    for k, t in (("bold", "bold"), ("italic", "italic"), ("caps", "all caps"), ("hidden", "hidden text")):
        if d.get(k):
            bits.append(t)
    if d.get("color") and str(d["color"]).upper() not in ("AUTO", "000000"):
        bits.append(f"color {d['color']}")
    if d.get("before") or d.get("after"):
        bits.append(f"{d.get('before') or 0:g} pt before, {d.get('after') or 0:g} pt after" if isinstance(d.get("before") or 0, (int, float))
                    and isinstance(d.get("after") or 0, (int, float)) else "spacing set")
    if d.get("based_on"):
        bits.append(f"based on {d['based_on']}")
    return ", ".join(bits) or "defined"


def fonts_of(style_defs, path=None, data=None):
    """Every font named by the styles and the file's font table."""
    out = {str(d.get("font")) for d in style_defs.values() if d.get("font") and not str(d.get("font")).startswith("+")}
    try:
        import zipfile, io
        z = zipfile.ZipFile(io.BytesIO(data) if data is not None else path)
        if "word/fontTable.xml" in z.namelist():
            out |= set(re.findall(r'<w:font w:name="([^"]+)"', z.read("word/fontTable.xml").decode("utf-8", "replace")))
    except Exception:                                   # noqa: BLE001  a font table that cannot be read adds nothing
        pass
    return sorted(f for f in out if f and len(f) < 64)


def read_theme(xml):
    """{"name", "colors": {slot: hex}, "major", "minor", "xml"} from a theme part (theme1.xml), or None."""
    if not xml or "clrScheme" not in xml:
        return None
    colors = {}
    for slot in THEME_SLOTS:
        m = re.search(rf"<a:{slot}>\s*<a:(?:srgbClr val|sysClr val=\"[^\"]*\" lastClr)=\"([0-9A-Fa-f]{{6}})\"", xml)
        if m:
            colors[slot] = m.group(1).upper()
    nm = re.search(r'<a:theme [^>]*name="([^"]*)"', xml)
    maj = re.search(r"<a:majorFont>\s*<a:latin typeface=\"([^\"]*)\"", xml)
    mnr = re.search(r"<a:minorFont>\s*<a:latin typeface=\"([^\"]*)\"", xml)
    return {"name": nm.group(1) if nm else "Theme", "colors": colors, "major": maj.group(1) if maj else "",
            "minor": mnr.group(1) if mnr else "", "xml": xml}


def theme_of_file(path=None, data=None):
    """The theme a .thmx, template or document carries (read once), or None."""
    import io, zipfile
    try:
        z = zipfile.ZipFile(io.BytesIO(data) if data is not None else path)
        names = z.namelist()
        part = next((n for n in ("theme/theme/theme1.xml", "word/theme/theme1.xml") if n in names), None)
        part = part or next((n for n in names if re.match(r"(word/)?theme/(theme/)?theme\d*\.xml$", n)), None)
        return read_theme(z.read(part).decode("utf-8", "replace")) if part else None
    except Exception:                                   # noqa: BLE001  not a package
        return None


def theme_summary(t):
    return (f"headings {t['major'] or '(none)'}, body {t['minor'] or '(none)'}; "
            + ", ".join(f"{THEME_NAMES[k]} #{v}" for k, v in t["colors"].items() if k.startswith("accent")))


class Card:
    """One group of found items to confirm: [{"kind", "name", "values", "summary", "state", "match", "keep"}]."""

    def __init__(self, key, title, items, note=""):
        self.key, self.title, self.items, self.note = key, title, items, note


def collect(path, std, lib, installed_fonts=None):
    """Reads the file once (never writing it) and returns ([Card], error). Each item says whether the library has it
    already (same), has the name with other values (variant) or not (new); 'keep' starts ticked for new and variant."""
    import prodlearn as PL
    import prodquickparts as QP
    if path.lower().endswith(".thmx"):                  # a theme file: its colors and fonts only
        t = theme_of_file(path)
        if not t:
            return [], "That file holds no theme."
        st, hit = lib.match("theme", t["name"], t)
        return [Card("theme", "Theme: colors and fonts", [{"kind": "theme", "name": t["name"], "values": t, "summary": theme_summary(t),
                                                           "state": st, "match": hit["name"] if hit else "", "keep": st != "same"}],
                     "Word's 12 theme colors (the palette in every color picker) and the heading and body theme fonts.")], ""
    tmp_parts = os.path.join(lib.root, "_collecting")
    shutil.rmtree(tmp_parts, ignore_errors=True)
    os.makedirs(tmp_parts, exist_ok=True)
    raw = open(path, "rb").read()
    ln = PL.learn(path, std, data=raw, parts_dir=tmp_parts)
    if ln.error:
        return [], ln.error
    cards = []

    def item(kind, name, values, summary):
        st, hit = lib.match(kind, name, values)
        return {"kind": kind, "name": name, "values": values, "summary": summary, "state": st,
                "match": hit["name"] if hit else "", "keep": st != "same"}

    layer = {k: a["layer"] for k, a in ln.areas.items()}
    sd = (layer.get("styles") or {}).get("style_defs") or {}
    groups = (("Headings", lambda n: n.lower().startswith("heading") or n.lower() == "title"),
              ("Captions and TOC", lambda n: n.lower().startswith(("caption", "toc", "table of figures"))),
              ("Hidden text", lambda n: bool(sd[n].get("hidden"))),
              ("Lists", lambda n: "list" in n.lower()),
              ("Headers and footers", lambda n: n.lower() in ("header", "footer")),
              ("Body and the rest", lambda n: True))
    placed = set()
    for title, test in groups:
        names = [n for n in sorted(sd) if n not in placed and test(n)]
        placed |= set(names)
        if names:
            cards.append(Card("styles:" + title, f"Styles: {title.lower()} ({len(names)})",
                              [item("style", n, sd[n], _summary_style(sd[n])) for n in names]))
    va = {k: v for k, v in ((layer.get("variables") or {}).get("variables") or {}).items() if v not in (None, "")}
    if va:
        cards.append(Card("variables", "Base fonts and sizes", [item("variables", f"{os.path.splitext(os.path.basename(path))[0]} fonts and sizes", va,
                          ", ".join(f"{k.replace('_', ' ')} {v}" for k, v in list(va.items())[:8]))],
                          "The body, table and caption fonts and sizes, spacing and margins that drive the styles."))
    ps = (layer.get("pages") or {}).get("page_setups") or {}
    if ps:
        cards.append(Card("pages", f"Page setups ({len(ps)})", [item("page_setup", k, v, ", ".join(f"{a} {b}" for a, b in v.items()))
                                                               for k, v in ps.items()]))
    hf = (layer.get("headers") or {}).get("hf_layouts") or {}
    if hf:
        cards.append(Card("headers", f"Headers and footers ({len(hf)} parts)",
                          [item("hf", k, v, f"header: {v.get('header') or 'empty'}; footer: {v.get('footer') or 'empty'}") for k, v in hf.items()],
                          "Each is a design: the number style comes from the pagination structure, so one footer serves every part."))
    hn = (layer.get("heading_numbering") or {}).get("heading_numbering")
    if hn:
        cards.append(Card("heading_numbering", "Heading numbering", [item("heading_numbering", "Heading numbering", hn,
                          "; ".join(f"{l['style']} {l['text']}" for l in hn.get("levels", [])[:4]))]))
    lnn = (layer.get("list_numbering") or {}).get("list_numbering")
    if lnn:
        cards.append(Card("list_numbering", f"List numbering ({len(lnn.get('lists', []))})",
                          [item("list_numbering", l["name"], l, ", ".join(f"{v['style']} {v['text']}" for v in l["levels"][:3])) for l in lnn.get("lists", [])]))
    rt = (layer.get("tables") or {}).get("row_types") or {}
    if rt:
        cards.append(Card("tables", "Table looks by row role", [item("table_look", "Table looks", layer["tables"],
                          "; ".join(f"{r}: fill {lk.get('fill') or 'none'}" for r, lk in rt.items()))],
                          "Caption row, header, body, notes row and the rest, each with its fill, text and borders."))
    toc = (layer.get("toc") or {}).get("toc")
    if toc:
        cards.append(Card("toc", "Table of contents", [item("toc", "Table of contents", toc, " ".join(toc.get("switches", [])))]))
    pp = (layer.get("page_parts") or {}).get("page_parts") or {}
    pages = []
    for where, fn in pp.items():
        b = open(os.path.join(tmp_parts, fn), "rb").read()
        h = hashlib.sha256(b).hexdigest()[:16]
        pages.append(item("cover" if where == "cover" else "backer", f"{os.path.splitext(os.path.basename(path))[0]} {where}",
                          {"file": fn, "sha": h, "_tmp": os.path.join(tmp_parts, fn)},
                          "the page as built: pictures, tables over them, text boxes and placeholders kept whole"))
    if pages:
        cards.append(Card("pages_design", "Cover and back cover", pages))
    try:
        qps = QP.read(path)
    except Exception:                                   # noqa: BLE001
        qps = []
    if qps:
        h = hashlib.sha256(raw).hexdigest()[:10]
        cards.append(Card("quickparts", f"Quick Parts ({len(qps)})",
                          [item("quickpart", e["name"], {"entry": e["name"], "category": e["category"] or "", "gallery": e["gallery"] or "",
                                                         "source_sha": h, "description": e.get("description") or ""},
                                f"{e['category'] or 'no category'} / {QP.gallery_name(e['gallery'])}"
                                + (f", {e['pictures']} picture{_pl(e['pictures'])}" if e["pictures"] else "") + (f": {e['text'][:80]}" if e.get("text") else ""))
                           for e in qps],
                          "Copied whole when used: field codes, content controls, pictures and the styles they use."))
    try:                                                # 3.24.0: each part's header and footer, kept whole
        from prodengine.engine.pkg import Package
        from prodengine.pe import hf as H
        des = H.designs_of(Package.from_bytes(raw, os.path.basename(path)), std)
    except Exception:                                   # noqa: BLE001
        des = {}
    if des:
        stem = os.path.splitext(os.path.basename(path))[0]
        cards.append(Card("hf_designs", f"Header and footer designs, whole ({len(des)} parts)",
                          [item("hf_design", f"{stem} {k}", dict(v, part=k),
                                f"{k}: header and footer as built (tables at their inch widths, tab stops, pictures, fields)")
                           for k, v in des.items()],
                          "Kept exactly as built. The page numbers' style comes from the pagination structure, so a design serves any part."))
    th = theme_of_file(data=raw)
    if th:
        cards.append(Card("theme", "Theme: colors and fonts", [item("theme", th["name"], th, theme_summary(th))],
                          "Word's 12 theme colors (the palette in every color picker) and the heading and body theme fonts."))
    fonts = fonts_of(sd, data=raw)
    if fonts:
        inst = {f.casefold() for f in (installed_fonts or [])}
        cards.append(Card("fonts", f"Fonts ({len(fonts)})", [item("font", f, {"font": f}, ("installed on this PC" if f.casefold() in inst else
                          "NOT installed on this PC") if installed_fonts is not None else "") for f in fonts]))
    return cards, ""


def save_collected(lib, path, cards, tags=None, who=None, quickparts=None):
    """Keeps the ticked items of the cards (names as the person left them). Returns {"new", "same", "variant"}.
    quickparts (3.32.0): a list that gets the ids of the Quick Parts kept, to measure their pages."""
    counts = {"new": 0, "same": 0, "variant": 0}
    with lib.transaction():                             # 3.49.0: all or nothing
        _save_cards(lib, path, cards, tags, who, quickparts, counts)
    return counts


def _save_cards(lib, path, cards, tags, who, quickparts, counts):
    kept_source = None
    for c in cards:
        for it in c.items:
            if not it.get("keep"):
                continue
            values = dict(it["values"])
            if it["kind"] in ("cover", "backer"):
                values["file"] = lib.keep_file(values.pop("_tmp"), values["file"])
            if it["kind"] == "quickpart":
                kept_source = kept_source or lib.keep_file(path, os.path.basename(path))
                values["source"] = kept_source
            _item, st = lib.add(it["kind"], it["name"], values, tags=tags, source=path, summary=it.get("summary", ""), who=who)
            counts[st] += 1
            if quickparts is not None and it["kind"] == "quickpart" and not _item.get("pages"):
                quickparts.append(_item["id"])


def cleanup(lib):
    """The work folder of a collection, taken away when it closes."""
    shutil.rmtree(os.path.join(lib.root, "_collecting"), ignore_errors=True)


# ------------------------------------------------------------------ into a standard
def use_kit(lib, kid, work):
    """Every item of a kit into the standard being edited, in the order kept. Returns what it changed, in words."""
    k = lib.kit(kid)
    if k is None:
        return []
    out = []
    for iid in k["items"]:
        s = use_in_standard(lib, iid, work, (k.get("categories") or {}).get(iid, ""))
        if s:
            out.append(s)
    return out


def use_in_standard(lib, iid, work, category=""):
    """Puts a library item into a standard being edited (a layer dict). Returns what it changed, in words."""
    it = lib.get(iid)
    v = lib.values(it) if it else None
    if v is None:
        return ""
    if it["kind"] == "quickpart":                       # QP-1: its name and place in Word are the item's
        v = dict(v, _name=lib.base_of(it), _menu=lib.menu_of(it))
    return use_values(lib.config_dir, it["kind"], it.get("base_name") or it["name"], v, work, category,
                      file_path=lib.source_path)


def use_values(config_dir, k, name, v, work, category="", file_path=None, src=""):
    """3.25.0: puts one item's values into a standard being edited, from the library or straight from a file being
    imported (file_path finds a kept cover's file; src is the file a Quick Part comes from). Returns what it changed."""
    v = dict(v) if isinstance(v, dict) else v
    if k == "style":
        work.setdefault("style_defs", {})[name] = {x: y for x, y in v.items()}
        return f"style {name}"
    if k == "part":                                     # 3.26.0: a part design onto the part named by category
        import partdesigns as PD
        key = category or v.get("part", "body")
        pf = ""
        if v.get("page_file") and key in ("cover", "backer"):
            import prodparts as PP
            pdir = PP.parts_dir(config_dir)
            os.makedirs(pdir, exist_ok=True)
            if not os.path.isfile(os.path.join(pdir, v["page_file"])):
                shutil.copyfile(file_path(v["page_file"]), os.path.join(pdir, v["page_file"]))
            pf = v["page_file"]
        return PD.apply_design(work, v, key, pf)
    if k == "variables":
        work.setdefault("variables", {}).update({x: y for x, y in v.items() if y not in (None, "")})
        return "base fonts and sizes"
    if k == "page_setup":
        work.setdefault("page_setups", {})[name] = v
        return f"page setup {name}"
    if k == "hf":
        work.setdefault("hf_layouts", {})[name] = v
        return f"headers and footers for {name}"
    if k == "heading_numbering":
        work["heading_numbering"] = v
        return "heading numbering"
    if k == "pagination":                               # 3.33.0: a pagination scheme: the parts, their numbers and restarts
        work["pagination"] = copy.deepcopy(v)
        return f"pagination scheme {name}"
    if k == "list_numbering":
        ln = work.setdefault("list_numbering", {"on": False, "lists": []})
        ln["lists"] = [l for l in ln.get("lists", []) if l.get("name") != v.get("name")] + [v]
        return f"list {v.get('name')}"
    if k == "table_style":                              # QP-1, his rule 2026-12-23: "We can't use the word table styles"
        return ""
    if k == "table_look":                       # 3.32.1: each role's look goes over what the standard has, not in its place
        import prodrules as PRL
        for top, val in v.items():
            if isinstance(val, dict) and isinstance(work.get(top), dict):
                for role, look in val.items():
                    have = work[top].get(role)
                    work[top][role] = dict(copy.deepcopy(have), **look) if isinstance(have, dict) and isinstance(look, dict) else copy.deepcopy(look)
            else:
                work[top] = copy.deepcopy(val)
        PRL.repair_rows(work)
        return "table looks"
    if k == "toc":
        work["toc"] = v
        return "table of contents"
    if k in ("cover", "backer", "title"):                # 3.34.0: title pages too
        import prodparts as PP
        pdir = PP.parts_dir(config_dir)
        os.makedirs(pdir, exist_ok=True)
        if not os.path.isfile(os.path.join(pdir, v["file"])):
            shutil.copyfile(v.get("_tmp") or file_path(v["file"]), os.path.join(pdir, v["file"]))
        work.setdefault("page_parts", {})[k] = v["file"]
        return f"{ {'cover': 'cover', 'backer': 'back cover', 'title': 'title page'}[k] } {name}"
    if k == "section":                                   # 3.44.0: a Word section: its page setup; its header and footer on a part
        pg = dict(v.get("page") or {})
        key = "section_" + re.sub(r"[^a-z0-9]+", "_", (name or "section").lower()).strip("_")
        work.setdefault("page_setups", {})[key] = dict(pg, name=name or pg.get("name", "Section"))
        said = f"page setup {name}"
        if category and (v.get("header") or v.get("footer")):
            work.setdefault("hf_designs", {})[category] = {x: v[x] for x in ("header", "footer", "header_media", "footer_media") if x in v}
            said += f", with its header and footer on the {category} part"
        return said
    if k == "hf_design":
        part = category or v.get("part", "body")
        work.setdefault("hf_designs", {})[part] = {x: v[x] for x in ("header", "footer", "header_media", "footer_media") if x in v}
        return f"header and footer design for {part}"
    if k == "captions":                                 # 3.49.0: the caption rules (label, place, numbering)
        work["captions"] = copy.deepcopy(v.get("captions") or [])
        return "captions"
    if k == "theme":
        work["theme"] = {"name": v.get("name", ""), "xml": v.get("xml", "")}
        return f"theme {v.get('name', '')}"
    if k == "quickpart":
        import prodparts as PP
        pdir = PP.parts_dir(config_dir)
        os.makedirs(pdir, exist_ok=True)
        if not v.get("source") and src:
            import prodquickparts as QP
            v["source"] = QP.keep_source(config_dir, src)
        if not os.path.isfile(os.path.join(pdir, v["source"])):
            shutil.copyfile(file_path(v["source"]), os.path.join(pdir, v["source"]))
        qp = work.setdefault("quick_parts", {"one_gallery": False, "entries": []})
        cat, gal = v.pop("_menu", None) or (v.get("category", ""), v.get("gallery", ""))
        e = {"name": v.pop("_name", "") or v["entry"], "entry": v["entry"], "entry_category": v.get("category", ""), "category": category or cat,
             "gallery": gal, "description": v.get("description", ""), "source": v["source"]}
        qp["entries"] = [x for x in qp.get("entries", []) if not ((x.get("entry") or x.get("name")) == e["entry"] and x.get("source") == e["source"])] + [e]
        return f"Quick Part {v['entry']}"
    return ""
