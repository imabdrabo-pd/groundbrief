# Competitive analysis

Four layers, then a synthesis. Each answers a different question, and all of them go in the `competitors` section.

Aim for 4 to 8 direct competitors (same market, same problem) and 3 to 5 indirect ones (different industry, same pattern). Include local players, and include "a spreadsheet" or "a paper book" when that is the real competitor. If the market has fewer, say so instead of padding.

## Layer 1: Mechanics (`mechanics` block)

Describe what a user does in each product, in numbered steps:

1. [Role] opens [screen] and does [action].
2. The system does [X]. The user enters [Y] by hand.
3. …

End each with what it does not solve. Take the steps from help centers, demos or the product itself, never from a marketing page alone. Cite them.

- Weak: "[Competitor] has recipe costing with inventory support."
- Strong: "The chef opens Recipes, picks an ingredient and types a quantity. The system shows the cost at the last purchase price. It does not warn when that price is months old."

## Layer 2: Weighted score (`scorecard` block)

1. List 10 to 14 features that matter to this problem. Skip generic product features.
2. Group them into categories.
3. Weight them by how much users need them, **before** looking at who has what:
   - 3, core: the problem can't be solved without it
   - 2, important: clearly improves the solution
   - 1, advanced: sets a product apart
4. Score each product:
   - `full`: built in and complete, earns all the points
   - `partial`: limited, or needs an add-on, earns half
   - `none`: you checked and it is absent, earns 0
   - `unknown`: you could not confirm either way
5. Include the user's product only if it is live.

The script calculates the result: points earned divided by points possible. `unknown` counts as 0 in the confirmed score, and the page shows how high the score could go if the feature exists. **Not finding a feature is not proof that it is absent.** Use `none` only when documentation, a comparison table or the product itself shows it.

Test each score: could you explain it in 30 seconds by pointing at a row and its source? If not, change it to `unknown`.

## Layer 3: Positioning map (`map` block)

Choose two axes that reveal a strategic choice for this domain. They should be independent: if "simple" always comes with "shallow", every dot falls on one line and the map says nothing. Avoid "bad to good" axes.

Place each product from 0 to 100 on both axes. Positions are judgments, so explain the ones a reader might dispute. Mark the user's live product `today` and the goal `target`.

**An empty quadrant is a question, not an answer.** It may be empty because nobody wants it or because it can't make money. In `target_evidence`, say what shows there is demand. If nothing does, mark it `unverified` and add a next step to test it.

Follow the map with a `roadmap` block: V1 is the least that reaches the target, V2 extends or defends it.

## Layer 4: Screens (`screens` block)

Mechanics are claims. Screens are evidence. Collect them for two jobs:

- **Setup:** doing the job for the first time (creating, configuring, connecting, publishing)
- **Maintenance:** keeping it right afterwards (editing, syncing, fixing errors, approving)

Where to look, in order:

1. A design reference tool such as Mobbin, if one is connected. Search for the pattern as well as the brand.
2. Public help centers and documentation, using a browser if you have one.
3. Screenshots the user provides.

Never invent, redraw or generate a competitor screen. Do not sign up for a product or get around a login to get one. If no screen is available, add the item with `missing_reason` and no `src`.

For each screen record what it shows (one line, mechanics), the takeaway ("We should…" or "Avoid…"), the source URL, and alt text that tells a blind colleague what the layout is and what matters in it. Resize images to about 1400px wide before building, with whatever image tool is available.

Screens belong to their owners. Keep them in internal briefs. The `--public` build leaves them out.

Follow the screens with 2 or 3 things they revealed that the text research missed, and a short list of patterns worth adapting, naming where each comes from.

## Synthesis

Finish with a short text block:

- What do most competitors already do? That is the minimum.
- What has nobody you checked solved well?
- What would winning look like, in one sentence?
