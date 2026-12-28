"""Likely Ordinary Words (4.365.0, OG-A, open item 289): which finds on Acronyms > Decide are likely a word written in
capitals, a person's name or a misread, not an acronym. His pick 2026-12-27 07:45 MT: "I3 Set names and drawing words
apart"; his cards 08:28 to 08:29 MT: "Last, after the other terms", "Tick list, one button", "Words everywhere, names this
effort".

A find goes in the group only while it is to decide and in capitals, and is a word (four letters or more in the app's
spelling list, or one of a few short ones), a person's name (person_names.txt, or someone named in the effort), or a
misread of a word (T0RQUE, CARGOLATCH). Never one a database or the customer's list knows, one whose meaning is written
in the documents, or one marked for its author. The group only sets finds apart; nothing is left out here.

kind(term, people) -> WORD, NAME, MISREAD or ""        reads_as(term) -> the word a misread reads as, or ""
group(session, people, reviewed) -> {term: its kind}    GOES[kind] -> "every" or "effort", where it goes when left out
keep / unkeep / kept: the words he unticked, never in the group again. Rules only (No AI); nothing leaves the PC. No Qt."""
import re

WORD, NAME, MISREAD = "word", "name", "misread"
GOES = {WORD: "every", NAME: "effort", MISREAD: "effort"}
KEY = "acr_ordinary_kept"                                  # {term: True}: unticked, so it is a term to decide like any other
LEAST = 4                                                  # letters of a word, and of each half of two run together

# Words of two and three letters that are not also common acronyms (MAX, STD, EVA, ROM, IT, AT and TO are, so they stay out).
SHORT = set("""of by if no on per and the for all any are but did end few get had has her him his how its key let low may new nor
not now off old one our out own red row run see she six ten top too try two use via was way who why yes yet you""".split())
DATES = set("""january february march april may june july august september october november december monday tuesday wednesday
thursday friday saturday sunday""".split())
# In the spelling list, and acronyms or short forms all the same: the ones SCOWL itself writes in capitals, then our trade's.
NOT_WORDS = set("""abta aclu acth adhd adsl afaik afdc agms algol amus anzus asap asbo asbos ascii asean aspca atvs awacs bafta
bogof bpoe bscs btec byob catv cctv celta cllr cobol consol covid dbms deet dmca dmso dvrs ebcdic eeoc emts esol espn eula
eulas faqs fdic fica fifo fmri fnma fofl fortran fslic fwiw gatt gcse geds geog gigo gmat gmos gnupg gnvq gprs hcfc hdmi hdtv
hgvs hncs hsbc html http iaea icao icbm icsh ieee ielts ikea imax imho imnsho inri isas isbn isbns isdn isis isps jhvh jpeg
jpegs lgbt lifo loran lorans lsat mbes meps mirv mlle mooc mori mpeg mpvs mrsa msps naacp naafi nafta nasa nascar nasdaq nato
ncaa ncos nlrb norad nsfw ntsc nvidia nvqs nyse oaps oecd ohps ohsa opec osha otoh paba paye pcbs pcmcia pdfs pgce pgces psat
pshe ptas rcmp reit resp retd risc rofl rotc rsfsr rsvp rtfm saes sars sase sases sats scart scsi sdlp seato secam sgml sids
spca stol suse swak tefl tesl tesol tgif toefl toeic ucla umpc unesco unicef unix usaf usbs uscg usda usenet usia usmc usps
ussr vdts voip vols vtol wpcs wrac wraf yhvh ymca ymha ymmv ywca ywha
aids basic bios cons jato midi nimby pascal salt satcom swat tarp tiff wasp wats wysiwyg
cage cots gots mots laser lasers radar radars sonar sonars lidar lidars ladar ladars maser masers swot sage pert mems dart
darts scuba codec codecs leds leos stem raid sams dias ella nava coax hass demo info spec specs temp temps telecom config
intel recon ammo prelim sync comm comms dept govt approx""".split())
_CAPS = re.compile(r"[A-Z0]{2,}")
_names = None


def _words():
    import techedit
    return techedit.word_list()


def _list_names():
    """The names that ship with the app, read once; comment lines left out."""
    global _names
    if _names is None:
        import app_gui as A
        try:
            with open(A.asset_path("person_names.txt") or "", encoding="utf-8") as f:
                _names = {w.strip() for w in f if w.strip() and not w.startswith("#")}
        except OSError:
            _names = set()
    return _names


def _is_word(low):
    if low in SHORT or low in DATES:
        return True
    return len(low) >= LEAST and low not in NOT_WORDS and low in _words()


def surnames(people):
    """The names in a list of people, in capitals: Ana Zzyvek gives ANA and ZZYVEK. Only parts written as a name is, so a role
    or initials typed there (TBD, PMO Lead) give nothing of their own."""
    out = set()
    for p in people or ():
        parts = re.findall(r"[^\W\d_]+", str(p or ""))
        if any(len(x) > 1 and x.isupper() for x in parts):
            continue
        out |= {x.upper() for x in parts if len(x) >= 3 and x[0].isupper()}
    return out


def reads_as(term):
    """T0RQUE reads as TORQUE, CARGOLATCH as CARGO LATCH; "" for anything else."""
    t = str(term or "")
    if not _CAPS.fullmatch(t):
        return ""
    low = t.lower()
    if "0" in t:
        fixed = low.replace("0", "o")
        return fixed.upper() if len(fixed) >= LEAST and _is_word(fixed) else ""
    if _is_word(low) or low in NOT_WORDS:
        return ""
    for i in range(LEAST, len(low) - LEAST + 1):
        if _is_word(low[:i]) and _is_word(low[i:]):
            return f"{t[:i]} {t[i:]}"
    return ""


def _kind(t, mine):
    if not _CAPS.fullmatch(t):
        return ""
    low = t.lower()
    if low in NOT_WORDS:
        return ""
    known = low in _list_names()                           # the spelling list holds names in small letters too (patel);
    if _is_word(low) and (low in DATES or not known):      # person_names.txt leaves out every name that is a word (park)
        return WORD
    return NAME if known or t in mine else MISREAD if reads_as(t) else ""


def kind(term, people=()):
    return _kind(str(term or ""), surnames(people))


def _has_meaning(t, d):
    """Whether its meaning is written in the documents. A phrase whose first letters fit is chance for a word of two or
    three letters, and tells nothing unless it is written as a name (sure)."""
    if any(d.get(k) for k in ("customer_definitions", "definitions", "text_defs", "spelled")):
        return True
    return len(t) >= LEAST and any(p.get("sure") for p in d.get("phrases") or ())


def group(s, people=(), reviewed=()):
    """{term: its kind} for the finds that are likely ordinary and still to decide. reviewed: those marked Author review."""
    if s is None:
        return {}
    import acrlater as LT
    import acrpages as AG
    out, mine, off = {}, surnames(people), None
    for t, d in (s.results or {}).items():
        if AG.state_of(d) != "decide" or d.get("gone") or d.get("file_error"):
            continue
        k = _kind(t, mine)
        if not k or _has_meaning(t, d):
            continue
        if off is None:                                    # the settings are read once, and only when they are needed
            off = kept(s) | set(LT.marks(s)) | set(reviewed or ())
        if t not in off and not s.known_in(t, d):
            out[t] = k
    return out


# ------------------------------------------------------------------ the words he unticked
def kept(s):
    ws = getattr(s, "ws", None)
    got = ws.get(KEY, {}) if ws is not None else {}
    return set(got) if isinstance(got, dict) else set()


def _save(s, terms, was):
    if terms != was and getattr(s, "ws", None) is not None:
        s.ws.set(KEY, {t: True for t in sorted(terms)})


def keep(s, terms):
    was = kept(s)
    _save(s, was | set(terms), was)


def unkeep(s, terms):
    was = kept(s)
    _save(s, was - set(terms), was)
