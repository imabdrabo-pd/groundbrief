# What each section must answer

Depth beats length. Before writing a section, ask: is this a feature description or something a person does? Is it specific to this market and segment?

## 1. Domain overview (`overview`)

- Define the domain in plain language.
- Describe the target user's typical day around it, concretely enough to picture.
- Best practices, and what separates a great implementation from a weak one.
- The 3 most common wrong assumptions designers or PMs bring to this domain.

## 2. Users and mental models (`users`)

- **Segments:** a table with profile, key need and key pain. Keep only segments that would lead to different design decisions.
- **Needs:** functional and emotional. What must they get done, and how do they want to feel?
- **Pains:** name the exact moment. "At month end they see the number is wrong but can't trace why, because there is no activity log", not "they find it hard".
- **Behaviors:** how they really operate, including shortcuts and informal tools such as spreadsheets, chat groups and paper.
- **Mental model:** the words they use, and which of their assumptions clash with how products work.

## 3. How the job gets done today (`current`)

- The real job, not the feature.
- One concrete scenario: a [role] at a [segment] company, step by step.
- How people manage with no dedicated software, and how those with software fill its gaps.
- What breaks, what slows them down, what they do then.
- Each workaround by name: "they open [tool] and do [action] because [reason]".

Check: if this could describe any industry, rewrite it.

## 4. Workflow map (`workflow`)

Use a `workflow` block. Each step is one person doing one thing.

- Cover trigger, inputs, decisions, handoffs and output.
- For each step: what the system does, what is done by hand, where it breaks.
- Mark the 2 or 3 steps where value is won or lost as `critical`.
- Finish with what the whole workflow still does not solve.

## 5. Competitive analysis (`competitors`)

See `competitors.md`.

## 6. Business model and metrics (`business`)

- How does solving this make, protect or save money for a business in this market?
- Which metrics does it move? Name them the way a team would track them, such as "share of booked visits attended", and say in which direction.
- Link at least 3 design or scope decisions to a metric: "Asking for a deposit at booking should lower no-shows, but may lower completed bookings."
- How do competitors charge for it: in the base plan, as an add-on, per use?
- What would tell us after launch that it worked? Give one success metric and one metric that must not get worse.

## 7. Market size and constraints (`market`)

**Size and demand**
- Number of businesses or people in the segment, with growth if known.
- How many are served by any tool, and how many rely on workarounds.
- What the problem costs them.
- If no reliable figure exists, write a gap. Never estimate without showing the calculation and its inputs. Mark such estimates `inferred`.

**Why now:** regulation, mandates, or shifts in technology or behavior.

**Constraints:** law, tax, privacy, licensing, accessibility, language, payment methods, connectivity, devices. State what each one means for the design.

**Internal signals:** the user's own data answers these. Use it if they shared it (and mark the block internal). Otherwise list them as questions:
- How many current customers are in this segment, and what revenue do they bring?
- How many use one feature to imitate this missing one?
- Which support tickets, requests or churn reasons mention it?

## 8. SWOT and opportunities (`swot`)

- Strengths and weaknesses are internal, about the user's product or team. Opportunities and threats are external.
- With no product, leave strengths and weaknesses out.
- Start opportunities with "We should" ("علينا" in Arabic). The reason comes from outside: a gap, a shift, an unmet need.
- Write threats as the risk plus the response: "If [competitor] bundles this for free, our add-on price falls away, so we should…"
- Then 2 to 4 opportunities in an `opportunities` block, each with why now and what it unlocks. Order them by strength of evidence.

## 9. Gaps and next steps (`next`)

See `discovery.md`. Include:
- The biggest research gaps, each with who or what could close it.
- Who to talk to next, with questions written for this domain.
- 2 or 3 recommended activities, in order.
- The statements the reader should be able to complete before designing.
