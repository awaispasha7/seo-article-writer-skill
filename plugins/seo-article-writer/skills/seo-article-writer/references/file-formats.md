# The three working files

The examples below are invented, to show the layout only. Never use their figures.

## facts.md

What the owner told you, one fact to a line.

```
Business: Example Plumbing
Area served: Springfield
Sells: water heater repair and replacement, drain cleaning
Website: https://www.example.com
Owner's facts: free estimates; call-out fee is USD 89, waived if we do the work; open Monday to Saturday
```

## research.md

One block for each page you opened. Start each with a Markdown link to the page, because the checker takes its list of allowed links from here. Copy figures exactly, with any condition the page attaches to them. The errors that reach the finished article mostly start here.

```
## [Example Energy Office: water heater guide](https://energy.example.org/water-heaters)
Published: March 2026
- Tank water heaters last 10 to 15 years.
- Applies nationally.

## [Example City: plumbing permits](https://city.example.org/permits)
Published: not stated
- A permit is needed to replace a water heater.
- The fee is USD 45.
```

Note at the end what you looked for and didn't find. Don't put figures in that note, because the checker would count them as backed.

## article.md

The title and description sit between two `---` lines, then the body.

```
---
title: How long does a water heater last?
description: What decides a water heater's life, the signs it is failing, and when to replace it.
---

The answer, in the first paragraph.

## First section

## Common questions

### Does a water heater need a permit?

A short answer.
```
