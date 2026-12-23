# SEO article writer skill

A skill for Claude and ChatGPT that researches and writes one article for a business's website, then checks its figures before handing it over.

From [Soft Techniques](https://softtechniques.com).

## What it does

1. Asks for the business's name, area and what it sells.
2. Suggests topics, if you don't have one.
3. Searches the web twice: once for the question, once for the question in your area.
4. Writes the article, with the answer in the first paragraph and each source named and linked.
5. Runs a script that fails the article if a price, percentage or time span written in digits isn't in the research or in the facts you gave. It gets three tries.
6. Rereads each claim against its source, because the script can't tell whether a figure is used correctly.
7. Gives you the article in Markdown, or as HTML for your website.

It never publishes anything. You read the article and publish it yourself.

## Install it

**Claude (web or desktop app).** Download [seo-article-writer.zip](downloads/seo-article-writer.zip). In Claude, open Customize, then Skills (or Plugins, if the sidebar shows that), choose Add, then Upload skill, and turn it on. Code execution and web search need to be on.

**Claude Code.**

```
/plugin marketplace add awaispasha7/seo-article-writer-skill
/plugin install seo-article-writer@soft-techniques
```

**ChatGPT.** On ChatGPT Business, Enterprise, Healthcare and Edu, open Plugins, then the Skills tab, choose Add, then Upload from your computer, and pick the same zip. Your workspace's admin may have turned uploads off.

**Codex and the ChatGPT desktop app.** Add this repository as a plugin marketplace, then install the plugin. In the desktop app, restart it and install from the Plugins Directory.

```
codex plugin marketplace add awaispasha7/seo-article-writer-skill
codex plugin add seo-article-writer@soft-techniques
```

Then ask for an article: "Write an SEO article for my gutter cleaning business in Leeds: how often should gutters be cleaned?"

## Use the checker on its own

It needs Python 3 and nothing else, and it doesn't go online. You need three files of your own: the article, the research and the facts.

```
cd plugins/seo-article-writer/skills/seo-article-writer
python3 scripts/check_article.py article.md --research research.md --facts facts.md --site https://example.com
```

The three files' layout is in [file-formats.md](plugins/seo-article-writer/skills/seo-article-writer/references/file-formats.md).

## What it can't do

- The script knows whether a figure is in your notes. It doesn't know whether the article uses it correctly. A repair price given as a replacement price passes. The skill tells the assistant to reread each figure against its source, but read the article yourself too.
- Only prices, percentages and time spans in digits can fail an article. Figures in words and most other numbers are listed for you to look at. Whole numbers up to 10 with no unit aren't, and neither are phrases like "an hour".
- Units such as inches or square feet aren't checked.
- It reads English only.
- It doesn't know search volumes, and it can't promise rankings, visitors or sales.

## How it was tested

The skill wrote four articles for made-up businesses, and was corrected from what each one showed. Changing the figures in three of them to invented ones, one at a time, the script caught 83 of 83. Changing each to a different real figure from the same notes, it caught 0 of 84. A separate fact-check of 30 important claims against the live pages found 29 supported and one wrong: a rebate rule that lost its condition when the notes were taken. That is why the skill rereads every claim, and why you should too.

## The hosted version

Soft Techniques also runs an [AI SEO Writer](https://softtechniques.com/seo-writer) on its website, which reads your site to draft your business profile and find questions it doesn't answer yet. This skill is a separate, simpler version.

## Tests

```
python3 -m unittest discover tests
```

## Licence

[Apache 2.0](LICENSE). You may use, change and share it, including commercially. The licence doesn't give you the right to use the Soft Techniques name or logo.
