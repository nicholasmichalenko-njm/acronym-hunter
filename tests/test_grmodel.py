"""Graphics Review's effort state (grmodel): pictures, versions, marks, threads, per-person decisions, roles, sort, packs.
The design is the graphics page's "Graphics Review: the design as tried" (open item 162). Kestrel names only."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import grjoin as J  # noqa: E402
import grmodel as g  # noqa: E402

AV, JO = "Avery Kestrel", "Jordan Kestrel"


def fresh():
    st = g.new_state("e1", "Kestrel Ground Station")
    g.add_person(st, AV, role="Author")
    g.add_person(st, JO, role="Designer")
    pid = g.add_picture(st, "Kestrel_Figure_1.png", "aa.png", 800, 600, AV)
    return st, pid


class Pictures(unittest.TestCase):
    def test_add_picture_makes_v1(self):
        st, pid = fresh()
        p = g.picture(st, pid)
        self.assertEqual([v["n"] for v in p["versions"]], [1])
        self.assertEqual(g.newest(p)["file"], "aa.png")

    def test_new_version_locks_the_old(self):
        st, pid = fresh()
        g.add_version(st, pid, "Kestrel_Figure_1_v2.png", "bb.png", 800, 600, JO)
        self.assertTrue(g.locked(st, pid, 1))
        self.assertFalse(g.locked(st, pid, 2))
        with self.assertRaises(g.Locked):
            g.add_mark(st, pid, 1, "box", [1, 2, 3, 4], AV)

    def test_delete_picture_adder_or_designer(self):
        st, pid = fresh()
        self.assertTrue(g.may_delete_picture(st, pid, AV))
        self.assertTrue(g.may_delete_picture(st, pid, JO))
        g.add_person(st, "Riley Kestrel")
        self.assertFalse(g.may_delete_picture(st, pid, "Riley Kestrel"))
        g.delete_picture(st, pid, JO)
        self.assertEqual(g.live_pictures(st), [])
        self.assertIn(pid, st["gone"]["pics"])


class Marks(unittest.TestCase):
    def test_marks_numbered_and_owned(self):
        st, pid = fresh()
        a = g.add_mark(st, pid, 1, "box", [10, 10, 50, 40], AV)
        b = g.add_mark(st, pid, 1, "pin", [100, 100], JO)
        v = g.version(st, pid, 1)
        self.assertEqual([m["no"] for m in v["marks"]], [1, 2])
        with self.assertRaises(g.NotYours):
            g.set_geom(st, pid, 1, a, [15, 15, 50, 40], JO)
        g.set_geom(st, pid, 1, a, [15, 15, 50, 40], AV)
        self.assertEqual(g.mark(st, pid, 1, a)["geom"], [15, 15, 50, 40])
        g.set_geom(st, pid, 1, b, [90, 103], JO)
        self.assertEqual(g.mark(st, pid, 1, b)["geom"], [90, 103])

    def test_all_kinds_known(self):
        for k in ("box", "circle", "arrow", "highlight", "text", "pin", "strike", "replace"):
            self.assertIn(k, g.KINDS)

    def test_replace_text_keeps_the_new_words(self):
        st, pid = fresh()
        m = g.add_mark(st, pid, 1, "replace", [10, 10, 80, 20], AV, text="2027")
        self.assertEqual(g.mark(st, pid, 1, m)["text"], "2027")

    def test_text_style(self):
        st, pid = fresh()
        m = g.add_mark(st, pid, 1, "text", [10, 10, 200, 40], AV, text="Use the 2027 date")
        g.set_style(st, pid, 1, m, {"size": 28, "bold": True, "color": "#c92a2a"}, AV)
        self.assertEqual(g.mark(st, pid, 1, m)["style"]["size"], 28)
        with self.assertRaises(ValueError):
            g.set_style(st, pid, 1, m, {"size": 900}, AV)

    def test_delete_mark_leaves_a_tombstone(self):
        st, pid = fresh()
        m = g.add_mark(st, pid, 1, "box", [1, 1, 9, 9], AV)
        g.delete_mark(st, pid, 1, m, AV)
        self.assertEqual(g.version(st, pid, 1)["marks"], [])
        self.assertIn(m, st["gone"]["marks"])


class Threads(unittest.TestCase):
    def test_comments_edit_delete_ack(self):
        st, pid = fresh()
        m = g.add_mark(st, pid, 1, "box", [1, 1, 9, 9], AV, note="Point this at the ground station.")
        c1 = g.mark(st, pid, 1, m)["comments"][0]["id"]
        c2 = g.add_comment(st, pid, 1, m, JO, "Changed in my file.")
        with self.assertRaises(g.NotYours):
            g.edit_comment(st, pid, 1, m, c1, JO, "x")
        g.edit_comment(st, pid, 1, m, c2, JO, "Changed in my file today.")
        g.toggle_ack(st, pid, 1, m, c2, JO)            # the poster may thumbs-up too
        g.toggle_ack(st, pid, 1, m, c2, AV)
        c = g.comment(st, pid, 1, m, c2)
        self.assertEqual(sorted(c["acks"]), [AV, JO])
        g.toggle_ack(st, pid, 1, m, c2, AV)
        self.assertEqual(g.comment(st, pid, 1, m, c2)["acks"], [JO])
        g.delete_comment(st, pid, 1, m, c2, JO)
        self.assertEqual(len(g.mark(st, pid, 1, m)["comments"]), 1)

    def test_only_a_designer_resolves(self):
        st, pid = fresh()
        m = g.add_mark(st, pid, 1, "box", [1, 1, 9, 9], AV)
        with self.assertRaises(g.NotAllowed):
            g.resolve(st, pid, 1, m, AV)
        g.resolve(st, pid, 1, m, JO)
        self.assertTrue(g.is_resolved(g.mark(st, pid, 1, m)))
        g.unresolve(st, pid, 1, m, JO)
        self.assertFalse(g.is_resolved(g.mark(st, pid, 1, m)))


class Decisions(unittest.TestCase):
    def test_a_decision_closes_only_its_maker(self):
        st, pid = fresh()
        g.decide(st, pid, 1, AV, g.NOT_APPROVED)
        self.assertFalse(g.live(st, pid, 1, AV))
        self.assertTrue(g.live(st, pid, 1, JO))
        with self.assertRaises(g.Locked):
            g.add_mark(st, pid, 1, "box", [1, 1, 9, 9], AV)
        g.add_mark(st, pid, 1, "box", [1, 1, 9, 9], JO)
        g.undo_decision(st, pid, 1, AV)
        self.assertTrue(g.live(st, pid, 1, AV))

    def test_decision_list_one_row_each_latest_only(self):
        st, pid = fresh()
        g.decide(st, pid, 1, AV, g.APPROVED_AS_IS)
        g.undo_decision(st, pid, 1, AV)
        g.decide(st, pid, 1, JO, g.WITH_CHANGES)
        rows = g.decision_rows(st, pid, 1)
        self.assertEqual([(r["by"], r["d"]) for r in rows], [(JO, g.WITH_CHANGES), (AV, g.NO_DECISION)])
        self.assertIsNone(rows[1]["at"])

    def test_three_decisions_and_old_words(self):
        self.assertEqual(g.DECISIONS, ["Approved As-Is", "Approved with Changes", "Not Approved, Changes Required"])
        self.assertEqual(g.renamed("Not approved"), g.NOT_APPROVED)
        self.assertEqual(g.renamed("Changes required"), g.NOT_APPROVED)
        self.assertEqual(g.renamed("Approved as is"), g.APPROVED_AS_IS)


class Versions(unittest.TestCase):
    def setUp(self):
        self.st, self.pid = fresh()
        self.m1 = g.add_mark(self.st, self.pid, 1, "box", [1, 1, 9, 9], AV)
        g.add_version(self.st, self.pid, "v2.png", "bb.png", 800, 600, JO)
        self.m2 = g.add_mark(self.st, self.pid, 2, "circle", [5, 5, 20, 20], AV, note="Still wrong")

    def test_revert_keep_marks(self):
        with self.assertRaises(g.NotAllowed):                # 4.287.0 (call b): reverting is the Designer's
            g.revert(self.st, self.pid, 1, AV, keep_marks=True)
        g.revert(self.st, self.pid, 1, JO, keep_marks=True)
        p = g.picture(self.st, self.pid)
        self.assertEqual(g.newest(p)["n"], 1)
        self.assertEqual([m["no"] for m in g.version(self.st, self.pid, 1)["marks"]], [1, 2])
        self.assertEqual(g.version(self.st, self.pid, 1)["marks"][1]["comments"][0]["text"], "Still wrong")

    def test_revert_delete_marks(self):
        g.revert(self.st, self.pid, 1, JO, keep_marks=False)
        self.assertEqual(len(g.version(self.st, self.pid, 1)["marks"]), 1)
        self.assertFalse(g.locked(self.st, self.pid, 1))

    def test_replace_keeps_number(self):
        with self.assertRaises(g.NotAllowed):                # 4.287.0 (call b): not another person's version
            g.replace_file(self.st, self.pid, "x.png", "ee.png", 1, 1, AV, keep_marks=True)
        g.replace_file(self.st, self.pid, "v2b.png", "cc.png", 800, 600, JO, keep_marks=False)
        v = g.newest(g.picture(self.st, self.pid))
        self.assertEqual((v["n"], v["file"], v["marks"]), (2, "cc.png", []))
        g.decide(self.st, self.pid, 2, AV, g.WITH_CHANGES)
        with self.assertRaises(g.Locked):
            g.replace_file(self.st, self.pid, "x.png", "dd.png", 1, 1, JO, keep_marks=True)

    def test_only_designer_deletes_earlier_version(self):
        with self.assertRaises(g.NotAllowed):
            g.delete_version(self.st, self.pid, 1, AV)
        with self.assertRaises(g.NotAllowed):
            g.delete_version(self.st, self.pid, 2, JO)     # never the current one
        g.delete_version(self.st, self.pid, 1, JO)
        self.assertTrue(g.version(self.st, self.pid, 1)["deleted"])
        g.restore_version(self.st, self.pid, 1, JO)
        self.assertFalse(g.version(self.st, self.pid, 1).get("deleted"))


class Roles(unittest.TestCase):
    def test_roles_add_remove(self):
        roles = list(g.BASE_ROLES)
        roles = g.add_role(roles, "Reviewer")
        self.assertIn("Reviewer", roles)
        st, _ = fresh()
        g.set_role(st, AV, "Reviewer", roles)
        roles = g.remove_role(roles, "Reviewer", [st])
        self.assertEqual(g.person(st, AV)["role"], "Author")
        with self.assertRaises(ValueError):
            g.remove_role(roles, "Designer", [st])


class SortAndFilter(unittest.TestCase):
    def test_sorts(self):
        st, pid = fresh()
        a = g.add_mark(st, pid, 1, "box", [1, 1, 9, 9], AV, at="2026-12-15T01:00:00")
        b = g.add_mark(st, pid, 1, "box", [1, 1, 9, 9], AV, at="2026-12-15T02:00:00")
        c = g.add_mark(st, pid, 1, "box", [1, 1, 9, 9], JO, at="2026-12-15T03:00:00")
        g.add_comment(st, pid, 1, a, JO, "late reply", at="2026-12-15T05:00:00")
        g.resolve(st, pid, 1, c, JO)
        ms = g.version(st, pid, 1)["marks"]
        ids = lambda xs: [m["id"] for m in xs]  # noqa: E731
        self.assertEqual(ids(g.sort_marks(ms, "new")), [c, b, a])
        self.assertEqual(ids(g.sort_marks(ms, "old")), [a, b, c])
        self.assertEqual(ids(g.sort_marks(ms, "act"))[0], a)
        self.assertEqual(ids(g.sort_marks(ms, "status"))[-1], c)
        self.assertEqual(ids(g.sort_marks(ms, "new", people=[JO])), [c, a, b])   # Jordan made c, replied on a
        self.assertEqual(ids(g.filter_marks(ms, "open")), [a, b])


class Packs(unittest.TestCase):
    def test_merge_adds_and_sender_wins(self):
        st, pid = fresh()
        m = g.add_mark(st, pid, 1, "box", [1, 1, 9, 9], AV, note="first")
        other = g.clone(st)
        g.add_comment(other, pid, 1, m, JO, "reply from the designer")
        g.resolve(other, pid, 1, m, JO)
        g.decide(other, pid, 1, JO, g.WITH_CHANGES)
        n = J.merge(st, g.pack_state(other), sender=JO)
        mk = g.mark(st, pid, 1, m)
        self.assertEqual(len(mk["comments"]), 2)
        self.assertTrue(g.is_resolved(mk))
        self.assertEqual(g.version(st, pid, 1)["decisions"][JO], g.WITH_CHANGES)
        self.assertEqual(n["comments"], 1)

    def test_merge_carries_deletes_and_undo(self):
        st, pid = fresh()
        m = g.add_mark(st, pid, 1, "box", [1, 1, 9, 9], AV)
        g.decide(st, pid, 1, JO, g.WITH_CHANGES)
        other = g.clone(st)
        g.delete_mark(other, pid, 1, m, AV)
        g.undo_decision(other, pid, 1, JO)
        J.merge(st, g.pack_state(other), sender=AV)
        self.assertEqual(g.version(st, pid, 1)["marks"], [])
        self.assertIn(JO, g.version(st, pid, 1)["decisions"])     # only Jordan's own pack takes it back
        J.merge(st, g.pack_state(other), sender=JO)
        self.assertNotIn(JO, g.version(st, pid, 1)["decisions"])

    def test_merge_is_repeatable(self):
        st, pid = fresh()
        g.add_mark(st, pid, 1, "box", [1, 1, 9, 9], AV, note="x")
        other = g.clone(st)
        g.add_version(other, pid, "v2.png", "bb.png", 800, 600, JO)
        J.merge(st, g.pack_state(other), sender=JO)
        before = g.clone(st)
        J.merge(st, g.pack_state(other), sender=JO)
        self.assertEqual(before, st)


class Scribble(unittest.TestCase):
    """A Scribble is a freehand line: geometry is its points, x1, y1, x2, y2, ..."""

    def test_scribble_keeps_its_points(self):
        st, pid = fresh()
        mid = g.add_mark(st, pid, 1, "scribble", [10.4, 10, 20, 15, 30, 12.6, 40, 30], AV)
        m = g.mark(st, pid, 1, mid)
        self.assertEqual(m["geom"], [10, 10, 20, 15, 30, 13, 40, 30])
        self.assertEqual(g.KIND_NAMES["scribble"], "Scribble")

    def test_scribble_needs_two_points_in_pairs(self):
        st, pid = fresh()
        for bad in ([1, 2], [1, 2, 3], [1, 2, 3, 4, 5]):
            with self.assertRaises(ValueError):
                g.add_mark(st, pid, 1, "scribble", bad, AV)

    def test_scribble_point_limit(self):
        st, pid = fresh()
        with self.assertRaises(ValueError):
            g.add_mark(st, pid, 1, "scribble", [1, 1] * (g.SCRIBBLE_MAX + 1), AV)

    def test_scribble_moves_every_point_and_only_by_its_drawer(self):
        st, pid = fresh()
        mid = g.add_mark(st, pid, 1, "scribble", [10, 10, 20, 15, 30, 12], AV)
        g.set_geom(st, pid, 1, mid, [15, 8, 25, 13, 35, 10], AV)
        self.assertEqual(g.mark(st, pid, 1, mid)["geom"], [15, 8, 25, 13, 35, 10])
        with self.assertRaises(g.NotYours):
            g.set_geom(st, pid, 1, mid, [16, 9, 26, 14, 36, 11], JO)
        with self.assertRaises(g.NotYours):
            g.delete_mark(st, pid, 1, mid, JO)
        g.delete_mark(st, pid, 1, mid, AV)
        self.assertIn(mid, st["gone"]["marks"])

    def test_scribble_travels_in_a_pack(self):
        st, pid = fresh()
        other = g.clone(st)
        mid = g.add_mark(other, pid, 1, "scribble", [1, 2, 3, 4, 5, 6], AV, note="Thin this line")
        J.merge(st, g.pack_state(other), sender=AV)
        self.assertEqual(g.mark(st, pid, 1, mid)["geom"], [1, 2, 3, 4, 5, 6])


if __name__ == "__main__":
    unittest.main()
