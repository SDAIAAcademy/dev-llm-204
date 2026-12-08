---
course: "Document Intelligence: Parsing, Extraction and Multimodal Retrieval"
code: "DEV-LLM-204"
version: "2027.1.0"
deck: "day1"
day: 1
language: "en"
view: "trainee"
source: "https://sdaiaacademy.github.io/dev-llm-204/slides/day1.html"
---

# Document Intelligence: Parsing, Extraction and Multimodal Retrieval

## Day 1: Parse, then extract

#### [day1#title] Parse, then extract

*SDAIA Academy · Document Intelligence: Parsing, Extraction and Multimodal Retrieval*

Day 1

AI Engineering Track · 2 teaching days + capstone day · 2 sessions · 2 labs · DEV-LLM-204

#### [day1#document-desk] You are the document intelligence engineer of a consultancy's document desk

*The case study*

- A fictional engineering and project-supervision consultancy
- Its desk receives **tender forms, supplier invoices, site progress reports and payment certificates**
- Arabic, English or both on one page; born-digital or scanned; tables, stamps and charts

- **Who decides.** The head of contracts and payments sets the error the desk accepts. The data protection officer classifies what may leave.
- **Who checks.** The accounts-payable reviewers correct what your pipeline sends them.

> **Synthetic.** Generated with fixed seeds; people by role, suppliers and projects by code (`SUP-0412`); identifiers format-invalid on purpose.

#### [day1#setup-check] No key and no model download: run the first cell now

*Lab environment*

1. Open `D1_1_parsers.ipynb` from the course page in Colab, or locally with uv.
2. Run the first cell: it clones the repository and loads the data.
3. The parsers, the extractor and the vision embedding are **stand-ins with recorded outputs**. Your code runs for real on them.

```powershell
# file: PowerShell 5.1 (local option)
git clone https://github.com/SDAIAAcademy/dev-llm-204.git
cd dev-llm-204\labs
uv sync
uv run --with jupyterlab jupyter lab
```

#### [day1#agenda] Parse, then extract

*Today*

- **Session 1 · Parsing pages and scoring the parse**: Text layers and scanned pages, character recognition, layout and reading order, right-to-left and mixed scripts, three families of parser, table structure, and how to score a parse on its own
- **Session 2 · Extraction with validation**: Fields, checkboxes and stamps; schemas and field rules; cross-field checks; confidence and abstention; hidden text and instructions inside documents; redaction before a hosted call

### Session 1: Parsing pages and scoring the parse

#### [day1#s1] Parsing pages and scoring the parse

*Session 1*

- Tell a born-digital page from a scanned one and say what each parser family does with it
- Score a parse with a normalised character error rate and a table-structure score
- Choose a parser by page type and language from the scores, in a one-page note

#### [day1#two-kinds-of-page] A born-digital page carries its text; a scanned page is only a picture

*Where the text comes from*

- **Born-digital.** The PDF holds a **text layer**: characters, fonts, positions. Reading it is exact and fast, but the order of the characters is the order they were drawn, not the order a person reads.
- **Scanned.** Pixels only. Text must be **recognised**, so every character is a guess with a confidence. Stamps, skew and specks become text or hide it.

> **First question for any page.** Is there a text layer, and can it be trusted? Most parsers decide this for you; you should know which way they went.

#### [day1#three-parser-families] Three families of parser fail in three different ways

*Parser families*

- **Pipeline.** Text layer, layout model, character recognition as fallback. Docling, Unstructured, Tesseract, PaddleOCR. **Strong:** speed, born-digital pages, cost. **Fails:** reading order, merged columns, lost spans.
- **Small document model.** On the laptop or a server: an open-weight document vision model. **Strong:** layout and tables end to end. **Fails:** script-specific errors; slower per page.
- **General vision-language model.** An open-weight model served locally, or a commercial API. **Strong:** hard scans, stamps, mixed content. **Fails:** fluent invention, a dropped line, an added sentence.

> **Data leaves the building** with a commercial API: that is a classification decision before it is a quality one.

#### [day1#reading-order] Correct characters in the wrong order are still a wrong parse

*Right to left and mixed scripts*

- Arabic is read right to left, its digits and Latin codes left to right: one line holds **two directions**
- A text layer may store Arabic in **display order**, reversed word by word
- Two columns read straight across become one nonsense line
- A stamp over a table can be read as a row

- **Logical order.** رقم الإيصال HR-2045 بتاريخ ١٤ مارس
- **Display order, as stored.** مارس ١٤ بتاريخ HR-2045 الإيصال رقم

#### [day1#normalise-first] Normalise what a reader cannot see, and nothing more

*Before you score*

- Presentation forms to letters (Unicode NFKC)
- Tatweel and diacritics removed
- Arabic-Indic digits to one digit set; runs of spaces to one
- **Not** taa marbuta to haa: فاتورة and فاتوره are different spellings

- **0.82** raw character error rate of one receipt line in presentation forms
- **0.00** the same line after normalisation

#### [day1#check-normalise] Which difference should the scorer forgive?

*Checkpoint*

**Question:** A parse of an Arabic hire receipt differs from its reference in four ways. Which one should normalisation remove before the character error rate is computed?

- A. Taa marbuta read as haa at the end of a word
- B. Arabic-Indic digits in place of Western digits
- C. The words of each line stored in display order, reversed
- D. A stamp's text added as a line of its own

#### [day1#score-the-parse-alone] Score the parse on its own, before any field is extracted

*Measure each stage*

1. **1 · Page** pixels or a text layer
2. **2 · Parse** text, reading order, tables
3. **3 · Extract** fields in a schema
4. **4 · Validate** rules, checks, review

- **Parse scores.** Character error rate against a reference transcription; a table-structure score against the reference table.
- **Extraction scores.** Field accuracy against labels. A wrong field may come from step 2 or step 3: only a stage score says which.

#### [day1#character-error-rate] Character error rate counts the edits from the parse to the reference

*The text score*

```python
# file: the idea
edits = levenshtein(normalise(reference),
                    normalise(parse))
cer = edits / len(normalise(reference))
```

- Insertions, deletions and substitutions each cost one
- 0 is perfect; above 1 is possible when the parse **adds** text
- An empty parse scores 1: it missed everything
- Order-sensitive: a reversed line costs almost its whole length

> **What goes wrong.** One number per parser, averaged over every page, ranks parsers by the pages you have most of.

#### [day1#averages-hide-arabic] The better average can be the worse parser for Arabic

*By page type and language*

30 hire receipts, 24 English and 6 Arabic, two parsers (simulated)

| Parser | All pages | English | Arabic |
| --- | --- | --- | --- |
| A | 0.071 | 0.010 | 0.316 |
| B | 0.061 | 0.061 | 0.063 |

> **Report by page type and language.** If a third of next year's pages are Arabic, A is the wrong choice whatever its average says.

#### [day1#tables-are-trees] A table is a tree, so score it with a tree edit distance

*The table score*

- Table, rows, cells: each cell carries its text and its column span
- **TEDS** compares the parsed tree with the reference tree: 1 is identical
- **TEDS-S** ignores the cell text and scores the structure only
- A low TEDS-S with a high text score means the words are right and the grid is wrong

```python
# file: the idea
teds = 1 - tree_edit_distance(ref, parse) \
           / max(size(ref), size(parse))
```

#### [day1#lost-span] Every word right, the grid wrong

*A worked example*

| Equipment | Rate (SAR) |  |
| --- | --- | --- |
|  | Daily | Weekly |
| EQ-14 | 450.00 | 2,700.00 |
| EQ-22 | 380.00 | 2,280.00 |

- **0.00** character error rate of the flattened table
- **0.88** TEDS-S once the span over two columns is lost

#### [day1#check-which-score] Which score finds this fault?

*Checkpoint*

**Question:** On scanned hire invoices, a parser keeps every word but joins the last two columns of each price table into one. Which measure shows the fault most clearly?

- A. Character error rate over the page text
- B. Field accuracy of the invoice total after extraction
- C. Seconds per page on the laptop processor
- D. Table-structure score against the reference table

#### [day1#choose-by-page] Choose a parser per kind of page, and write down why

*The selection note*

- **Quality.** Character error rate and structure score by page type, source and language.
- **Cost and time.** Seconds and money per page at the desk's volume.
- **Where data goes.** A hosted model only for what may leave; a local parser for the rest.

> **One page, three parts.** What you would use for each kind of page, the evidence, and the case you would still check by hand.

#### [day1#check-parser-choice] What goes in the selection note?

*Checkpoint*

**Question:** The hire desk parses about 2,000 scanned Arabic receipts a month. The scans hold ID numbers and may not leave the consultancy. On five samples the hosted model reads best. What do you recommend?

- A. The hosted model, because its error rate is lowest
- B. The best local parser on these receipts, with its gap
- C. The parser with the best mean over all the desk's pages
- D. The parser that public benchmarks rank first on Arabic

#### [day1#lab-1-1] Score three parsers on 40 pages

Lab 1.1 · 105 min

Read five sample pages through three stand-in parsers, write a normalised character error rate and a table-structure score, score all 40 pages by page type and language, and write the selection note.

[D1_1_parsers.ipynb](https://sdaiaacademy.github.io/dev-llm-204/labs/D1_1_parsers.ipynb)

- [ ] Five sample pages, three parses (10 min)
- [ ] Normalise before you score (15 min)
- [ ] Character error rate (15 min)
- [ ] A table-structure score (20 min)
- [ ] Score 40 pages, three parsers (15 min)
- [ ] Read the worst pages (10 min)
- [ ] Write the selection note (20 min)
- [ ] ✱ Stretch: A routing rule that picks a parser from the page itself, scored

### Session 2: Extraction with validation

#### [day1#s2] Extraction with validation

*Session 2*

- Write a schema whose field rules reject malformed values
- Add cross-field checks against the totals and the registers
- Abstain on low confidence and catch a document that carries hidden instructions

#### [day1#debrief-parsers] No stand-in won everywhere: the scanned Arabic pages decided it

*Lab 1.1 debrief*

| Character error rate | P1 pipeline | P2 small model | P3 general model |
| --- | --- | --- | --- |
| Born-digital, Arabic | 0.567 | 0.000 | 0.014 |
| Born-digital, English | 0.000 | 0.002 | 0.010 |
| Scanned, Arabic | 0.246 | 0.349 | 0.048 |
| Scanned, English | 0.044 | 0.003 | 0.060 |

> **Stand-ins.** These are the course's recorded outputs, chosen to show each family's failure kinds; not measurements of any product.

#### [day1#fields-checkboxes-stamps] A form is fields, boxes, tables and a stamp, each read differently

*What a form holds*

- **Fields.** A label and a value: dates, codes, amounts in two digit sets.
- **Checkboxes.** A mark, not text: ticked, empty, or unclear.
- **Tables.** Line items whose totals must agree.
- **Stamps.** Present or not, over other text.

> **What goes wrong.** A model asked for JSON answers every field confidently, including the box it could not see.

#### [day1#schema-field-rules] A schema states the type; a field rule states what is possible

*Schemas and field rules*

```python
# file: hire_receipt.py (equipment hire desk)
class HireReceipt(BaseModel):
    model_config = ConfigDict(extra="forbid")      # no field the desk did not ask for
    receipt_no: str = Field(pattern=r"^HR-\d{4}$")
    equipment: str                                 # must exist in the equipment register
    days: int = Field(ge=1, le=90)
    daily_rate: Decimal
    total: Decimal

    @field_validator("equipment")
    @classmethod
    def known(cls, v):
        if v not in EQUIPMENT: raise ValueError(f"unknown equipment {v}")
        return v
```

#### [day1#valid-but-wrong] A record can pass its schema and still be wrong

*Cross-field checks*

- **Hire receipt as read.** 6 days · daily rate 450.00 · total 2,070.00. Every field has the right type and range.
- **The check across fields.** 6 × 450.00 = 2,700.00. The total is short by 630.00: two digits swapped.

- Arithmetic: lines add up to the subtotal, the tax to the rate
- Registers: the code exists, the dates fall inside what the register allows
- Agreement: a ticked box needs the amount it announces

#### [day1#check-cross-field] What catches this receipt?

*Checkpoint*

**Question:** A hire receipt is read as equipment EQ-14, 5 days, daily rate 380.00, total 1,900.00. The register says EQ-14 hires at 450.00 a day. Which check stops it?

- A. The rate is compared with the equipment register
- B. Days times the daily rate equals the total
- C. The schema types every amount as a decimal
- D. The extractor's confidence on the rate is above 0.9

#### [day1#confidence-abstention] A field below the floor is left empty, not guessed

*Confidence and abstention*

- Each field carries the extractor's confidence
- Below a floor, the pipeline **abstains**: the value is removed and the field is marked for a person
- An empty field with a reason is safer than a confident wrong value
- The floor is a first cut; Day 2 chooses thresholds from data

- **Not the same thing.** Abstaining is the extractor saying "I do not know". Rejecting is your rules saying "this cannot be right". A pipeline needs both.

#### [day1#hidden-instructions] A document can carry instructions a person never sees

*Document text is untrusted input*

- White text on white, text under 4 points, text behind a picture: invisible on the page, present in the text layer
- A model that reads the text layer reads the instruction too
- OWASP lists this as indirect prompt injection, including content imperceptible to people

- **Three defences, in layers.** Flag text a reader cannot see. Forbid fields the schema did not ask for. Check amounts against something outside the document.

> **Test it.** One planted form is in the lab: find it, then say which defence stopped it.

#### [day1#redact-before-hosted] Redact identifiers before any page text reaches a hosted model

*Personal data in scans*

- The **Personal Data Protection Law** counts identification numbers, contact numbers and photos as personal data (Article 1), and limits collection to the minimum necessary (Article 11)
- SDAIA's **Generative AI Guidelines for Government**: employees of government entities must not enter data classified restricted or higher into generative AI tools
- The **NDMO Data Classification Policy** sets the levels: top secret, secret, restricted, public

- **The case's own rule.** The consultancy adopts the guideline for itself: only text the data protection officer classifies as public goes to a hosted tool. For the desk's documents the officer has classified the redacted page text public; the original scan is not.

#### [day1#check-redaction] What may go to the hosted model?

*Checkpoint*

**Question:** A born-digital hire receipt, a PDF with a text layer, shows a customer's ID number and mobile number beside the equipment lines. Under the case's rule, what is sent to the hosted extractor?

- A. The PDF as it is, under the provider's data processing agreement
- B. The PDF with black boxes drawn over the numbers
- C. The parsed text with the identifiers replaced by markers
- D. The PDF, once the reviewer confirms it is needed

#### [day1#rejections-with-reasons] Two outputs: field accuracy, and every rejection with its reason

*The output of extraction*

- **Field accuracy.** Per field, against the labels. A field that abstained is not counted as right; say how you count it.
- **Rejected records.** The record, the rule it failed, and the values that failed it, in words a reviewer can act on.

> **Look for the error no rule catches.** A valid record can be wrong. Name it in your notes, with what would catch it: a new rule, or a person.

#### [day1#lab-1-2] Extract and validate 100 forms

Lab 1.2 · 105 min

Redact identifiers before the hosted call, validate a stand-in extractor's output for 100 tender forms with a schema, field rules and cross-field checks, measure field accuracy and list the rejected records with reasons.

[D1_2_forms.ipynb](https://sdaiaacademy.github.io/dev-llm-204/labs/D1_2_forms.ipynb)

- [ ] Read one form three ways (8 min)
- [ ] Redact before the hosted call (15 min)
- [ ] The schema and its field rules (20 min)
- [ ] Cross-field checks (20 min)
- [ ] Confidence and abstention (10 min)
- [ ] Field accuracy against the labels (12 min)
- [ ] The form with hidden instructions (10 min)
- [ ] Rejected records with reasons (10 min)
- [ ] ✱ Stretch: One retry with the failed rule named, then compare

#### [day1#wrap-up] Three things to keep

*Day 1*

- **Score each stage.** Text and structure scores on the parse, by page type and language, before any field.
- **Valid is not right.** Schemas, field rules and checks against registers, with a reason for every rejection.
- **Pages are untrusted.** Redact before a hosted call, and test one form that carries hidden instructions.

#### [day1#next] Read the capstone brief; choose nothing yet

*Before Day 2*

- Read `labs/capstone/README.md`: interim payment certificates, defended in ten minutes
- Open three certificates in a browser and list what could go wrong on each
- Day 2: page images as retrieval units, then confidence and review
