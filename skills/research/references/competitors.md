# Competitive analysis

Four layers, then a synthesis. Each answers a different question, and all of them go in the `competitors` section.

Study 3 direct competitors (same market, same problem) and 1 indirect one (different industry, same pattern). Choose the ones this market uses most, and say in one line why you chose them. Include local players, and include "a spreadsheet" or "a paper book" when that is the real competitor. If the market has fewer, say so instead of padding.

## Layer 1: Mechanics (`mechanics` block)

Describe what a user does in each product, in numbered steps:

1. [Role] opens [screen] and does [action].
2. The system does [X]. The user enters [Y] by hand.
3. …

End each with what it does not solve. Take the steps from help centers, demos or the product itself, never from a marketing page alone. Cite them.

- Weak: "[Competitor] has recipe costing with inventory support."
- Strong: "The chef opens Recipes, picks an ingredient and types a quantity. The system shows the cost at the last purchase price. It does not warn when that price is months old."

## Layer 2: Weighted score (`scorecard` block)

Write steps 1 to 3 before you open any competitor's pages. If the research later shows a feature you missed, add it with a weight based on need. Leave the other weights as they are, unless new evidence about users changes them.

1. List 10 to 14 features that matter to this problem. Skip generic product features.
2. Group them into categories.
3. Weight them by how much users need them, **before** looking at who has what:
   - 3, core: the problem can't be solved without it
   - 2, important: clearly improves the solution
   - 1, advanced: sets a product apart
4. Score the direct competitors only. Most features don't apply to the indirect one, so its score would mean nothing. It stays in the mechanics, where you say what to borrow from it.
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

## Layer 4: Feature screens (`screens` block)

Show the reader what the feature looks like in the strongest products. Mechanics are claims; screens are evidence. **Show screens for 2 products only: the direct competitors with the highest confirmed scores.** Each needs at least one screen, or an entry saying why there isn't one. The build stops otherwise. The other products stay in the mechanics, without screens, unless one has to step in (see "When a strong product has no screens"). Put this block right after the mechanics.

Collect up to 3 screens per product, all for the core feature. Label each with its job:

- **Setup:** doing the job for the first time (creating, configuring, connecting, publishing)
- **Maintenance:** keeping it right afterwards (editing, filling, syncing, fixing errors, approving)

### 1. Find the right articles

Support articles, FAQs and product guides show the real interface step by step. For each of the 2 products search:

- `[competitor] help center [feature]`
- `[competitor] how to [task the user does]`
- `[competitor] support [feature] settings`
- `[competitor] FAQ [problem]`

Prefer the competitor's own help center, documentation or product update posts. Next best are its community forum and tutorials by partners. Marketing pages come last: their images are often staged, and a staged image is not a screen. Open the article before using it, and note the date. Old screens may no longer match the product, so say so when an article is more than two years old.

#### When a strong product has no screens

Never drop or swap a competitor because its screens are hard to find. Products are chosen for the market, and the scores don't change. Only the screens do. Go in this order, and stop at the first step that works:

1. **Look in its other official places:** the developer docs, product update posts, videos on its own channel, an open demo, its app store listing. Developer docs often show the real admin when the help center is text only.
2. **Show the next product instead:** the direct competitor with the next highest confirmed score that has screens. Keep the entry for the first one, with a `missing_reason` that names every place you looked.
3. **Nothing for the others either?** Keep the `missing_reason` entries, and tell the user that their own screenshots would fill the gap if they have an account.

### 2. Save the screens

```bash
python3 scripts/help_images.py list "https://help.example.com/article"
python3 scripts/help_images.py save "https://help.example.com/article" 2 3 5 --out img --name rival-waitlist
```

`list` shows every image with the heading and text around it, so you can choose the ones that show the feature. Images that look like decoration come last, with the reason. `save` stores them in the order you give and shrinks wide ones.

If the script can't read the page ("answered 403" is common, on sites in any language), open it in a browser and take screenshots of the images there. If it says this Python is too old for the site, the site has not refused: run the script with a newer Python 3, or use a browser. If the browser is refused too, use `missing_reason`. Screenshots from the user also work.

**Look at every saved image before using it.** Keep it only if it shows the feature's real interface clearly. Drop banners, logos, icons, illustrations, stock photos and marketing mockups. Check that no real person's private details are visible.

### 3. Tell the flow

Put each product's screens, 3 at most, in the order a person meets them. The page groups them into one numbered flow per product and job. For each screen:

- `title`: what the person does here ("Pick a patient from the list")
- `shows`: one line on the design: what is on the screen and how it behaves
- `alt`: what a blind colleague would need to know about the layout
- `url` and `article`: the article's address and title

Give each flow at least one `takeaway`, as "We should…" or "Avoid…".

### 4. Compare

After the flows, add a short list of what the screens revealed that the text missed, and the patterns worth adapting, naming where each comes from.

### Limits

Never invent, redraw or generate a competitor screen. Never sign up, sign in or get around a block to reach one. If nothing is available, add the entry with `missing_reason` and say where you looked. It still needs `shows`: one line on how the feature works, taken from the article's text. For example: "Help center and FAQ checked, the articles have no images."

Screens belong to their owners. Keep them in internal briefs. The `--public` build leaves them out.

## Synthesis

Finish with a short text block:

- What do most competitors already do? That is the minimum.
- What has nobody you checked solved well?
- What would winning look like, in one sentence?
