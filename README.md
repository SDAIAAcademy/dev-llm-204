<!-- academy:title -->
# Document Intelligence: Parsing, Extraction and Multimodal Retrieval

ذكاء الوثائق: التحليل والاستخراج والاسترجاع متعدد الوسائط

AI Engineering Track · SDAIA Academy · DEV-LLM-204 · Level 200

REPLACE: one line under the title: what participants can do after the course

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
| Day 1 | REPLACE: the theme of this unit, in a few words | REPLACE: the title of Session 1; REPLACE: the title of Session 2; REPLACE: the title of Session 3; REPLACE: the title of Session 4 | [`slides/day1.html`](slides/day1.html) |
| Day 2 | REPLACE: the theme of this unit, in a few words | REPLACE: the title of Session 1; REPLACE: the title of Session 2; REPLACE: the title of Session 3; REPLACE: the title of Session 4 | [`slides/day2.html`](slides/day2.html) |
| Capstone | Capstone project presentations |  | [`slides/capstone.html`](slides/capstone.html) |
<!-- /academy:units -->

## Case study

**REPLACE: the name of the fictional organisation every lab works on.** REPLACE: two sentences on the case study and its synthetic data

<!-- academy:labs -->
## Labs

Every lab is a notebook in `labs/`. Open it in Google Colab from the course page, or run it locally with `uv`. Exercises raise `NotImplementedError` until they are done; the reference versions are in `labs/solutions/`.

| | Session | Lab | File |
|---|---|---|---|
| 1.1 | Day 1 · Session 1 | REPLACE: what participants build in lab 1.1 | [`D1_1.ipynb`](labs/D1_1.ipynb) |
| 1.2 | Day 1 · Session 2 | REPLACE: what participants build in lab 1.2 | [`D1_2.ipynb`](labs/D1_2.ipynb) |
| 1.3 | Day 1 · Session 3 | REPLACE: what participants build in lab 1.3 | [`D1_3.ipynb`](labs/D1_3.ipynb) |
| 1.4 | Day 1 · Session 4 | REPLACE: what participants build in lab 1.4 | [`D1_4.ipynb`](labs/D1_4.ipynb) |
| 2.1 | Day 2 · Session 1 | REPLACE: what participants build in lab 2.1 | [`D2_1.ipynb`](labs/D2_1.ipynb) |
| 2.2 | Day 2 · Session 2 | REPLACE: what participants build in lab 2.2 | [`D2_2.ipynb`](labs/D2_2.ipynb) |
| 2.3 | Day 2 · Session 3 | REPLACE: what participants build in lab 2.3 | [`D2_3.ipynb`](labs/D2_3.ipynb) |
| 2.4 | Day 2 · Session 4 | REPLACE: what participants build in lab 2.4 | [`D2_4.ipynb`](labs/D2_4.ipynb) |
<!-- /academy:labs -->

## Capstone

An extraction pipeline for one document type with measured accuracy and automation rate, defended in ten minutes

**Submission:** REPLACE: what participants submit and how: a public repository link, or a shared folder for a course without code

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

<!-- academy:sources -->
## Sources

- REPLACE: every source the course cites, with its address, in course.json under "sources"; this list is written from there
<!-- /academy:sources -->

### National references

- Personal Data Protection Law (PDPL): REPLACE: the address of the official text
- NDMO data classification policy: REPLACE: the address of the official text
