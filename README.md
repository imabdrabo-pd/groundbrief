# Domain Intelligence Brief

A Claude skill that researches a product domain before you design for it. Give it a feature and a market. It returns a brief on how people do the job today, who already solves it and how, what is still unproven, and what to do next.

Made for product designers and product managers.

![The workflow tab of a sample brief: five numbered steps with two critical moments highlighted, beside a contents list that switches sections](docs/preview.png)

## What you get

One HTML file that works offline, with nine sections: domain overview, users, current behavior, workflow map, competitive analysis, business model, market and constraints, SWOT, and next steps.

- **One section at a time.** Sections open as tabs, so nobody faces a wall of text. Links, Back and your browser's search still work, and printing gives the full brief.
- **The point first.** Every section opens with the one sentence to remember. Deeper detail stays folded until you want it.
- **Real competitor screens.** Claude finds each competitor's help articles and FAQs, saves the screens that show the feature, and lays them out as step-by-step flows. If there are none, the brief says where it looked.
- **Evidence marks.** Key claims are marked sourced, inferred or needs checking, and the page opens with how many there are of each.
- **Honest scores.** Competitor scores are calculated from a feature table. A feature nobody could confirm widens the range instead of counting as missing.
- **An order that fits your role.** Designers start with users, PMs start with the market. Both get every section, with their common blind spot pointed out.
- **English or Arabic.** You choose one or both. English reads left to right and Arabic right to left, with a switch at the top when you ask for both.
- **A shareable version.** One option leaves out competitor screenshots and anything marked internal.

![Weighted scores for four invented products, with a striped part for features that could not be verified](docs/scores.png)

![The same sample brief in Arabic, laid out right to left](docs/preview-ar.png)

To see a full brief, download the sample in [English](examples/appointment-no-shows.html) and [Arabic](examples/appointment-no-shows.ar.html), keep both in one folder and open either in a browser. Their companies, figures and sources are invented, so they have no competitor screens.

## Install

**Claude Code**

```
/plugin marketplace add imabdrabo-pd/Domain-Features-Context-Brief
/plugin install domain-intelligence-brief@abdrabo-skills
```

**Claude apps**

Download [domain-intelligence-brief.zip](download/domain-intelligence-brief.zip) and upload it where Claude lets you add custom skills. Code execution has to be on for the HTML page to be built.

**By hand**

Copy `skills/domain-intelligence-brief` into `~/.claude/skills/`.

Building the page needs Python 3.8 or later and nothing else. Web access makes the research much better. Competitor screens come from public help articles. A browser or a design reference tool such as Mobbin helps when a site can't be read directly.

## Use

Ask in your own words:

> I'm starting work on appointment reminders for independent dental clinics. Brief me.

Claude asks which language you want and confirms the domain, market, product, role and format, all in one message. Then it gets to work. Word and Markdown are available too.

## Accessibility

The page is built toward WCAG 2.2 AA. Text contrast is at least 4.5:1, and no meaning depends on color alone. It works with a keyboard, reflows at 320px wide, respects reduced motion, lays Arabic out right to left and prints cleanly. It has not been through a formal audit or tested with every screen reader. If something gets in your way, please open an issue.

## Make it yours

Colors are variables at the top of [`assets/brief.css`](skills/domain-intelligence-brief/assets/brief.css). The tests check contrast, so run them after a change:

```bash
python3 -m unittest discover tests
```

To rebuild a sample:

```bash
python3 skills/domain-intelligence-brief/scripts/build_brief.py examples/appointment-no-shows.json
```

After changing the skill, recreate the zip:

```bash
(cd skills && rm -f ../download/domain-intelligence-brief.zip && zip -rqX ../download/domain-intelligence-brief.zip domain-intelligence-brief -x '*/__pycache__/*' '*.DS_Store')
```

## Good to know

AI research can be wrong even when it cites a source. Open the sources behind any claim you plan to act on. Competitor screenshots belong to their owners, so keep them inside your team.

## License

[MIT](LICENSE)
