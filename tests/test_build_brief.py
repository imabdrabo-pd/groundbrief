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

    def test_two_direct_competitors_need_screens(self):
        items = self.find("screens")["items"]
        self.assertEqual({i["competitor"] for i in items}, {"Slotwise", "Dentaflow"})
        items[:] = [i for i in items if i["competitor"] != "Slotwise"]
        self.assertError("Show screens for the 2 strongest")
        items.append({**items[0], "competitor": "TableTurn", "kind": "indirect"})
        self.assertError("Show screens for the 2 strongest")

    def test_a_market_with_one_competitor_needs_one_set_of_screens(self):
        mechanics, screens = self.find("mechanics"), self.find("screens")
        mechanics["items"] = mechanics["items"][:1]
        screens["items"] = screens["items"][:1]
        self.assertEqual(self.errors(), [])

    def test_more_than_the_set_amount_is_warned_about(self):
        mechanics, screens = self.find("mechanics")["items"], self.find("screens")["items"]
        mechanics += [{**mechanics[0], "name": "Extra"}, {**mechanics[3], "name": "Other"}]
        (self.dir / "x.png").write_bytes(PNG)
        for screen in screens:
            screen.pop("missing_reason", None)
            screen.update(src="x.png", alt="A list of patients.", url="https://example.com/help")
        screens += [screens[0]] * 3 + [{**screens[0], "competitor": "Clinic One"}]
        errors, warnings = bb.validate(self.brief, self.dir)
        self.assertEqual(errors, [])
        for text in ("4 direct competitors instead of 3", "2 indirect competitors instead of 1",
                     "3 products have screens", "Slotwise has 4 screens"):
            self.assertTrue(any(text in w for w in warnings), (text, warnings))

    def test_the_schema_examples_of_screens_are_accepted(self):
        text = (ROOT / "skills/research/references/schema.md").read_text("utf-8")
        screens = [json.loads(b) for b in re.findall(r"```json\n(\{.*?\})\n```", text, re.S) if '"competitor"' in b and '"job"' in b]
        self.assertEqual([("src" in s, "missing_reason" in s) for s in screens], [(True, False), (False, True)])
        for screen in screens:
            self.assertEqual([k for k in bb.ITEM_REQUIRED["screens"] if not screen.get(k)], [])

    def test_unsafe_source_url(self):
        self.brief["sources"][0]["url"] = "javascript:alert(1)"
        self.assertError("must start with http")

    def test_next_product_can_show_screens_for_one_that_has_none(self):
        items = self.find("screens")["items"]
        (self.dir / "x.png").write_bytes(PNG)
        picture = {"src": "x.png", "alt": "A list of patients.", "url": "https://example.com/help", "article": "Help"}
        shown = {k: v for k, v in items[0].items() if k != "missing_reason"}
        listed = list(dict.fromkeys(i["competitor"] for i in items))
        spare = next(m["name"] for m in self.find("mechanics")["items"]
                     if m["kind"] == "direct" and m["name"] not in listed)
        gap = next(i for i in items if i["competitor"] == listed[1])
        self.find("screens")["items"] = [{**shown, **picture}, gap, {**shown, **picture, "competitor": spare}]
        errors, warnings = bb.validate(self.brief, self.dir)
        self.assertEqual(errors, [])
        self.assertFalse([w for w in warnings if "products have screens" in w], warnings)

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

    def test_a_brief_with_no_evidence_marks_is_warned_about(self):
        def strip(node):
            if isinstance(node, dict):
                node.pop("evidence", None)
                node = list(node.values())
            for value in node if isinstance(node, list) else []:
                strip(value)
        strip(self.brief["sections"])
        strip(self.brief["takeaways"])
        errors, warnings = bb.validate(self.brief, self.dir)
        self.assertEqual(errors, [])
        self.assertTrue(any("evidence mark" in w for w in warnings), warnings)

    def test_a_product_is_scored_once(self):
        self.find("scorecard")["products"].append("Slotwise")
        self.assertError("Slotwise is in products more than once")

    def test_wrong_structure_says_where(self):
        cases = [
            (lambda b: b["sections"]["market"].append("x"), "market[3] must be an object"),
            (lambda b: b["sections"].update(users={}), "sections.users must be a list"),
            (lambda b: b.update(sources={"s1": 1}), "sources must be a list"),
            (lambda b: b["sources"].append("s9"), "sources[5] must be an object"),
            (lambda b: b["meta"].update(product="Acme"), "meta.product must be an object"),
            (lambda b: b["summary"].update(sources="s1"), "summary.sources must be a list"),
            (lambda b: self.find("map").update(x="Manual"), ".x must be an object"),
            (lambda b: self.find("scorecard")["products"].append(5), "products[4] must be a product name"),
            (lambda b: self.find("scorecard")["features"][0].update(scores=["full"]), "features[0].scores must be"),
        ]
        for change, text in cases:
            with self.subTest(text):
                self.brief = copy.deepcopy(EXAMPLE)
                change(self.brief)
                self.assertError(text)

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

    def test_own_score_never_reaches_the_shareable_page(self):
        for name, brief in (("en", EXAMPLE), ("ar", ARABIC)):
            with self.subTest(name):
                self.brief = copy.deepcopy(brief)
                before = copy.deepcopy(self.brief)
                block = self.find("scorecard")
                self.assertFalse(block.get("internal"))
                inside, out = self.render(), self.render(public=True)
                self.assertEqual(self.brief, before, "the brief itself must not change")
                for text in ('<span class="bar-name">Brightbook', '<th scope="col" role="columnheader">Brightbook</th>',
                             'data-label="Brightbook"',
                             "chip-own\">", "<b>18%</b>", "<strong>18%</strong>", "width:18%"):
                    self.assertIn(text, inside)
                    self.assertNotIn(text, out)
                for rival, score in (("Slotwise", 59), ("Dentaflow", 43), ("Clinic One", 27)):
                    self.assertIn(f'<span class="bar-name">{rival}', out)
                    self.assertIn(f"<strong>{score}%</strong>", out)
                matrix = out.split('class="matrix">')[1].split("</table>")[0]
                self.assertEqual(matrix.count('<span class="sc '), 3 * len(block["features"]))
                page = Page(out)
                self.assertEqual((page.problems, page.stack), ([], []))

    def test_only_the_full_version_says_to_keep_it_in_the_team(self):
        for name, brief, labels in (("en", EXAMPLE, bb.LABELS), ("ar", ARABIC, bb.LABELS_AR)):
            with self.subTest(name):
                self.brief = copy.deepcopy(brief)
                note = bb.esc(labels["team_only_note"])
                self.assertIn(note, self.render())
                self.assertNotIn(note, self.render(public=True))

    def test_no_reminder_when_the_brief_judges_no_product(self):
        self.brief["meta"]["product"] = {"status": "none"}
        card, swot = self.find("scorecard"), self.find("swot")
        own = card.pop("own")
        card["products"].remove(own)
        for feature in card["features"]:
            del feature["scores"][own]
        del swot["strengths"], swot["weaknesses"]
        self.assertNotIn(bb.esc(bb.LABELS["team_only_note"]), self.render())

    def test_scorecard_with_only_the_own_product_is_left_out(self):
        block = self.find("scorecard")
        block["products"] = [block["own"]]
        for feature in block["features"]:
            feature["scores"] = {block["own"]: feature["scores"][block["own"]]}
        self.assertIn("b-scorecard", self.render().split("<body>")[1])
        self.assertNotIn("b-scorecard", self.render(public=True).split("<body>")[1])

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

    def test_every_section_must_match_the_language(self):
        for brief, other in ((ARABIC, EXAMPLE), (EXAMPLE, ARABIC)):
            for key in bb.SECTION_TITLES:
                for part in ("sections", "takeaways"):
                    with self.subTest(brief["meta"]["lang"], key=key, part=part):
                        self.brief = copy.deepcopy(brief)
                        self.brief[part][key] = copy.deepcopy(other[part][key])
                        self.assertError(f"{part}.{key} is written in another language")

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

    def test_folded_titles_show_words_not_symbols(self):
        block = self.brief["sections"]["market"][-1]
        block.update(title="**Bold** & `code`", detail=True)
        self.assertIn("Bold &amp; code</summary>", self.render())

    def test_table_cells_name_their_column_on_a_phone(self):
        table = self.find("table")
        out = self.render().split('class="stacked">')[1].split("</table>")[0]
        for column in table["columns"][1:]:
            self.assertEqual(out.count(f'data-label="{bb.plain(column)}"'), len(table["rows"]))
        self.assertEqual(out.count('role="row"'), len(table["rows"]) + 1)

    def test_feature_table_names_each_product_when_it_stacks(self):
        card = self.find("scorecard")
        out = self.render().split('class="matrix">')[1].split("</table>")[0]
        for name in card["products"]:
            self.assertEqual(out.count(f'data-label="{bb.plain(name)}"'), len(card["features"]) + 1)
        groups = len({f.get("category") for f in card["features"]})
        self.assertEqual(out.count('role="row"'), len(card["features"]) + groups + 2)
        self.assertEqual(out.count('role="rowheader"'), len(card["features"]) + groups + 1)

    def test_feature_table_is_never_folded(self):
        page = self.render()
        before = page[page.index('class="block b-scorecard"'):page.index('class="matrix"')]
        self.assertNotIn("<details", before)

    def test_text_outside_the_blocks_sits_in_a_card(self):
        page = self.render()
        self.assertEqual(page.count('<div class="lead"><h2 '), page.count('<section class="sec'))

    def test_source_numbers_stay_with_their_mark(self):
        page = self.render()
        self.assertRegex(page, r'<span class="marks"><span class="ev ev-sourced">[^<]+</span> <span class="cites">')

    def test_title_on_a_table_is_reported(self):
        self.assertFalse([w for w in bb.validate(self.brief, self.dir)[1] if "does not show its title" in w])
        self.find("table")["title"] = "Lost title"
        self.assertTrue([w for w in bb.validate(self.brief, self.dir)[1] if "Put the words in caption" in w])
        self.assertNotIn("Lost title", self.render())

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

    def test_skills_sh_lists_only_the_copy_called_groundbrief(self):
        sys.path.insert(0, str(ROOT / "tools"))
        import pack
        copied = {path.relative_to(pack.SKILLS_SH).as_posix(): path.read_bytes()
                  for path in pack.SKILLS_SH.rglob("*")
                  if path.is_file() and "__pycache__" not in path.parts and path.name != ".DS_Store"}
        self.assertEqual(copied, pack.contents(), "run: python3 tools/pack.py")
        self.assertNotIn(b"internal: true", copied["groundbrief/SKILL.md"])
        plugin = (ROOT / "skills/research/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("\nname: research\n", plugin)
        self.assertIn("\nmetadata:\n  internal: true\n", plugin)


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
