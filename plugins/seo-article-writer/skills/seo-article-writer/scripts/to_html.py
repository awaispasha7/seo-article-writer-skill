#!/usr/bin/env python3
"""Turn a checked article into plain HTML for a website's editor.

    python3 to_html.py article.md > article.html

Headings, paragraphs, lists, bold, italics and http(s) links. Everything else is escaped. No styles, no scripts.
"""
import html
import re
import sys

sys.dont_write_bytecode = True  # leave no cache files in the skill's folder
from check_article import LINK, read_article  # noqa: E402


def inline(text):
    links = []

    def keep(m):
        links.append((m.group(1), m.group(2)))
        return f"\0{len(links) - 1}\0"

    def style(s):
        s = html.escape(s)
        s = re.sub(r"(?<!\w)(__?)(?=\S)(.+?)(?<=\S)\1(?!\w)", lambda m: "*" * len(m.group(1)) + m.group(2) + "*" * len(m.group(1)), s)
        s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
        return re.sub(r"(?<![\w*])\*([^*\s](?:[^*]*[^*\s])?)\*(?![\w*])", r"<em>\1</em>", s)

    out = style(LINK.sub(keep, text.replace("\0", "")))
    return re.sub(r"\0(\d+)\0", lambda m: '<a href="{}">{}</a>'.format(html.escape(links[int(m.group(1))][1]), style(links[int(m.group(1))][0])), out)


def to_html(title, body):
    out, paragraph, items, kind, start = [f"<h1>{inline(title)}</h1>"], [], [], "", "1"

    def close():
        nonlocal paragraph, items, kind
        if paragraph:
            out.append(f"<p>{inline(' '.join(paragraph))}</p>")
        if items:
            number = f' start="{start}"' if kind == "ol" and start != "1" else ""
            out.append(f"<{kind}{number}>\n" + "\n".join(f"<li>{inline(i)}</li>" for i in items) + f"\n</{kind}>")
        paragraph, items, kind = [], [], ""

    for line in body.split("\n"):
        text = line.strip()
        heading = re.match(r"(#{2,3})\s+(.*)", text)
        item = re.match(r"(?:[-*+]|(\d+)[.)])\s+(.*)", text)
        if heading:
            close()
            level = len(heading.group(1))
            out.append(f"<h{level}>{inline(heading.group(2))}</h{level}>")
        elif item:
            want = "ol" if item.group(1) else "ul"
            if paragraph or (kind and kind != want):
                close()
            if not items:
                start = item.group(1) or "1"
            kind = want
            items.append(item.group(2))
        elif not text:
            if paragraph:
                close()
        elif items:
            if line[:1].isspace():
                items[-1] += " " + text  # the rest of a wrapped list item
            else:
                close()
                paragraph.append(text)
        else:
            paragraph.append(text)
    close()
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python3 to_html.py article.md > article.html")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    article_title, _, article_body, _ = read_article(sys.argv[1])
    sys.stdout.write(to_html(article_title, article_body))
