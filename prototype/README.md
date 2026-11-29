# Scrum company (prototype)

A view from above of a company whose three Scrum teams develop the company's own booking service. It is a **prototype** for trying out the look and the experience, not agent-office itself (as of 2026-11-29). The prototype's on-screen text is in Japanese.

## Opening it

Open `index.html` in a browser. It needs no server and makes no network requests. Time advances only while the page is visible.

Set the number of people and sticky notes in the URL: `index.html?sizes=3,7,5&n=12` (`sizes` is the number of developers in each of the three teams, `n` the number of sticky notes taken at the start). `?shot=…` selects a scene for checks and screenshots.

## Important assumptions (differences from the real thing)

- **No development happens.** Sticky notes, test results, customer feedback, and outcome numbers are all samples or fiction. It is not connected to agent-cluster jobs.
- The buttons act only inside the page and send nothing anywhere.
- Autonomous mode decides by provisional rules: accept when tests pass and no acceptance criterion is missing, and when a consultation gets no answer, provisionally choose the first option. Do not use these rules as they are in production.
- Conversations, monologues, the cat, passers-by, cars, and events are **decoration** and are not based on records.

## What it includes

| Area | Content |
| --- | --- |
| Process | Daily standup (9:30), sprints, refinement (14:00), peer review, acceptance, briefings, retrospectives, autonomous mode |
| Value | Product goal, sticky notes created from customer feedback, highest value first, definition of done, outcome numbers (fictional) |
| Organization | Three development teams (3–7 people each), three POs (you are team A's PO), 10 people in business and administration, 36 names |
| A day | Commuting by bus, from home, or along the sidewalk; lunch; no work after 18:00; a social gathering on days that finish early; fast-forward at night; rain at most once in 7 days |
| Building | Free-address project room, meeting room, cafe, courtyard, nap room, refresh room, corridor, elevator to another floor |
| Other | The office cat, six kinds of cars on the road, customer visits, external events, holidays, chores |

Click a person to see their name tag. Click the cat to see what it is doing.

## Known limitations

- Outcome numbers always improve with each acceptance, reach their floor after about 12 days, and stop changing.
- The sprint deadline (15:00 the next day) never takes effect, because the work finishes earlier.
- Customer feedback runs out after 5 items per team.
- In scenes where people gather (standup, briefing, social gathering), names and speech bubbles overlap and are hard to read.
- Not checked at phone width. Smoothness of motion is not checked automatically.
- The code grew by accretion and has not been cleaned up. Rebuild it rather than bringing it into the product.

## Next

Connecting to agent-cluster: see sections 8 and 10 of [Needs and requirements](../docs/requirements.md) for the requirements and the decisions to make first. A first live view is in [`live/`](../live/README.md).
