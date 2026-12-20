# Domain Intelligence Brief

A Claude skill that researches a product domain before you design for it. Give it a feature and a market. It returns a brief on how people do the job today, who already solves it and how, what is still unproven, and what to do next.

Made for product designers and product managers.

![The first page of a sample brief: a dark cover with the title Appointment no-shows, then the main finding, four key points and how many claims are sourced](docs/example-summary.png)

**[See an example](#what-a-brief-looks-like)** · **[Install in Claude](#install-in-claude)** · **[Install in Claude Code](#install-in-claude-code)**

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

## What a brief looks like

This sample answers "I'm starting work on appointment no-shows for dental clinics". Its companies, figures and sources are invented, so it has no competitor screens.

**Workflow map.** Each step shows what happens today and where it breaks. The critical moments stand out.

![The workflow tab: five numbered steps with two critical moments highlighted, beside a contents list that switches sections](docs/preview.png)

**Competitive analysis.** How each product does the job, step by step, and what it still does not solve.

![The competitive analysis tab: small tabs for screens, scores and the positioning map, above four product cards with numbered steps](docs/example-competitors.png)

**Weighted score.** The striped part shows features that could not be verified.

![Weighted scores for four invented products, with a striped part for features that could not be verified](docs/scores.png)

**SWOT and opportunities.** What to build, why now and what it unlocks.

![The SWOT tab: four cards with opportunities highlighted, above two opportunities with why now and what each unlocks](docs/example-opportunities.png)

**In Arabic.** The same brief, laid out right to left.

![The same sample brief in Arabic, laid out right to left](docs/preview-ar.png)

**Try the full sample:** open the [English](examples/appointment-no-shows.html) or [Arabic](examples/appointment-no-shows.ar.html) file here on GitHub and click the download button above the code. Then open the downloaded file in your browser. Keep both in one folder if you want the language switch to work.

## Install in Claude

For claude.ai and the Claude desktop app. Skills work on every plan, including Free.

1. [Download the skill](https://github.com/imabdrabo-pd/Domain-Features-Context-Brief/raw/main/download/domain-intelligence-brief.zip). Keep it as a ZIP file.
2. In **Settings > Capabilities**, turn on **Code execution and file creation**. Some accounts call it **Create and edit files**.
3. Click **Plugins** in the sidebar, or go to [claude.ai/plugins](https://claude.ai/plugins).
4. Click **Add**, choose **Upload plugin** and select the ZIP file.
5. Start a new chat and ask for a brief. See [Use](#use).

If your sidebar says **Customize** instead of Plugins, go to **Customize > Skills**, click **+**, then **Create skill**, then **Upload a skill**.

On a Team or Enterprise plan, an owner may need to allow skills first. Claude's [help article on skills](https://support.claude.com/en/articles/12512180-use-skills-in-claude) has the details.

## Install in Claude Code

Run these two commands inside Claude Code, one at a time:

```
/plugin marketplace add imabdrabo-pd/Domain-Features-Context-Brief
```

```
/plugin install domain-intelligence-brief@abdrabo-skills
```

Or run them from your terminal:

```bash
claude plugin marketplace add imabdrabo-pd/Domain-Features-Context-Brief
claude plugin install domain-intelligence-brief@abdrabo-skills
```

Start a new session and ask for a brief, or type `/domain-intelligence-brief:domain-intelligence-brief`.

**Without the plugin:** copy the folder `skills/domain-intelligence-brief` into `~/.claude/skills/`.

## What it needs

In Claude Code, building the page needs Python 3.8 or later and nothing else. Web access makes the research much better. Competitor screens come from public help articles. A browser or a design reference tool such as Mobbin helps when a site can't be read directly.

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
