"""4.323.0 (GV-1, open item 255): a round you can trust. An earlier version's open threads are checked on the newest one
(Fixed or Not Fixed); reviews joined from packs or a shared folder lose no version, comment or decision, in any order;
marks and people can be told apart. Kestrel names only."""
import copy, os, random, sys, tempfile, unittest
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import grjoin as J  # noqa: E402
import grmodel as g  # noqa: E402
import grstore  # noqa: E402

AV, RI, JO, SA = "Avery Kestrel", "Riley Quill", "Jordan Pike", "Sam Ortiz"
FILE = "%064x.png"


def fresh():
    st = g.new_state("e1", "Kestrel Flight Test")
    g.add_person(st, JO, "Designer")
    pid = g.add_picture(st, "Flight Path", FILE % 1, 800, 600, JO)
    g.version(st, pid, 1)["at"] = "2026-12-19T09:00:00"
    return st, pid


def with_person(st, name, role="Author"):
    out = g.clone(st)
    g.add_person(out, name, role)
    return out


def v2(st, pid, by=JO, file=2, at=None, size=(800, 600)):
    n = g.add_version(st, pid, "Flight Path v2", FILE % file, size[0], size[1], by)
    if at:
        g.version(st, pid, n)["at"] = at
    return n


def shape(st, pid):
    return [(v["n"], v["by"], v["file"], sorted(m["id"] for m in v["marks"]), dict(v["decisions"]))
            for v in g.picture(st, pid)["versions"]]


class Carried(unittest.TestCase):
    def setUp(self):
        self.st, self.pid = fresh()
        g.add_person(self.st, AV); g.add_person(self.st, RI)
        self.a = g.add_mark(self.st, self.pid, 1, "box", [80, 60, 40, 30], AV, "Endurance is 4.5 hours now.")
        self.b = g.add_mark(self.st, self.pid, 1, "pin", [400, 300], RI, "Recovery is at the launch site.")
        self.done = g.add_mark(self.st, self.pid, 1, "pin", [10, 10], AV, "Use the new logo.")
        g.resolve(self.st, self.pid, 1, self.done, JO)
        v2(self.st, self.pid, size=(1600, 1200))
        self.p = g.picture(self.st, self.pid)

    def ids(self, rows):
        return [m["id"] for m in rows]

    def test_open_threads_show_on_the_newest_version_and_count(self):
        self.assertEqual(self.ids(J.carried(self.p)), [self.a, self.b])
        self.assertEqual(self.ids(J.closed_before(self.p)), [self.done])
        self.assertEqual(J.open_in(self.p), 2)
        self.assertEqual(self.ids(J.to_check(self.p)), [self.a, self.b])

    def test_a_carried_mark_is_scaled_to_the_newest_size(self):
        self.assertEqual(J.scaled(self.p, g.mark(self.st, self.pid, 1, self.a))["geom"], [160, 120, 80, 60])
        self.assertEqual(J.scaled(self.p, g.mark(self.st, self.pid, 1, self.b))["geom"], [800, 600])

    def test_fixed_closes_and_not_fixed_keeps_it_open_until_fixed(self):
        J.answer(self.st, self.pid, self.a, AV, True)
        J.answer(self.st, self.pid, self.b, RI, False)
        self.assertEqual(J.open_in(self.p), 1)
        self.assertEqual(J.to_check(self.p), [])
        self.assertEqual(self.ids(J.carried(self.p)), [self.a, self.b])        # both answers can still be changed here
        a = J.last_answer(g.mark(self.st, self.pid, 1, self.a))
        self.assertEqual((a["by"], a["fixed"], J.number_of(self.p, a["on"])), (AV, True, 2))
        v2(self.st, self.pid, file=3)
        self.assertEqual(self.ids(J.carried(self.p)), [self.b])
        self.assertEqual(self.ids(J.to_check(self.p)), [self.b])               # to be checked again on v3
        self.assertEqual(sorted(self.ids(J.closed_before(self.p))), sorted([self.a, self.done]))

    def test_the_latest_answer_counts(self):
        J.answer(self.st, self.pid, self.a, AV, True)
        J.answer(self.st, self.pid, self.a, AV, False)
        self.assertEqual(J.open_in(self.p), 2)
        J.answer(self.st, self.pid, self.a, AV, True)
        self.assertEqual(J.open_in(self.p), 1)

    def test_the_opener_or_a_designer_answers(self):
        with self.assertRaises(g.NotAllowed):
            J.answer(self.st, self.pid, self.a, RI, True)
        J.answer(self.st, self.pid, self.a, JO, True)
        self.assertEqual(J.last_answer(g.mark(self.st, self.pid, 1, self.a))["by"], JO)

    def test_no_answer_once_you_decided_or_on_a_mark_of_this_version(self):
        m = g.add_mark(self.st, self.pid, 2, "pin", [5, 5], AV)
        with self.assertRaises(ValueError):
            J.answer(self.st, self.pid, m, AV, True)
        g.decide(self.st, self.pid, 2, AV, g.WITH_CHANGES)
        with self.assertRaises(g.Locked):
            J.answer(self.st, self.pid, self.a, AV, True)

    def test_not_fixed_opens_a_thread_resolved_on_v1(self):
        J.answer(self.st, self.pid, self.done, AV, False)
        self.assertFalse(g.is_resolved(g.mark(self.st, self.pid, 1, self.done)))
        self.assertIn(self.done, self.ids(J.carried(self.p)))

    def test_a_carried_thread_takes_replies_and_only_those_are_edited(self):
        c = g.add_comment(self.st, self.pid, 1, self.a, JO, "Changed on v2.")
        g.edit_comment(self.st, self.pid, 1, self.a, c, JO, "Changed on v2, see the leg.")
        first = g.mark(self.st, self.pid, 1, self.a)["comments"][0]["id"]
        g.toggle_ack(self.st, self.pid, 1, self.a, first, JO)
        with self.assertRaises(g.Locked):
            g.edit_comment(self.st, self.pid, 1, self.a, first, AV, "Something else")
        with self.assertRaises(g.Locked):
            g.add_mark(self.st, self.pid, 1, "pin", [1, 1], AV)
        J.answer(self.st, self.pid, self.a, AV, True)
        with self.assertRaises(g.Locked):
            g.add_comment(self.st, self.pid, 1, self.a, JO, "Once it is Fixed the thread is closed")

    def test_a_deleted_version_is_not_carried(self):
        g.delete_version(self.st, self.pid, 1, JO)
        self.assertEqual(J.carried(self.p), [])
        with self.assertRaises(g.Locked):
            g.add_comment(self.st, self.pid, 1, self.a, JO, "x")

    def test_going_back_to_v1_keeps_the_answers_say(self):
        J.answer(self.st, self.pid, self.a, AV, True)
        g.revert(self.st, self.pid, 1, JO, True)
        self.assertTrue(g.is_resolved(g.mark(self.st, self.pid, 1, self.a)))
        g.unresolve(self.st, self.pid, 1, self.a, JO)
        self.assertFalse(g.is_resolved(g.mark(self.st, self.pid, 1, self.a)))
        g.resolve(self.st, self.pid, 1, self.a, JO)
        self.assertTrue(g.is_resolved(g.mark(self.st, self.pid, 1, self.a)))

    def test_answers_travel_and_the_latest_wins_either_way_round(self):
        a, d = g.clone(self.st), g.clone(self.st)
        J.answer(d, self.pid, self.a, JO, True)
        J.answer(a, self.pid, self.a, AV, False)
        g.mark(a, self.pid, 1, self.a)["answers"][0]["at"] = "2099-01-01T00:00:00"
        x, y = g.clone(a), g.clone(d)
        J.merge(x, d, JO); J.merge(y, a, AV)
        for st in (x, y):
            self.assertFalse(J.last_answer(g.mark(st, self.pid, 1, self.a))["fixed"])


class Late(unittest.TestCase):
    def test_a_late_comment_and_decision_on_v1(self):
        st, pid = fresh()
        ri = with_person(st, RI)
        v2(st, pid)
        m = g.add_mark(ri, pid, 1, "pin", [9, 9], RI, "Add the date.")
        g.decide(ri, pid, 1, RI, g.NOT_APPROVED)
        old = g.clone(st)
        J.merge(st, ri, RI)
        p = g.picture(st, pid)
        self.assertEqual([x["id"] for x in J.to_check(p)], [m])
        self.assertEqual(g.strictest(g.newest(p)), g.NO_DECISION)
        row = next(r for r in g.decision_rows(st, pid, 2) if r["by"] == RI)
        self.assertEqual((row["d"], row["was"]), (g.NO_DECISION, (1, g.NOT_APPROVED)))
        said = J.news(old, st, ri)
        self.assertEqual(said, ["Flight Path: 1 late mark on v1, 1 late decision on v1 (%s, %s)" % (g.NOT_APPROVED, RI)])


class TwoVersions(unittest.TestCase):
    def setUp(self):
        base, self.pid = fresh()
        g.add_person(base, SA, "Designer"); g.add_person(base, AV)
        self.d, self.s = g.clone(base), g.clone(base)
        v2(self.d, self.pid, JO, 2, "2026-12-23T10:00:00")
        v2(self.s, self.pid, SA, 3, "2026-12-23T11:00:00")
        self.dm = g.add_mark(self.d, self.pid, 2, "pin", [1, 1], JO, "On Jordan's v2")
        self.sm = g.add_mark(self.s, self.pid, 2, "pin", [2, 2], SA, "On Sam's v2")
        g.decide(self.s, self.pid, 2, SA, g.WITH_CHANGES)

    def test_both_are_kept_in_upload_order_whichever_pack_came_first(self):
        x, y = g.clone(self.d), g.clone(self.s)
        J.merge(x, self.s, SA); J.merge(y, self.d, JO)
        self.assertEqual(shape(x, self.pid), shape(y, self.pid))
        self.assertEqual([(v["n"], v["by"]) for v in g.picture(x, self.pid)["versions"]], [(1, JO), (2, JO), (3, SA)])
        self.assertEqual([m["id"] for m in g.version(x, self.pid, 3)["marks"]], [self.sm])
        self.assertEqual(g.version(x, self.pid, 3)["decisions"], {SA: g.WITH_CHANGES})
        self.assertEqual(g.version(x, self.pid, 2)["decisions"], {})
        self.assertIn("Sam Ortiz", J.news(self.d, x, self.s)[0])
        self.assertIn("v3", J.news(self.d, x, self.s)[0])
        self.assertIn("is now v3", J.news(self.s, y, self.d)[0])              # Sam is told their v2 moved
        before = g.clone(x)
        J.merge(x, self.s, SA); J.merge(x, self.d, JO)
        self.assertEqual(before, x)
        self.assertEqual(J.news(before, x, self.s), [])

    def test_packs_from_an_older_program_join_the_same(self):
        def older(st):
            st = g.clone(st); st["format"] = 3
            for p in st["pics"]:
                for v in p["versions"]:
                    del v["id"]
            return J.upgrade(st)
        d, s = older(self.d), older(self.s)
        x, y = g.clone(d), g.clone(s)
        J.merge(x, s, SA); J.merge(y, d, JO)
        self.assertEqual(shape(x, self.pid), shape(y, self.pid))
        self.assertEqual(len(g.picture(x, self.pid)["versions"]), 3)

    def test_a_new_version_always_sorts_after_the_one_before_it(self):
        g.newest(g.picture(self.d, self.pid))["at"] = "2099-01-01T00:00:00"    # a PC clock that is ahead
        v2(self.d, self.pid, JO, 4)
        vs = g.picture(self.d, self.pid)["versions"]
        self.assertGreater(vs[2]["at"], vs[1]["at"])


class Reverts(unittest.TestCase):
    def test_a_revert_holds_when_an_older_pack_comes_in_and_late_marks_are_kept(self):
        st, pid = fresh()
        v2(st, pid)
        av = with_person(st, AV)
        m = g.add_mark(av, pid, 2, "pin", [7, 7], AV, "Late on the version taken back")
        g.revert(st, pid, 1, JO, True)
        J.merge(st, av, AV)
        self.assertEqual([v["n"] for v in g.picture(st, pid)["versions"]], [1])
        self.assertEqual([x["id"] for x in g.version(st, pid, 1)["marks"]], [m])
        J.merge(av, st, JO)
        self.assertEqual(shape(av, pid), shape(st, pid))

    def test_a_new_v2_after_a_revert_is_not_the_old_one(self):
        st, pid = fresh()
        v2(st, pid)
        other = g.clone(st)
        g.revert(st, pid, 1, JO, False)
        v2(st, pid, JO, 5)
        J.merge(other, st, JO)
        self.assertEqual([v["file"] for v in g.picture(other, pid)["versions"]], [FILE % 1, FILE % 5])
        J.merge(st, other, JO)
        self.assertEqual(shape(st, pid), shape(other, pid))

    def test_an_older_programs_revert_still_holds(self):
        st, pid = fresh()
        v2(st, pid, at="2026-12-20T10:00:00")
        other = g.clone(st)
        g.revert(st, pid, 1, JO, False)
        r = g.picture(st, pid)["reverts"][0]
        g.picture(st, pid)["reverts"][0] = {"to": 1, "by": r["by"], "at": r["at"]}
        J.merge(other, J.upgrade(st), JO)
        self.assertEqual([v["n"] for v in g.picture(other, pid)["versions"]], [1])


class ToldApart(unittest.TestCase):
    def test_two_authors_first_marks(self):
        st, pid = fresh()
        a, r = with_person(st, AV), with_person(st, RI)
        g.add_mark(a, pid, 1, "pin", [1, 1], AV); g.add_mark(r, pid, 1, "pin", [2, 2], RI)
        x = g.clone(st); J.merge(x, a, AV); J.merge(x, r, RI)
        y = g.clone(st); J.merge(y, r, RI); J.merge(y, a, AV)
        for s in (x, y):
            self.assertEqual(sorted(J.label(s, m) for m in g.version(s, pid, 1)["marks"]), ["AK 1", "RQ 1"])
            self.assertEqual(len({p["color"] for p in s["people"]}), 3)
        self.assertEqual({p["name"]: p["color"] for p in x["people"]}, {p["name"]: p["color"] for p in y["people"]})

    def test_a_picked_color_travels(self):
        st, pid = fresh()
        a = with_person(st, AV)
        g.set_color(a, AV, g.COLORS[0])                                        # the same as Jordan's, on purpose
        J.merge(st, a, AV)
        self.assertEqual(g.color_of(st, AV), g.COLORS[0])
        self.assertNotEqual(g.color_of(st, JO), g.COLORS[0])

    def test_initials(self):
        st, _ = fresh()
        for n in (AV, "Alan King", "nmich", "R. Diaz"):
            g.add_person(st, n)
        t = J.initials(st)
        self.assertEqual((t["Jordan Pike"], t["R. Diaz"], t["nmich"]), ("JP", "RD", "NM"))
        self.assertEqual((t[AV], t["Alan King"]), ("AvK", "AlK"))

    def test_a_number_is_not_used_again_on_the_next_version(self):
        st, pid = fresh()
        g.add_mark(st, pid, 1, "pin", [1, 1], JO)
        v2(st, pid)
        m = g.add_mark(st, pid, 2, "pin", [1, 1], JO)
        self.assertEqual(g.mark(st, pid, 2, m)["no"], 2)


class SharedFolder(unittest.TestCase):
    """Two PCs in one effort's folder: before a save, what the other saved is folded in (skqt/gredition.shared)."""
    def test_what_the_other_pc_changed_is_theirs(self):
        st, pid = fresh()
        g.add_person(st, AV)
        m = g.add_mark(st, pid, 1, "box", [1, 1, 9, 9], AV, "first")
        g.decide(st, pid, 1, AV, g.NOT_APPROVED)
        disk = g.clone(st)
        g.undo_decision(disk, pid, 1, AV)
        g.set_geom(disk, pid, 1, m, [50, 50, 9, 9], AV)
        g.edit_comment(disk, pid, 1, m, g.mark(disk, pid, 1, m)["comments"][0]["id"], AV, "changed")
        g.decide(disk, pid, 1, AV, g.WITH_CHANGES)
        mine = g.add_mark(st, pid, 1, "pin", [3, 3], JO)
        J.merge(st, disk, sender="", me=JO)
        k = g.mark(st, pid, 1, m)
        self.assertEqual((k["geom"], k["comments"][0]["text"]), ([50, 50, 9, 9], "changed"))
        self.assertEqual(g.version(st, pid, 1)["decisions"][AV], g.WITH_CHANGES)
        self.assertTrue(g.mark(st, pid, 1, mine))


class AnyOrder(unittest.TestCase):
    def test_four_people_end_the_same_whatever_was_sent_when(self):
        """150 made-up rounds: four people upload, go back, mark, reply, answer, resolve, decide and swap packs in any order.
        Once everyone has everyone's pack they all hold the same review, and the same pack again changes nothing."""
        real, tick, names = g.now, [datetime(2026, 12, 1)], [AV, RI, JO, SA]
        try:
            for seed in range(150):
                r = random.Random(seed)

                def now():
                    tick[0] += timedelta(seconds=r.randint(0, 40))
                    return tick[0].isoformat()
                g.now = now
                base = g.new_state("e", "Kestrel Flight Test"); g.add_person(base, JO, "Designer")
                pid = g.add_picture(base, "Flight Path", FILE % 1, 100, 100, JO)
                pcs = {n: with_person(base, n, "Designer" if n in (JO, SA) else "Author") for n in names}
                for _ in range(25):
                    self.step(r, pcs, names, pid)
                for _ in range(3):
                    for a in names:
                        for b in names:
                            if a != b:
                                before = g.clone(pcs[a]); J.merge(pcs[a], g.clone(pcs[b]), b); J.news(before, pcs[a], pcs[b])
                ends = [[(v["n"], v["id"], sorted((m["id"], g.is_resolved(m), len(m["comments"]), str(m.get("answers"))) for m in v["marks"]),
                          sorted(v["decisions"].items())) for v in g.picture(pcs[n], pid)["versions"]] for n in names]
                self.assertTrue(all(e == ends[0] for e in ends), seed)
                again = g.clone(pcs[AV]); J.merge(again, g.clone(pcs[JO]), JO)
                self.assertEqual(again, pcs[AV], seed)
                self.assertEqual(len({p["color"] for p in pcs[AV]["people"]}), 4, seed)
        finally:
            g.now = real

    def step(self, r, pcs, names, pid):
        n = r.choice(names); s = pcs[n]; p = g.picture(s, pid); v = g.newest(p); k = r.random()
        any_mark = r.choice(v["marks"])["id"] if v["marks"] else None
        try:
            if k < .12:
                g.add_version(s, pid, "P", FILE % r.randint(2, 10 ** 6), 100, 100, n)
            elif k < .17 and len(p["versions"]) > 1:
                g.revert(s, pid, r.randint(1, v["n"]), n, r.random() < .5)
            elif k < .45:
                g.add_mark(s, pid, v["n"], "pin", [1, 1], n, "c")
            elif k < .6 and any_mark:
                g.add_comment(s, pid, v["n"], any_mark, n, "r")
            elif k < .7 and J.carried(p):
                J.answer(s, pid, r.choice(J.carried(p))["id"], n, r.random() < .5)
            elif k < .75 and any_mark:
                g.resolve(s, pid, v["n"], any_mark, n)
            elif k < .8:
                g.decide(s, pid, v["n"], n, r.choice(g.DECISIONS))
            elif k < .83:
                g.undo_decision(s, pid, v["n"], n)
            elif k > .83:
                o = r.choice(names)
                if o != n:
                    J.merge(s, g.clone(pcs[o]), o)
        except (g.NotAllowed, g.NotYours, g.Locked):
            pass

    def test_two_answers_in_the_same_second_end_the_same_everywhere(self):
        st, pid = fresh(); g.add_person(st, AV)
        m = g.add_mark(st, pid, 1, "pin", [1, 1], AV, "x"); v2(st, pid)
        real, late = g.now, "2099-01-01T00:00:00"
        a, b = g.clone(st), g.clone(st)
        try:
            g.now = lambda: late
            J.answer(a, pid, m, AV, True); J.answer(b, pid, m, AV, False)
        finally:
            g.now = real
        one, two = g.clone(a), g.clone(b)
        J.merge(one, b, AV); J.merge(two, a, AV)
        self.assertEqual(g.mark(one, pid, 1, m)["answers"], g.mark(two, pid, 1, m)["answers"])
        self.assertEqual((len(g.mark(one, pid, 1, m)["answers"]), J.open_in(g.picture(one, pid))), (2, 1))   # Not Fixed keeps it open

    def test_the_printed_width_picked_last_wins(self):
        st, pid = fresh(); other = g.clone(st)
        J.set_printed(st, pid, "half"); J.merge(other, st, JO)
        J.set_printed(other, pid, "turned"); g.picture(other, pid)["printed"]["at"] = "2099-01-01T00:00:00"
        J.merge(st, other, SA)
        self.assertEqual(J.printed(g.picture(st, pid)), "turned")
        J.merge(st, g.clone(other), SA)
        self.assertEqual(J.printed(g.picture(st, pid)), "turned")


class OnDisk(unittest.TestCase):
    def test_a_pack_is_never_opened_over_a_review_that_cannot_be_read(self):
        s = grstore.Store(tempfile.mkdtemp())
        st, _pid = fresh(); eid = s.current(); st["effort"]["id"] = eid; s.save(eid, st)
        pack = os.path.join(tempfile.mkdtemp(), "a.skrpack"); s.export_pack(eid, JO, pack)
        path = os.path.join(s.folder(eid), "review.json")
        with open(path, "w", encoding="utf-8") as f:
            f.write('{"pics": [cut off')
        with self.assertRaises(OSError):
            s.import_pack(pack, into=eid)
        self.assertEqual(open(path, encoding="utf-8").read(), '{"pics": [cut off')

    def test_a_format_3_file_is_read_as_format_4(self):
        s = grstore.Store(tempfile.mkdtemp())
        st, pid = fresh()
        eid = s.current(); st["effort"]["id"] = eid; v2(st, pid)
        raw = copy.deepcopy(st)
        for v in raw["pics"][0]["versions"]:
            del v["id"]
        s.save(eid, raw)
        got = s.load(eid)
        self.assertTrue(all(v["id"] for v in got["pics"][0]["versions"]))
        self.assertEqual(got, s.read_saved(eid))
        self.assertEqual((g.FORMAT, grstore.PACK_FORMAT), (4, 3))


if __name__ == "__main__":
    unittest.main()
