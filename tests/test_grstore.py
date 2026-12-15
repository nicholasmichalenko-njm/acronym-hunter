"""Graphics Review on disk (grstore): settings, one folder per effort, pictures by fingerprint, Review Packs, old files.
Uses generated Kestrel pictures only."""
import os
import shutil
import struct
import sys
import tempfile
import unittest
import zipfile
import zlib

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import grmodel as g  # noqa: E402
import grstore  # noqa: E402

AV, JO = "Avery Kestrel", "Jordan Kestrel"


def png(w, h, rgba=(255, 255, 255, 255)):
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    raw = b"".join(b"\x00" + bytes(rgba) * w for _ in range(h))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)) +
            chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.home = os.path.join(self.tmp, "a")
        self.s = grstore.Store(self.home)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def pic(self, name, w=40, h=30, rgba=(255, 255, 255, 255)):
        p = os.path.join(self.tmp, name)
        with open(p, "wb") as f:
            f.write(png(w, h, rgba))
        return p


class Efforts(Base):
    def test_first_start_has_one_effort(self):
        self.assertEqual(len(self.s.efforts()), 1)
        self.assertEqual(self.s.current(), self.s.efforts()[0]["id"])

    def test_new_rename_unique_and_remembered(self):
        e = self.s.new_effort("Kestrel Uplink")
        with self.assertRaises(ValueError):
            self.s.new_effort("kestrel uplink")
        self.s.rename_effort(e, "Kestrel Uplink Two")
        self.s.set_current(e)
        again = grstore.Store(self.home)
        self.assertEqual(again.current(), e)
        self.assertEqual(again.effort(e)["name"], "Kestrel Uplink Two")

    def test_each_effort_its_own_folder(self):
        a = self.s.current()
        b = self.s.new_effort("Kestrel Uplink")
        self.assertNotEqual(self.s.folder(a), self.s.folder(b))
        st = self.s.load(b)
        self.assertEqual(st["effort"]["name"], "Kestrel Uplink")
        self.assertEqual(self.s.load(a)["pics"], [])

    def test_me_and_roles_kept(self):
        self.s.set_me(AV)
        self.s.set_roles(g.add_role(self.s.roles(), "Reviewer"))
        again = grstore.Store(self.home)
        self.assertEqual(again.me(), AV)
        self.assertIn("Reviewer", again.roles())


class Pictures(Base):
    def test_kinds_by_first_bytes(self):
        self.assertEqual(grstore.picture_kind(png(2, 2)), "png")
        self.assertEqual(grstore.picture_kind(b"\xff\xd8\xff\xe0abc"), "jpg")
        self.assertEqual(grstore.picture_kind(b"GIF89a\x02\x00\x03\x00"), "gif")
        self.assertEqual(grstore.picture_kind(b"RIFF\x00\x00\x00\x00WEBPVP8 "), "webp")
        self.assertEqual(grstore.picture_kind(b"BM" + b"\x00" * 30), "bmp")
        self.assertEqual(grstore.picture_kind(b"II*\x00rest"), "tif")
        self.assertEqual(grstore.picture_kind(b"<?xml version='1.0'?><svg xmlns='x'/>"), "svg")
        self.assertIsNone(grstore.picture_kind(b"%PDF-1.7"))
        self.assertEqual(grstore.picture_size(b"GIF89a\x05\x00\x07\x00"), [5, 7])

    def test_stored_once_by_fingerprint(self):
        e = self.s.current()
        f1 = self.s.take_picture(e, self.pic("Kestrel_Figure_1.png"))
        f2 = self.s.take_picture(e, self.pic("Kestrel_Figure_1_copy.png"))
        self.assertEqual(f1["file"], f2["file"])
        self.assertEqual(os.listdir(os.path.join(self.s.folder(e), "pictures")), [f1["file"]])
        self.assertEqual((f1["w"], f1["h"]), (40, 30))

    def test_not_a_picture(self):
        p = os.path.join(self.tmp, "x.png")
        with open(p, "wb") as f:
            f.write(b"%PDF-1.7 not a picture")
        with self.assertRaises(grstore.NotAPicture):
            self.s.take_picture(self.s.current(), p)

    def test_save_and_reload(self):
        e = self.s.current()
        st = self.s.load(e)
        g.add_person(st, AV)
        f = self.s.take_picture(e, self.pic("Kestrel_Figure_1.png"))
        g.add_picture(st, "Kestrel_Figure_1.png", f["file"], f["w"], f["h"], AV)
        self.s.save(e, st)
        self.assertEqual(self.s.load(e), st)
        self.assertTrue(self.s.saved_at(e))


class Packs(Base):
    def setUp(self):
        super().setUp()
        self.e = self.s.current()
        self.s.rename_effort(self.e, "Kestrel Ground Station")
        st = self.s.load(self.e)
        g.add_person(st, AV)
        g.add_person(st, JO, role="Designer")
        f = self.s.take_picture(self.e, self.pic("Kestrel_Figure_1.png"))
        self.pid = g.add_picture(st, "Kestrel_Figure_1.png", f["file"], f["w"], f["h"], AV)
        g.add_mark(st, self.pid, 1, "box", [1, 1, 9, 9], AV, note="Use the 2027 date")
        self.s.save(self.e, st)

    def test_name(self):
        n = grstore.pack_name("Kestrel Ground Station", AV, "2026-12-15 0643")
        self.assertEqual(n, "Kestrel Ground Station - Review Pack - Avery Kestrel - 2026-12-15 0643.skrpack")
        self.assertEqual(grstore.pack_name("A/B: C", AV, "2026-12-15 0643")[:5], "A B C")

    def test_round_trip_to_another_pc(self):
        path = os.path.join(self.tmp, "out.skrpack")
        self.s.export_pack(self.e, AV, path)
        with zipfile.ZipFile(path) as z:
            names = sorted(z.namelist())
        self.assertEqual(names[0], "pack.json")
        self.assertTrue(all(n.startswith("pictures/") for n in names[1:]))
        other = grstore.Store(os.path.join(self.tmp, "b"))
        eid, n = other.import_pack(path)
        self.assertEqual(other.effort(eid)["name"], "Kestrel Ground Station")
        self.assertEqual(n["pics"], 1)
        st = other.load(eid)
        f = st["pics"][0]["versions"][0]["file"]
        self.assertTrue(os.path.exists(os.path.join(other.folder(eid), "pictures", f)))
        eid2, n2 = other.import_pack(path)
        self.assertEqual((eid2, n2["pics"], n2["marks"]), (eid, 0, 0))

    def test_reply_comes_back(self):
        path = os.path.join(self.tmp, "out.skrpack")
        self.s.export_pack(self.e, AV, path)
        other = grstore.Store(os.path.join(self.tmp, "b"))
        eid, _ = other.import_pack(path)
        st = other.load(eid)
        mid = st["pics"][0]["versions"][0]["marks"][0]["id"]
        g.add_comment(st, self.pid, 1, mid, JO, "Changed in my file.")
        other.save(eid, st)
        back = os.path.join(self.tmp, "back.skrpack")
        other.export_pack(eid, JO, back)
        _, n = self.s.import_pack(back)
        self.assertEqual(n["comments"], 1)

    def test_a_tampered_pack_is_refused(self):
        bad = os.path.join(self.tmp, "bad.skrpack")
        with zipfile.ZipFile(bad, "w") as z:
            z.writestr("pack.json", '{"kind": "graphics-review-pack", "format": 1, "state": {"pics": [{"id": "x", '
                                    '"versions": [{"file": "../../evil.png"}]}]}}')
        with self.assertRaises(grstore.NotAPack):
            self.s.import_pack(bad)
        with self.assertRaises(grstore.NotAPack):
            self.s.import_pack(self.pic("Kestrel_Figure_1.png"))

    def test_a_damaged_review_in_a_pack_changes_nothing(self):
        bad = os.path.join(self.tmp, "damaged.skrpack")
        with zipfile.ZipFile(bad, "w") as z:
            z.writestr("pack.json", '{"kind": "graphics-review-pack", "format": 1, "effort": {"name": "Odd"}, '
                                    '"state": {"pics": [{"id": "x", "versions": [{"n": 1, "file": '
                                    '"%s.png", "marks": 5}]}]}}' % ("a" * 64))
        before = len(self.s.efforts())
        with self.assertRaises(grstore.NotAPack):
            self.s.import_pack(bad)
        self.assertEqual(len(self.s.efforts()), before)

    def test_a_pack_with_an_endless_scribble_is_refused(self):
        bad = os.path.join(self.tmp, "long.skrpack")
        geom = [1, 2] * (g.SCRIBBLE_MAX + 1)
        with zipfile.ZipFile(bad, "w") as z:
            z.writestr("pack.json", '{"kind": "graphics-review-pack", "format": 2, "effort": {"name": "Odd"}, '
                                    '"state": {"pics": [{"id": "x", "versions": [{"n": 1, "file": "%s.png", "marks": '
                                    '[{"id": "m1", "kind": "scribble", "geom": %s}]}]}]}}' % ("a" * 64, geom))
        before = len(self.s.efforts())
        with self.assertRaises(grstore.NotAPack):
            self.s.import_pack(bad)
        self.assertEqual(len(self.s.efforts()), before)

    def test_several_efforts_one_pack_each(self):
        e2 = self.s.new_effort("Kestrel Uplink")
        paths = self.s.export_packs([self.e, e2], AV, self.tmp, stamp="2026-12-15 0643")
        self.assertEqual([os.path.basename(p) for p in paths],
                         ["Kestrel Ground Station - Review Pack - Avery Kestrel - 2026-12-15 0643.skrpack",
                          "Kestrel Uplink - Review Pack - Avery Kestrel - 2026-12-15 0643.skrpack"])


class OldFiles(Base):
    def test_a_format_1_review_becomes_an_effort(self):
        import skreviewfile
        r = skreviewfile.Review()
        p = r.add_picture(self.pic("Kestrel_Figure_1.png"), AV)
        r.add_mark(p["id"], 1, "box", [1, 1, 9, 9], AV, note="Point this at the ground station.")
        r.decide(p["id"], 1, JO, "Changes required")
        path = os.path.join(self.tmp, "old.skreview")
        r.save(path)
        eid = self.s.import_skreview(path)
        st = self.s.load(eid)
        self.assertEqual(st["effort"]["name"], "old")
        v = st["pics"][0]["versions"][0]
        self.assertEqual(v["marks"][0]["comments"][0]["text"], "Point this at the ground station.")
        self.assertEqual(v["decisions"], {JO: g.NOT_APPROVED})


if __name__ == "__main__":
    unittest.main()
