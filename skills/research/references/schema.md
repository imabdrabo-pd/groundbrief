# brief.json

```json
{
  "meta": {
    "title": "Appointment no-shows",
    "subtitle": "One sentence on scope (optional)",
    "market": "Independent dental clinics, Ireland",
    "role": "designer",
    "date": "12 March 2026",
    "product": { "name": "Acme", "status": "existing" },
    "lang": "en",
    "alternate": { "lang": "ar", "href": "brief.ar.html" }
  },
  "summary": { "headline": "…", "points": ["**Short label.** Full sentence.", "…"] },
  "takeaways": { "overview": "…", "users": "…", "current": "…", "workflow": "…", "competitors": "…", "business": "…", "market": "…", "swot": "…", "next": "…" },
  "sources": [
    { "id": "s1", "title": "…", "publisher": "…", "date": "2025", "url": "https://…", "accessed": "12 March 2026" }
  ],
  "sections": {
    "overview": [], "users": [], "current": [], "workflow": [], "competitors": [],
    "business": [], "market": [], "swot": [], "next": []
  }
}
```

- `takeaways` needs one claim per section: the sentence to remember, under 30 words.
- `role` is `designer` or `pm`. The script orders the sections.
- `product.status` is `existing`, `planned` or `none`. With `none`, leave `name` out.
- All 9 sections are required, each with at least one block. Found nothing? Use a `callout` with `"tone": "gap"`.
- `lang` is `en` or `ar`, as the user chose. It sets the direction and the fixed words.
- `alternate` links to the same brief in the other language. Leave it out when there is only one.
- Optional in `meta`: `section_titles` (section key to title) and `labels` (your own wording for fixed words; the keys are in `LABELS` in `scripts/build_brief.py`).

## Claims

Anywhere the tables below say **claim**, use a plain string or an object:

```json
{ "text": "Clinics call patients by hand the day before.", "evidence": "sourced", "sources": ["s1"] }
```

`evidence` is `sourced`, `inferred` or `unverified`. `sourced` needs at least one source id. `text`, `callout`, `map`, `stats`, `mechanics` and `opportunities` items, workflow steps, scorecard features and `summary` take `evidence` and `sources` directly. Mark the claims that matter. Marking every sentence makes the page hard to read.

Text accepts `**bold**`, `*emphasis*`, `` `code` `` and `[label](https://…)`. Everything else, HTML included, appears as typed.

## Blocks

Every block has a `type`. All except `heading` and `table` can take a `title`: a table shows its `caption` instead. Any block can be `"internal": true`, which leaves it out of `--public` builds, or `"detail": true`, which folds it. Neighbouring detail blocks share one fold. Sections open as tabs. Each block gets its own card. A section with five or more titled blocks, or three in `next`, also gets small tabs named after those titles, so keep titles under five words and give the first block one.

| Type | Fields |
|---|---|
| `heading` | `text` |
| `text` | `body` (blank line starts a new paragraph) |
| `list` | `items`: claims |
| `steps` | `items`: claims, shown as a numbered list |
| `callout` | `body`, `tone`: `insight`, `warning` or `gap` |
| `table` | `caption`, `columns`, `rows` (arrays of claims; the first cell names the row) |
| `stats` | `items`: `value`, `label`. Up to 4, and only for figures that matter |
| `workflow` | `steps`: `who`, `action`, optional `system`, `manual`, `pain`, `critical` (true); `unsolved` |
| `mechanics` | `items`: `name`, `kind` (`direct` or `indirect`), optional `summary`, `steps` (claims), `unsolved` |
| `scorecard` | `products`, `own` (live product only, must match a name in `products`; `--public` builds leave it out), `features` |
| `map` | `x` and `y`: `low`, `high` labels; `points`: `name`, `x`, `y` (0 to 100), optional `role` (`today` or `target`); `target_evidence` |
| `roadmap` | `v1`, `v2`: claims |
| `screens` | `items`: see below |
| `swot` | `strengths`, `weaknesses`, `opportunities`, `threats`: claims. Opportunities start with "We should", or "علينا" in Arabic |
| `opportunities` | `items`: `title`, `why_now`, `unlocks` |
| `activities` | `items`: `name`, `why`, `when`, `how` (claims), `outcome` |

**Scorecard feature**

```json
{ "name": "Two-way reminders", "category": "Reminders", "weight": 3,
  "scores": { "Acme": "none", "Rival": "full", "Other": "unknown" }, "sources": ["s4"] }
```

`weight` is 3, 2 or 1. Every product needs a score: `full`, `partial`, `none` or `unknown`.

**Screen**

```json
{ "title": "Choosing when reminders go out", "competitor": "Rival", "kind": "direct", "job": "setup",
  "src": "img/rival-reminders.jpg", "alt": "Settings form with three reminder rows, each with a channel and a delay.",
  "shows": "Each reminder has its own channel and timing.",
  "takeaway": "We should start with one sensible default.",
  "url": "https://…", "article": "Set up reminders" }
```

Screens with the same competitor and job become one numbered flow, in the order listed. `competitor` must match the name in `mechanics`. Each flow needs at least one `takeaway`. `job` is `setup` or `maintenance`. `src` is relative to `brief.json` and needs `alt` and `url`. Images can be PNG, JPEG, GIF or WebP.

If there is no screen, replace `src` and `alt` with `missing_reason`, saying where you looked. Every other field stays. `shows` then says how the feature works according to the article's text:

```json
{ "title": "Setting up reminders", "competitor": "Rival", "kind": "direct", "job": "setup",
  "missing_reason": "Help center and developer docs checked. The articles have no images.",
  "shows": "According to the article, each reminder has its own channel and timing.",
  "takeaway": "We should ask for a live demo before comparing the design.",
  "url": "https://…", "article": "Set up reminders" }
```
