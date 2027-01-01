"""The effort's style sheet for technical editing (4.229.0, TE1 of claude/stationkeeper-technical-editing-direction.md):
one list that Copy review, the Style sheet page and Stationkeeper Macros in Word all read (his card of 2026-12-18
19:10 MT, "App finds, Word fixes, one list").

Kept in the effort's workspace under "techedit_sheet" (3.54.0) with two lists added in 4.229.0, both optional so an
older effort reads the same:
    terms {written: write}, off [rule ids], skips [finding keys], words [known words], customer_terms {word: theirs},
    keep [{"text", "kind"}]   places Word keeps on one line (Keep together; the Chicago set is built into the macro),
    proper [words]            proper nouns the capitals check leaves alone, added by an editor,
    word_at                   the time of the last word taken in from Word,
    weak [words]              4.267.0: weak promise words the voice check flags (none kept: the starter list).
Proper nouns also come from the acronym list's meanings (each capitalized word of a meaning) and the style sheet's
terms; nothing is guessed from a word's look alone.

From Word: "Add as a proper noun" writes Stationkeeper Data\\proper_nouns_word.json ({"format": 1, "added": [{"word",
"document", "at"}]}); take_in_word() moves new words onto the sheet. This Is Right on a person's name there writes
names_right_word.json the same way ({"name", "document", "at"}; 4.382.0); take_in_names() moves those. Rules only; nothing leaves the PC."""
import json, os, re

import diag

KEEP_KINDS = ("Document name", "Acronym", "Term")
WORD_FILE = "proper_nouns_word.json"
NAMES_FILE, NAMES_FORMAT = "names_right_word.json", 1               # formats.py "names kept as right in Word"
ADDED, MACRO = "Added", "Added from Macro"
_CAP = re.compile(r"\b[A-Z][a-z][A-Za-z'’-]*\b")
SMALL = {"The", "A", "An", "And", "Or", "Of", "For", "To", "In", "On", "At", "By", "With", "From", "As", "Is", "Are", "Be"}


def sheet(ws):
    """The effort's sheet with every key present (an effort with none reads as empty)."""
    s = (ws.get("techedit_sheet") if ws is not None else None) or {}
    keep = []
    for k in s.get("keep") or []:
        if isinstance(k, dict) and str(k.get("text") or "").strip():
            keep.append({"text": " ".join(str(k["text"]).split()), "kind": k.get("kind") if k.get("kind") in KEEP_KINDS else "Term"})
    return {"terms": dict(s.get("terms") or {}), "off": list(s.get("off") or []), "skips": list(s.get("skips") or []),
            "words": list(s.get("words") or []), "customer_terms": dict(s.get("customer_terms") or {}),
            "keep": keep, "proper": sorted({str(w).strip() for w in s.get("proper") or [] if str(w).strip()}, key=str.casefold),
            "word_at": str(s.get("word_at") or ""),
            # 4.382.0 (NC-1): names kept as right as written (This Is Right), and the time of the last one taken in from Word
            "names_right": [{"name": str(x["name"]), "from": MACRO if x.get("from") == MACRO else ADDED}
                            for x in s.get("names_right") or [] if isinstance(x, dict) and str(x.get("name") or "").strip()],
            "names_at": str(s.get("names_at") or ""),
            # 4.267.0 (V1): weak promise words, the effort's own list once edited (the starter list until then)
            "weak": [str(w).strip() for w in s["weak"] if str(w).strip()] if isinstance(s.get("weak"), list)
            else list(__import__("techvoice").WEAK)}


def for_review(config_dir, ws, deck=False):
    """RU1 (4.243.0): the sheet as Copy Review and the macros use it: the rules off are every rule not in force (off for
    every effort, off here, or set aside as the customer asks) and the writing rules' values (ruleset). deck (4.367.0,
    LD-2): a PowerPoint file, so the rules off for slides are off too (slideset)."""
    s = sheet(ws)
    try:
        import ruleset as RS
        kept = {rid for rid, m in RS.WRITING_META.items() if m[0] != RS.SWITCH}      # fixed and choice rules: no switch
        s["off"] = sorted({x for x in s["off"] if x not in kept} | set(__import__("slideset").off(config_dir, ws) if deck else RS.writing_off(config_dir, ws)))
        s["values"] = RS.writing_values(config_dir, ws)
        if "short_last" not in s["off"]:                         # RC5 (4.270.0): about how many characters a line holds
            s["values"]["line_chars"] = __import__("shortline").for_effort(config_dir, ws)
    except Exception:  # noqa: BLE001
        diag.swallowed()
    return s


def save(ws, s):
    if ws is not None:
        ws.set("techedit_sheet", s)


def add_keep(s, text, kind="Term"):
    text = " ".join((text or "").split())
    if text and " " in text and not any(k["text"].casefold() == text.casefold() for k in s["keep"]):
        s["keep"].append({"text": text, "kind": kind if kind in KEEP_KINDS else "Term"})
        s["keep"].sort(key=lambda k: k["text"].casefold())
        return True
    return False


def add_proper(s, words):
    have = {w.casefold() for w in s["proper"]}
    new = [w.strip() for w in words if w and w.strip() and w.strip().casefold() not in have]
    s["proper"] = sorted(set(s["proper"]) | set(new), key=str.casefold)
    return new


def add_right(s, names, source=ADDED):
    """This Is Right (4.382.0, NC-1): a person's name right as written, in this effort only. Returns the new ones."""
    import namecheck as NC
    have, new = {NC.key(x["name"]) for x in s["names_right"]}, []
    for n in names:
        n = " ".join(str(n or "").split())
        if n and NC.key(n) not in have:
            have.add(NC.key(n)); new.append(n)
    s["names_right"] = sorted(s["names_right"] + [{"name": n, "from": source} for n in new], key=lambda x: x["name"].casefold())
    return new


def from_meanings(acronyms):
    """Capitalized words of the acronym list's meanings ({term: meaning}): Night Watch Office gives Night, Watch,
    Office. Small words (The, Of) are left out."""
    out = set()
    for meaning in (acronyms or {}).values():
        for w in _CAP.findall(str(meaning or "")):
            if w not in SMALL:
                out.add(w)
    return out


def proper_nouns(s, acronyms=None):
    """{word: where it came from}: the editor's list, the style sheet's terms, the acronym meanings."""
    out = {}
    for w in from_meanings(acronyms):
        out[w] = "Acronym meaning"
    for right in s["terms"].values():
        for w in _CAP.findall(str(right)):
            if w not in SMALL:
                out[w] = "Style sheet"
    for w in s["proper"]:
        out[w] = "Added"
    return out


def keep_kind_of(text, acronyms=None):
    """The kind a Keep together entry gets: an acronym with a space or slash, else a term."""
    if acronyms and text in acronyms:
        return "Acronym"
    return "Acronym" if re.fullmatch(r"[A-Z0-9&]+(?:[ /][A-Za-z0-9&]+)+", text) else "Term"


def acronym_keeps(acronyms):
    """Acronyms with a space or slash (Eb/N0, DO 178): Word keeps them on one line."""
    return sorted({t for t in (acronyms or {}) if re.search(r"\S[ /]\S", t)}, key=str.casefold)


def take_in_names(ws, data_dir):
    """Names kept as right in Word (names_right_word.json) onto the sheet, marked Added from Macro. Returns the new ones. A file
    that is missing, broken or newer than this version reads is left alone."""
    p = os.path.join(data_dir or "", NAMES_FILE)
    if ws is None or not data_dir or not os.path.isfile(p):
        return []
    try:
        with open(p, encoding="utf-8-sig") as f:
            data = json.load(f)
        if int(data.get("format") or 0) > NAMES_FORMAT:
            return []
        s = sheet(ws)
        later = [a for a in data.get("added") or [] if isinstance(a, dict) and str(a.get("at") or "") > s["names_at"]]
    except (OSError, ValueError, TypeError, AttributeError):
        diag.swallowed()
        return []
    if not later:
        return []
    new = add_right(s, [a.get("name") for a in later], MACRO)
    s["names_at"] = max(str(a["at"]) for a in later)
    save(ws, s)
    return new


def take_in_word(ws, data_dir):
    """Words added in Word (proper_nouns_word.json in the effort's Stationkeeper Data folder) onto the sheet. Returns the
    new words. A broken or missing file is left alone."""
    p = os.path.join(data_dir or "", WORD_FILE)
    if ws is None or not data_dir or not os.path.isfile(p):
        return []
    try:
        with open(p, encoding="utf-8-sig") as f:
            data = json.load(f)
        rows = [a for a in data.get("added") or [] if isinstance(a, dict)]
    except (OSError, ValueError, AttributeError):
        diag.swallowed()
        return []
    s = sheet(ws)
    later = [a for a in rows if str(a.get("at") or "") > s["word_at"]]     # a word removed here is not brought back
    if not later:
        return []
    new = add_proper(s, [str(a.get("word") or "") for a in later])
    s["word_at"] = max(str(a.get("at") or "") for a in later)
    save(ws, s)
    return new
