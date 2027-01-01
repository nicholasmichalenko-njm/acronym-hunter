"""Drafts by volume (4.4.0; claude/stationkeeper-drafts-plan-4.4.md, decisions 6 and 7 of
claude/stationkeeper-releases-4.3-to-4.5-decisions-2026-11-10.md).

Each volume of the response structure has a folder, usually a SharePoint library synced to this PC (workspace
"draft_folders"). 4.174.0 (DH5): the drafts themselves are read from Documents only (the documents marked Draft); the
newest Word file in a volume's folder is offered to Documents (draftoffer.py), never read from the folder.

volumes(M) / folders(ws) / set_folder(ws, volume, folder) / newest(folder) / drafts(ws, M)
read_all(M, ws, rec, std, wpp): every volume's draft read by the outline (setupread.read), each read kept in the record.
check_acronyms(ws, M, entries): every volume's draft against the effort's list (acrfix.check).
send_unlisted(s, volume, report, path=None): a term not in the list goes back to Acros & Abs, marked "From our drafts:
    <volume>", kept at its places in the draft (places) with its uses as its count (4.187.7).
places(path, volume, terms) -> {term: ["From our drafts: <volume> | section '...', para a-b"]}; chunk_label(path, loc).
pending(s): the terms from our drafts still to decide there. Rules only; nothing leaves the PC."""
import datetime
import os

KEY = "draft_folders"
FROM = "From our drafts"
# 4.144.3 (Nicholas 2026-12-07: "Drafts are really just the documents we place in there as drafts"): with no response
# structure there are no volumes, so the effort has one folder for its drafts and every Word file in it is a draft
LOOSE = "Drafts"
# 4.156.0 (P1): a program has no volumes and no drafts' folder; its program documents (Documents) are what Our drafts reads
PROGRAM = "Program documents"
# 4.371.0 (D91; Nicholas 2026-12-28: "Decks can definitely be deliverables and frequently are"): a draft is a Word file or a deck
DECKS = (".pptx", ".pptm")
WHAT = "A draft is a Word file or a PowerPoint deck"
DECK_SAYS = "Its draft is a PowerPoint deck. Copy Review reads it; this page reads Word files"


def volumes(M):
    """The volumes' names, as Setup groups the outline (one name when the response is one volume). With no response
    structure yet: [LOOSE], the one folder whose Word files are all drafts (4.144.3)."""
    if M is None or not getattr(M, "outline", None):
        return [LOOSE]
    import setupdoc as SD
    return [n for n, _e in SD.volume_groups(M)]


def folders(ws):
    return dict(ws.get(KEY, {}) or {}) if ws is not None else {}


def set_folder(ws, volume, folder):
    f = folders(ws)
    if folder:
        f[volume] = folder
    else:
        f.pop(volume, None)
    ws.set(KEY, f)
    return f


def _working(name):
    """4.358.0 (ID-1): the Word copy of a draft with its lost edits put back is not a draft yet."""
    return __import__("editednext").is_working(name)


def newest(folder):
    """The newest .docx in the folder (by when it was saved), or None."""
    if not folder or not os.path.isdir(folder):
        return None
    best = None
    for n in os.listdir(folder):
        p = os.path.join(folder, n)
        if n.lower().endswith(".docx") and not n.startswith("~$") and os.path.isfile(p) and not _working(n):
            t = os.path.getmtime(p)
            if best is None or t > best[0]:
                best = (t, p)
    return best[1] if best else None


def saved(path):
    if not path or not os.path.isfile(path):
        return ""
    return datetime.datetime.fromtimestamp(os.path.getmtime(path)).strftime("%Y-%m-%d %H:%M")


def every(folder):
    """4.144.3: every .docx in the folder, newest first (Word's ~$ lock files left out)."""
    if not folder or not os.path.isdir(folder):
        return []
    got = [os.path.join(folder, n) for n in os.listdir(folder) if n.lower().endswith(".docx") and not n.startswith("~$") and not _working(n)]
    return sorted((p for p in got if os.path.isfile(p)), key=os.path.getmtime, reverse=True)


def _library(ws):
    """The effort's Documents, or None (an effort with no Documents yet has no drafts there)."""
    if ws is None:
        return None
    try:
        import docversions as DVS
        import effortlib as EL
        import workspace as W
        lib = DVS.Library(ws.p("documents")).load()
        root = os.path.abspath(ws.root)
    except Exception:  # noqa: BLE001
        __import__("diag").swallowed()
        return None
    try:                                                  # 4.379.0 (D33 d): on its own, so Documents is read even when this fails
        if root.endswith(W.DATA_SUFFIX):
            EL.attach(lib, root[:-len(W.DATA_SUFFIX)] + ".xlsx")
    except Exception:  # noqa: BLE001
        __import__("diag").swallowed()
    return lib


def _word_files(lib, d):
    """A document's Word versions on this PC, oldest first: [path]."""
    out = []
    for v in d.get("versions") or []:
        p = lib.path_of(v) or ""
        if p.lower().endswith(".docx") and os.path.isfile(p):
            out.append(p)
    return out


def _first_name(lib, d, fallback):
    """The name a document's draft keeps: its first Word version's file name without the ending, whether or not that
    file is on this PC (a first file kept on another PC must not rename the draft and start its checks over)."""
    for v in d.get("versions") or []:
        p = lib.path_of(v) or v.get("file") or v.get("name") or ""
        if str(p).lower().endswith(".docx"):
            return os.path.splitext(os.path.basename(p))[0]
    for v in d.get("versions") or []:                     # 4.371.0: a draft that was always a deck, by its first one
        p = lib.path_of(v) or v.get("file") or v.get("name") or ""
        if is_deck(p):
            return os.path.splitext(os.path.basename(p))[0]
    return os.path.splitext(os.path.basename(fallback))[0]


def is_deck(path):
    return str(path or "").lower().endswith(DECKS)


def can_draft(path):
    """A file that can be a draft: a Word file or a PowerPoint deck."""
    return str(path or "").lower().endswith((".docx", *DECKS))


def deck_draft(lib, d):
    """The deck, when this document is a draft whose newest file is a PowerPoint deck on this PC; else ""."""
    v = lib.latest(d) if d and d.get("draft") else None
    p = (lib.path_of(v) or "") if v is not None else ""
    return p if is_deck(p) and os.path.isfile(p) else ""


def marked(ws, every=False, names=None, firsts=None):
    """4.149.1 (his card 2026-12-07, "Yes, only those marked drafts"): the Word files filed in Documents as one of our drafts (Quick tools' Move to an effort..., "One of our
    drafts"): [path], each document's newest version, those on this PC. firsts (4.169.2): {path: the name of the
    document's first Word file, without its ending}, the name its draft keeps whatever later versions are called."""
    lib = _library(ws)
    if lib is None:
        return []
    out = []
    for d in lib.all:
        v = lib.latest(d) if (every or d.get("draft")) else None
        p = lib.path_of(v) if v is not None else ""
        if p and p.lower().endswith(".docx") and os.path.isfile(p) and p not in out:
            out.append(p)
            if names is not None:                         # WF3 (4.167.2): the document's own name, the same for each rev
                names[p] = d.get("name") or ""
            if firsts is not None:
                firsts[p] = _first_name(lib, d, p)
    return out


def version_file(ws, volume, file_name):
    """4.169.2: the Word file named file_name among the versions of the draft named volume (the one marked draft that
    holds a file of that name, when the name fits none), for a check made again from the file it was first made from. "" when it is not on this PC."""
    lib = _library(ws)
    if lib is None or not file_name:
        return ""
    want, found = os.path.normcase(file_name), []
    try:                                                  # 4.178.0 (D33 b): the draft Drafts names by this volume comes first,
        import acrreadings as AR                          # so two drafts whose files share a name each keep their own
        mine = (AR._docs(ws) or {}).get(volume)
    except Exception:  # noqa: BLE001
        mine = None
    if mine is not None:
        got = [p for p in _word_files(lib, mine) if os.path.normcase(os.path.basename(p)) == want]
        if got:
            return got[0]
    for d in lib.all:
        files = _word_files(lib, d)
        got = [p for p in files if os.path.normcase(os.path.basename(p)) == want]
        if got and _first_name(lib, d, files[0]) == volume:
            return got[0]
        if got and d.get("draft"):
            found.append(got[0])
    return found[0] if len(found) == 1 else ""            # two drafts with a file of that name: neither is taken on a guess


def draft_file(ws, volume):
    """4.186.1 (fix, open items 143): the Word file on this PC of the volume's newest reading, the file Changes shows; a
    term sent back from a draft is kept by the volume's name ("From our drafts: <volume>"), not by a file. Else the
    newest file of the document marked draft for that volume. "" when it is not on this PC."""
    import acrchecks as AK
    try:
        h = AK.history(ws, volume) if ws is not None and volume else []
        p = version_file(ws, volume, (h[-1] or {}).get("file", "")) if h else ""
        if p and os.path.isfile(p):
            return p
        lib = _library(ws)
        for d in (lib.all if lib is not None else []):
            if d.get("draft") and volume in (__import__("draftof").label(d.get("volume")), d.get("name")):
                q = lib.path_of(lib.latest(d))
                if q and os.path.isfile(q) and not is_deck(q):
                    return q
    except Exception:  # noqa: BLE001  Documents could not be read: the place says the file is not here
        import diag
        diag.swallowed()
    return ""


def can_mark(lib, d):
    """4.149.2: Read as a draft is offered on a document in Our Documents whose newest file can be a draft."""
    if lib is None or not d or d.get("category", "customer") != "ours":
        return False
    v = lib.latest(d)
    return bool(v and can_draft(v.get("file") or lib.path_of(v)))


def set_draft(lib, d, on=True):
    """4.149.2: the document read as a draft, or no longer (kept with the effort's Documents)."""
    if on:
        d["draft"] = True
        __import__("versionlabel").draft_labels(d)    # 4.203.0: its versions read Draft N
    else:
        d.pop("draft", None)
    lib.save()
    return bool(on)


def drafts(ws, M):
    """[{"volume", "folder", "file", "saved", "doc"}]: the effort's drafts, read from Documents only (4.174.0, DH5; his
    card D2, 2026-12-10). One row per document marked Draft, named by its volume (else its first Word file), its
    newest Word file on this PC. With a response structure the volumes come first, in the outline's order, a volume
    with no draft yet as a row with no file. A volume's folder is not read: its file is offered (draftoffer).
    4.371.0: a draft that is a deck is a row with "deck", the deck's path, and no "file": what reads Word leaves it alone."""
    import programs as PG
    if ws is not None and PG.holds(ws):
        out, names, got = [], {}, {}
        for p in marked(ws, every=True, names=names):     # WF3 (4.167.2): a program's revs of one document are one line
            name = names.get(p) or os.path.splitext(os.path.basename(p))[0]
            if name not in got or os.path.getmtime(p) >= os.path.getmtime(got[name]):   # the newest rev under that name
                got[name] = p
        for name, p in got.items():
            out.append({"volume": name, "folder": os.path.dirname(p), "file": p, "saved": saved(p)})
        return out or [{"volume": PROGRAM, "folder": "", "file": None, "saved": ""}]
    f = folders(ws)
    lib = _library(ws)
    rows, names = [], __import__("draftnames").names(lib)  # 4.375.0 (E38): two drafts of one volume, told apart by their files
    for d in sorted(lib.all if lib is not None else [], key=lambda d: bool(deck_draft(lib, d))):   # a Word draft keeps its volume's name
        v = lib.latest(d) if d.get("draft") else None
        p = lib.path_of(v) if v is not None else ""
        deck = is_deck(p)
        if not (p and (deck or p.lower().endswith(".docx")) and os.path.isfile(p)):
            continue
        rows.append({"volume": names[d["id"]], "folder": os.path.dirname(p), "file": None if deck else p, "saved": saved(p), "doc": d["id"],
                     **({"deck": p} if deck else {})})
    if M is None or not getattr(M, "outline", None):
        return rows or [{"volume": LOOSE, "folder": f.get(LOOSE, ""), "file": None, "saved": ""}]
    by = {r["volume"]: r for r in rows}
    vols = volumes(M)
    import draftof as DO                                  # 4.193.0 (DV2): with one volume, the whole response's draft is its draft
    if len(vols) == 1 and vols[0] not in by and DO.WHOLE_WORDS in by:
        return [by[DO.WHOLE_WORDS]] + [r for r in rows if r["volume"] != DO.WHOLE_WORDS]
    out = [by.get(v) or {"volume": v, "folder": f.get(v, ""), "file": None, "saved": ""} for v in vols]
    return out + [r for r in rows if r["volume"] not in vols]


def _why_not(d):
    if d.get("deck"):
        return DECK_SAYS
    if d.get("volume") == PROGRAM and not d.get("folder"):
        return "No program document yet: Add Documents on Documents"
    if not d["folder"]:
        return "No draft yet: add one on Documents with the type Draft, or choose its folder with Volume folders..."
    if not os.path.isdir(d["folder"]):
        return "No draft yet, and its folder is not on this PC (is the library still synced?)"
    return "No draft yet: File as the next draft takes the Word file in its folder"


def read_all(M, ws, rec=None, std=None, wpp=None):
    """Every volume's newest draft read by the outline. [{volume, folder, file, saved, rep, said}]."""
    import setupread as SR
    rows = []
    for d in drafts(ws, M):
        r = dict(d, rep=None, said="")
        if not d["file"]:
            r["said"] = _why_not(d)
        else:
            try:
                rep = SR.read(M, d["file"], std=std, template=SR.file_template(d["file"]), wpp=wpp or SR.WORDS_PER_PAGE)
            except Exception as e:  # noqa: BLE001  a file Word cannot have written is said, never a crash
                r["said"] = f"Could not be read as a Word document ({type(e).__name__})"
            else:
                r["rep"] = rep
                if rep["matched"] and rec is not None:
                    SR.keep(rec, rep)
                r["said"] = SR.summary_line(rep)     # 4.144.3: a mismatch with the structure is said, never a stop
        rows.append(r)
    return rows


def counts(r):
    """A volume's row: sections not started, under way (near budget too), over budget, requirements removed."""
    rep = r.get("rep") or {}
    c = rep.get("counts") or {}
    return {"not_started": c.get("Not started", 0), "under_way": c.get("Under way", 0) + c.get("Near budget", 0),
            "over": c.get("Over budget", 0), "removed": rep.get("removed", 0)}


# ------------------------------------------------------------------ acronyms in our drafts
def check_acronyms(ws, M, entries, reads=None, say=None, acronyms=None, settle=None, only=None):
    """Every volume's newest draft against the effort's list. [{volume, folder, file, saved, report, said}].
    reads (4.96.0): acrkeep.reads of the effort, so a find kept as its part is a use of the part.
    4.119.0: the figures inside each draft are read in the same check (draftfigs); say(text) is told as they are.
    only (4.179.0, DC3): the volumes to read, the others left as they are."""
    import acrfix as F
    import draftfigs as FG
    listed = {t for t, _d in entries if t}
    rows = []
    rows_in = [d for d in drafts(ws, M) if only is None or d["volume"] in only]   # 4.179.0 (DC3): Read this draft again

    def one(path, volume=""):
        if say and volume:                                                    # 4.169.2: the file being read, by name
            say(f"{volume}: {os.path.basename(path)}")
        rep = F.check(path, __import__("acrdoubt").entries_for(entries, path, volume), reads, acronyms,                         # 4.150.0 (FU0): acronyms only
                      __import__("firstusestart").get(ws, volume) if volume else None,   # 4.194.0 (FU2)
                      need=__import__("firstusestart").need(ws, volume))              # FT-A (FT3)
        return FG.add_to(rep, path, listed, reads, (lambda m, v=volume: say(f"{v}: {m}")) if say and volume else None)

    # 4.169.2: a first check the Acronym Finder made is read again as a draft's check before the new one is compared with it
    # (settle(report): the earlier decisions applied, as the page applies them to each report before it keeps the check)
    import acrfirstcheck as FC
    FC.repair(ws, [d["volume"] for d in rows_in if d["file"]], lambda p: (settle(one(p)) if settle else one(p)))
    for d in rows_in:
        r = dict(d, report=None, said="")
        if not d["file"]:
            r["said"] = _why_not(d)
        else:
            try:
                r["report"] = one(d["file"], d["volume"])
            except Exception as e:  # noqa: BLE001
                r["said"] = f"Could not be read as a Word document ({type(e).__name__})"
        rows.append(r)
    return rows


def acr_counts(report):
    f = (report or {}).get("findings") or []
    tab = (report or {}).get("table") or {}
    return {"before": sum(1 for x in f if x["kind"] == "before"), "again": sum(1 for x in f if x["kind"] == "again"),
            "unlisted": sum(1 for x in f if x["kind"] == "unlisted") + len(((report or {}).get("figures") or {}).get("unlisted") or []),
            "table": len(tab.get("listed_not_used") or []) + len(tab.get("used_not_listed") or []) if tab.get("rows") else None}


def plain_word(t):
    """WF5 (4.167.2; walk 1, item 4): an ordinary English word written in capitals (a heading's DESIGN, KEY, OF, SCOPE,
    THERMAL, WORK) is not sent back from a draft as a term to decide, as the scan of the customer's documents already
    leaves such words out (app_gui.mark_heading_words). A word on the Acronym Database or the effort's list is not
    unlisted, so it never reaches here."""
    import app_gui as A
    if not (t.isalpha() and t.isupper() and len(t) >= 2):
        return False
    low = t.lower()
    return low in A.common_words() or low in A._STRUCTURE_WORDS or (len(low) >= 7 and low.endswith(A._ENGLISH_ENDINGS))


def is_word(f):
    """A row of the draft's check that is a plain word and no term. 4.356.0 (D57): COTS in running text, never written
    small in the draft, is a term although "cots" is a word."""
    return plain_word(" ".join(str(f["term"]).split())) and not f.get("alone")


SEP = " | "


class Places(dict):
    """{term: [place]}, and .spelled {term: [{"definition", "where"}]}: the places that spell a meaning out (4.348.0)."""

    def __init__(self):
        super().__init__()
        self.spelled, self.phrases = {}, {}                # 4.348.0 (HP-C): .phrases, those that match the term's letters


def places(path, volume, terms):
    """4.187.7 (his words, 2026-12-14: "I need to be able to see the candidate on the page"): where each term is in the
    draft's typed text, as a scan keeps a customer's Word file (its section and paragraphs), so On the page shows the
    draft by its sections. {term: [place]}; a term only in a figure has none here."""
    import app_gui as A
    import acrfix as F
    if not path or not terms or not os.path.isfile(path):
        return {}
    base = os.path.basename(path)
    out, said, TX = Places(), [], __import__("acrtextdef")
    try:
        chunks = A.typed_chunks(path)
    except Exception:  # noqa: BLE001  the volume's name alone, as before
        __import__("diag").swallowed()
        return {}
    rx = {t: F._term_rx(t) for t in terms}                # 4.329.1: once a term; once a paragraph held the window for minutes
    for lbl, text in chunks:
        lbl = str(lbl)
        inner = lbl[len(base):].strip()[1:-1] if lbl.startswith(base + " (") and lbl.endswith(")") else lbl
        here = {}
        for t in terms:
            if t in text and rx[t].search(text):
                out.setdefault(t, []).append(f"{FROM}: {volume}{SEP}{inner}")
                here[t] = {}
        TX.note(here, f"{FROM}: {volume}{SEP}{inner}", text)
        for t, d in here.items():
            if d.get("spelled"):
                out.spelled.setdefault(t, []).extend(d["spelled"])
        said.append((f"{FROM}: {volume}{SEP}{inner}", text))
    import listtables as LT                                # 4.356.0 (D58, 14): the draft's own acronym table says it too
    listed = {t: {} for t in out}
    LT.note(listed, path, [(w, x) for w, x in said if LT.is_label(w)])
    for t, d in listed.items():
        if d.get("spelled"):
            out.spelled.setdefault(t, []).extend(d["spelled"])
    out.phrases = __import__("acrphrase").of(said, {t: [] for t in out})
    return out


def chunk_label(path, loc):
    """The typed passage's own label for a draft's place ("<file> (section ..., para a-b)"); loc itself otherwise."""
    if not str(loc or "").startswith(FROM + ": ") or SEP not in loc:
        return loc
    return f"{os.path.basename(path)} ({loc.split(SEP, 1)[1]})"


def _this_volume(loc, volume):
    return loc == f"{FROM}: {volume}" or loc.startswith(f"{FROM}: {volume}{SEP}")


def _sent(report):
    """The rows of a reading whose terms are not in the list: the text's, then the figures'."""
    figs = ((report or {}).get("figures") or {}).get("unlisted") or []
    return [f for f in list((report or {}).get("findings") or []) + [dict(u, kind="unlisted", figure=True) for u in figs]
            if f["kind"] == "unlisted"]


def places_sent(path, volume, report):
    """4.329.1: places() of every term a reading sends to Decide, for the thread that reads the draft (no window needed)."""
    return places(path, volume, [t for t in (" ".join(str(f["term"]).split()) for f in _sent(report) if not is_word(f))])


def send_unlisted(s, volume, report, path=None, where=None):
    """Each term the draft uses that is not in the list goes back to Acros & Abs, marked From our drafts: <volume>.
    A term already among the scan's is marked, not added again. Returns how many were added. 4.187.7: with the draft's
    path, each term is kept at its places in the draft and counts its uses there (it was the volume's name and 0).
    where: those places, when the reading already found them (places_sent)."""
    import acrmore as AM
    added, skipped = 0, __import__("exclusionlists").leaves_out(s)   # 4.189.0 (EL2): both lists, every tab
    rows = _sent(report)
    now = {" ".join(str(f["term"]).split()) for f in rows}
    for t, d in list(s.results.items()):                  # WF3 (4.167.2): a term gone from this draft leaves To decide
        if volume in (d.get("from_drafts") or []) and t not in now and not d.get("effort"):
            for x in (d, s.manual_items.get(t)):
                if x is not None:
                    x["from_drafts"] = [v for v in x.get("from_drafts") or [] if v != volume]
                    if volume in (x.get("draft_uses") or {}):      # 4.187.7: its uses in that draft go with it
                        x["draft_uses"] = {v: n for v, n in x["draft_uses"].items() if v != volume}
                        x["count"] = sum(x["draft_uses"].values())
                    (x.get("from_figures") or {}).pop(volume, None)
    sent = [" ".join(str(f["term"]).split()) for f in rows]
    words = {" ".join(str(f["term"]).split()) for f in rows if is_word(f)}
    where = places(path, volume, [t for t in sent if t not in skipped and t not in words]) if where is None else where
    uses = (report or {}).get("unlisted_use") or {}
    for f in rows:
        t = " ".join(str(f["term"]).split())
        if t in skipped:                                  # 4.139.0 (SK1): Left out always, so not sent back to decide
            continue
        if t in words:                                 # WF5 (4.167.2): DESIGN, KEY, OF, SCOPE: words, not terms
            continue
        if t not in s.results:
            AM.add_manual(s, t, "Acronym", "", f"{FROM}: {volume}", ("results",))
            added += 1
        for d in (s.results.get(t), s.manual_items.get(t)):
            if d is not None:
                if where.get(t) or path:                  # 4.187.7: its places in this draft, the reading's own
                    old = list(d.get("locations") or [])
                    mine = [x for x in old if _this_volume(x, volume)]
                    new = list(where.get(t) or [f"{FROM}: {volume}"])
                    if mine != new and (mine or not any(not str(x).startswith(FROM + ": ") for x in old)):
                        d["locations"] = [x for x in old if not _this_volume(x, volume)] + new
                    d["spelled"] = [x for x in d.get("spelled") or [] if not _this_volume(x["where"], volume)] \
                        + [dict(x) for x in getattr(where, "spelled", {}).get(t, [])]        # 4.348.0 (HP-A)
                    d["phrases"] = [x for x in d.get("phrases") or [] if not _this_volume(x["where"], volume)] \
                        + [dict(x) for x in getattr(where, "phrases", {}).get(t, [])]        # 4.348.0 (HP-C)
                    __import__("acrtextdef").offer(d, lambda x: _this_volume(x, volume), getattr(where, "spelled", {}).get(t, []))
                    sure = {k: v for k, v in (d.get("read_conf") or {}).items() if not _this_volume(k, volume)}
                    if f.get("read") and not where.get(t):                     # 4.348.0 (HP-B): only in a figure's picture
                        sure[f"{FROM}: {volume}"] = list(f["read"])
                    d["read_conf"] = sure
                if not any(not str(x).startswith(FROM + ": ") for x in d.get("locations") or []):
                    du = dict(d.get("draft_uses") or {})  # 4.187.7: a term found only in our drafts counts its uses there
                    du[volume] = int(uses.get(t) or 0) or len(where.get(t) or []) or 1
                    d["draft_uses"] = du
                    d["count"] = sum(du.values())
                vols = list(d.get("from_drafts") or [])
                if volume not in vols:
                    vols.append(volume)
                d["from_drafts"] = vols
                if f.get("figure"):                       # 4.119.0: found in a figure of the draft, not its text
                    figs_of = dict(d.get("from_figures") or {})
                    figs_of[volume] = f["where"]
                    d["from_figures"] = figs_of
    s.save()
    return added


def pending(s):
    """{term: [volumes]}: the terms from our drafts still to decide on Acros & Abs (not in the list, not Not a term)."""
    if s is None:
        return {}
    return {t: list(d["from_drafts"]) for t, d in s.results.items()
            if d.get("from_drafts") and not d.get("excluded") and not d.get("effort")}
