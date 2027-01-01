"""People's names spelled right, and the same way throughout (4.382.0, NC-1; open item 313; "People's names" on
claude/stationkeeper-technical-editing-direction.md; his cards of 2027-01-01). Copy Review and the macros in Word and PowerPoint
(SKW_TeNames.bas) run the same steps in the same order: change both. tests/names_cases.py holds the cases both must answer alike.

places(paras, people, keep, proper) -> [{"para", "start", "end", "hit", "fix", "choices", "why"}] in reading order
  paras   techedit.read's paragraphs        people  [{"name", "from"}], the effort's lists in order (peoplenames)
  keep    names kept as right for this effort (This Is Right)       proper  the effort's proper nouns
  fix     the right spelling, "" when there is more than one to pick from (then "choices" holds them)
person(text) -> a list's line read as a person's name, or None when it is not one

Close: the first or the last name is the same and the other is one letter off (two in a name of six letters or more; two
letters swapped count as one). Two people on the lists are never taken for each other. A name on no list is compared with the
other names in the document, and the form used most is offered. Rules only (No AI); nothing leaves the PC."""
import re

# Names in one group are one name: Bob and Robert. A name may be in more than one.
NICKNAMES = (
    "Robert Bob Bobby Rob Robbie|William Bill Billy Will Willie Liam|Richard Rick Ricky Rich Dick|James Jim Jimmy Jamie|John Johnny Jack|"
    "Jonathan Jon|Joseph Joe Joey|Michael Mike Mikey Mick|Thomas Tom Tommy|Charles Charlie Chuck|Christopher Chris|Christine Christina Chris Chrissy Tina|"
    "Daniel Dan Danny|David Dave Davey|Edward Ed Eddie Ted Ned|Theodore Ted Teddy Theo|Anthony Tony|Andrew Andy Drew|Matthew Matt|Steven Steve|Stephen Steve|"
    "Kenneth Ken Kenny|Ronald Ron Ronnie|Donald Don Donnie|Gregory Greg|Jeffrey Jeff|Geoffrey Geoff Jeff|Lawrence Larry|Gerald Gerry Jerry|Jerome Jerry|"
    "Samuel Sam Sammy|Samantha Sam Sammy|Benjamin Ben Benny|Nicholas Nick Nicky|Alexander Alex Xander Sandy|Alexandra Alex Alexa Sandra Sandy|"
    "Patrick Pat Paddy|Patricia Pat Patty Trish Tricia|Timothy Tim Timmy|Peter Pete|Philip Phil|Phillip Phil|Raymond Ray|Walter Walt|Frederick Fred Freddie|"
    "Francis Frank|Franklin Frank|Albert Al Bert|Alan Al|Allen Al|Arthur Art|Zachary Zach Zack|Joshua Josh|Jacob Jake|Nathaniel Nathan Nate|Vincent Vince Vinny|"
    "Leonard Len Lenny Leo|Douglas Doug|Harold Hal Harry|Henry Hank Harry|Eugene Gene|Martin Marty|Russell Russ|Stanley Stan|Terrence Terry|Theresa Teresa Terry Tess|"
    "Elizabeth Liz Lizzie Beth Betty Betsy Eliza|Margaret Maggie Meg Peggy Marge|Katherine Kathy Kate Katie Kat|Catherine Cathy Cate Kate Katie|Kathleen Kathy Kate|"
    "Jennifer Jen Jenny|Jessica Jess Jessie|Rebecca Becky Becca|Deborah Debbie Deb|Debra Debbie Deb|Barbara Barb Babs|Susan Sue Susie|Susanna Sue Susie|"
    "Kimberly Kim|Victoria Vicky Vicki Tori|Cynthia Cindy|Pamela Pam|Judith Judy|Jacqueline Jackie|Abigail Abby|Amanda Mandy|Angela Angie|Veronica Ronnie|"
    "Virginia Ginny|Dorothy Dot Dottie|Josephine Josie Jo|Joanna Jo|Melissa Missy Mel|Melanie Mel|Gabriel Gabe|Gabrielle Gabby|Isabella Bella Izzy|Valerie Val|"
    "Maximilian Max|Dominic Dom|Sebastian Seb|Bradley Brad|Curtis Curt|Clifford Cliff|Clinton Clint|Mitchell Mitch|Randall Randy|Randolph Randy|Rodney Rod|Wesley Wes")
# Given names that say a pair of capitalized words is a person, when no list does (with every name above)
GIVEN = (
    "Aaron Adam Adrian Aisha Aiden Alice Alicia Alison Allison Alyssa Amy Ana Andre Andrea Anita Ann Anna Anne Annie Antonio April Ashley Audrey Austin Barry Beatrice Bernard "
    "Beverly Blake Bonnie Brandon Brenda Brendan Brent Brett Brian Brianna Bridget Bruce Bryan Byron Caleb Cameron Candace Carl Carla Carlos Carmen Carol Caroline Carolyn Carrie "
    "Casey Cecilia Chad Chandra Charlotte Chelsea Cheryl Claire Clara Claudia Clayton Cody Colin Colleen Connie Connor Corey Courtney Craig Crystal Dale Damon Dana Darlene Darren "
    "Darryl Dawn Dean Deepak Denise Dennis Derek Diana Diane Diego Dolores Donna Doris Duane Dustin Dwight Dylan Earl Edith Eduardo Eileen Elaine Eleanor Elena Eli Elijah Ellen "
    "Emily Emma Eric Erica Erik Erin Ernest Ethan Eva Evan Evelyn Faith Felicia Felix Fernando Florence Gail Gary George Georgia Gina Glenn Gloria Gordon Grace Graham Grant Gwen "
    "Hannah Harvey Heather Hector Heidi Helen Herbert Holly Hope Howard Hugh Ian Ingrid Irene Isaac Ivan Jackson Jane Janet Janice Jared Jason Javier Jay Jean Jeanne Jeremy Jill "
    "Joan Joann Joanne Jodi Joel Jordan Jorge Jose Joyce Juan Juanita Judy Julia Julian Julie June Justin Karen Karl Katrina Kayla Keith Kelly Kelvin Kerry Kevin Kirk Kristen "
    "Kristin Kristina Kurt Kyle Lance Laura Lauren Laurie Leah Lee Leslie Lewis Linda Lindsay Lisa Lloyd Logan Lois Lori Louis Louise Lucas Lucy Luis Luke Lydia Lynn Madison "
    "Manuel Marc Marcia Marcus Maria Marian Marie Marilyn Mario Marion Marisa Marjorie Mark Marlene Marsha Marvin Mary Maureen Maurice May Megan Meghan Melinda Meredith Michele "
    "Michelle Miguel Mildred Miranda Miriam Molly Monica Morgan Nancy Naomi Natalie Natasha Neil Nicole Nina Noah Noel Nora Norma Norman Olivia Omar Oscar Owen Pablo Paige Paul "
    "Paula Paulina Pauline Pearl Pedro Perry Phyllis Priya Rachel Rafael Rajesh Ralph Ramon Raul Ravi Regina Renee Ricardo Rita Roberta Roberto Robin Robyn Roger Roland Rosa Rosemary "
    "Ross Roy Ruben Ruby Ruth Ryan Sally Sandra Sanjay Sara Sarah Scott Sean Seth Shane Shannon Sharon Shaun Shawn Sheila Shelby Shelly Sherry Shirley Sidney Simon Sofia Sonia "
    "Sophia Spencer Stacey Stacy Stella Stephanie Stuart Sunil Sylvia Tamara Tammy Tanya Tara Taylor Tiffany Todd Tracey Tracy Travis Trevor Troy Tyler Vanessa Vera Vernon Vickie "
    "Victor Vivian Wanda Warren Wayne Wendy Whitney Yolanda Yvette Yvonne")
# Given names that are also ordinary words, months or places: with these, two ordinary words are not a person (Grant Programs)
DOUBTFUL = "april art august austin bill charlotte chase chuck dale dawn dean don drew earl faith florence frank gene georgia grace grant hope jack jackson jean june logan madison mark may merit pat pearl ray rich rob rod ross ruby spencer sue virginia warren will".split()
TITLES = ("mr", "ms", "mrs", "dr", "miss", "prof")
SUFFIXES = ("jr", "sr", "ii", "iii", "iv")
PARTICLES = ("de", "del", "della", "der", "den", "di", "da", "das", "do", "dos", "du", "la", "le", "van", "von", "bin", "al", "el", "ter", "ten", "y")
CAP_PARTICLES = ("de", "del", "della", "di", "da", "du", "la", "le", "van", "von")
# The last word of a job title or a heading on a resume's top line: it is no person
NOT_PEOPLE = ("engineer manager director lead leader architect analyst officer specialist president scientist technician administrator coordinator consultant developer designer "
              "resume personnel team office group program support expert chief executive assistant associate operator planner scheduler writer editor tester inspector supervisor "
              "controller counsel estimator instructor trainer vitae experience summary position services systems operations management engineering").split()
# The plain letter of each accented one: 192 to 255, then 256 to 383 (the macros hold the same two lines)
_PLAIN = ("AAAAAAACEEEEIIIIDNOOOOO*OUUUUYTsaaaaaaaceeeeiiiidnooooo/ouuuuyty"
          "AaAaAaCcCcCcCcDdDdEeEeEeEeEeGgGgGgGgHhHhIiIiIiIiIiIiJjKkkLlLlLlLlLlNnNnNnnNnOoOoOoOoRrRrRrSsSsSsSsTtTtTtUuUuUuUuUuUuWwYyYZzZzZzs")
_L = "A-Za-z\u00c0-\u00d6\u00d8-\u00f6\u00f8-\u024f"
_HY = "\\-\u2010\u2011\x1e"
_WORD = re.compile(f"[{_L}]+(?:['\u2019{_HY}][{_L}]+)*")
_GAP = re.compile("[ \u00a0]+")
MOST_MIDDLE = 2


# ------------------------------------------------------------------ words
def fold(w):
    """Lower case, no accents."""
    return "".join(_PLAIN[ord(c) - 192] if 192 <= ord(c) < 384 and c not in "\u00d7\u00f7" else c for c in w).lower()


def squash(w):
    """A name's letters alone: Smith-Jones, Smith Jones and SmithJones are one."""
    return re.sub(f"['\u2019{_HY} \u00a0.]", "", fold(w))


def key(t):
    """A name as written, capitals and the kind of apostrophe, hyphen and space aside."""
    t = re.sub("[\u2010\u2011\x1e]", "-", t.replace("\u2019", "'").replace("\u00a0", " "))
    return re.sub(" +", " ", t).strip().lower()


def _list(s):
    return {fold(w) for w in re.split(r"[ |]+", s)}


_GROUPS = [[fold(w) for w in g.split()] for g in NICKNAMES.split("|")]
_NICK = {}
for _g in _GROUPS:
    for _w in _g:
        _NICK.setdefault(_w, set()).update(_g)
_GIVEN = _list(GIVEN) | set(_NICK)
_DOUBTFUL = set(DOUBTFUL)


def letters_off(a, b, most=2):
    """How many letters apart, two swapped letters as one; most + 1 when more."""
    if abs(len(a) - len(b)) > most:
        return most + 1
    prev2, prev = None, list(range(len(b) + 1))
    for i in range(1, len(a) + 1):
        row = [i] + [0] * len(b)
        for j in range(1, len(b) + 1):
            row[j] = min(prev[j] + 1, row[j - 1] + 1, prev[j - 1] + (a[i - 1] != b[j - 1]))
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                row[j] = min(row[j], prev2[j - 2] + 1)
        prev2, prev = prev, row
    return min(prev[-1], most + 1)


def off(a, b):
    """1 or 2 when a is b misspelled, else 0."""
    if a == b or min(len(a), len(b)) < 2:
        return 0
    most = 2 if min(len(a), len(b)) >= 6 else 1
    n = letters_off(a, b, most)
    return n if n <= most else 0


def _known(w, memo={}):  # noqa: B006  kept between calls on purpose
    if w not in memo:
        import techedit as T
        memo[w] = T._known(w, T.word_list(), ())
    return memo[w]


# ------------------------------------------------------------------ reading
def _cap(w):
    return w[0] != w[0].lower()


def _runs(t):
    """The runs of capitalized words in t: [[(start, end, kind)]], kind w a word, i an initial, t a title. A small word, a
    number or any mark ends a run; de la in Anna de la Cruz does not, and goes with the word after it."""
    out, run, last, held = [], [], -1, None
    for m in _WORD.finditer(t):
        a, b = m.span()
        w = m.group(0)
        tail = re.search("['\u2019][sS]$", w)
        if tail:
            b -= 2
            w = w[:-2]
        low = w.lower()
        joined = last >= 0 and (bool(_GAP.fullmatch(t, last, a)) or (a == last and run and run[-1][2] == "i" and t[last - 1] == "."))
        if not joined:
            if run:
                out.append(run)
            run, held = [], None
        if run and run[-1][2] != "t" and (low in PARTICLES and not _cap(w) or low in CAP_PARTICLES and _cap(w)) and not tail:
            held = a if held is None else held
            last = b
            continue
        if not _cap(w):
            if run:
                out.append(run)
            run, held, last = [], None, -1
            continue
        kind = "w"
        if low in TITLES:
            kind = "t"
        elif len(w) == 1:
            kind = "i"
        if kind != "w" and t[b:b + 1] == ".":
            b += 1
        if kind == "t" and run:
            out.append(run)
            run = []
        run.append((a if held is None else held, b, kind))
        held = None
        last = -1 if tail else b
    if run:
        out.append(run)
    return out


def _name(t, toks):
    """What a run's tokens say as a name: first, middles and last, squashed, with the words as written."""
    text = t[toks[0][0]:toks[-1][1]]
    sq = [squash(t[a:b]) for a, b, _k in toks]
    return {"text": text, "key": key(text), "first": sq[0], "last": sq[-1], "mids": tuple(zip(sq[1:-1], (k for _a, _b, k in toks[1:-1]))), "whole": "".join(sq)}


def _title_case(s):
    return re.sub(f"[{_L}]+", lambda m: m.group(0)[:1] + m.group(0)[1:].lower(), s)


def person(text):
    """A list's line as a name ({"text", "first", "mids", "last", ...}), its title and credentials set aside; None when it is
    not a person's name (a file's name, a job title, one word)."""
    s = " ".join(re.sub(r"\([^)]*\)|[\"\u201c][^\"\u201d]*[\"\u201d]", " ", str(text or "")).split())
    parts = [p.strip() for p in s.split(",")]
    if len(parts) > 1 and " " not in parts[0] and len(parts[1].split()) <= 3 and squash(parts[1]) not in SUFFIXES:
        s = parts[1] + " " + parts[0]                            # Tanner, Robert
    else:
        s = parts[0]
    runs = _runs(s)
    if len(runs) != 1 or re.search(r"[^\w .'\u2019\u00a0\-\u2010\u2011]|[\d_]", s):
        return None
    toks = [x for x in runs[0] if x[2] != "t"]
    if len(toks) > 2 and squash(s[toks[-1][0]:toks[-1][1]]) in SUFFIXES:
        toks = toks[:-1]
    if not 2 <= len(toks) <= 2 + MOST_MIDDLE or toks[0][2] != "w" or toks[-1][2] != "w":
        return None
    rest = s[toks[-1][1]:].strip(" .").lower()
    if (rest and rest not in SUFFIXES) or s[:toks[0][0]].strip(" .").lower() not in ("",) + TITLES:
        return None
    n = _name(s, toks)
    if n["last"] in NOT_PEOPLE or n["first"] in NOT_PEOPLE:
        return None
    n["caps"] = n["text"].isupper()
    if n["caps"]:
        n["text"] = _title_case(n["text"])
    return n


# ------------------------------------------------------------------ the lists' people
def _nick(a, b):
    return a == b or b in _NICK.get(a, ())


def _mids_agree(a, b):
    for (x, kx), (y, ky) in zip(a, b):
        if x[:1] != y[:1] or (kx == ky == "w" and x != y):
            return False
    return True


def _same(a, b):
    """One person, however evenly written."""
    return a["whole"] == b["whole"] or (a["last"] == b["last"] and _nick(a["first"], b["first"]) and _mids_agree(a["mids"], b["mids"]))


class _People:
    def __init__(self, people):
        self.all, self.words = [], set()                  # [[form]], a form {"text", "key", ..., "from": [lists]}
        forms = []
        for p in people or ():
            n = person(p.get("name"))
            if n is None:
                continue
            f = next((x for x in forms if x["key"] == n["key"]), None)
            if f is None:
                forms.append(dict(n, **{"from": [p.get("from") or "the effort's lists"]}))
                continue
            if f["caps"] and not n["caps"]:
                f.update(text=n["text"], caps=False)
            if p.get("from") and p["from"] not in f["from"]:
                f["from"].append(p["from"])
        # the fullest first, so John A. and John B. stay two people and a plain John is his own
        for f in sorted(forms, key=lambda f: -len(f["mids"])):
            hit = [g for g in self.all if all(_same(f, x) for x in g)]
            if len(hit) == 1:
                hit[0].append(f)
            else:
                self.all.append([f])
        order = {f["key"]: i for i, f in enumerate(forms)}
        for g in self.all:
            g.sort(key=lambda f: order[f["key"]])
        self.all.sort(key=lambda g: order[g[0]["key"]])
        self.by_last, self.by_first, self.by_whole = {}, {}, {}
        for i, g in enumerate(self.all):
            for f in g:
                f["who"] = i
                self.by_last.setdefault(f["last"], []).append(f)
                self.by_whole.setdefault(f["whole"], []).append(f)
                for w in sorted({f["first"]} | _NICK.get(f["first"], set())):
                    self.by_first.setdefault(w, []).append(f)
                self.words |= {f["first"], f["last"]} | {m for m, _k in f["mids"]}
        self.lasts = {}                                   # squashed last name -> (as written, the form it is on)
        for g in self.all:
            for f in g:
                self.lasts.setdefault(f["last"], f)

    def same(self, n):
        return sorted({f["who"] for f in self.by_whole.get(n["whole"], []) + self.by_last.get(n["last"], []) if _same(n, f)})

    def close(self, n):
        """The people n is a misspelling of, the nearest."""
        best, who = 9, []
        if not (_known(n["first"]) and n["first"] not in _GIVEN):
            for f in self.by_last.get(n["last"], []):
                d = off(n["first"], f["first"])
                if d and _mids_agree(n["mids"], f["mids"]):
                    best, who = (d, [f["who"]]) if d < best else (best, who + [f["who"]] if d == best else who)
        if not (n["first"] in _DOUBTFUL and _known(n["last"])):
            for f in self.by_first.get(n["first"], []):
                d = off(n["last"], f["last"])
                if d and _mids_agree(n["mids"], f["mids"]):
                    best, who = (d, [f["who"]]) if d < best else (best, who + [f["who"]] if d == best else who)
        return sorted(set(who))


def last_as_written(f):
    """The last name of a form, as written (de la Cruz)."""
    runs = _runs(f["text"])
    a, b, _k = runs[0][-1]
    return f["text"][a:b]


# ------------------------------------------------------------------ the check
def lists(names):
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def pick(choices):
    """What a place with more than one right form asks."""
    return "Pick one: " + ", ".join(choices[:-1]) + " or " + choices[-1]


def _times(n):
    return "once" if n == 1 else f"{n} times"


def _read(p):
    """The paragraph's text with what is not read blotted out, or "" when none of it is."""
    style = re.sub(r"[ _]", "", p.get("style") or "").lower()
    if p.get("copy") or style.startswith(("toc", "tableoffigures")) or "customertext" in style or "quote" in style:
        return ""
    t = p["text"]
    for a, b in list(p.get("hide") or ()) + list(p.get("inner") or ()):
        t = t[:a] + "\0" * (b - a) + t[b:]
    return t


def _para_runs(p):
    t = _read(p)
    if not t:
        return t, []
    runs = _runs(t)
    for g in p.get("gaps") or ():                          # a tab or a line break the text leaves out ends a word and a name
        if any(r[0][0] < g < r[-1][1] for r in runs):
            cuts = [0] + sorted(set(p["gaps"])) + [len(t)]
            return t, [[(x + a, y + a, k) for x, y, k in r] for a, b in zip(cuts, cuts[1:]) for r in _runs(t[a:b])]
    return t, runs


class _Check:
    def __init__(self, people, keep, proper):
        self.P, self.keep, self.proper = _People(people), {key(k) for k in keep or ()}, {squash(w) for w in proper or ()}
        self.out, self.exact, self.free, self.memo = [], {}, [], {}

    def add(self, i, a, b, t, fix, choices, why):
        hit = t[a:b]
        if key(hit) in self.keep:
            return
        if hit.isupper():
            fix, choices = fix.upper(), [c.upper() for c in choices]
        if not choices and fix == hit:
            return
        self.out.append({"para": i, "start": a, "end": b, "hit": hit, "fix": "" if choices else fix, "choices": choices, "why": why})

    def offer(self, i, toks, t, who):
        """A place that means these people, written another way."""
        forms = [f for w in who for f in self.P.all[w]]
        a, b = toks[0][0], toks[-1][1]
        if len(forms) == 1:
            self.add(i, a, b, t, forms[0]["text"], [], f"{forms[0]['text']} is on {lists(forms[0]['from'])}.")
        elif len(who) == 1:
            self.add(i, a, b, t, "", [f["text"] for f in forms], self.ways(forms))
        else:
            self.add(i, a, b, t, "", [f["text"] for f in forms], "Close to more than one name: " + ", ".join(f"{f['text']} ({lists(f['from'])})" for f in forms) + ".")

    @staticmethod
    def ways(forms):
        return "The effort's lists write this name more than one way: " + ", ".join(f"{f['text']} ({lists(f['from'])})" for f in forms) + "."

    # ---- against the lists
    def run(self, i, t, run):
        """One run of capitalized words: the lists' names, then misspelled ones, then last names by themselves."""
        taken = [False] * len(run)
        if self.P.all:
            for close in (False, True):
                at = 0
                while at < len(run):
                    at += self.names_at(i, t, run, at, taken, close) or 1
            for at in range(len(run)):
                if not taken[at] and run[at][2] == "w":
                    self.last_alone(i, t, run, at)
        if sum(1 for x, d in zip(run, taken) if x[2] == "w" and not d) > 1:
            self.free.append((i, t, run, taken))

    def names_at(self, i, t, run, at, taken, close):
        """The name that starts at a word of the run, the longest first. Returns how many words it takes."""
        if run[at][2] != "w" or taken[at]:
            return 0
        for mids in range(MOST_MIDDLE, -1, -1):
            j = at + mids + 1
            if j >= len(run) or run[j][2] != "w" or any(taken[at:j + 1]) or any(x[2] == "t" for x in run[at:j]):
                continue
            if close and any(x[2] != "i" for x in run[at + 1:j]):
                continue
            toks = run[at:j + 1]
            n = _name(t, toks)
            who = self.P.close(n) if close else self.P.same(n)
            if not who:
                continue
            taken[at:j + 1] = [True] * (mids + 2)
            if close:
                self.offer(i, toks, t, who)
            elif len(who) == 1:
                forms = self.P.all[who[0]]
                if any(f["key"] == n["key"] for f in forms):
                    if len(forms) > 1 and n["key"] not in self.keep:
                        self.exact.setdefault(who[0], []).append((i, toks, t, n["key"]))
                else:
                    self.offer(i, toks, t, who)
            return mids + 2
        return 0

    def last_alone(self, i, t, run, at):
        a, b, _k = run[at]
        w = t[a:b]
        titled = at > 0 and run[at - 1][2] == "t" and (at + 1 == len(run) or run[at + 1][2] != "w")
        sq = squash(w)
        if (len(sq) < 5 or w.isupper()) and not titled:
            return
        if not titled and self.someone_else(t, run, at):
            return
        m = (sq, titled)
        if m not in self.memo:
            self.memo[m] = self.lasts_near(sq, titled)
        forms = self.memo[m]
        if not forms:
            return
        words = list(dict.fromkeys(last_as_written(f) for f in forms))
        if len(words) == 1:
            self.add(i, a, b, t, words[0], [], f"{forms[0]['text']} is on {lists(forms[0]['from'])}.")
        else:
            self.add(i, a, b, t, "", words, "Close to more than one name: " + ", ".join(f"{f['text']} ({lists(f['from'])})" for f in forms) + ".")

    @staticmethod
    def someone_else(t, run, at):
        """Part of another person's name: a given name before it (Paul Tannor), or a name that is no word after it."""
        if at and run[at - 1][2] == "w" and squash(t[run[at - 1][0]:run[at - 1][1]]) in _GIVEN:
            return True
        return at + 1 < len(run) and run[at + 1][2] == "w" and not _known(squash(t[run[at + 1][0]:run[at + 1][1]]))

    def lasts_near(self, sq, titled):
        if sq in self.P.words or sq in self.P.lasts:
            return []
        if not titled and (sq in _GIVEN or sq in self.proper or _known(sq) or any(sq == x + "s" or sq == x + "es" for x in self.P.lasts)):
            return []
        best, got = 9, []
        for x, f in self.P.lasts.items():
            d = off(sq, x)
            if d and d <= best and (d == 1 or sq[0] == x[0]):
                got = got + [f] if d == best else [f]
                best = d
        return got

    def mixed(self):
        """A person the lists write more than one way: fine while the draft keeps to one of them."""
        for who, places in self.exact.items():
            if len({k for _i, _toks, _t, k in places}) > 1:
                forms = self.P.all[who]
                for i, toks, t, _k in places:
                    self.add(i, toks[0][0], toks[-1][1], t, "", [f["text"] for f in forms], self.ways(forms))

    # ---- names on no list, against each other
    def others(self):
        forms, used = {}, [set() for _ in self.free]

        def put(r, at, j):
            i, t, run, _taken = self.free[r]
            n = _name(t, run[at:j + 1])
            f = forms.setdefault(n["key"], dict(n, places=[]))
            f["places"].append((r, at, j))
            used[r].update(range(at, j + 1))

        def windows(r, full=False):
            """(from, to) of each two-word name of the run, initials between; full: one whole word between."""
            _i, _t, run, taken = self.free[r]
            for at in range(len(run)):
                if run[at][2] != "w" or taken[at]:
                    continue
                j, words = at + 1, 0
                while j < len(run) and not taken[j] and run[j][2] != "t" and j - at <= MOST_MIDDLE + 1:
                    if run[j][2] == "w":
                        if words == (1 if full else 0):
                            yield at, j
                            break
                        words += 1
                    j += 1

        for r, (_i, t, run, _taken) in enumerate(self.free):           # a given name or a title says who is a person
            for at, j in windows(r):
                if at in used[r] or squash(t[run[j][0]:run[j][1]]) in SUFFIXES:
                    continue
                if squash(t[run[at][0]:run[at][1]]) in _GIVEN or (at > 0 and run[at - 1][2] == "t"):
                    put(r, at, j)
        if not forms:
            return
        pairs = {(f["first"], f["last"]) for f in forms.values()}
        for r, (_i, t, run, _taken) in enumerate(self.free):           # John Robert Smith, when John Smith is there too
            for at, j in windows(r, full=True):
                a, b = squash(t[run[at][0]:run[at][1]]), squash(t[run[j][0]:run[j][1]])
                if (a, b) not in pairs:
                    continue
                for f in forms.values():
                    f["places"] = [p for p in f["places"] if not (p[0] == r and p[1] <= j and p[2] >= at)]
                put(r, at, j)
        known = [f for f in forms.values() if f["places"]]
        by_last, by_first = {}, {}
        for f in known:
            by_last.setdefault(f["last"], set()).add(f["first"])
            by_first.setdefault(f["first"], set()).add(f["last"])
        for r, (_i, t, run, _taken) in enumerate(self.free):           # the same names with no title, or a misspelled first name
            for at, j in windows(r):
                if at in used[r] or j in used[r]:
                    continue
                a, b = squash(t[run[at][0]:run[at][1]]), squash(t[run[j][0]:run[j][1]])
                if (any(a == x or (off(a, x) and not _known(a)) for x in by_last.get(b, ()))) or any(off(b, x) for x in by_first.get(a, ())):
                    put(r, at, j)
        names = [f for f in forms.values() if f["places"]]
        names.sort(key=lambda f: f["places"][0])
        self.pair(names)

    def pair(self, names):
        """Each name against the ones like it: the form used most is offered; with a tie, both are listed to pick from."""
        idx = {}
        for n, f in enumerate(names):
            idx.setdefault(("l", f["last"]), []).append(n)
            idx.setdefault(("w", f["whole"]), []).append(n)
            for w in {f["first"]} | _NICK.get(f["first"], set()):
                idx.setdefault(("f", w), []).append(n)
        for n, f in enumerate(names):
            best = None
            for m in sorted(set(idx.get(("l", f["last"]), []) + idx.get(("w", f["whole"]), []) + idx.get(("f", f["first"]), []))):
                g = names[m]
                if m != n and self.alike(f, g) and (best is None or len(g["places"]) > len(names[best]["places"])):
                    best = m
            if best is None or len(names[best]["places"]) < len(f["places"]):
                continue
            g, tie = names[best], len(names[best]["places"]) == len(f["places"])
            two = [f, g] if tie and n < best else [g, f]
            why = f"Written {two[0]['text']} {_times(len(two[0]['places']))}, {two[1]['text']} {_times(len(two[1]['places']))}."
            for r, at, j in f["places"]:
                i, t, run, _taken = self.free[r]
                self.add(i, run[at][0], run[j][1], t, g["text"], [x["text"] for x in two] if tie else [], why)

    def alike(self, f, g):
        if f["key"] in self.keep or g["key"] in self.keep:
            return False
        if _same(f, g):
            return True
        if not _mids_agree(f["mids"], g["mids"]):
            return False
        if f["last"] == g["last"]:
            return bool(off(f["first"], g["first"]))
        if not _nick(f["first"], g["first"]) or not off(f["last"], g["last"]):
            return False
        both = _known(f["last"]) and _known(g["last"])
        if both and (f["first"] in _DOUBTFUL or g["first"] in _DOUBTFUL or f["last"] + "s" == g["last"] or g["last"] + "s" == f["last"]):
            return False                                           # Grant Program and Grant Programs
        return f["last"] not in self.proper and g["last"] not in self.proper


def places(paras, people=(), keep=(), proper=()):
    c = _Check(people, keep, proper)
    for p in paras:
        t, runs = _para_runs(p)
        for run in runs:
            c.run(p["i"], t, run)
    c.mixed()
    c.others()
    return sorted(c.out, key=lambda x: (x["para"], x["start"]))
