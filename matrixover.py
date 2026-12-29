"""A matrix laid over the solicitation (4.370.0, open item 302; claude/stationkeeper-matrix-direction.md, "The matrix laid
over the solicitation"): which rows of a matrix cover each requirement, and where each row came from. One row can cover
several requirements, and one requirement can be split across rows, so the match is made from the solicitation's side:
the share of a requirement's own words, its rare words weighing more, that a row carries.

A requirement is Found ("ok"), Look At ("look") or Not Found ("no"). A changed number, a shall that became should, a not
that came or went, a limit turned round or a part left out is Look At, never Found: a wrong Found is worse than a
question. What the person answered (overanswers) is used in place of the match for that wording.
Rules only (No AI); nothing leaves the PC."""
import collections
import difflib
import hashlib
import heapq
import math
import re

CUT = 0.5                                             # a row that carries this share of a requirement is about it
CLOSE = 0.34                                          # ... or this share, for a row that is about nothing else, in the same paragraph
CLEAR = 0.26                                          # more than this share of the requirement missing: a part is left out
RUN = 0.15                                            # ... or this share, when it is several words together
SHORT = 6                                             # in a requirement of this few words, what is to be done is most of it
PART = 0.6                                            # a row this much made of the requirement can carry a part of it
MOST = 16                                             # rows weighed closely for one requirement
WINDOW = 3                                            # sentences of a long cell looked at together
WHY = {"number": "A number is different.", "numbers": "The numbers are different.", "should": "“Shall” became “{}”.",
       "gone": "The solicitation says “not” and the row doesn't.", "came": "The row says “not” and the solicitation doesn't.",
       "limit": "The limit is the other way round.", "part": "Part of this isn't in the row.",
       "reworded": "Reworded. Many of the words are different.",
       "picture": "This page was read from a picture, and a few words read differently."}

_WORD = re.compile(r"[A-Za-z]-\d+(?:\.\d+)*|\d+(?:[.,:]\d+)*|[A-Za-z]+(?:['’][a-z]+)?|\d+[A-Za-z]+")
_OCR_WORD = re.compile(r"[A-Za-z]-\d+(?:\.\d+)*|\d+(?:[.,:]\d+)*(?![A-Za-z])|[A-Za-z0-9]+")
_END = re.compile(r"[;\n•]|[.?!:](?=\s|$)")
_STOP = set("a an the of to in for and or nor each every any all by with as is are be been being that which this these those its it "
            "on at from into shall must will should may can could would might offeror offerors contractor contractors proposer their they "
            "them he she his her how not no than then so if when also both either such other through per via within only more less fewer "
            "least most up do does have has had there where who whom whose what while during under over between including include includes "
            "included following".split())
_PLAIN = set("provide describe submit identify show give use proposal proposals proposed propose government ensure address discuss".split())
_SAME = {"personnel": "person", "people": "person", "staff": "person", "persons": "person", "facsimile": "fax", "faxed": "fax", "emailed": "email",
         "mailed": "mail", "larger": "large", "utilize": "use", "utilized": "use", "percentage": "percent", "pct": "percent",
         "retention": "retain", "description": "describe", "documentation": "document", "certification": "certify"}
_ONES = {w: n for n, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
                                    "seventeen eighteen nineteen".split())}
_TENS = {w: n * 10 for n, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split(), 2)}
_ROMAN = re.compile(r"^(?:I|II|III|IV|V|VI|VII|VIII|IX|X|XI|XII)$")
_HARD = re.compile(r"\b(shall|must|will|required to)\b", re.I)
_SOFT = re.compile(r"\b(should|may|can|could|encouraged to|optional(?:ly)?)\b", re.I)
_MAX = re.compile(r"\b(?:no (?:more|greater|larger|later|longer) than|not (?:to )?exceed(?:ing)?|at most|maximum|up to|or (?:less|fewer|smaller|earlier))\b", re.I)
_MIN = re.compile(r"\b(?:no (?:less|fewer|smaller|earlier|shorter) than|at least|minimum|or (?:more|greater|larger|later))\b", re.I)
_NOT = re.compile(r"\b(not|never|cannot|without|neither|nor|prohibited)\b|n['’]t\b|\bno\b(?! (?:more|greater|larger|later|longer|less|fewer|smaller|earlier|shorter) than)", re.I)

Tok = collections.namedtuple("Tok", "key a b number")  # what it is matched by, where it is in the text, whether it is a number


def key(text):
    """The words of a passage or a row, however they are spaced or cased: what an answer is kept by."""
    return hashlib.sha1(" ".join(re.findall(r"\w+", str(text or "").casefold())).encode("utf-8")).hexdigest()[:16]


def _stem(w):
    w = _SAME.get(w, w)
    if len(w) > 4 and w.endswith("ies"):
        w = w[:-3] + "y"
    elif len(w) > 4 and w.endswith("s") and not w.endswith(("ss", "us", "is")):
        w = w[:-1]
    for s in ("ing", "ed"):
        if w.endswith(s) and len(w) > len(s) + 2 and re.search("[aeiouy]", w[:-len(s)]):
            w = w[:-len(s)]
            if len(w) > 3 and w[-1] == w[-2] and w[-1] not in "lsz":
                w = w[:-1]
            break
    if len(w) > 3 and w.endswith("e"):
        w = w[:-1]
    return _SAME.get(w, w)


def tokens(text, picture=False):
    """The words that say something, and every number (forty, 40 and XL-style volume numbers) with where each is."""
    text = re.sub(r"(?i)\be-mail", lambda m: "email ", text)  # one word, the same length
    out = []
    for m in (_OCR_WORD if picture else _WORD).finditer(text):
        t, a, b = m.group(0), m.start(), m.end()
        low = t.lower()
        if t[0].isdigit() and re.fullmatch(r"[\d.,:]+", t):
            v = t.replace(",", "")
            v = re.sub(r"\.0+$", "", v)
            if out and out[-1].number and out[-1].key == "#" + v and text[out[-1].b:a].strip() == "(":
                continue                              # two (2)
            out.append(Tok("#" + v, a, b, True))
        elif low in _TENS:
            out.append(Tok(f"#{_TENS[low]}", a, b, True))
        elif low in _ONES:
            n = _ONES[low]
            if out and out[-1].number and text[out[-1].b:a] in ("-", " ") and text[out[-1].a:out[-1].b].lower() in _TENS and 0 < n < 10:
                out[-1] = Tok(f"#{int(out[-1].key[1:]) + n}", out[-1].a, b, True)     # twenty-five
            else:
                out.append(Tok(f"#{n}", a, b, True))
        elif _ROMAN.match(t):
            out.append(Tok("#" + t, a, b, True))
        elif re.fullmatch(r"[A-Za-z]-\d[\d.]*", t):
            out.append(Tok("#" + t.upper(), a, b, True))
        elif low not in _STOP and len(low) > 1:
            out.append(Tok(_stem(low.replace("’", "'").split("'")[0]), a, b, False))
    return out


def page_no(it):
    """The page a piece is on, from 1 (0 when it is not known)."""
    m = re.match(r"\s*(\d+)", str(it.get("page") or "")) or re.search(r"(?i)\bp(?:age|\.)?\s*(\d+)", str(it.get("loc") or ""))
    return int(m.group(1)) if m else 0


def passages(items, old=()):
    """The solicitation's pieces, in its order, as what a matrix is laid over. kind: "must" (shall, must, an order), "eval"
    (how it is scored), "soft" (should, may: marked, not counted), "" (background). old: files a newer version replaced."""
    out = []
    for it in items:
        lead = "" if it.get("lead_in") else " ".join(str(it.get("lead") or "").split())
        text = " ".join(str(it.get("text") or "").split())
        if not text:
            continue
        s = it.get("strength") or ""
        if not s:                                     # a piece added by hand, or read before 2.0 kept it
            import compliance as C
            s = (C.classify(text, lead, (it.get("section", ""), "")) or {}).get("strength", "")
        kind = "eval" if s == "Evaluation" or it.get("type") == "Evaluation" else "must" if s == "Mandatory" else \
            "soft" if s in ("Desired", "Optional") else ""
        out.append({"id": it["id"], "text": text, "lead": lead, "full": f"{lead} {text}" if lead and lead not in text else text, "kind": kind,
                    "file": it.get("file", ""), "section": it.get("section", ""), "title": it.get("section_title", ""),
                    "page": it.get("page", ""), "loc": it.get("loc", ""), "old": it.get("file", "") in old, "picture": bool(it.get("picture"))})
    return out


class _Text:
    """A passage or a row, read once: its words, its sentences and the words beside each number."""

    def __init__(self, text, picture=False):
        self.text = text
        self.toks = tokens(text, picture)
        ends = [m.end() for m in _END.finditer(text)]
        self.clause = []
        k = 0
        for t in self.toks:
            while k < len(ends) and t.a >= ends[k]:
                k += 1
            self.clause.append(k)
        self.bounds = [0] + ends + [len(text)]
        self.keys = {t.key for t in self.toks}
        self._near = {}

    def near(self, i):
        """The words beside the number at i: two after it, one before."""
        got = self._near.get(i)
        if got is None:
            got = self._near[i] = {t.key for t in self.toks[max(0, i - 1):i + 3]} - {self.toks[i].key}
        return got

    def part(self, k):
        return self.text[self.bounds[k]:self.bounds[k + 1]] if k + 1 < len(self.bounds) else ""


def _joined(texts):
    return _Text("\n".join(texts))


class Over:
    """rows: [{"n", "text", "ref"}]. answers: .get(passage's text, row's text) -> "yes", "no" or "", .adds(text) -> bool."""

    def __init__(self, passages, rows, answers=None):
        self.passages, self.rows, self.answers = passages, rows, answers
        self.by = {p["id"]: p for p in passages}
        self.at = {p["id"]: i for i, p in enumerate(passages)}
        self.row = {r["n"]: r for r in rows}
        self._p = {p["id"]: _Text(p["full"], p["picture"]) for p in passages}
        self._r = {r["n"]: _Text(r["text"]) for r in rows}
        df = collections.Counter(k for p in passages if not p["old"] for k in self._p[p["id"]].keys)
        n = max(1, len(passages))
        self._w = lambda k: (0.35 if k[0] == "#" else 0.4 if k in _PLAIN else 1.0) * math.log(1 + n / (1 + df.get(k, 0)))
        self._post = collections.defaultdict(list)
        for r in rows:
            for k in self._r[r["n"]].keys:
                self._post[k].append(r["n"])
        self._same = collections.defaultdict(list)
        for r in rows:
            self._same[key(r["text"])].append(r["n"])
        self._pairs = {p["id"]: self._pair(p) for p in passages}
        self.resolve()

    # ------------------------------------------------------------ every row that is about the requirement
    def _pair(self, p):
        """[(row, share of the requirement it carries, what is different)], the best first."""
        P = self._p[p["id"]]
        whole = sum(map(self._w, P.keys))
        same = self._same.get(key(p["full"]))
        if same:                                      # word for word: whatever the words are
            return [{"rows": [n], "share": 1.0, "have": P.keys, "why": "", "marks": [], "row_marks": [], "same": True} for n in same]
        if not whole or not any(k[0] != "#" for k in P.keys):
            return []
        got = collections.defaultdict(float)
        many = max(200, len(self.rows) // 4)
        ks = sorted(P.keys, key=lambda k: len(self._post.get(k, ())))
        for k in ks:                                  # a word most rows have only adds to a row that has a rarer one
            on = self._post.get(k, ())
            w = self._w(k)
            if len(on) > many and got:
                on = [n for n in got if k in self._r[n].keys]
            for n in on:
                got[n] += w
        top = heapq.nsmallest(MOST, ((-s, n) for n, s in got.items() if s / whole >= 0.2))
        out = [self._judge(p, P, whole, self._r[n], [n]) for _s, n in top]
        if p["picture"]:
            out = [self._read(p, P, whole, n) for n in [n for _s, n in top] or self._r]
        out = [x for x in out if x["share"] >= 0.2]
        out.sort(key=lambda x: (-x["share"], x["rows"][0]))
        return out

    def _read(self, p, P, whole, n):
        """A page read from a picture: a word one letter off is the same word, and says so."""
        R = self._r[n]
        swap = {}
        for k in P.keys - R.keys:
            if len(k) >= 4:
                near = difflib.get_close_matches(k, [x for x in R.keys if len(x) >= 4], 1, 0.75)
                if near:
                    swap[k] = near[0]
        x = self._judge(p, P, whole, R, [n], swap)
        if swap or (x["share"] < 1 and not x["why"]):
            x["why"] = (WHY["picture"] + " " + x["why"]).strip()
        return x

    def _window(self, P, R, swap):
        """The sentences of the row that carry the most of the requirement: a long cell is not one bag of words."""
        last = max(R.clause, default=0)
        want = {swap.get(k, k) for k in P.keys}
        best = (0.0, 0, last)
        if last < WINDOW:
            return 0, last
        by = collections.defaultdict(set)
        for t, c in zip(R.toks, R.clause):
            if t.key in want:
                by[c].add(t.key)
        for a in range(0, last + 1):
            ks = set().union(*(by.get(c, set()) for c in range(a, a + WINDOW)))
            s = sum(map(self._w, ks))
            if s > best[0] + 1e-9:
                best = (s, a, a + WINDOW - 1)
        return best[1], best[2]

    def _judge(self, p, P, whole, R, ns, swap=None):
        swap = swap or {}
        lo, hi = self._window(P, R, swap) if len(ns) == 1 else (0, 10 ** 6)
        inside = [(i, t) for i, (t, c) in enumerate(zip(R.toks, R.clause)) if lo <= c <= hi]
        keys = {t.key for _i, t in inside}
        have = {k for k in P.keys if swap.get(k, k) in keys}
        share = sum(map(self._w, have)) / whole
        x = {"rows": ns, "share": share, "have": {swap.get(k, k) for k in have}, "why": "", "marks": [], "row_marks": [], "text": R.text}
        if share < CLOSE:                             # only ever a part of it: what is different is not asked
            return x
        why = []
        self._numbers(P, R, inside, x, why)
        self._words(p, P, R, inside, have, x, why)
        self._part(P, have, whole, share, x, why)
        x["why"] = " ".join(why)
        return x

    def _numbers(self, P, R, inside, x, why):
        """Each number with the words beside it: five contracts in three years is not three contracts in five years."""
        theirs = [(i, t, R.near(i)) for i, t in inside if t.number]
        left, bad = [], []
        for i, t in enumerate(P.toks):
            if not t.number:
                continue
            by = P.near(i)
            same = [j for j, u, _n in theirs if u.key == t.key]
            if any(by & n for j, u, n in theirs if u.key == t.key):
                continue
            other = [(j, u) for j, u, n in theirs if u.key != t.key and by & {k for k in n if k[0] != "#"} and
                     not any(v.key == u.key and P.near(q) & n for q, v in enumerate(P.toks) if v.number)]
            if other:
                bad.append(t)
                x["row_marks"].append((other[0][1].a, other[0][1].b))
            elif not same and t.key != "#1":
                left.append(t)
        if bad:
            why.append(WHY["number" if len(bad) == 1 else "numbers"])
            x["marks"] += [(t.a, t.b) for t in bad]
        if left:
            x["marks"] += [(t.a, t.b) for t in left]
            why.append(WHY["part"])

    def _words(self, p, P, R, inside, have, x, why):
        """Shall and should, not, and which way a limit goes, in the sentence of the row that is about the requirement."""
        got = collections.Counter()
        for i, t in inside:
            if t.key in x["have"]:
                got[R.clause[i]] += self._w(t.key)
        if not got:
            return
        top = max(got.values())
        on = [c for c, s in got.items() if s >= top * 0.5]
        said = " ".join(R.part(c) for c in on)
        text = P.text
        if p["kind"] in ("must", "eval") and not _HARD.search(said):
            m = _SOFT.search(said)
            if m and not re.search(rf"\b{re.escape(m.group(1))}\b", text, re.I):
                c = next(c for c in on if _SOFT.search(R.part(c)))
                k = _SOFT.search(R.part(c))
                x["row_marks"].append((R.bounds[c] + k.start(1), R.bounds[c] + k.end(1)))
                h = _HARD.search(text)
                if h:
                    x["marks"].append((h.start(1), h.end(1)))
                why.append(WHY["should"].format(m.group(1).lower()))
        a, b = _MAX.search(text), _MIN.search(text)
        c, d = _MAX.search(said), _MIN.search(said)
        turned = (a and not b and d and not c) or (b and not a and c and not d)
        if turned:
            m = a or b
            x["marks"].append((m.start(), m.end()))
            why.append(WHY["limit"])
        plain = lambda s: _MAX.sub(" ", _MIN.sub(" ", s))
        ours, theirs = _NOT.search(plain(text)), _NOT.search(plain(said))
        if ours and not theirs:                       # its not can be in another sentence than most of its words
            c = next(c for c in range(len(P.bounds) - 1) if _NOT.search(plain(P.part(c))) or c == len(P.bounds) - 2)
            ks = {t.key for t, k in zip(P.toks, P.clause) if k == c}
            also = collections.Counter()
            for i, t in inside:
                if t.key in ks:
                    also[R.clause[i]] += self._w(t.key)
            theirs = bool(also) and _NOT.search(plain(R.part(max(also, key=also.get))))
        if ours and not theirs and not turned and not (a and c):
            m = next((m for m in _NOT.finditer(text) if not any(k.start() <= m.start() < k.end() for k in _MAX.finditer(text))), None)
            if m:
                x["marks"].append((m.start(), m.end()))
            why.append(WHY["gone"])
        elif theirs and not ours and not turned:
            whole = sum(self._w(t.key) for i, t in inside if R.clause[i] in on) or 1
            if sum(self._w(t.key) for i, t in inside if R.clause[i] in on and t.key in x["have"]) / whole >= 0.6:
                c = next((c for c in on if _NOT.search(plain(R.part(c)))), None)
                m = _NOT.search(R.part(c)) if c is not None else None
                if m:
                    x["row_marks"].append((R.bounds[c] + m.start(), R.bounds[c] + m.end()))
                why.append(WHY["came"])

    @staticmethod
    def _verb(P):
        """What is to be done: the word after shall or must, when it says something of its own."""
        m = _HARD.search(P.text)
        m = m and re.compile(r"\s+(?:not\s+)?(?:be\s+)?([A-Za-z]+)").match(P.text, m.end())
        t = next((t for t in P.toks if t.a == m.start(1)), None) if m else None
        return t.key if t is not None and t.key not in _PLAIN else ""

    def _part(self, P, have, whole, share, x, why):
        runs, now = [], []
        for t in P.toks:
            if t.key in have or t.number:
                if now:
                    runs.append(now)
                now = []
            else:
                now.append(t)
        if now:
            runs.append(now)
        size = lambda r: sum(self._w(k) for k in {t.key for t in r}) / whole
        gone = [r for r in runs if len({t.key for t in r}) > 1 and size(r) >= RUN]
        short = len({t.key for t in P.toks if not t.number}) <= SHORT and self._verb(P) not in have | {""}
        if not gone and 1 - share <= CLEAR and not short:
            return
        x["marks"] += [(r[0].a, r[-1].b) for r in (gone or runs)]
        w = WHY["reworded"] if share < 0.62 else WHY["part"]
        if w not in why:
            why.append(w)

    # ------------------------------------------------------------ what it comes to, with the answers
    def resolve(self):
        """After an answer: the same rows, settled again (nothing is matched again)."""
        say = self.answers.get if self.answers is not None else (lambda _p, _r: "")
        self._links, self._state, self._add = {}, {}, {}
        clean = collections.defaultdict(set)          # row -> its words that a requirement found in it already accounts for
        todo = []
        for p in self.passages:
            pid = p["id"]
            pairs, yes = self._pairs[pid], []
            if self.answers is not None and self._asked(p):
                yes = [r for r in self.rows if say(p["full"], r["text"]) == "yes"]
                pairs = [x for x in pairs if say(p["full"], self.row[x["rows"][0]]["text"]) != "no"]
            self._add[pid] = bool(self.answers is not None and self.answers.adds(p["full"]))
            if yes:
                self._put(p, "ok", [self._link(r["n"], next((x for x in pairs if x["rows"][0] == r["n"]), None), "yes") for r in yes])
            else:
                good = [x for x in pairs if x["share"] >= CUT and not x["why"] and self._enough(p, x)]
                good = good or self._between(p, pairs)
                if good:
                    self._put(p, "ok", [self._link(n, x) for x in good for n in x["rows"]])
                else:
                    todo.append((p, pairs))
                    continue
            for k in self._links[pid]:
                clean[k["row"]["n"]] |= self._p[pid].keys
        for p, pairs in todo:                         # a row that is another requirement word for word is not a near one for this
            near = [x for x in pairs if x["share"] >= CUT and self._enough(p, x) and not x["have"] <= clean[x["rows"][0]]]
            top = max((x["share"] for x in near), default=0)
            near = [x for x in near if x["share"] >= top - 0.1][:3]
            self._put(p, "look" if near else "no", [self._link(x["rows"][0], x) for x in near])
        self._loose(todo)

    def _asked(self, p):
        f = getattr(self.answers, "about", None)
        return True if f is None else f(p["full"])

    def _put(self, p, state, links):
        self._links[p["id"]] = links
        self._state[p["id"]] = state if p["kind"] and not p["old"] else ""

    def _link(self, n, x, said=""):
        x = x or {"share": 0.0, "why": "", "marks": [], "row_marks": []}
        one = len(x.get("rows", [n])) == 1
        return {"row": self.row[n], "share": x["share"], "why": "" if said else x["why"], "said": said,
                "marks": [] if said else sorted(set(x["marks"])), "row_marks": sorted(set(x["row_marks"])) if one and not said else []}

    def _enough(self, p, x):
        """One word in common is a match only when the requirement has no other."""
        if x.get("same"):
            return True
        P = self._p[p["id"]]
        words = {k for k in P.keys if k[0] != "#"}
        return len({k for k in x["have"] if k[0] != "#"}) >= min(2, len(words))

    def _between(self, p, pairs):
        """Rows that each carry a part of it, and all of it between them."""
        P = self._p[p["id"]]
        some = []
        for x in pairs[:12]:
            R = self._r[x["rows"][0]]
            whole = sum(map(self._w, R.keys)) or 1
            if x["share"] >= CUT or sum(self._w(k) for k in R.keys & P.keys) / whole >= PART:
                some.append(x)
        pick, have = [], set()
        for x in some:
            if x["have"] - have and (not pick or sum(map(self._w, x["have"] - have)) / sum(map(self._w, P.keys)) >= 0.1):
                pick.append(x); have |= x["have"]
        if len(pick) < 2:
            return []
        ns = [x["rows"][0] for x in pick]
        got = self._judge(p, P, sum(map(self._w, P.keys)), _joined([self.row[n]["text"] for n in ns]), ns)
        return [got] if not got["why"] else []

    def _loose(self, todo):
        """A row that is about nothing yet, beside a requirement in the same paragraph that no row covers: worth a look."""
        import outsideplan as OP
        used = {k["row"]["n"] for ks in self._links.values() for k in ks}
        for p, pairs in todo:
            if self._links[p["id"]] or not p["kind"]:
                continue
            for x in pairs:
                r = self.row[x["rows"][0]]
                if x["share"] >= CLOSE and r["n"] not in used and r.get("ref") and self._enough(p, x) and OP.same_ref(r["ref"], p["section"]):
                    used.add(r["n"])
                    self._put(p, "look", [self._link(r["n"], x)])
                    break

    # ------------------------------------------------------------ what the page asks
    def state(self, pid):
        """"ok", "look", "no", or "" for background."""
        return self._state[pid]

    def links(self, pid):
        """[{"row", "share", "why", "said", "marks", "row_marks"}]: the rows that cover it, or the ones to look at."""
        return self._links[pid]

    def added(self, pid):
        return self._add[pid]

    def places(self, n):
        """The passages a row came from, in the solicitation's order (not from a version that was replaced)."""
        return [p for p in self.passages if not p["old"] and any(k["row"]["n"] == n for k in self._links[p["id"]])]

    def came(self):
        """{row: its passages}, for every row at once."""
        out = collections.defaultdict(list)
        for p in self.passages:
            if not p["old"]:
                for n in dict.fromkeys(k["row"]["n"] for k in self._links[p["id"]]):
                    out[n].append(p)
        return out

    def near(self, pid):
        """The rows that share the most with a requirement, however little, the nearest first."""
        return [x["rows"][0] for x in self._pairs[pid]]

    def old_places(self, n):
        return [p for p in self.passages if p["old"] and any(k["row"]["n"] == n for k in self._links[p["id"]])]

    def loose(self):
        """The rows that match nothing, in their order."""
        used = {k["row"]["n"] for p in self.passages if not p["old"] for k in self._links[p["id"]]}
        return [r["n"] for r in self.rows if r["n"] not in used]

    def counted(self, file=None):
        return [p for p in self.passages if p["kind"] in ("must", "eval") and not p["old"] and (file is None or p["file"] == file)]

    def counts(self, file=None):
        c = collections.Counter(self._state[p["id"]] for p in self.counted(file))
        return {"ok": c["ok"], "look": c["look"], "no": c["no"], "all": sum(c.values())}

    def section(self, file, sec):
        """(found, of how many) in one section of one document."""
        ps = [p for p in self.counted(file) if p["section"] == sec]
        return sum(self._state[p["id"]] == "ok" for p in ps), len(ps)

    def todo(self, file=None):
        return [p for p in self.counted(file) if self._state[p["id"]] == "look" or (self._state[p["id"]] == "no" and not self._add[p["id"]])]

    def next(self, pid, file=None):
        """The next one to look at after pid; at the end, the first again. None when there is nothing left."""
        ps = self.todo(file)
        at = self.at.get(pid, -1) if pid else -1
        return next((p for p in ps if self.at[p["id"]] > at), ps[0] if ps else None)
