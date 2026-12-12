"""Tests for catalog.py: CATALOG.md is generated from catalog.json alone, and the check fails when it is out of date.
Plain Python, no Blender.

  python3 -m unittest discover -s tools/pipes/tests -p 'test_*.py'
"""
import contextlib, copy, io, json, os, re, sys, tempfile, unittest

PIPES = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PIPES)
import catalog  # noqa: E402


def quiet(fn, *a, **k):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = fn(*a, **k)
    return rc, buf.getvalue()


class Fixture(unittest.TestCase):
    """a temp copy of catalog.json and its freshly generated CATALOG.md, so a test can break either one"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cat = catalog.load()
        self.json_path = os.path.join(self.tmp.name, "catalog.json")
        self.md_path = os.path.join(self.tmp.name, "CATALOG.md")
        self.write_json(self.cat)
        quiet(catalog.main, ["--md", self.md_path], catalog_path=self.json_path)

    def tearDown(self):
        self.tmp.cleanup()

    def write_json(self, cat):
        with open(self.json_path, "w") as f:
            f.write(json.dumps(cat, indent=1) + "\n")

    def run_main(self, args):
        return quiet(catalog.main, args, catalog_path=self.json_path, md_path=self.md_path)


class CommittedFile(unittest.TestCase):
    def test_committed_catalog_md_is_up_to_date(self):
        diff = catalog.md_diff(catalog.load())
        self.assertEqual(diff, [], "CATALOG.md is out of date: run python3 tools/pipes/catalog.py --md\n" + "\n".join(diff[:30]))

    def test_committed_catalog_is_valid(self):
        self.assertEqual(catalog.validate(catalog.load()), [])


class Render(unittest.TestCase):
    def setUp(self):
        self.cat = catalog.load()
        self.md = catalog.render_md(self.cat)

    def test_deterministic_and_ends_with_one_newline(self):
        self.assertEqual(self.md, catalog.render_md(copy.deepcopy(self.cat)))
        self.assertTrue(self.md.endswith("\n") and not self.md.endswith("\n\n"))

    def test_marked_as_generated(self):
        self.assertTrue(self.md.startswith(catalog.GENERATED))

    def test_every_category_item_owner_and_gate_is_in_the_file(self):
        for c in self.cat["categories"]:
            self.assertEqual(self.md.count(f"### {c['name']} (`{c['id']}`)"), 1, c["id"])
            for items in c["items"].values():
                for i in items:
                    self.assertIn(" ".join(i.split()), self.md, c["id"])
            for p in c["passing"]:
                self.assertIn(p, self.md)
            if c.get("note"):
                self.assertIn(" ".join(c["note"].split()), self.md)
        for k, o in self.cat["owners"].items():
            self.assertIn(f"`{k}`", self.md)
            if o.get("branch"):
                self.assertIn(o["branch"], self.md)
        for g in self.cat["gates_all"]:
            self.assertIn(g, self.md)

    def test_summary_has_one_row_per_category_in_priority_order(self):
        rows = re.findall(r"^\| (\d) \| .*\(`(\w+)`\) \|", self.md, re.M)
        self.assertEqual(sorted(i for _, i in rows), sorted(c["id"] for c in self.cat["categories"]))
        pri = [int(p) for p, _ in rows]
        self.assertEqual(pri, sorted(pri))

    def test_sections_follow_groups(self):
        heads = re.findall(r"^## (.+)$", self.md, re.M)
        used = [g for g in self.cat["groups"] if any(c["group"] == g for c in self.cat["categories"])]
        self.assertEqual(heads[-len(used):], used)

    def test_era_rows_follow_era_order(self):
        order = [e["id"] + " " + e["name"] for e in self.cat["eras"]]
        for block in self.md.split("\n### ")[1:]:
            eras = [r for r in re.findall(r"^\| ([^|]+?) \| ", block, re.M) if r != "Era"]
            self.assertEqual(eras, sorted(eras, key=order.index), block.splitlines()[0])

    def test_gaps_list_only_no_pipeline_categories(self):
        gaps = self.md.split("## Gaps: categories with no pipeline")[1].split("\n## ")[0]
        names = re.findall(r"^- \*\*(.+?)\*\*", gaps, re.M)
        self.assertEqual(names, [c["name"] for c in self.cat["categories"] if c["status"] == "no_pipeline"])

    def test_pipes_and_newlines_cannot_break_a_table(self):
        cat = copy.deepcopy(self.cat)
        c = cat["categories"][0]
        c["items"]["I"] = ["a | b", "two\nlines"]
        c["passing"] = ["x|y"]
        md = catalog.render_md(cat)
        self.assertIn("a \\| b, two lines", md)
        self.assertIn("x\\|y", md)
        for line in md.splitlines():
            if line.startswith("| "):
                self.assertTrue(line.endswith(" |"), line)

    def test_empty_era_gets_no_row(self):
        cat = copy.deepcopy(self.cat)
        cat["categories"][0]["items"]["B"] = []
        md = catalog.render_md(cat)
        block = md.split(f"(`{cat['categories'][0]['id']}`)\n\nOwner")[1].split("\n### ")[0]
        self.assertNotIn("| B Beyond", block)

    def test_rules_take_the_shared_gates(self):
        line = [l for l in self.md.splitlines() if "passes every shared gate" in l][0]
        self.assertIn("; ".join(self.cat["gates_all"]), line)
        self.assertNotIn("{gates_all}", self.md)


class Check(Fixture):
    def test_fresh_file_passes(self):
        rc, out = self.run_main(["--check-md"])
        self.assertEqual(rc, 0, out)
        rc, out = self.run_main([])
        self.assertEqual(rc, 0, out)

    def test_hand_edit_to_md_fails(self):
        with open(self.md_path, "a") as f:
            f.write("a line typed by hand\n")
        rc, out = self.run_main(["--check-md"])
        self.assertEqual(rc, 1)
        self.assertIn("out of date", out)
        self.assertIn("a line typed by hand", out)

    def test_json_edit_without_regenerating_fails_in_plain_run_too(self):
        cat = copy.deepcopy(self.cat)
        cat["categories"][0]["items"]["I"].append("one more thing")
        self.write_json(cat)
        rc, out = self.run_main([])
        self.assertEqual(rc, 1)
        self.assertIn("CATALOG.md is out of date", out)
        rc, out = self.run_main(["--md"])
        self.assertEqual(rc, 0, out)
        rc, out = self.run_main(["--check-md"])
        self.assertEqual(rc, 0, out)
        with open(self.md_path) as f:
            self.assertIn("one more thing", f.read())

    def test_missing_md_fails(self):
        os.remove(self.md_path)
        rc, _ = self.run_main(["--check-md"])
        self.assertEqual(rc, 1)

    def test_filters_do_not_run_the_md_check(self):
        with open(self.md_path, "a") as f:
            f.write("stale\n")
        rc, _ = self.run_main(["--era", "I"])
        self.assertEqual(rc, 0)


class Write(Fixture):
    def test_md_refuses_an_invalid_catalog(self):
        with open(self.md_path) as f:
            before = f.read()
        cat = copy.deepcopy(self.cat)
        cat["categories"][0]["status"] = "maybe"
        self.write_json(cat)
        rc, out = self.run_main(["--md"])
        self.assertEqual(rc, 1)
        self.assertIn("not written", out)
        with open(self.md_path) as f:
            self.assertEqual(f.read(), before)

    def test_md_to_another_path(self):
        other = os.path.join(self.tmp.name, "OUT.md")
        rc, _ = self.run_main(["--md", other])
        self.assertEqual(rc, 0)
        with open(other) as f, open(self.md_path) as g:
            self.assertEqual(f.read(), g.read())

    def test_unknown_group_is_an_error(self):
        cat = copy.deepcopy(self.cat)
        cat["categories"][0]["group"] = "Nowhere"
        self.assertTrue(any("not in groups" in e for e in catalog.validate(cat)))


if __name__ == "__main__":
    unittest.main()
