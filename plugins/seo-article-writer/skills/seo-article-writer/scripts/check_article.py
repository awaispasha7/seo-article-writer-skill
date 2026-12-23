#!/usr/bin/env python3
"""Check an article's figures, links and layout against the research and the owner's facts.

    python3 check_article.py article.md --research research.md --facts facts.md --site https://example.com

Prints what is wrong and exits 1, or exits 0 when nothing is. Needs Python 3.8+ and nothing else; uses no network.

What it can't do: it knows whether a figure appears in the notes, not whether the article uses it correctly. It reads
English units and number words only.
"""
import argparse
import html
import re
import sys
from urllib.parse import urlsplit

LIMITS = {"title": 90, "description": 160, "min_words": 700, "min_sections": 5, "min_questions": 3}

LINK = re.compile(r"(?<!!)\[((?:[^\[\]]|\[[^\[\]]*\])*)\]\((https?://(?:[^\s()]|\([^\s()]*\))+)(?:\s+\"[^\"]*\")?\)")
URL = re.compile(r"(?:https?://|\bwww\.)[^\s<>\"']+", re.I)

N = r"(\d+(?:\.\d+)?)"
MULT = r"(?:\s?(k|thousand|m|mn|million|bn|billion)(?![a-z]))?"
JOIN = r"\s?(?:-|to|or|and)\s?"
SIGN = r"(us\$|ca\$|c\$|au\$|a\$|\$|£|€|¥|₹|usd\s?|cad\s?|aud\s?|gbp\s?|eur\s?)"
CURRENCY = {"us$": "usd", "$": "usd", "dollar": "usd", "buck": "usd", "ca$": "cad", "c$": "cad", "au$": "aud", "a$": "aud", "£": "gbp", "€": "eur", "euro": "eur"}
TIME = r"(seconds?|secs?|minutes?|mins?|hours?|hrs?|days?|nights?|weeks?|months?|years?|yrs?|decades?)"
TIME_NAME = {"sec": "second", "min": "minute", "hr": "hour", "yr": "year"}
PERCENT = r"(?:%|percent(?:age points?)?\b|per cent\b)"

MONEY_BEFORE = re.compile(SIGN + r"\s?" + N + MULT + r"(?:(?:\s?(?:-|to)\s?" + SIGN + r"?|\s?(?:and|or)\s?" + SIGN + r")\s?" + N + r"(?!\d|\.\d|\s?%|[\s-]?(?:(?:business|working|calendar)\s)?" + TIME.replace("(", "(?:", 1) + r"\b)" + MULT + r")?")
MONEY_AFTER = re.compile(r"(?<![\d.])" + N + MULT + r"(?:" + JOIN + N + MULT + r")?[\s-]?((?:dollars?|bucks?|euros?|usd|cad|aud|gbp|eur|cents?)\b|[$£€¥₹](?!\s?\d))")
PERCENTS = re.compile(r"(?<![\d.])" + N + r"\s?%?(?:" + JOIN + N + r")?[\s-]?" + PERCENT)
TIMES = re.compile(r"(?<![\d.])" + N + r"(?:" + JOIN + N + r")?[\s-]?(?:(?:business|working|calendar|full|more|extra)\s)?" + TIME + r"\b")
BARE = re.compile(r"(?<![\w.])\d+(?:\.\d+)?(?!\w)")

RATIO = re.compile(r"(?<![\w.])\d+(?:\.\d+)?(?:x\b|[\s-]?(?:times|fold|stars?)\b|\s(?:out of|in)\s\d+\b)")
PARTS = re.compile(r"\b(?:half (?:of|an?)|(?:a|\d)[\s-](?:third|quarter|fifth)s?|twice|doubled?|doubles|tripled?|triples)\b")

ONES = dict(zip("one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split(), range(1, 20)))
TENS = dict(zip("twenty thirty forty fifty sixty seventy eighty ninety".split(), range(20, 100, 10)))
FRACTION = {"½": ".5", "¼": ".25", "¾": ".75"}


def tidy(text):
    """Lower case, one kind of dash and space, no emphasis marks, no web addresses, and figures spelled one way."""
    text = LINK.sub(lambda m: m.group(1), text)
    text = html.unescape(URL.sub(" ", text)).lower().replace("*", "")
    text = re.sub(r"(?<!\w)_+|_+(?!\w)", "", text)
    text = re.sub(r"[\u2010-\u2015\u2212]", "-", text)
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", text)
    text = re.sub(r"(\d*)\s?([½¼¾])", lambda m: (m.group(1) or "0") + FRACTION[m.group(2)], text)
    text = re.sub(r"(?<![\d.\w])\.(?=\d)", "0.", text)  # "$.99"
    text = re.sub(r"(\d)\s?¢", r"\1 cents", text)
    text = re.sub(r"\b24/7\b", "24 hours 7 days", text)
    return re.sub(r"(\d)(?:\s?\+|[\s-]plus\b|\sor (?:more|so|less)\b)", r"\1", text)  # "20+ years"


def digits(text):
    """Number words as digits: "twenty-five" is 25, "ten thousand" is 10 thousand."""
    text = re.sub(r"\ba couple of\b", "2", text)
    text = re.sub(r"\ba (?=(?:hundred|thousand|million)\b)", "1 ", text)
    tens, ones = "|".join(TENS), "|".join(ONES)
    text = re.sub(rf"\b({tens})(?:[\s-]({ones}))?\b", lambda m: str(TENS[m.group(1)] + ONES.get(m.group(2), 0)), text)
    text = re.sub(rf"\b({ones})\b", lambda m: str(ONES[m.group(1)]), text)
    return re.sub(r"\b(\d+) hundred(?: and (\d+))?\b", lambda m: str(int(m.group(1)) * 100 + int(m.group(2) or 0)), text)


def times(number, mult):
    value = float(number)
    if mult:
        value *= 1e3 if mult in ("k", "thousand") else 1e9 if mult.startswith("b") else 1e6
    return round(value, 6)


def figures(line):
    """Every price, percentage and time span in a line: [(text, {(kind, value), ...})], and the line without them."""
    found = []

    def money(first, m1, second, m2, unit):
        unit = unit.strip()
        cents = unit.startswith("cent")
        unit = "usd" if cents else CURRENCY.get(unit.rstrip("s") if unit.isalpha() else unit, unit)
        if second and m2 and not m1:
            m1 = m2  # "$1 to 2 million" means one million to two million
        return {(unit, round(times(n, m) / (100 if cents else 1), 6)) for n, m in ((first, m1), (second, m2)) if n}

    def take(pattern, read):
        nonlocal line

        def keep(m):
            found.append((m.group(0).strip(), read(m)))
            return " ; "

        line = pattern.sub(keep, line)

    take(MONEY_BEFORE, lambda m: money(m.group(2), m.group(3), m.group(6), m.group(7), m.group(1)))
    take(MONEY_AFTER, lambda m: money(m.group(1), m.group(2), m.group(3), m.group(4), m.group(5)))
    take(PERCENTS, lambda m: {("%", float(n)) for n in m.groups() if n})

    def span(m):
        unit = m.group(3).rstrip("s")
        unit = TIME_NAME.get(unit, unit)
        return {(unit, float(n)) for n in m.groups()[:2] if n}

    take(TIMES, span)
    return found, line


def page(url):
    """One spelling of a page's address, so a trailing slash, "www." or #part doesn't matter."""
    try:
        u = urlsplit(url if "://" in url else "https://" + url)
        host = (u.hostname or "").lower()
    except ValueError:
        return ("", url, "")
    return (host[4:] if host.startswith("www.") else host, u.path.rstrip("/"), u.query)


def blocks(text, first=1):
    """[(line number, text)]: a wrapped paragraph or list item is one block, so a figure split over two lines is seen whole."""
    out, start, held = [], first, []
    for i, l in enumerate(text.split("\n") + [""], first):
        if held and (not l.strip() or re.match(r"\s*(?:#|[-*+]\s|\d+[.)]\s|\|)", l) or held[-1].lstrip().startswith("#")):
            out.append((start, " ".join(held)))
            held = []
        if l.strip():
            if not held:
                start = i
            held.append(l)
    return out


def read(path):
    try:
        with open(path, encoding="utf-8-sig") as f:
            return f.read().replace("\r\n", "\n")
    except (OSError, UnicodeDecodeError) as e:
        sys.exit(f"Can't read {path}: {e}")


def read_article(path):
    """(title, description, body, the body's first line number)."""
    text = read(path)
    m = re.match(r"\s*---\n(.*?)\n---[ \t]*\n", text, re.S)
    if not m:
        return "", "", text, 1
    head = dict(re.findall(r"^(title|description):[ \t]*(.*?)[ \t]*$", m.group(1), re.M | re.I))
    clean = {k.lower(): re.sub(r"^(['\"])(.*)\1$|^[>|][+-]?$", r"\2", v) for k, v in head.items()}
    return clean.get("title", ""), clean.get("description", ""), text[m.end():], text[: m.end()].count("\n") + 1


def check(title, description, body, notes, site="", min_words=LIMITS["min_words"], first_line=1):
    """(problems, things to look at, how many figures were checked)."""
    problems, look = [], []
    lines = [("title", title), ("description", description)]
    lines += [(f"line {i}", l) for i, l in blocks(body, first_line)]

    # Figures
    backed, seen, notes_text = set(), set(), []
    for _, l in blocks(notes):
        plain = digits(tidy(l))
        notes_text.append(plain)
        for _, values in figures(plain)[0]:
            backed |= values
        seen |= {float(n) for n in re.findall(r"\d+(?:\.\d+)?", plain)}
    notes_text = "\n".join(notes_text)
    count = 0
    for where, l in lines:
        plain = tidy(re.sub(r"^\s*\d+[.)]\s", "", l))
        found, rest = figures(plain)
        count += len(found)
        for text, values in found:
            if not values <= backed:
                problems.append(f"{where}: \"{text}\" is not in the research or the facts")
        for n in BARE.findall(rest):
            if (float(n) > 10 or "." in n) and float(n) not in seen:
                look.append(f"{where}: the number {n} is not in the research or the facts")
        # Figures in words are only pointed out: "wait two or three days" is often advice, not a claim.
        in_digits = digits(rest)
        for text, values in figures(in_digits)[0]:
            if not values <= backed:
                look.append(f"{where}: a figure in words ({text}) is not in the research or the facts")
        for m in list(RATIO.finditer(in_digits)) + list(PARTS.finditer(in_digits)):
            if m.group(0) not in notes_text:
                look.append(f"{where}: is \"{m.group(0)}\" backed?")

    # Links
    allowed = {page(u) for _, u in LINK.findall(notes)}
    if site and "://" not in site:
        site = "https://" + site
    own = page(site)[0] if site else ""
    cited = False
    for where, l in lines:
        for u in [u for _, u in LINK.findall(l)] + [u.rstrip(".,;:!?)") for u in URL.findall(LINK.sub(" ", l))]:
            if page(u) in allowed:
                cited = True
            elif not own or page(u)[0] != own:
                problems.append(f"{where}: {u} is not a page in the research or on the business's site")
        if re.search(r"(?<!!)\[[^\[\]]*\]\((?!https?://)", l):
            problems.append(f"{where}: a link without a full web address (it should start with https://)")
    if allowed and not cited:
        look.append("no source from the research is linked")

    # Layout
    for name, value in (("title", title), ("description", description)):
        if not value:
            problems.append(f"no {name} (put it between two --- lines at the top)")
        elif len(value) > LIMITS[name]:
            problems.append(f"the {name} is {len(value)} characters; the most is {LIMITS[name]}")
    words = len(re.findall(r"\w[\w'’.,%-]*", LINK.sub(r"\1", body)))
    if words < min_words:
        problems.append(f"the article is {words} words; the least is {min_words}")
    sections = re.split(r"^## ", body, flags=re.M)[1:]
    if len(sections) < LIMITS["min_sections"]:
        problems.append(f"{len(sections)} \"## \" sections; the least is {LIMITS['min_sections']}")
    if not sections or len(re.findall(r"^### .*[?？]\W*$", sections[-1], re.M)) < LIMITS["min_questions"]:
        problems.append(f"the last section should be questions and answers, with at least {LIMITS['min_questions']} \"### \" headings that end in a question mark")
    for pattern, what in (
        (r"^# ", "a \"# \" heading (the title is separate)"), (r"^#{4,} ", "a heading deeper than \"### \""), (r"!\[", "a picture"),
        (r"^\s*\|.*\|\s*$|^\s*\|?\s*:?-{3,}:?\s*\|", "a table"), (r"`|^\s*~~~", "code"),
        (r"^\s*>", "a quote block"), (r"^\s*(?:-{3,}|\*{3,}|_{3,})\s*$", "a dividing line"), (r"<(?!https?://)/?[a-zA-Z!][^>]*>", "HTML"),
    ):
        if re.search(pattern, body, re.M):
            problems.append(f"{what} is not allowed")
    return list(dict.fromkeys(problems)), list(dict.fromkeys(look)), count


def main():
    p = argparse.ArgumentParser(description="Check an article's figures, links and layout against its notes.")
    p.add_argument("article")
    p.add_argument("--research", required=True)
    p.add_argument("--facts", required=True)
    p.add_argument("--site", default="", help="the business's own website; links to it are allowed")
    p.add_argument("--min-words", type=int, default=LIMITS["min_words"])
    a = p.parse_args()
    title, description, body, first = read_article(a.article)
    problems, look, count = check(title, description, body, read(a.research) + "\n" + read(a.facts), a.site, a.min_words, first)
    print(f"{count} prices, percentages and time spans in digits checked.")
    if problems:
        print(f"\nFAILED, {len(problems)} to fix:")
        print("\n".join(f"- {x}" for x in problems))
    if look:
        print(f"\nLOOK AT THESE YOURSELF, {len(look)}:")
        print("\n".join(f"- {x}" for x in look))
    if not problems:
        print("\nPASSED. Each figure checked is somewhere in your notes. That doesn't show it is used correctly: reread each one against its source.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
