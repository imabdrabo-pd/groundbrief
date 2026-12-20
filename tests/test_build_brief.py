"""Run with: python3 -m unittest discover tests"""
import base64
import contextlib
import copy
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
import zipfile
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "skills/research/scripts"))
import build_brief as bb  # noqa: E402

EXAMPLE = json.loads((ROOT / "examples/appointment-no-shows.json").read_text("utf-8"))
ARABIC = json.loads((ROOT / "examples/appointment-no-shows.ar.json").read_text("utf-8"))
PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")
VOID = {"meta", "img", "br", "hr", "input", "link"}


class Page(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.stack, self.ids, self.hrefs, self.problems = [], [], [], []
        self.headings, self.images = [], []
        self.feed(text)
        self.close()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.append(attrs["id"])
        if tag == "a":
            self.hrefs.append(attrs["href"])
        if tag == "img":
            self.images.append(attrs)
        if re.fullmatch(r"h[1-6]", tag):
            self.headings.append(int(tag[1]))
        if tag not in VOID:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if not self.stack or self.stack.pop() != tag:
            self.problems.append(tag)


class Base(unittest.TestCase):
    def setUp(self):
        self.brief = copy.deepcopy(EXAMPLE)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def errors(self):
        return bb.validate(self.brief, self.dir)[0]

    def render(self, public=False):
        self.assertEqual(self.errors(), [])
        return bb.Renderer(self.brief, self.dir, public).page()

    def find(self, kind):
        return next(b for s in self.brief["sections"].values() for b in s if b["type"] == kind)

    def assertError(self, text):
        self.assertTrue(any(text in e for e in self.errors()), self.errors())


class Scores(Base):
    def test_unknown_widens_the_range_instead_of_counting_as_absent(self):
        block = {"products": ["A", "B"], "features": [
            {"weight": 3, "scores": {"A": "full", "B": "none"}},
            {"weight": 2, "scores": {"A": "partial", "B": "full"}},
            {"weight": 1, "scores": {"A": "unknown", "B": "unknown"}}]}
        self.assertEqual(bb.compute_scores(block), {"A": (67, 83), "B": (33, 50)})


class Validation(Base):
    def test_example_is_clean(self):
        self.assertEqual(bb.validate(self.brief, self.dir), ([], []))

    def test_sourced_claim_needs_a_source(self):
        self.brief["sections"]["overview"][0].update(evidence="sourced", sources=[])
        self.assertError("cites nothing")

    def test_unknown_source(self):
        self.brief["summary"]["sources"] = ["nope"]
        self.assertError('unknown source "nope"')

    def test_missing_section(self):
        del self.brief["sections"]["business"]
        self.assertError('"business" is missing')

    def test_live_product_must_be_scored(self):
        del self.find("scorecard")["own"]
        self.assertError("list it in products")

    def test_planned_product_must_not_be_scored(self):
        self.brief["meta"]["product"]["status"] = "planned"
        self.assertError("own must be left out")

    def test_no_product_has_no_internal_swot(self):
        self.brief["meta"]["product"] = {"status": "none"}
        self.assertError("no internal side")

    def test_missing_score(self):
        del self.find("scorecard")["features"][0]["scores"]["Slotwise"]
        self.assertError('score for "Slotwise"')

    def test_every_section_needs_a_takeaway(self):
        del self.brief["takeaways"]["market"]
        self.assertError("takeaways.market is missing")

    def test_direct_competitors_need_screens(self):
        items = self.find("screens")["items"]
        items[:] = [i for i in items if i["competitor"] != "Slotwise"]
        self.assertError("No screens for Slotwise")

    def test_unsafe_source_url(self):
        self.brief["sources"][0]["url"] = "javascript:alert(1)"
        self.assertError("must start with http")

    def test_screens_need_alt_url_and_file(self):
        item = self.find("screens")["items"][1]
        del item["missing_reason"]
        item["src"] = "img/x.png"
        for text in ("alt is missing", "url is missing", "image not found"):
            self.assertError(text)

    def test_bad_input_gives_a_message_not_a_traceback(self):
        for content in ("{oops", "[]", '{"meta": [], "sections": {"overview": ["x"]}}'):
            path = self.dir / "b.json"
            path.write_text(content)
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                self.assertEqual(bb.main([str(path)]), 1)
            self.assertIn("Error:", err.getvalue())


    def test_wrong_types_are_errors_not_odd_pages(self):
        cases = [
            ("list", {"type": "list", "items": "ABC"}, "must be a list"),
            ("null claim", {"type": "list", "items": [None]}, "must be text"),
            ("no text", {"type": "list", "items": [{"evidence": "inferred"}]}, "must be text"),
            ("how", {"type": "activities", "items": [
                {"name": "n", "why": "w", "when": "x", "how": "ABC", "outcome": "o"}]}, "how must be a list"),
            ("pain", {"type": "workflow", "unsolved": "u", "steps": [
                {"who": "w", "action": "a", "pain": {"text": "x"}}]}, "pain must be plain text"),
            ("row", {"type": "table", "caption": "c", "columns": ["a"], "rows": ["x"]}, "must be a list"),
            ("blank", {"type": "text", "body": "  "}, "missing body"),
        ]
        for name, block, text in cases:
            with self.subTest(name):
                self.brief = copy.deepcopy(EXAMPLE)
                self.brief["sections"]["market"].append(block)
                self.assertError(text)
        self.brief = copy.deepcopy(EXAMPLE)
        self.brief["summary"]["points"] = "ABC"
        self.assertError("summary.points must be a list")

    def test_planned_product_is_not_in_the_scorecard(self):
        self.brief["meta"]["product"]["status"] = "planned"
        del self.find("scorecard")["own"]
        self.assertError("has not shipped yet")

    def test_arabic_names_print_where_the_default_encoding_lacks_them(self):
        path = self.dir / "b.json"
        text = json.dumps(ARABIC, ensure_ascii=False).replace("Slotwise", "\u0645\u0648\u0639\u062f")
        path.write_text(text, "utf-8")
        run = subprocess.run([sys.executable, "-B", bb.__file__, str(path)], capture_output=True,
                             env={**os.environ, "PYTHONIOENCODING": "cp1252"})
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertTrue(path.with_suffix(".html").is_file())


class Public(Base):
    def test_private_sources_and_takeaways_are_left_out(self):
        self.brief["sources"].insert(0, {"id": "private", "title": "PRIVATE BOARD DECK"})
        for block in self.brief["sections"]["market"]:
            block["internal"] = True
        self.brief["sections"]["market"][0].update(evidence="sourced", sources=["private"])
        self.brief["takeaways"]["market"] = "We earn SECRET from this segment."
        self.assertIn("SECRET", self.render())
        out = self.render(public=True)
        for text in ("SECRET", "PRIVATE BOARD DECK"):
            self.assertNotIn(text, out)
        self.assertIn(bb.LABELS["section_removed"], out)
        page = Page(out)
        for href in page.hrefs:
            if href.startswith("#"):
                self.assertIn(href[1:], page.ids)

    def test_public_build_has_its_own_name_and_language_link(self):
        path = self.dir / "b.json"
        path.write_text(json.dumps(self.brief))
        err = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            self.assertEqual(bb.main([str(path)]), 0)
            internal = (self.dir / "b.html").read_text("utf-8")
            self.assertEqual(bb.main([str(path), "--public"]), 0)
        self.assertEqual((self.dir / "b.html").read_text("utf-8"), internal)
        self.assertIn('href="appointment-no-shows.ar.public.html"', (self.dir / "b.public.html").read_text("utf-8"))
        self.assertIn("with --public too", err.getvalue())


class Languages(Base):
    def test_language_must_be_chosen(self):
        del self.brief["meta"]["lang"]
        self.assertError('meta.lang must be "en" or "ar"')

    def test_text_must_match_the_language(self):
        self.brief["meta"].update(lang="ar", alternate=None)
        self.assertError("written in another language")

    def test_direction_cannot_contradict_the_language(self):
        self.brief["meta"]["dir"] = "rtl"
        self.assertError("direction follows meta.lang")

    def test_every_fixed_word_is_translated(self):
        self.assertEqual(set(bb.LABELS), set(bb.LABELS_AR))
        self.assertEqual(set(bb.SECTION_TITLES), set(bb.SECTION_TITLES_AR))

    def test_both_samples_agree(self):
        self.assertEqual(bb.validate(ARABIC, self.dir), ([], []))

        def facts(brief):
            card = next(b for b in brief["sections"]["competitors"] if b["type"] == "scorecard")
            page = bb.Renderer(brief, self.dir)
            page.page()
            return bb.compute_scores(card), page.counts, [s["id"] for s in brief["sources"]]
        self.assertEqual(facts(ARABIC), facts(EXAMPLE))


class Rendering(Base):
    def test_structure(self):
        page = Page(self.render())
        self.assertEqual((page.problems, page.stack), ([], []))
        self.assertEqual(len(page.ids), len(set(page.ids)), "duplicate ids")
        for href in page.hrefs:
            if href.startswith("#"):
                self.assertIn(href[1:], page.ids)
        self.assertEqual(page.headings.count(1), 1)

    def test_role_changes_order_but_drops_nothing(self):
        def order():
            return re.findall(r'<section class="sec" id="(\w+)"', self.render())
        designer = order()
        self.brief["meta"]["role"] = "pm"
        pm = order()
        self.assertEqual(designer, bb.ORDER["designer"])
        self.assertEqual(pm, bb.ORDER["pm"])
        self.assertEqual(set(designer), set(pm))
        self.assertEqual(set(pm), set(bb.SECTION_TITLES))

    def test_text_is_escaped(self):
        self.brief["summary"]["headline"] = '<script>alert(1)</script> [x](javascript:alert(1)) **ok**'
        out = self.render()
        self.assertNotIn("<script>alert", out)
        self.assertNotIn('href="javascript', out)
        self.assertIn("<strong>ok</strong>", out)

    def test_links_may_contain_brackets(self):
        self.assertEqual(bb.inline("([x](https://a.b/c_(d)))"), '(<a href="https://a.b/c_(d)">x</a>)')
        self.assertEqual(bb.inline("[x](https://a.b/c)."), '<a href="https://a.b/c">x</a>.')

    def test_detail_is_folded_but_present(self):
        out = self.render()
        self.assertIn("<summary>More detail: A typical day at the front desk</summary>", out)
        self.assertIn("They call each unconfirmed patient", out)

    def add_screen(self):
        (self.dir / "a.png").write_bytes(PNG)
        item = self.find("screens")["items"][0]
        del item["missing_reason"]
        item.update(src="a.png", alt="A form")

    def test_screenshots_are_embedded(self):
        self.add_screen()
        out = self.render()
        self.assertIn("data:image/png;base64", out)
        self.assertTrue(all("alt" in i for i in Page(out).images))

    def test_public_build_leaves_out_screens_and_internal_blocks(self):
        self.add_screen()
        self.brief["sections"]["market"].append({"type": "text", "body": "SECRET revenue", "internal": True})
        self.assertIn("SECRET", self.render())
        out = self.render(public=True)
        self.assertNotIn("SECRET", out)
        self.assertNotIn("data:image", out)

    def test_arabic_page_is_rtl_and_links_back(self):
        out = self.render()
        self.assertIn('<html lang="en" dir="ltr">', out)
        self.assertIn('href="appointment-no-shows.ar.html" lang="ar"', out)
        self.brief = copy.deepcopy(ARABIC)
        out = self.render()
        self.assertIn('<html lang="ar" dir="rtl">', out)
        self.assertIn('href="appointment-no-shows.html" lang="en"', out)
        for text in (*bb.SECTION_TITLES_AR.values(), bb.LABELS_AR["contents"]):
            self.assertIn(text, out)
        out = out[out.index("<body>"):out.index("<script>")]
        for text in (*bb.SECTION_TITLES.values(), "Contents", "Sourced", "Where it breaks"):
            self.assertNotIn(text, out)


class Contrast(unittest.TestCase):
    """The colour pairs the page relies on."""

    def ratio(self, a, b):
        def lum(name):
            h = self.vars[name]
            v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
            v = [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in v]
            return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]
        hi, lo = sorted((lum(a), lum(b)), reverse=True)
        return (hi + .05) / (lo + .05)

    def test_pairs(self):
        css = (ROOT / "skills/research/assets/brief.css").read_text("utf-8")
        self.vars = dict(re.findall(r"--([\w-]+): (#[0-9a-f]{6});", css))
        for surface in ("page", "card", "panel", "panel-strong", "lime-soft"):
            for text in ("muted", "body", "strong", "ink"):
                self.assertGreaterEqual(self.ratio(text, surface), 4.5, (text, surface))
            self.assertGreaterEqual(self.ratio("edge", surface), 3, ("edge", surface))
        self.assertGreaterEqual(self.ratio("lime", "ink"), 4.5)


class Download(unittest.TestCase):
    def test_zip_is_up_to_date_and_has_its_own_name(self):
        sys.path.insert(0, str(ROOT / "tools"))
        import pack
        with zipfile.ZipFile(pack.TARGET) as archive:
            packed = {name: archive.read(name) for name in archive.namelist()}
        self.assertEqual(packed, pack.contents(), "run: python3 tools/pack.py")
        self.assertIn(b"\nname: groundbrief\n", packed["groundbrief/SKILL.md"])


class Credit(unittest.TestCase):
    def test_both_languages_credit_the_maker_with_a_link(self):
        root = Path(__file__).resolve().parent.parent / "examples"
        for name, maker in (("appointment-no-shows.html", "Mahmoud Abdrabo"), ("appointment-no-shows.ar.html", "محمود عبد ربه")):
            page = (root / name).read_text(encoding="utf-8")
            self.assertIn(f'<a href="https://imabdrabo.com">{maker}</a>', page)


class Tabs(unittest.TestCase):
    page = (Path(__file__).resolve().parent.parent / "examples/appointment-no-shows.html").read_text(encoding="utf-8")

    def test_every_tab_has_a_section(self):
        nav = self.page.split('<nav class="toc"')[1].split("</nav>")[0]
        ids = re.findall(r'href="#([\w-]+)"', nav)
        self.assertEqual(len(ids), 11)
        self.assertEqual(ids[0], "summary")
        for i in ids:
            self.assertIn(f' id="{i}"', self.page)

    def test_nothing_is_hidden_without_the_script(self):
        body = self.page.split("<main")[1].split("</main>")[0].split('<nav class="pager"')[0]
        self.assertNotRegex(body, r"<[^>]*\shidden[\s>=]")


if __name__ == "__main__":
    unittest.main()
