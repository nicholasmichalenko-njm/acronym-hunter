"""Makes assets/person_names.txt (4.365.0, OG-A): the people's names Decide's Likely Ordinary Words group knows.

    python tools/make_person_names.py FOLDER_WITH_THE_CENSUS_FILES SCOWL_WORDS_FILE

The names are the U.S. Census Bureau's 1990 name files (dist.all.last, dist.male.first, dist.female.first): a work of the
U.S. Government, in the public domain. The PyPI package names 0.3.0 carries the three files unchanged. The second file is
SCOWL's own word file (data/scowl-pre.txt of github.com/en-wl/wordlist, branch v2), read only to leave out every name that is
also a word written small (park, ward) and every abbreviation; none of it is copied. Run by hand; not part of a build."""
import os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "person_names.txt")
LAST = {4: 3000, 5: 12000}                    # how common a last name of 4 or 5 letters has to be (its rank); 6 and more: REST
REST = 40000
FIRST = {4: 250}                              # first names of 4 letters: the most common only (EULA, META, TERA are also terms)
HEAD = """# People's names (4.365.0), for the Likely Ordinary Words group on Acronyms > Decide. From the U.S. Census Bureau's 1990
# name files (last names, and men's and women's first names): a work of the U.S. Government, in the public domain. The
# common ones only; a name that is also an ordinary word (park, ward) is left out. Made by tools/make_person_names.py.
"""


def scowl(path, most=70):
    """(the words written small, those written all in capitals or marked abbreviations), up to the size most."""
    small, caps = set(), set()
    with open(path, encoding="utf-8") as f:
        for line in f:
            parts = line.strip().split(": ")
            m = re.match(r"\d+", parts[0])
            if not m or int(m.group()) > most:
                continue
            rest = parts[1:]
            if rest and re.fullmatch(r"(?:[A-Z][vV]?\s*)+", rest[0]):          # the spelling's region
                rest = rest[1:]
            if not rest:
                continue
            abbr = "abbr" in rest[0].partition("<")[2]
            head = rest[0].split(" <")[0].split(" {")[0].strip()
            for w in [head] + ([x.strip() for x in rest[1].split(",")] if len(rest) > 1 else []):
                if re.fullmatch(r"[A-Za-z]+", w):
                    (caps if abbr or (w.isupper() and len(w) > 1) else small if w.islower() else set()).add(w.lower())
    return small, caps


def rows(path):
    with open(path, encoding="utf-8") as f:
        for line in f:
            p = line.split()
            if len(p) == 4:
                yield p[0].lower(), int(p[3])


def main(folder, words):
    small, caps = scowl(words)
    keep = set()
    for name, most in (("dist.all.last", LAST), ("dist.male.first", FIRST), ("dist.female.first", FIRST)):
        for n, rank in rows(os.path.join(folder, name)):
            if len(n) >= 4 and n.isalpha() and n not in small and n not in caps and rank <= most.get(len(n), REST):
                keep.add(n)
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(HEAD + "\n".join(sorted(keep)) + "\n")
    print(len(keep), "names,", os.path.getsize(OUT), "bytes")


if __name__ == "__main__":
    main(*sys.argv[1:3])
