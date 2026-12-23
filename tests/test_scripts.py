"""python3 -m unittest discover tests"""
import pathlib
import sys
import unittest
import zipfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "plugins/seo-article-writer/skills/seo-article-writer/scripts"))
from check_article import check  # noqa: E402
from to_html import to_html  # noqa: E402

NOTES = """## [Energy Office](https://energy.example.org/heaters)
- Tank heaters last 10 to 15 years. A new one costs $1,200 to $2,500.
- Heating water is 18% of a home's energy use. Permits take 3 business days.
## [Costs [2026]](https://costs.example.org/a "Costs")
- Power is 16.5¢ or $.50. Cover lasts five years.
Owner's facts: call-out fee is USD 89 - 24 hour service, 20+ years in business, open 24/7
"""


def body(extra):
    filler = " ".join(["word"] * 700)
    return f"{extra}\n\n{filler}\n\n## One\n\n## Two\n\n## Three\n\n## Four\n\n## Questions\n\n### A?\n\n### B?\n\n### C?\n"


def problems(extra, **kw):
    return check("T", "D", body(extra), NOTES, **kw)[0]


class Figures(unittest.TestCase):
    def test_backed_figures_pass(self):
        for text in (
            "It lasts 10 to 15 years.", "It lasts 10–15 years.", "A 10-year life.", "It costs $1,200.", "It costs 1200 dollars.", "$1.2k is the low end.",
            "About 18 percent.", "About 18%.", "Our fee is $89.", "Between $1,200 and $2,500.", "Allow 3 days.", "See [this](https://energy.example.org/heaters/) for 18%.",
            "Over **15**\u00a0years.", "Fit it in 3 days, with 20 years behind us.", "Open 24 hours a day.", "Running costs are $0.50 or 16.5 cents.", "A 5-year cover and $89, 24-hour service.", "It takes 10 to\n15 years.",
        ):
            self.assertEqual(problems(text), [], text)

    def test_made_up_figures_fail(self):
        for text, figure in (
            ("It costs $499.", "$499"), ("It lasts 22 years.", "22 years"), ("Saves 30%.", "30%"), ("Saves 30 per cent.", "30 per cent"), ("Takes 6 weeks.", "6 weeks"),
            ("From $1,200 to $9,000.", "$1200 to $9000"), ("From £1,200.", "£1200"), ("A $12,000 job.", "$12000"), ("It costs $1.2 million.", "$1.2 million"), ("Lasts 10 to 25 years.", "10 to 25 years"),
            ("Over 8+ years.", "8 years"), ("Just $.99.", "$0.99"), ("About 5½ years.", "5.5 years"), ("It is _30_ years.", "30 years"), ("Costs 75¢.", "75 cents"), ("Costs 499$.", "499$"), ("Saves 30-percent.", "30-percent"),
        ):
            self.assertIn(f"\"{figure}\" is not in", " ".join(problems(text)), text)

    def test_the_unit_has_to_match(self):
        self.assertTrue(problems("It takes 18 hours."))  # 18 is in the notes, but as a percentage
        self.assertTrue(problems("It costs $15."))

    def test_title_and_description_are_checked_too(self):
        self.assertTrue(check("Save 40% today", "D", body(""), NOTES)[0])

    def test_words_and_plain_numbers_are_pointed_out(self):
        text = "About seventeen years, or two extra days, or ten thousand dollars, for 340 heaters. 9 out of 10 agree; 4.9 stars; 3x faster; half of them. Five years is backed."
        found, look, _ = check("T", "D", body(text), NOTES)
        self.assertEqual(found, [])
        look = " ".join(look)
        for part in ("17 years", "2 extra days", "10 thousand dollars", "340", "9 out of 10", "4.9", "3x", "half of"):
            self.assertIn(part, look)
        self.assertNotIn("5 years", look)


class LinksAndLayout(unittest.TestCase):
    def test_links(self):
        self.assertTrue(problems("[x](https://other.example.net/a)"))
        self.assertTrue(problems("See https://other.example.net/a."))
        self.assertTrue(problems("[us](https://www.shop.example.com/book)"))
        self.assertEqual(problems("[us](https://www.shop.example.com/book)", site="shop.example.com"), [])
        self.assertEqual(problems("[c](https://costs.example.org/a)"), [])
        for text in ("www.evil.example", "[x](www.evil.example)", "[us](tel:123)", "[c](/contact)", "https://[your-site]/x"):
            self.assertTrue(problems(text, site="shop.example.com"), text)
        self.assertTrue(problems("[x](https://shop.example.com.evil.example/a)", site="shop.example.com"))

    def test_layout(self):
        for text in ("# Big", "![p](https://energy.example.org/heaters)", "| a | b |", "<b>x</b>", "a | b\n--- | ---", "> quote", "---", "`x`", "```\nx\n```", "#### Deep"):
            self.assertTrue(problems(text), text)
        self.assertTrue(check("T", "D", body("").replace("?", ""), NOTES)[0])
        found = " ".join(check("", "", "short", NOTES)[0])
        for part in ("no title", "no description", "words", "sections", "questions"):
            self.assertIn(part, found)


class Html(unittest.TestCase):
    def test_html(self):
        out = to_html("Rain & <gutters>", "Call **today** or [read more](https://a.example/?b=1&c=2)\nfirst.\n\n## Steps\n1. Look\n- ladder\n- gloves\n2. Clean _well_\n\n[no](javascript:x) <img src=x onerror=y>")
        self.assertEqual(out, """<h1>Rain &amp; &lt;gutters&gt;</h1>
<p>Call <strong>today</strong> or <a href="https://a.example/?b=1&amp;c=2">read more</a> first.</p>
<h2>Steps</h2>
<ol>
<li>Look</li>
</ol>
<ul>
<li>ladder</li>
<li>gloves</li>
</ul>
<ol start="2">
<li>Clean <em>well</em></li>
</ol>
<p>[no](javascript:x) &lt;img src=x onerror=y&gt;</p>
""")


class Download(unittest.TestCase):
    def test_the_zip_holds_the_same_skill(self):
        root = pathlib.Path(__file__).resolve().parents[1]
        skills = root / "plugins/seo-article-writer/skills"
        files = {str(p.relative_to(skills)): p.read_bytes() for p in skills.rglob("*") if p.is_file() and "__pycache__" not in p.parts}
        with zipfile.ZipFile(root / "downloads/seo-article-writer.zip") as z:
            self.assertEqual({n: z.read(n) for n in z.namelist() if not n.endswith("/")}, files)


if __name__ == "__main__":
    unittest.main()
