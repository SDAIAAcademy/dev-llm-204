---
course: "Document Intelligence: Parsing, Extraction and Multimodal Retrieval"
code: "DEV-LLM-204"
version: "2027.1.0"
deck: "day2"
day: 2
language: "en"
view: "trainee"
source: "https://sdaiaacademy.github.io/dev-llm-204/slides/day2.html"
---

# Document Intelligence: Parsing, Extraction and Multimodal Retrieval

## Day 2: Retrieve and review

#### [day2#title] Retrieve and review

*SDAIA Academy · Document Intelligence: Parsing, Extraction and Multimodal Retrieval*

Day 2

AI Engineering Track · 2 teaching days + capstone day · 2 sessions · 2 labs · DEV-LLM-204

#### [day2#agenda] Retrieve and review

*Today*

- **Session 1 · Page images as retrieval units**: Why charts vanish from parsed text, page images as the unit of retrieval, multi-vector late interaction, recall at k, and fusing two rankings
- **Session 2 · Confidence, abstention and review**: Confidence and calibration by segment, a target error rate set by the process owner, review queues and their cost, thresholds chosen on one half and reported on the other, and the capstone brief

#### [day2#review-day1] Where do you look first?

*Day 1 review*

**Question:** The hire desk switches to a new parser. Field accuracy on receipt totals falls from 0.97 to 0.90; the extraction prompt and schema did not change. What do you check first?

- A. A rewrite of the extraction prompt for the receipt totals
- B. A lower confidence floor for the total field
- C. The new parser's structure score on receipt tables
- D. The new parser's mean error rate over all pages

### Session 1: Page images as retrieval units

#### [day2#s1] Page images as retrieval units

*Session 1*

- Explain why a text-only index misses what a chart shows
- Index page images with late interaction beside a text index
- Compare recall with and without images by kind of query and language

#### [day2#debrief-forms] Rules rejected 30 forms in 100, and valid records were still wrong

*Lab 1.2 debrief*

- **30** forms of 100 rejected, each with its reasons
- **0.96** field accuracy of the subtotal, the lowest field
- **1** form with hidden instructions, stopped by its extra field

> **The error no rule caught.** A stamp read as present when it was not: valid, consistent, wrong. A person, or a check of the stamp region, finds it.

#### [day2#charts-vanish] A chart's message never reaches the parsed text

*What parsing loses*

- **What the page shows.** The hire desk's monthly report: a bar chart of crane utilisation, lowest in month 7.
- **What the parser keeps.** "Figure 2: Crane utilisation by month." The caption, and nothing the bars say.

> **What goes wrong.** A text index answers "which month had the lowest crane utilisation?" with whatever page mentions cranes most.

#### [day2#pages-as-units] Index the page as an image, beside its text

*Page images as retrieval units*

1. **1 · Page image** split into patches
2. **2 · Vision embedding** one vector per patch
3. **3 · Query** one vector per query token
4. **4 · Score** late interaction

- No parsing step stands between the page and the index: charts, stamps and layout are all there
- The unit of retrieval becomes the **page**, which is also what a reviewer opens

#### [day2#late-interaction] Late interaction: each query token finds its best patch

*Scoring a page*

```python
# file: the idea
score(query, page) = sum(
    max(dot(q, p) for p in page_vectors)
    for q in query_vectors)
```

- "lowest", "crane" and "utilisation" can each match a different patch: the bars, the legend, the title
- Called **MaxSim**: a maximum per query token, then a sum
- One vector per page averages those patches away

#### [day2#index-cost] Many vectors per page multiply the index

*What it costs*

- **2.64 GB** 10,000 pages, 1,030 vectors of 128 numbers each, 2 bytes per number
- **2.56 MB** the same pages, one vector of the same width per page

> **Trade it knowingly.** Fewer patches, smaller numbers, or images only for the pages that carry charts and tables.

#### [day2#recall-at-k] Recall at k: was the right page in the first k?

*Measuring retrieval*

- Each query has the page or pages that answer it
- Recall at 3 is the share of queries whose answer page is in the top 3
- Report it **by kind of query**: text, table, chart; and by language
- k matches what follows: a reviewer opens 3 pages, a model reads 5

- **Not the whole story.** Ranking quality, answer quality and latency matter too; this course measures recall only. The evaluation course goes further.

#### [day2#check-index-choice] Which index answers this query?

*Checkpoint*

**Question:** "Which month had the lowest crane utilisation?" The answer is drawn only in a bar chart; the parsed text keeps the chart's caption. Which index is most likely to put the right page in the top 3?

- A. Page-region vectors scored by late interaction
- B. A keyword index over the parsed text
- C. One pooled image vector per page
- D. Smaller text chunks with more overlap

#### [day2#fusion] Fuse the text and image rankings by rank, not by score

*Two rankings*

```python
# file: reciprocal rank fusion
fused[page] = sum(1 / (k + rank)
                  for each ranking
                  where page appears)
```

- Text and image scores live on different scales; ranks do not
- A constant k damps the top ranks; the lab uses 60
- Fusion helps when each index fails on different queries

#### [day2#when-text-is-enough] For words and exact codes, the text index is hard to beat

*Not everything needs images*

- **Text wins.** Exact codes, names of items, phrases in a paragraph.
- **Images win.** Charts, layout, stamps, figures without captions.
- **Tables: test it.** Numbers in cells are text if the parse kept the grid.

> **Measure by kind of query.** The overall recall can hide a kind of query that one index fails completely.

#### [day2#images-carry-identifiers] A page image carries everything on the page, identifiers included

*Responsible use*

- Redacting the parsed text does not redact the picture: the ID number is still in the pixels
- A hosted vision embedding receives the whole page: under the case's rule that page is not public
- Options: embed on your own machines, or mask identifier regions in the image before it leaves
- The index itself holds what the pages hold: protect it like the documents

> **Course rule.** The case adopts SDAIA's guideline for government: only content classified public goes to a hosted tool.

#### [day2#check-fusion] When does fusing the two rankings pay?

*Checkpoint*

**Question:** On the hire desk's reports, the text index finds every query about equipment codes and few about charts; the image index finds the chart queries and few about codes. What does fusion most likely do?

- A. Lower recall on both kinds of query
- B. Fail, because the two scores have different scales
- C. Match the image index and lose the code queries
- D. Raise recall across both kinds of query

#### [day2#lab-2-1] Compare text-only and image retrieval

Lab 2.1 · 105 min

Build a text index and a late-interaction index over page-image vectors for 60 progress-report pages, measure recall at k on 30 queries by kind and language, fuse the rankings and weigh what the image index costs.

[D2_1_retrieval.ipynb](https://sdaiaacademy.github.io/dev-llm-204/labs/D2_1_retrieval.ipynb)

- [ ] One chart page, two views (8 min)
- [ ] A text-only index and recall at k (15 min)
- [ ] Late interaction over page regions (20 min)
- [ ] One vector per page instead (10 min)
- [ ] Recall by kind of query and language (15 min)
- [ ] Fuse the two rankings (15 min)
- [ ] What the image index costs (10 min)
- [ ] Write the comparison (12 min)
- [ ] ✱ Stretch: Route each query to text, images or both, and score the router

### Session 2: Confidence, abstention and review

#### [day2#s2] Confidence, abstention and review

*Session 2*

- Choose a review threshold that meets a target error rate
- Check whether confidence means the same in every segment
- Price the review queue and justify the threshold in writing

#### [day2#debrief-retrieval] Images won the chart queries; text kept the tables

*Lab 2.1 debrief*

| Recall at 3 | Text index | Page regions | Fused |
| --- | --- | --- | --- |
| Chart queries | 0.429 | 0.929 | 0.786 |
| Table queries | 1.000 | 0.333 | 0.833 |
| Text queries | 1.000 | 1.000 | 1.000 |
| All 30 queries | 0.733 | 0.833 | 0.867 |

Index size for 60 pages: text 10.0 KiB, page regions 67.5 KiB, one vector per page 11.2 KiB. V is a stand-in embedding.

#### [day2#confidence-is-a-claim] A confidence is a claim about how often the value is right

*Confidence*

- **Calibrated**: among fields reported at 0.9, about 9 in 10 are right
- Extractors are rarely calibrated the same way on every kind of page
- A threshold is only as good as the confidence under it
- So you check the claim against labels, segment by segment, before you route on it

#### [day2#calibration-by-segment] On handwritten receipts, 0.93 meant right three times in four

*The same confidence, two meanings*

Hire-receipt fields reported at a confidence of 0.90 to 0.95 (simulated)

| Item | Value |
| --- | --- |
| Typed: share correct | 0.995 |
| Handwritten: share correct | 0.752 |

Mean confidence in the bin: typed 0.926, handwritten 0.929. 835 typed and 105 handwritten fields.

#### [day2#owner-sets-target] The process owner sets the error rate; you find the cheapest way to meet it

*Who sets the target*

- **The owner decides.** How many wrong values in straight-through fields the payment process accepts: a business risk.
- **The engineer measures.** Automation rate and error rate for each design, the reviewer minutes, and a recommendation.

> **Two numbers, always together.** Automation rate: the share of fields that go straight through. Error rate: the share of those that are wrong.

#### [day2#threshold-curve] Raising the threshold buys accuracy with automation

*The trade*

- Sweep the threshold; at each value, compute automation and error on labelled fields
- Choose the **lowest** threshold that meets the target: it sends the most fields through
- Abstained fields and rule failures never go through, whatever the threshold

- **On the hire receipts, one threshold for all.** Target 2 in 100: the lowest threshold that meets it is 0.96, and only 23% of fields go straight through.

#### [day2#tune-then-report] Choose the threshold on one half; report it on the other

*An honest number*

1. **1 · Tuning half** sweep, choose thresholds
2. **2 · Freeze** write them down
3. **3 · Report half** measure once, report that

> **What goes wrong.** The lowest threshold that meets the target on one sample is fitted to that sample's luck. On new documents the error rate can come out higher.

#### [day2#check-threshold] Which number goes in the report?

*Checkpoint*

**Question:** You chose a threshold of 0.92 on 300 labelled receipts, where it gave an error rate of 0.9%. You have 300 more labelled receipts you have not used. What do you report to the owner?

- A. The 0.9% measured on the 300 receipts used to choose it
- B. The error rate at 0.92 on the 300 unused receipts
- C. The error rate on all 600 receipts together
- D. A new threshold chosen on the 300 unused receipts

#### [day2#rules-then-segments] Rules first, then a threshold for each segment

*A better design*

| Hire receipts, report half | Automation | Error |
| --- | --- | --- |
| One threshold for all (0.96) | 0.212 | 0.012 |
| Typed 0.815; handwritten always to a person | 0.675 | 0.016 |

> **No threshold is an answer.** Where no threshold meets the target within a segment, every field of that segment goes to a person.

#### [day2#queue-cost] Price the queue in reviewer minutes, per day

*The review queue*

- **44 min** 5% of fields routed, a quarter of receipts opened
- **109 min** 15% of fields routed, over half the receipts opened

The hire desk: 120 receipts a day, 6 fields each, 0.4 minutes a field, 1 minute to open a receipt (assumed).

#### [day2#who-decides] No one sets, builds and approves the same threshold

*Segregation of duties*

| Role | Does | Does not |
| --- | --- | --- |
| Head of contracts and payments | sets the target, approves the threshold | tune it |
| Document intelligence engineer | measures, recommends, writes the justification | approve their own change |
| A second engineer | reviews every threshold change before it goes live | review their own work |
| Accounts-payable reviewers | correct routed fields, check the weekly sample | change the routing |

#### [day2#watch-after-go-live] Check a sample of straight-through fields every week

*After go-live*

- A reviewer checks a fixed random sample of fields that went straight through
- The error rate of the sample is compared with the target, by segment
- A new supplier template or scanner is a new segment until measured

#### [day2#check-segment] What do you do with this segment?

*Checkpoint*

**Question:** On the tuning half, handwritten receipt fields stay above a 2% error rate at every threshold up to 0.995. Typed fields meet the target at 0.82. What routing do you recommend for the handwritten fields?

- A. The global threshold that meets the target overall
- B. Straight through above 0.995, the rest to a person
- C. Every handwritten field to a person
- D. Ask the extractor to report lower confidences

#### [day2#capstone-kickoff] A pipeline for interim payment certificates, defended on one you have not seen

*The capstone*

- 80 synthetic certificates of 10 contracts and a register, in `labs/capstone/`; labels for months 1 to 4 only
- Redaction, a schema, field rules and checks you design, a hidden-text check, routing tuned on months 1 to 4; the assessor scores months 5 to 8
- Submit a public GitHub repository with the run log and a one-page threshold justification
- Ten minutes: seven including a live run on an unseen certificate, three of questions

- **AI-full.** Use any assistant to build it. The live run and the questions are yours alone: explain what your pipeline did with the unseen certificate, and why.

#### [day2#lab-2-2] Add a review queue

Lab 2.2 · 105 min

Route 4,800 invoice fields: thresholds chosen on one half for a 1% error target, calibration by segment, the report half, the cost of the queue and a written justification.

[D2_2_review.ipynb](https://sdaiaacademy.github.io/dev-llm-204/labs/D2_2_review.ipynb)

- [ ] The policy and the fields (8 min)
- [ ] Error and automation at one threshold (15 min)
- [ ] The curve, on the tuning half (15 min)
- [ ] Is a confidence of 0.9 right nine times in ten? (15 min)
- [ ] Rules first, then a threshold per segment (17 min)
- [ ] Report on the half you did not tune on (10 min)
- [ ] The queue in reviewer minutes (10 min)
- [ ] Justify the threshold in writing (15 min)
- [ ] ✱ Stretch: Route whole documents, not fields, and compare the cost

#### [day2#wrap-up] Three things to keep

*Day 2*

- **Index what text loses.** Page images for charts and layout, measured by kind of query, with their storage cost.
- **Check the confidence.** Calibration by segment before any threshold; no threshold where none meets the target.
- **Report the held-out number.** Automation against error on data you did not tune on, and the owner decides.

#### [day2#next] Build the pipeline and commit the run log

*Before the capstone*

- About an hour: start from `labs/capstone/starter.py` and commit every run
- The capstone opens with the supervised check: no AI assistance, on paper
- Then a short build sprint, and the defences
