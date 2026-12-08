<!-- academy:title -->
# Document Intelligence: Parsing, Extraction and Multimodal Retrieval

ذكاء الوثائق: التحليل والاستخراج والاسترجاع متعدد الوسائط

AI Engineering Track · SDAIA Academy · DEV-LLM-204 · Level 200

Turn scanned and born-digital pages into checked fields, measure each stage on its own, and send the doubtful fields to a person

Participants turn scanned and digital documents into checked data. They compare parsers and vision models on Arabic and English pages, score parsing on its own, extract fields from forms and tables with validation rules, index page images beside parsed text, and send low-confidence fields to human review. The data is a synthetic set of tender forms, invoices and reports with tables, stamps and mixed scripts.

**Format:** Workshop: two days with labs and a short build project, with guided pre-work

**Course page:** https://sdaiaacademy.github.io/dev-llm-204/
<!-- /academy:title -->

## Outcomes

| | Outcomes | Level | Evidence |
|---|---|---|---|
| LO1 | Compare pipeline parsers, small document models and general vision-language models for layout, tables and Arabic text, given five sample pages | Awareness | a one-page selection note |
| LO2 | Measure parsing quality separately from extraction with edit distance and table-structure scores, given 40 pages with reference transcriptions | Applied | a comparison by page type and language |
| LO3 | Implement schema-based extraction with field rules and cross-field checks, given 100 synthetic forms | Applied | field accuracy and rejected records with reasons |
| LO4 | Implement retrieval that indexes page images alongside parsed text, given 30 queries over pages with charts | Applied | recall with and without images |
| LO5 | Build a pipeline that routes low-confidence fields to human review, given a target error rate | Performance | automation rate against error rate |

<!-- academy:units -->
## Units

| Unit | Title | Sessions | Slides |
|---|---|---|---|
| Day 1 | Parse, then extract | Parsing pages and scoring the parse; Extraction with validation | [`slides/day1.html`](slides/day1.html) |
| Day 2 | Retrieve and review | Page images as retrieval units; Confidence, abstention and review | [`slides/day2.html`](slides/day2.html) |
| Capstone | Capstone: an extraction pipeline and its defence |  | [`slides/capstone.html`](slides/capstone.html) |
<!-- /academy:units -->

## Case study

**The engineering consultancy's document desk.** A fictional engineering and project-supervision consultancy receives tender submission forms, supplier invoices, monthly site progress reports and interim payment certificates in Arabic, English or both, born-digital or scanned, with tables, stamps and charts. Participants are its document intelligence engineer: they choose a parser, extract and validate fields, index page images beside the parsed text and route low-confidence fields to the accounts-payable reviewers.

Every page, label and model output is synthetic, generated with fixed seeds. Organisations, projects, suppliers and people appear as codes and roles only, and identifiers in the documents are format-invalid on purpose. The parsers, the extractor and the vision embedding of the labs are scripted stand-ins with recorded outputs: their numbers are not measurements of any product (see [`labs/README.md`](labs/README.md)). The slides take their worked examples from a parallel desk of the same consultancy, equipment hire, computed by `labs/_tools/slide_examples.py`, so that the labs stay to be solved.

## How the course runs

Two teaching days of two sessions each: an hour of concepts with checkpoints, then a lab of 105 minutes. The third unit holds the supervised check and the capstone defences.

| Part | Hours | What happens |
|---|---|---|
| Instruction | 4 | Four concept blocks of 60 minutes, each with two checkpoints; the opening, debriefs, wrap-ups and the capstone brief are inside them |
| Labs | 7 | Four labs of 105 minutes, one per session |
| Guided self-study | 2 | Before Day 1, 45 minutes: the setup check, the case brief and three sample pages, a recap of schema validation. After Day 1, 15 minutes: read the capstone brief. After Day 2, 60 minutes: build the capstone pipeline |
| Assessment | 1 | The supervised check, on paper, without AI assistance, at the start of the capstone unit |
| Capstone | 2 | Opening 5 minutes, a last measured run 22, defences 80 (a cohort of 16 in two rooms, eight defences of 10 minutes each), changeovers 8, close 5 |

<!-- academy:labs -->
## Labs

Every lab is a notebook in `labs/`. Open it in Google Colab from the course page, or run it locally with `uv`. Exercises raise `NotImplementedError` until they are done; the reference versions are in `labs/solutions/`.

| | Session | Lab | File |
|---|---|---|---|
| 1.1 | Day 1 · Session 1 | Score three parsers on 40 pages | [`D1_1_parsers.ipynb`](labs/D1_1_parsers.ipynb) |
| 1.2 | Day 1 · Session 2 | Extract and validate 100 forms | [`D1_2_forms.ipynb`](labs/D1_2_forms.ipynb) |
| 2.1 | Day 2 · Session 1 | Compare text-only and image retrieval | [`D2_1_retrieval.ipynb`](labs/D2_1_retrieval.ipynb) |
| 2.2 | Day 2 · Session 2 | Add a review queue | [`D2_2_review.ipynb`](labs/D2_2_review.ipynb) |
<!-- /academy:labs -->

## Capstone

An extraction pipeline for one document type with measured accuracy and automation rate, defended in ten minutes.

The document type is the interim payment certificate: 80 synthetic certificates of 10 contracts in [`labs/capstone/`](labs/capstone/), with a register, a starter that runs and checks nothing, and labels for months 1 to 4 only: the assessor scores months 5 to 8 against labels kept off the repository. Participants add redaction, a schema with field rules and their own cross-field checks, a check for hidden text, and routing chosen on months 1 to 4 and reported on months 5 to 8. Individual; AI-full in the build.

**Submission:** a public GitHub repository link, individual: an extraction pipeline for interim payment certificates built on the course starter (`labs/capstone/`), whose README reports field accuracy on the tuning certificates, the rejected records with reasons and the automation rate on held-out certificates, whose accuracy and error rate the assessor scores against labels kept off the repository, with the run log committed. Then a ten-minute defence: seven minutes including a live run on an unseen certificate the assessor supplies, and three minutes of questions.

| Rubric criterion | Weight |
|---|---|
| Measured accuracy: field accuracy against the labels, by field, with the run log | 25 |
| Rules and checks: schema, field rules and cross-field checks, rejected records with reasons | 20 |
| Review routing: threshold chosen on one half and reported on the other, automation rate against error rate, queue cost | 20 |
| Responsible handling: redaction before any hosted call, the hidden-instruction test, the written threshold justification | 10 |
| Defence on the unseen certificate: the live run and the explanation of what the pipeline did with it | 25 |

The rubric weights and the split of the ten minutes into seven and three are the course's own choices.

## Assessment

From the catalog:

- Supervised check without AI assistance: score a parse against its reference and find extraction errors (15%)
- Graded labs (45%)
- Build project with defence (40%)
- Passing: 70% overall and a pass on the supervised check
- Authenticity: Run logs, and a defence on an unseen document the assessor supplies
- Certificate: completion with assessed work

The course's own rules, set where the catalog leaves the detail open:

- A pass on the supervised check is 60% of its marks.
- The four graded labs weigh the same: 11.25% of the course each. Each is marked on its run log line and its written output (the selection note, the rejected records with reasons, the comparison, the threshold justification).
- The graded labs are **not copy-proof**: their solutions are in `labs/solutions/` in this public repository. The run logs, the written notes and the defence carry the weight of authenticity.

## AI use

From the catalog: AI-off for the supervised check. AI-tutor in the labs. AI-full in the build project, which the participant defends live.

In the labs an assistant may explain code and errors; the measurements, notes and thresholds are the participant's own.

## Responsible use

From the catalog: Covers personal data in scans, document text as untrusted input and human oversight of fields that drive decisions. Participants redact identifiers before any hosted call, test one form carrying hidden instructions, and justify their review threshold in writing.

The case's own rules, labelled as such:

- **Only content classified public goes to a hosted tool.** The consultancy is private and adopts for itself the rule of SDAIA's Generative AI Guidelines for Government, which tells employees of government entities not to enter data classified restricted or higher into generative AI tools. The data protection officer classifies: for the desk's documents the officer has classified the redacted page text public, and the original scan is not. Redaction removes personal data, not commercial confidentiality, so that classification is the officer's call for each kind of document, not a consequence of redaction.
- **Segregation of duties.** The head of contracts and payments sets the target error rate and approves a threshold; the document intelligence engineer measures and recommends; a second engineer reviews every threshold change before it goes live; the accounts-payable reviewers correct routed fields and check a weekly sample of straight-through fields, and do not change the routing.

## Prerequisites

- DEV-LLM-201 Building Applications on Language Models
- Validates model output against a schema in Python

<!-- academy:tools -->
## Tools

Each line is a capability; the examples are interchangeable.

- **Document parsing:** Docling, Unstructured, an open-weight document vision model
- **Character recognition with Arabic support:** Tesseract, PaddleOCR
- **Vision-language model access:** a locally served open-weight model, any commercial API
- **Image and text retrieval:** colpali-engine, a vision-language embedding model with any vector index
<!-- /academy:tools -->

## What is not in this repository

The supervised-check paper and its key, the lab marking notes, the rubric guide, the answer key of the planted problems, the data generator and the unseen defence certificates are held by the trainers, not published. No real document, model weight or key is in the repository, and no model is called by the labs.

<!-- academy:sources -->
## Sources

### Parsing and character recognition

- [Docling: document conversion with layout, tables and OCR](https://github.com/docling-project/docling)
- [Unstructured: partitioning strategies (fast, hi_res, ocr_only, auto)](https://docs.unstructured.io/open-source/core-functionality/partitioning)
- [Tesseract: best-accuracy trained models, Arabic included](https://github.com/tesseract-ocr/tessdata_best)
- [PaddleOCR: multilingual recognition and document parsing pipelines](https://github.com/PaddlePaddle/PaddleOCR)

### Scoring parsers

- [Zhong et al.: Image-based table recognition (the TEDS score)](https://arxiv.org/abs/1911.10683)
- [KITAB-Bench: a multi-domain Arabic OCR and document understanding benchmark](https://arxiv.org/abs/2502.14949)
- [OmniDocBench: benchmarking diverse PDF document parsing](https://arxiv.org/abs/2412.07626)

### Retrieval over page images

- [Faysse et al.: ColPali, efficient document retrieval with vision language models](https://arxiv.org/abs/2407.01449)
- [colpali-engine repository (now pointing new work to Sentence Transformers)](https://github.com/illuin-tech/colpali)

### Untrusted documents and national references

- [OWASP Top 10 for LLM Applications 2025: LLM01 Prompt Injection](https://genai.owasp.org/llmrisk/llm01-prompt-injection/)
- [SDAIA: Personal Data Protection Law (English translation)](https://sdaia.gov.sa/en/SDAIA/about/Documents/PersonalDataProtectionLaw.pdf)
- [NDMO: Data Classification Policy](https://sdaia.gov.sa/en/SDAIA/about/Documents/DataClassificationPolicy.pdf)
- [SDAIA: Generative AI Guidelines for Government](https://sdaia.gov.sa/en/SDAIA/about/Files/GenAIGuidelinesForGovernmentENCompressed.pdf)
<!-- /academy:sources -->

### National references

- Personal Data Protection Law (PDPL): [English translation](https://sdaia.gov.sa/en/SDAIA/about/Documents/PersonalDataProtectionLaw.pdf) · [Arabic, the authoritative text](https://sdaia.gov.sa/ar/SDAIA/about/Documents/PersonalDataProtectionLawAr.pdf). Article 1 (what personal data is) and Article 11 (the minimum necessary) are cited from the English translation.
- NDMO data classification policy: [English](https://sdaia.gov.sa/en/SDAIA/about/Documents/DataClassificationPolicy.pdf) · [Arabic](https://sdaia.gov.sa/ar/SDAIA/about/Documents/DataClassificationPolicyAr.pdf)
- Generative AI Guidelines for Government, adopted by the case as its own rule: [English](https://sdaia.gov.sa/en/SDAIA/about/Files/GenAIGuidelinesForGovernmentENCompressed.pdf) · [Arabic](https://sdaia.gov.sa/ar/SDAIA/about/Files/GenAIGuidelinesForGovernmentARCompressed.pdf)
