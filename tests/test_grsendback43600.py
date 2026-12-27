"""4.360.0 (open item 286, his picks 2026-12-27; graphics direction page, "The design"): what a pack brings that needs a
person's look, what this PC remembers, packs that never replace each other, and the words asked for on Not Approved.
Fictional content."""
import json, os, sys, tempfile, unittest
from unittest import mock
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import grhere as H, grjoin as J, grmodel as g, grstore

JO, SAM, AV = "Jordan Pike", "Sam Ortiz", "Avery Kestrel"


def review():
    """Jordan (Designer) has two pictures; Sam has commented on the first."""
    st = g.new_state("e1", "Kestrel")
    g.add_person(st, JO, "Designer"); g.add_person(st, SAM); g.add_person(st, AV)
    a = g.add_picture(st, "Flight Path", "a.png", 800, 500, JO)
    b = g.add_picture(st, "Ground Station", "b.png", 800, 500, JO)
    m = g.add_mark(st, a, 1, "box", [1, 1, 9, 9], SAM, "Name the ridge.")
    return st, a, b, m


class Needs(unittest.TestCase):
    def setUp(self):
        self.st, self.a, self.b, self.m = review()
        self.was = g.clone(self.st)

    def needs(self, me=SAM):
        return H.needs(self.was, self.st, me)

    def test_nothing_new_needs_nothing(self):
        self.assertEqual(self.needs(), {})

    def test_a_new_picture(self):
        c = g.add_picture(self.st, "Schedule", "c.png", 80, 50, JO)
        self.assertEqual(self.needs(), {c: H.PICTURE})
        self.assertEqual(self.needs(JO), {})                       # not for the person who added it

    def test_a_first_pack_is_all_new(self):
        self.assertEqual(H.needs(None, self.st, SAM), {self.a: H.PICTURE, self.b: H.PICTURE})

    def test_a_new_version(self):
        g.add_version(self.st, self.b, "b2.png", "b2.png", 800, 500, JO)
        self.assertEqual(self.needs(), {self.b: H.VERSION})
        self.assertEqual(self.needs(JO), {})

    def test_the_same_version_with_another_file(self):
        g.replace_file(self.st, self.b, "b.png", "bb.png", 800, 500, JO, True)
        self.assertEqual(self.needs(), {self.b: H.VERSION})

    def test_a_reply_in_a_thread_the_person_is_in(self):
        g.add_comment(self.st, self.a, 1, self.m, JO, "Which ridge?")
        self.assertEqual(self.needs(), {self.a: H.REPLY})
        self.assertEqual(self.needs(AV), {})                       # not in that thread
        self.assertEqual(self.needs(JO), {})                       # their own words

    def test_a_reply_counts_for_someone_who_only_commented(self):
        g.add_comment(self.was, self.a, 1, self.m, AV, "I agree."); self.st = g.clone(self.was)
        g.add_comment(self.st, self.a, 1, self.m, JO, "Done.")
        self.assertEqual(self.needs(AV), {self.a: H.REPLY})

    def test_another_persons_mark_or_decision_alone_does_not_count(self):
        g.add_mark(self.st, self.b, 1, "pin", [5, 5], AV, "Larger type.")
        g.decide(self.st, self.b, 1, AV, g.NOT_APPROVED)
        self.assertEqual(self.needs(), {})

    def test_a_version_wins_over_a_reply(self):
        g.add_comment(self.st, self.a, 1, self.m, JO, "Named it.")
        g.add_version(self.st, self.a, "a2.png", "a2.png", 800, 500, JO)
        self.assertEqual(self.needs(), {self.a: H.VERSION})


class Remembers(unittest.TestCase):
    def setUp(self):
        self.path = os.path.join(tempfile.mkdtemp(), H.FILE)

    def test_the_folder_is_kept_for_each_effort(self):
        h = H.Here(self.path)
        h.set_folder("e1", "/reviews/one"); h.set_folder("e2", "/reviews/two")
        again = H.Here(self.path)
        self.assertEqual((again.folder("e1"), again.folder("e2"), again.folder("e3")), ("/reviews/one", "/reviews/two", ""))
        with open(self.path, encoding="utf-8") as f:
            self.assertEqual(json.load(f)["format"], H.FORMAT)

    def test_looks_are_each_persons_and_go_once_seen(self):
        h = H.Here(self.path)
        h.add_looks("e1", SAM, {"p1": H.REPLY, "p2": H.PICTURE}); h.add_looks("e1", AV, {"p1": H.VERSION})
        h.add_looks("e1", SAM, {"p1": H.VERSION, "p2": H.REPLY})      # the stronger reason stays
        self.assertEqual(H.Here(self.path).looks("e1", SAM), {"p1": H.VERSION, "p2": H.PICTURE})
        h.seen("e1", SAM, "p1"); h.seen("e1", SAM, "nothing here")
        self.assertEqual(H.Here(self.path).looks("e1", SAM), {"p2": H.PICTURE})
        self.assertEqual(H.Here(self.path).looks("e1", AV), {"p1": H.VERSION})

    def test_two_windows_do_not_undo_each_other(self):
        one, two = H.Here(self.path), H.Here(self.path)
        one.set_folder("e1", "/one"); two.set_folder("e2", "/two")
        self.assertEqual(H.Here(self.path).folder("e1"), "/one")

    def test_a_damaged_file_or_a_full_disk_stops_nothing(self):
        for bad in ('{"efforts": {"e1": ', '[]', '{"efforts": {"e1": 5, "e2": {"folder": 3, "looks": {"%s": [1]}}}}' % SAM):
            with open(self.path, "w", encoding="utf-8") as f:
                f.write(bad)
            h = H.Here(self.path)
            self.assertEqual((h.folder("e1"), h.folder("e2"), h.looks("e1", SAM), h.looks("e2", SAM)), ("", "", {}, {}))
        with mock.patch.object(H.os, "replace", side_effect=OSError("full")):
            h.set_folder("e1", "/one")
        self.assertEqual(h.folder("e1"), "/one")                      # still known while the window is open


class Packs(unittest.TestCase):
    def setUp(self):
        self.s = grstore.Store(tempfile.mkdtemp()); self.e = self.s.current(); self.out = tempfile.mkdtemp()

    def send(self):
        return self.s.export_packs([self.e], SAM, self.out, stamp="2026-12-27 0831")[0]

    def test_two_packs_in_one_minute_are_both_kept(self):
        got = [os.path.basename(self.send()) for _ in range(3)]
        self.assertEqual(got, ["My effort - Review Pack - Sam Ortiz - 2026-12-27 0831%s.skrpack" % x for x in ("", " (2)", " (3)")])
        self.assertEqual(sorted(os.listdir(self.out)), sorted(got))

    def test_a_pack_that_fails_leaves_nothing_behind(self):
        with mock.patch.object(grstore.os, "replace", side_effect=OSError("full")), self.assertRaises(OSError):
            self.send()
        self.assertEqual(os.listdir(self.out), [])

    def test_a_folder_that_holds_the_file_a_moment_is_waited_for(self):
        real, n = os.replace, []

        def held(a, b):
            n.append(1)
            if len(n) < 3:
                raise PermissionError("in use")
            real(a, b)
        with mock.patch.object(grstore.os, "replace", held), mock.patch.object(grstore.time, "sleep"):
            self.assertTrue(os.path.isfile(self.send()))

    def test_a_pack_that_cannot_be_read_is_not_called_the_wrong_kind(self):
        pack = self.send()
        with mock.patch.object(grstore.zipfile, "ZipFile", side_effect=OSError("cloud")), self.assertRaises(grstore.NotAPack) as c:
            self.s.import_pack(pack)
        self.assertIn("download", str(c.exception))
        with open(pack, "w") as f:
            f.write("not a pack")
        with self.assertRaises(grstore.NotAPack) as c:
            self.s.import_pack(pack)
        self.assertEqual(str(c.exception), "not a Review Pack")


class Why(unittest.TestCase):
    def setUp(self):
        self.st, self.a, self.b, self.m = review()

    def said(self, pid, me):
        p = g.picture(self.st, pid)
        return J.said_why(p, g.newest(p), me)

    def test_who_has_said_something(self):
        self.assertTrue(self.said(self.a, SAM)); self.assertFalse(self.said(self.a, AV)); self.assertFalse(self.said(self.b, SAM))
        g.add_comment(self.st, self.a, 1, self.m, AV, "I agree.")
        self.assertTrue(self.said(self.a, AV))

    def test_a_mark_with_no_words_says_nothing_new_words_do(self):
        g.add_mark(self.st, self.b, 1, "strike", [1, 1, 9, 9], SAM)
        self.assertFalse(self.said(self.b, SAM))
        g.add_mark(self.st, self.b, 1, "replace", [1, 1, 9, 9], SAM, text="Kestrel Ridge")
        self.assertTrue(self.said(self.b, SAM))

    def test_an_open_comment_from_the_version_before_counts_a_closed_one_does_not(self):
        g.add_version(self.st, self.a, "a2.png", "a2.png", 800, 500, JO)
        self.assertTrue(self.said(self.a, SAM))
        J.answer(self.st, self.a, self.m, SAM, True)
        self.assertFalse(self.said(self.a, SAM))

    def test_the_words_and_the_decision_are_one_change(self):
        J.decide_saying(self.st, self.b, 1, SAM, g.NOT_APPROVED, "  Use the new logo.\nMove the key. ")
        v = g.version(self.st, self.b, 1)
        self.assertEqual([(m["kind"], m["by"], [c["text"] for c in m["comments"]]) for m in v["marks"]],
                         [("pin", SAM, ["Use the new logo.\nMove the key."])])
        self.assertEqual(v["decisions"], {SAM: g.NOT_APPROVED})
        J.decide_saying(self.st, self.b, 1, AV, g.NOT_APPROVED, "  ")
        self.assertEqual((len(v["marks"]), v["decisions"][AV]), (1, g.NOT_APPROVED))

    def test_pins_sit_at_the_top_left_inside_the_picture_and_apart(self):
        for w, h in ((800, 500), (6000, 200), (30, 30), (200, 6000)):
            pid = g.add_picture(self.st, "x", "x.png", w, h, JO)
            for i in range(5):
                J.decide_saying(self.st, pid, 1, "Person %d" % i, g.NOT_APPROVED, "Change this.")
            at = [tuple(m["geom"]) for m in g.version(self.st, pid, 1)["marks"]]
            self.assertTrue(all(0 <= x < w and 0 <= y < h for x, y in at), at)
            self.assertLessEqual(at[0][0], w / 2); self.assertLessEqual(at[0][1], h / 2)
            if min(w, h) >= 200:
                self.assertEqual(len(set(at)), 5, at)


if __name__ == "__main__":
    unittest.main()
