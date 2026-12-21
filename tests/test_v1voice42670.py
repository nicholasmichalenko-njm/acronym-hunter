"""4.267.0 (V1, "Voice" on claude/stationkeeper-technical-editing-direction.md; his cards of 2026-12-20 16:15 to 16:20 MT):
three flag-only Checks in Copy Review's Voice group and a sharper passive Check.
- voice_person: we against the company name; Rules sets the way, or the draft's usual way wins; the other is flagged.
- voice_tense: in each section, will + verb or the present, whichever the section uses more, for what we or the company
  does; past performance sections expect the past; facts (we have, the company is) and ties are left alone.
- voice_weak: may, could, strive to and the like where we promise; the list is the effort's (Style Sheet).
- passive: state words (is based, are interested) no longer flag; "by X" names who does it.
Every voice finding is advice: the edited copy never rewrites it. Rules rows say Ours, never Chicago. Fictional (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import ruleset as RS, techedit as T, techeditdocx as TD, techsheet as TS, techvoice as TV, workspace as W

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  ({info})"))


LEFT = {"tracked": 0, "comments": 0, "hidden": 0}


def paras(*items):
    """items: ("H", heading text) or plain running text."""
    out = []
    for i, x in enumerate(items):
        head = isinstance(x, tuple)
        out.append({"i": i, "text": x[1] if head else x, "style": "Heading1" if head else "", "heading": head,
                    "table": False, "outline": 0 if head else None})
    return out


def run(ps, values=None, company="Kestrel", sheet_extra=None):
    sheet = {"values": values or {}, **(sheet_extra or {})}
    return T.review((ps, LEFT), "full", sheet, {"company": company})


def of(fs, rid):
    return [f for f in fs if f["rule"] == rid]


# ------------------------------------------------------------------ rules and groups
ids = [r["id"] for r in T.rules()]
check("three voice Checks in a Voice group", all(r in ids for r in ("voice_person", "voice_tense", "voice_weak"))
      and all(T.RULE[r]["group"] == "Voice" and T.RULE[r]["level"] == T.CHECK for r in ("voice_person", "voice_tense", "voice_weak"))
      and "Voice" in T.GROUPS and "Voice" in T.LEVELS["full"][1])

# ------------------------------------------------------------------ person
mix = paras(("H", "1.1 Technical Approach"), "We deliver the ground segment on time.", "Our team tests each release.",
            "Kestrel tests the antenna in the lab.", "We support the operators every day.")
p = of(run(mix), "voice_person")
check("person, not set: we is used more, so the company name is flagged", [f["hit"] for f in p] == ["Kestrel"], p)
check("... the finding names the usual form and is advice", p and "we" in p[0]["why"].lower() and not TD.replaces(p[0]), p)
p = of(run(mix, {"voice_person": "The company name"}), "voice_person")
check("person, Rules says the company name: every we, our and us is flagged", sorted(f["hit"] for f in p) == ["Our", "We", "We"], p)
p = of(run(mix, {"voice_person": "We"}), "voice_person")
check("person, Rules says we: the company name is flagged", [f["hit"] for f in p] == ["Kestrel"], p)
tie = paras("We deliver the ground segment.", "Kestrel tests the antenna.")
check("person, not set and a tie: nothing flagged", not of(run(tie), "voice_person"))
check("person, no company name known and not set: nothing flagged", not of(run(mix, company=""), "voice_person"))
quoted = paras("We deliver the ground segment.", "We test it.", "The customer wrote \u201cKestrel delivers on time\u201d last year.")
check("person: words inside quotation marks are left alone", not of(run(quoted), "voice_person"))
us = of(run(paras("We build US satellites.", "We test them.", "Kestrel ships them.", "We fly them.")), "voice_person")
check("person: US (United States) is not us", [f["hit"] for f in us] == ["Kestrel"], us)
lng = of(run(paras("We plan it.", "We test it.", "The Kestrel Relay carries the data.")), "voice_person")
check("person: the company name at the start of a longer name (Kestrel Relay) is left alone", not lng, lng)
pos = of(run(paras("We plan it.", "We test it.", "Kestrel\u2019s team ships it.")), "voice_person")
check("person: the company's possessive counts as the company name", [f["hit"] for f in pos] == ["Kestrel\u2019s"], pos)

# ------------------------------------------------------------------ tense
sec = paras(("H", "2.1 Management Approach"), "We will deliver monthly status reports.", "We will hold weekly reviews.",
            "We track every risk in one register.", "Kestrel will staff the help desk.")
t = of(run(sec), "voice_tense")
check("tense: the section uses will + verb more, so the present is flagged", [f["hit"] for f in t] == ["We track"], t)
check("... names the section's usual form and is advice", t and "will" in t[0]["why"] and not TD.replaces(t[0]), t)
pres = paras(("H", "2.2 Operations"), "We deliver the data daily.", "Kestrel monitors the link.", "We will report outages.")
t = of(run(pres), "voice_tense")
check("tense: the section uses the present more, so will + verb is flagged", [f["hit"] for f in t] == ["We will report"], t)
fact = paras(("H", "2.3 Corporate"), "We will deliver the ground segment.", "We have 20 years of experience.",
             "Kestrel is ISO 9001 registered.", "We are a small business.")
check("tense: statements of fact are left alone", not of(run(fact), "voice_tense"))
tie = paras(("H", "2.4 Training"), "We will train the operators.", "We train new staff each quarter.")
check("tense: a tie in a section flags nothing", not of(run(tie), "voice_tense"))
two = paras(("H", "3.1 Approach"), "We will deliver the reports.", "We will hold the reviews.",
            ("H", "3.2 Support"), "We deliver the data daily.", "We monitor the link.")
check("tense: each section has its own usual form", not of(run(two), "voice_tense"))
pp = paras(("H", "4.1 Past Performance"), "We delivered the Kestrel Relay ground segment in 2024.",
           "We operate the network for the customer.", "We will bring the same team.", "We have delivered six releases.")
t = of(run(pp), "voice_tense")
check("tense: past performance expects the past; present and will + verb are flagged",
      sorted(f["hit"] for f in t) == ["We operate", "We will bring"], t)
check("... and says the section expects the past", t and all("past" in f["why"].lower() for f in t), t)
other = paras(("H", "2.5 Schedule"), "We will deliver the reports.", "We will hold the reviews.", "The customer reviews each report.")
check("tense: sentences where the customer acts are not judged", not of(run(other), "voice_tense"))

# ------------------------------------------------------------------ weak promises
weak = paras("We will strive to meet every milestone.", "We may provide a spare antenna.", "Kestrel could add a second site.",
             "The customer may ask for more reports.", "We will deliver the reports.")
w = of(run(weak), "voice_weak")
check("weak promises: strive to, may and could where we promise are flagged",
      sorted(f["hit"].lower() for f in w) == ["could", "may", "strive to"], w)
check("... a weak word where the customer acts is left alone", not any("customer" in f["sentence"].lower() for f in w), w)
check("... flag only: the edited copy never rewrites one", w and not any(TD.replaces(f) for f in w), w)
own = of(run(weak, sheet_extra={"weak": ["may"]}), "voice_weak")
check("weak promises: the effort's own list replaces the starter list", [f["hit"].lower() for f in own] == ["may"], own)
check("... the starter list as the direction page sets it", set(TV.WEAK) == {"may", "might", "could", "should", "try to", "strive to",
      "aim to", "hope to", "intend to", "endeavor to", "seek to"})

# ------------------------------------------------------------------ the style sheet keeps the list
ws = W.Workspace(os.path.join(tmp, "ws"), "Kestrel")
check("style sheet: an effort with no list reads the starter list", TS.sheet(ws)["weak"] == list(TV.WEAK))
s = TS.sheet(ws); s["weak"] = ["may", "aim to"]; TS.save(ws, s)
check("... an edited list is kept", TS.sheet(ws)["weak"] == ["may", "aim to"])

# ------------------------------------------------------------------ passive, sharpened
st = paras("The design is based on the Kestrel Relay.", "The team is located in Denver.", "Operators are interested in the data.",
           "We are committed to the schedule.", "The staff are experienced and qualified.")
check("passive: state words no longer flag", not of(run(st), "passive"), of(run(st), "passive"))
by = of(run(paras("The antenna was tested by the Kestrel lab team, in March.")), "passive")
check("passive: by X names who does it", by and "the Kestrel lab team" in by[0]["fix"], by)
check("... still advice, never written as a change", by and not TD.replaces(by[0]), by)
when = of(run(paras("The antenna was tested by March 2027.")), "passive")
check("passive: by a date says when, not who", when and when[0]["fix"] == "Say who does it", when)
plain = of(run(paras("The antenna was tested in March.")), "passive")
check("passive: a real passive with no by still flags", plain and plain[0]["fix"] == "Say who does it", plain)
check("readability's passive share skips state words too", T.section_stats(st)[0]["passive_share"] == 0, T.section_stats(st))

# ------------------------------------------------------------------ Rules rows, labelled truthfully
cfg = A.CONFIG_DIR
vp = RS.get(cfg, "voice_person")
check("Rules: We or the company name is a choice, Not set by default", vp["kind"] == RS.CHOICE and vp["value"] == "Not set"
      and set(vp["choices"]) == {"Not set", "We", "The company name"}, vp)
check("Rules: the three voice rows name no Chicago paragraph and say Ours",
      all(RS.get(cfg, r)["chicago"] == "" and RS.get(cfg, r)["shown"].startswith("Ours") for r in ("voice_person", "voice_tense", "voice_weak")))
check("... the tense row cites plain language", "plain language" in RS.get(cfg, "voice_tense")["basis"].lower())
check("... every row is one sentence", all(RS.get(cfg, r)["text"].endswith(".") for r in ("voice_person", "voice_tense", "voice_weak")))
RS.set_value(cfg, "voice_person", "We")
check("Rules: the pick reaches Copy Review's values", RS.writing_values(cfg)["voice_person"] == "We")
RS.set_value(cfg, "voice_person", "Not set")
check("... and can go back to Not set", RS.writing_values(cfg)["voice_person"] == "Not set")

print(f"\n{sum(checks)}/{len(checks)} checks passed")
sys.exit(0 if all(checks) else 1)
