"""Voice checks for Copy Review (4.267.0, V1 of claude/stationkeeper-technical-editing-direction.md, section "Voice"; his
cards of 2026-12-20 16:15 to 16:20 MT): person, tense and promises, held steady through a draft. All three are Checks:
each finding names the draft's or the section's usual form and the author rewrites (no fix, no macro).

- voice_person: we (we, our, us, ours) against the company name (Folder plan's short name, and its possessive). Rules
  sets the way ("We or the company name"); Not set, the form the draft uses more wins and the other is flagged. A tie,
  or no company name with nothing set, flags nothing.
- voice_tense: per section (the heading above), clauses whose subject is we or the company name are sorted into will +
  verb and the present; the section's more common form wins and the other is flagged. A past performance section
  expects the past: the present and will + verb are flagged there. Facts (we have 20 years, the company is registered),
  modals (can, may) and ties are left alone.
- voice_weak: a weak word (the effort's list on the Style Sheet, this starter list when it has none) right after we or
  the company name.
Text inside quotation marks is never judged. Rules and word lists only; nothing leaves the PC."""
import re

WEAK = ("may", "might", "could", "should", "try to", "strive to", "aim to", "hope to", "intend to", "endeavor to", "seek to")
PERSON_CHOICES = ("Not set", "We", "The company name")
# A section whose heading holds one of these expects the past (Claude's call on the direction page: a word list in code)
PAST_HEADS = ("past performance", "experience", "relevant contract", "references", "prior contract", "contract history")
WE = re.compile(r"(?<![\w'’-])(?:we|We|WE|our|Our|OUR|ours|Ours|us|ourselves|Ourselves)(?![\w'’-])")
_TOK = re.compile(r"[\w'’]+")
SKIP = {"also", "not", "then", "now", "still", "always", "often", "already", "each", "both", "all", "together", "only",
        "first", "never", "jointly"}
FACT = {"am", "is", "are", "can", "may", "might", "could", "should", "would", "must", "cannot", "need", "needs"}
STOP = {"and", "or", "the", "a", "an", "at", "in", "on", "of", "for", "to", "with", "as", "by", "from", "that", "this",
        "who", "which", "team", "staff", "s", "it", "its", "but", "so", "if", "when"}
IRREGULAR_PAST = {"built", "made", "led", "ran", "won", "grew", "began", "brought", "sent", "kept", "held", "met", "paid",
                  "put", "set", "sold", "taught", "took", "gave", "found", "wrote", "chose", "drew", "flew", "bought",
                  "spent", "became", "saw", "knew", "stood", "understood", "did", "was", "were", "had", "got", "won",
                  "done", "given", "taken", "written", "shown", "grown", "begun", "flown", "known", "seen", "chosen"}
NOT_PAST = {"need", "embed", "proceed", "exceed", "succeed", "speed", "feed", "seed", "shed", "bed"}


def _mask(t):
    """The text with quoted spans blanked out (the same length, so places still line up)."""
    return re.sub(r"“[^”]*”|\"[^\"]*\"", lambda m: " " * len(m.group(0)), t)


def _company_rx(name):
    """The company name, with its possessive, when it is not the start of a longer name (the name then Relay)."""
    if not name or not name.strip():
        return None
    return re.compile(r"(?<![\w-])" + re.escape(name.strip()) + r"(?:['’]s)?(?![\w-])(?!\s+[A-Z][a-z])")


def _past(w):
    w = w.lower()
    return w in IRREGULAR_PAST or (w.endswith("ed") and not w.endswith("eed") and len(w) > 4 and w not in NOT_PAST)


def _running(paras):
    """[(paragraph, section heading, masked text)] for running text, the section being the heading above."""
    out, sec = [], ""
    for p in paras:
        t = p.get("text") or ""
        if not t.strip():
            continue
        if p.get("heading"):
            sec = t.strip()
            continue
        if not p.get("table"):
            out.append((p, sec, _mask(t)))
    return out


def subjects(t, company_rx):
    """[(start, end)] of we and the company name used as a subject in masked text."""
    out = [(m.start(), m.end()) for m in re.finditer(r"(?<![\w'’-])(?:we|We|WE)(?![\w'’-])", t)]
    if company_rx is not None:
        out += [(m.start(), m.end()) for m in company_rx.finditer(t) if not re.search(r"['’]s$", m.group(0))]
    return sorted(out)


def tense_of(t, start, end, company):
    """(form, hit end) for the clause whose subject is t[start:end]: form is "future", "present", "past" or None (a fact,
    a modal, or not a verb)."""
    toks = [(m.group(0), m.start(), m.end()) for m in _TOK.finditer(t, end, min(len(t), end + 80))]
    i = 0

    def nxt(j):
        while j < len(toks) and (toks[j][0].lower() in SKIP or toks[j][0].lower().endswith("ly")):
            j += 1
        return j
    i = nxt(i)
    if i >= len(toks) or re.search(r"[.;:!?]", t[end:toks[i][1]]):
        return None, end
    w, _a, b = toks[i]
    lw = w.lower()
    we = t[start:end].lower() == "we"
    if lw in ("will", "shall"):
        j = nxt(i + 1)
        return "future", toks[j][2] if j < len(toks) else b
    if lw in ("have", "has"):
        j = nxt(i + 1)
        if j < len(toks) and _past(toks[j][0]):
            return "past", toks[j][2]
        return None, b
    if lw in FACT or lw in STOP or not w.isalpha() or w[:1].isupper():
        return None, b
    if lw in ("do", "does"):
        j = nxt(i + 1)
        return "present", toks[j][2] if j < len(toks) else b
    if _past(lw):
        return "past", b
    if we or (lw.endswith("s") and not lw.endswith("ss")):
        return "present", b
    return None, b


def review(paras, sheet, refs, on, emit):
    """Calls emit(rid, paragraph, start, end, fix, why, section) for every voice finding."""
    vals = (sheet or {}).get("values") or {}
    company = ((refs or {}).get("company") or "").strip()
    crx = _company_rx(company)
    run = _running(paras)
    if on("voice_person"):
        _person(run, vals.get("voice_person") or "Not set", company, crx, emit)
    if on("voice_tense"):
        _tense(run, company, crx, emit)
    if on("voice_weak"):
        weak = (sheet or {}).get("weak")
        _weak(run, list(WEAK) if weak is None else list(weak), crx, emit)


def _person(run, way, company, crx, emit):
    wes, cos = [], []
    for p, sec, t in run:
        wes += [(p, sec, m.start(), m.end()) for m in WE.finditer(t)]
        if crx is not None:
            cos += [(p, sec, m.start(), m.end()) for m in crx.finditer(t)]
    name = company or "the company name"
    if way == "We":
        flag, usual, said = cos, "we", "Rules: we write of ourselves as we"
    elif way == "The company name":
        flag, usual, said = wes, name, f"Rules: we write of ourselves as {name}"
    else:
        if crx is None or len(wes) == len(cos):
            return
        flag, usual = (cos, "we") if len(wes) > len(cos) else (wes, name)
        said = f"The draft speaks of us as {usual} most ({max(len(wes), len(cos))} times against {min(len(wes), len(cos))})"
    for p, sec, a, b in flag:
        emit("voice_person", p, a, b, f"Rewrite: {usual}", said + "; keep one way through the draft.", sec)


def _tense(run, company, crx, emit):
    by_sec = {}
    for p, sec, t in run:
        for a, b in subjects(t, crx):
            form, end = tense_of(t, a, b, company)
            if form:
                by_sec.setdefault(sec, []).append((form, p, a, end))
    for sec, found in by_sec.items():
        if any(h in sec.lower() for h in PAST_HEADS):
            for form, p, a, end in found:
                if form in ("present", "future"):
                    emit("voice_tense", p, a, end, "Rewrite: past tense (we delivered)",
                         "A past performance section tells what we did, in the past tense.", sec)
            continue
        fut = sum(1 for f in found if f[0] == "future")
        pres = sum(1 for f in found if f[0] == "present")
        if fut == pres:
            continue
        usual, other = ("future", "present") if fut > pres else ("present", "future")
        say = "will + verb (we will deliver)" if usual == "future" else "the present (we deliver)"
        for form, p, a, end in found:
            if form == other:
                emit("voice_tense", p, a, end, f"Rewrite: {say}",
                     f"This section tells what we do with {say} ({max(fut, pres)} times against {min(fut, pres)}); "
                     "keep one tense.", sec)


def _weak(run, words, crx, emit):
    words = sorted({w.strip().lower() for w in words if w and w.strip()}, key=len, reverse=True)
    if not words:
        return
    subj = r"(?:we|We|WE)" + (f"|{crx.pattern}" if crx is not None else "")
    rx = re.compile(r"(?<![\w'’-])(?:" + subj + r")((?:\s+(?:\w+ly|also|will|then|each|not))*)\s+(?i:("
                    + "|".join(r"\s+".join(re.escape(x) for x in w.split()) for w in words) + r"))(?![\w-])")
    for p, sec, t in run:
        for m in rx.finditer(t):
            emit("voice_weak", p, m.start(2), m.end(2), "Rewrite: a firm promise (we will ...)",
                 "A weak word where we promise something; say what we will do.", sec)
