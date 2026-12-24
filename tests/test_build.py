"""Builds the base from the sample and checks that a wrong record stops the build."""

import copy
import json
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))
import build  # noqa: E402

CALLS = json.loads((ROOT / "sample/sources/calls.json").read_text("utf-8"))
DAY = "2026-12-24"


class BuildTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.dir.cleanup)
        cls.db = build.build(ROOT / "sample", pathlib.Path(cls.dir.name) / "base.sqlite")
        cls.addClassCleanup(cls.db.close)

    def one(self, sql, *args):
        return self.db.execute(sql, args).fetchone()[0]

    def test_every_call_of_the_sample_is_in_the_base(self):
        self.assertEqual(self.one("SELECT count(*) FROM calls"), len(CALLS))
        self.assertEqual(self.one("SELECT count(DISTINCT call_id) FROM call_facets WHERE facet = 'topic'"), len(CALLS))

    def test_every_deadline_has_the_words_it_comes_from(self):
        self.assertEqual(self.one("SELECT count(*) FROM calls WHERE deadline IS NOT NULL AND deadline_quote IS NULL"), 0)

    def test_search_works_without_polish_marks(self):
        title = self.one("SELECT title FROM calls WHERE title LIKE '%ó%' LIMIT 1")
        word = next(w for w in title.split() if "ó" in w and w.isalpha()).replace("ó", "o")
        self.assertGreater(self.one("SELECT count(*) FROM calls_search WHERE calls_search MATCH ?", f'"{word}"'), 0)

    def test_readme_queries_run(self):
        text = (ROOT / "README.md").read_text("utf-8")
        queries = [q.split("```")[0] for q in text.split("```sql\n")[1:]]
        self.assertGreaterEqual(len(queries), 3)
        for query in queries:
            self.db.execute(query).fetchall()


class ProblemsTest(unittest.TestCase):
    def broken(self, **change):
        calls = copy.deepcopy(CALLS)
        calls[0].update(status="open", deadline="2027-01-31", deadline_quote="do 31 stycznia 2027 r.")
        calls[0].update(change)
        return build.problems(calls, DAY)

    def test_the_sample_is_clean(self):
        self.assertEqual(self.broken(), [])

    def test_wrong_records_are_named(self):
        for change in (
            {"deadline": "31.01.2027"},
            {"deadline": "2026-12-23"},
            {"deadline_quote": None},
            {"deadline_quote": "pytania: jan@urzad.pl"},
            {"url": "javascript:alert(1)"},
            {"id": CALLS[1]["id"]},
        ):
            with self.subTest(change):
                self.assertEqual(len(self.broken(**change)), 1)

    def test_a_failed_build_keeps_the_previous_base(self):
        with tempfile.TemporaryDirectory() as name:
            target = pathlib.Path(name) / "base.sqlite"
            target.write_text("previous")
            with self.assertRaises((ValueError, OSError)):
                build.build(pathlib.Path(name), target)
            self.assertEqual(target.read_text(), "previous")


if __name__ == "__main__":
    unittest.main()
