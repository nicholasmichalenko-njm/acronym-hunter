"""The graphics log (4.25.5; Nicholas's recording 2026-11-12 10:00 to 11:15; the Documents board, step E): one row per
graphic, the customer's and ours, so "did we read its words and sweep its acronyms, on this version" is answered at a
glance. The rows come from three places that already exist: a document that is a picture (or filed as a graphic), a
picture the scan found terms in inside a document, and a graphic need tagged in Shred. Two marks per row: its words read
(a person confirms the reading) and its acros and abs swept (the page's Page done mark from Acros & Abs). Both are kept
by the file's name, so a new version, which is a new file, starts with neither. Standard library only; rules only."""
import os

WORDS_KEY = "graphic_words_ok"
PICTURE_EXTS = (".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".gif", ".webp", ".svg", ".emf", ".wmf")
CUSTOMER_SIDE = ("customer", "bidders", "qa")
INSIDE_MARKS = (", image ", ", vector ")
COLUMNS = ["Graphic", "In", "Source", "Version", "Owner", "Status", "Words read", "Acronyms"]
FILTERS = (("", "Every graphic"), ("customer", "Customer"), ("ours", "Internal"), ("need", "Needs"), ("todo", "Left to do"))


def is_graphic(d):
    """A document that is a graphic: filed as one, or its newest file is a picture."""
    vs = d.get("versions") or []
    ext = os.path.splitext(vs[-1].get("file", ""))[1].lower() if vs else ""
    return d.get("category") == "graphics" or ext in PICTURE_EXTS


def words_ok(ws):
    return set((ws.get(WORDS_KEY, []) if ws is not None else []) or [])


def set_words_ok(ws, keys, on=True):
    s = words_ok(ws)
    for k in keys:
        (s.add if on else s.discard)(k)
    if ws is not None:
        ws.set(WORDS_KEY, sorted(s))
    return s


def _acros(pages, scanned, done, file):
    """(text, state, the keys its mark is kept under): swept, to decide, decided, none found, not scanned."""
    keys = [p["key"] for p in pages] or [file]
    left = sum(p["to_decide"] for p in pages)
    if all(k in done for k in keys):
        return "Swept", "swept", keys
    if pages:
        return (f"{left} to decide" if left else "Decided, not marked swept"), ("decide" if left else "decided"), keys
    return ("None found, not marked swept", "none", keys) if scanned else ("Not scanned", "not", keys)


def ideas_of(rec):
    """4.118.0 (M4): the graphic ideas authors wrote in their packets' "A graphic idea" box, one per line, by section:
    [(section label, idea)]."""
    out = []
    for lab, sb in sorted(((rec.data.get("storyboards") or {}) if rec is not None else {}).items()):
        for line in str((sb or {}).get("graphics") or "").splitlines():
            if line.strip():
                out.append((lab, " ".join(line.split())))
    return out


def per_section(rec):
    """4.118.0 (M4): {section label: graphics wanted there}: the needs tagged in Shred and the authors' ideas."""
    import graphics as GX
    out = {}
    for lab in [g.get("section", "") for g in (GX.items(rec) if rec is not None else [])] + [lab for lab, _i in ideas_of(rec)]:
        if lab:
            out[lab] = out.get(lab, 0) + 1
    return out


def section_line(host, label):
    """The Outline's count for a section ("2 graphics"), or ''."""
    try:
        import effortrec as RR
        n = per_section(RR.Record(host.ws.root)).get(label, 0) if getattr(host, "ws", None) is not None else 0
    except Exception:  # noqa: BLE001
        n = 0
    return f"{n} graphic{'' if n == 1 else 's'} (Drafts > Graphics)" if n else ""


def rows(lib, pages=(), scanned=(), done=(), confirmed=(), needs=(), pictures=None, ideas=(), figures=()):
    """Every row of the log. pages: acrpages.pages(results); scanned: the file names of the last scan; done: the Page
    done marks; confirmed: the words-read marks; needs: graphics.items(rec); pictures (4.29.2): the session's
    {file: [[place, words read]]}, every picture the reader saw."""
    done, confirmed, scanned = set(done or ()), set(confirmed or ()), {os.path.basename(str(x)) for x in (scanned or ())}
    by_file = {}
    for p in pages or ():
        by_file.setdefault(p["name"], []).append(p)
    out, seen_files = [], set()
    docs = list(lib.all) if lib is not None else []
    for d in docs:
        vs = d.get("versions") or []
        if not vs or d.get("withdrawn") or not is_graphic(d):
            continue
        f = vs[-1].get("file", "")
        seen_files.add(f)
        text, state, keys = _acros(by_file.get(f, []), f in scanned, done, f)
        read = bool(by_file.get(f)) or f in scanned
        out.append({"kind": "file", "id": "doc:" + d["id"], "doc": d["id"], "name": d.get("name") or f, "where": "A file of its own",
                    "side": "customer" if d.get("category", "customer") in CUSTOMER_SIDE else "ours",
                    "version": vs[-1].get("label") or "", "versions": len(vs), "owner": "", "status": "",
                    "words": "Confirmed" if all(k in confirmed for k in keys) else ("Read, not confirmed" if read else "Not read"),
                    "words_ok": all(k in confirmed for k in keys), "acros": text, "acros_state": state, "keys": keys,
                    "page": (by_file.get(f) or [{}])[0].get("key", ""), "file": f})
    for d in docs:
        vs = d.get("versions") or []
        if not vs or d.get("withdrawn"):
            continue
        f = vs[-1].get("file", "")
        if f in seen_files:
            continue
        for p in by_file.get(f, []):
            if not any(m in p["key"] for m in INSIDE_MARKS):
                continue
            k = p["key"]
            left = p["to_decide"]
            out.append({"kind": "inside", "id": "page:" + k, "doc": d["id"], "name": p["label"], "where": d.get("name") or f,
                        "side": "customer" if d.get("category", "customer") in CUSTOMER_SIDE else "ours",
                        "version": vs[-1].get("label") or "", "versions": len(vs), "owner": "", "status": "",
                        "words": "Confirmed" if k in confirmed else "Read, not confirmed", "words_ok": k in confirmed,
                        "acros": "Swept" if k in done else (f"{left} to decide" if left else "Decided, not marked swept"),
                        "acros_state": "swept" if k in done else ("decide" if left else "decided"), "keys": [k], "page": k, "file": f})
    # 4.29.2 (answer 6 of 2026-11-13): every picture the reader saw, not only those with a term in them
    have = {r["page"] for r in out if r["kind"] == "inside"}
    for d in docs:
        vs = d.get("versions") or []
        if not vs or d.get("withdrawn"):
            continue
        f = vs[-1].get("file", "")
        if f in seen_files:
            continue
        for k, read in (pictures or {}).get(f) or []:
            if k in have:
                continue
            have.add(k)
            ok = k in confirmed
            out.append({"kind": "inside", "id": "page:" + k, "doc": d["id"], "name": _pic_name(k, f), "where": d.get("name") or f,
                        "side": "customer" if d.get("category", "customer") in CUSTOMER_SIDE else "ours",
                        "version": vs[-1].get("label") or "", "versions": len(vs), "owner": "", "status": "",
                        "words": "Confirmed" if ok else ("Read, not confirmed" if read else "No words read"), "words_ok": ok,
                        "acros": "No terms found", "acros_state": "swept", "keys": [k], "page": k, "file": f})
    for g in needs or ():
        out.append({"kind": "need", "id": "need:" + g.get("id", ""), "doc": "", "name": g.get("concept", ""),
                    "where": g.get("section") or g.get("doc") or "", "side": "ours", "version": "", "versions": 0,
                    "owner": g.get("owner", ""), "status": g.get("status", "Needed"), "words": "", "words_ok": True,
                    "acros": "", "acros_state": "", "keys": [], "page": "", "file": "", "need": g.get("id", ""),
                    "type": g.get("kind", ""), "picture": g.get("picture", ""), "picture_name": g.get("picture_name", "")})
    for i, (lab, idea) in enumerate(ideas or ()):           # 4.118.0 (M4): the authors' graphic ideas, as needs of their section
        out.append({"kind": "need", "id": f"idea:{lab}:{i}", "doc": "", "name": idea, "where": lab, "side": "ours", "version": "",
                    "versions": 0, "owner": "", "status": "Idea", "words": "", "words_ok": True, "acros": "", "acros_state": "",
                    "keys": [], "page": "", "file": "", "need": "", "type": "From the author packet", "picture": "", "picture_name": ""})
    for f in figures or ():                                 # 4.124.0 (AC4): our figures, from each volume's last check
        out.append(f)
    by_id = {r["id"]: r for r in out}                       # 4.29.2: a need and the picture that answers it name each other
    for r in [x for x in out if x["kind"] == "need" and x.get("picture")]:
        pic = by_id.get(r["picture"])
        if pic is not None:
            r["picture_name"] = pic["name"]
            pic.setdefault("answers", []).append(r["name"])
            pic.setdefault("answers_ids", []).append(r["need"])
        else:
            r["picture_gone"] = True
    return out


def figure_rows(newest, listed, confirmed=(), done=()):
    """4.124.0 (AC4 of claude/stationkeeper-acronyms-direction.md): one row per figure inside our volumes' drafts, from
    each volume's last Check the drafts (acrchecks.newest), its Acronyms mark filled from that check: the terms in it,
    how many are not in the list, or Could not read. Kept by the volume, the draft and the figure's name, so a new
    draft's figure starts unconfirmed. The Graphics page does not run an acronym process of its own."""
    out, confirmed, done = [], set(confirmed or ()), set(done or ())
    for vol, snap in sorted((newest or {}).items()):
        figs, info, unread = snap.get("figures") or {}, snap.get("figure_info") or {}, set(snap.get("unread") or [])
        for lab in sorted(set(figs) | set(info) | unread, key=str.casefold):
            key = f"fig:{vol}:{snap.get('file', '')}:{lab}"
            terms = list(figs.get(lab) or [])
            how = (info.get(lab) or {}).get("how", "unread" if lab in unread else "exact")
            left = [t for t in terms if t not in listed]
            if how == "unread":
                acros, state = "Could not read: check by eye", "decide"
            elif not terms:
                acros, state = "No terms found", "swept"
            elif left:
                acros, state = f"{len(left)} not in the list: {', '.join(left)}", "decide"
            else:
                acros, state = "In the list: " + ", ".join(terms), "decided"
            if key in done:
                acros, state = "Swept", "swept"
            ok = how == "exact" or key in confirmed
            out.append({"kind": "figure", "id": "fig:" + key, "doc": "", "name": lab, "where": f"{vol} ({snap.get('file', '')})",
                        "side": "ours", "version": "", "versions": 0, "owner": "", "status": "",
                        "words": "Read from the file" if how == "exact" else ("Confirmed" if ok else
                                 ("Could not read" if how == "unread" else "Read, not confirmed")),
                        "words_ok": ok, "acros": acros, "acros_state": state, "keys": [key], "page": "", "file": "",
                        "volume": vol, "terms": terms})
    return out


def linked_text(r):
    """What the In column adds: the picture a need is answered by, or the needs a picture answers."""
    if r["kind"] == "need" and r.get("picture"):
        return "answered by " + (r.get("picture_name") or "a picture") + (" (no longer listed)" if r.get("picture_gone") else "")
    if r.get("answers"):
        return "answers " + ", ".join(r["answers"])
    return ""


def _pic_name(key, file):
    """A picture's place as its row names it: the part of the place after the file's name."""
    k = str(key)
    rest = k[len(file):] if file and k.startswith(file) else k
    return rest.strip().strip("()").strip() or k


def todo(r):
    """The row still needs someone: a need not done, words not confirmed, or acros and abs not swept."""
    if r["kind"] == "need":
        return r["status"] not in ("Done", "Idea")
    return not r["words_ok"] or r["acros_state"] != "swept"


def shown(rs, flt="", text=""):
    t = (text or "").casefold().strip()
    out = []
    for r in rs:
        if flt == "need" and r["kind"] != "need":
            continue
        if flt in ("customer", "ours") and (r["side"] != flt or r["kind"] == "need"):
            continue
        if flt == "todo" and not todo(r):
            continue
        if t and t not in (r["name"] + " " + r["where"] + " " + r["owner"]).casefold():
            continue
        out.append(r)
    return out


def counts(rs):
    """(graphics, words still to confirm, still to sweep, needs open)."""
    gs = [r for r in rs if r["kind"] != "need"]
    return (len(gs), sum(1 for r in gs if not r["words_ok"]), sum(1 for r in gs if r["acros_state"] != "swept"),
            sum(1 for r in rs if r["kind"] == "need" and r["status"] not in ("Done", "Idea")))
