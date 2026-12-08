# Capstone: an extraction pipeline for interim payment certificates

Individual. AI-full: you may use any AI assistant to build it, and you defend it live without one.

The consultancy's contracts and payments section certifies a payment to each contractor every month. The certificate states the work done to date, what was certified before, this period's amount, the retention held back at the contract's rate, VAT and the net payable. You build the pipeline that reads these certificates into checked fields, measure it, and decide which fields a person must look at.

## What you have

- `data/`: 80 synthetic certificates of 10 contracts (`CT-01` to `CT-10`, months 1 to 8), in Arabic, English or both, born-digital or scanned: the pages (SVG), the parsed text, the text layer of the born-digital ones, the recorded output of the stand-in extractor with a confidence per field, `contracts.csv` (the register of contracts), and the labels of months 1 to 4 only.
- `starter.py`: a pipeline that runs and checks nothing. It runs all 80 certificates in order and reports two halves: on months 1 to 4 of every contract, the tuning half, field accuracy, the automation rate and the error rate among straight-through fields; on months 5 to 8, the report half, the automation rate and the rejected certificates. It appends every run to `out/run_log.jsonl`.

## What you build

1. Redaction of personal identifiers before anything would leave the machine.
2. A schema with field rules, and cross-field checks you design for this document type; rejected certificates carry their reasons.
3. A check for text a person cannot see, run on every born-digital certificate.
4. Routing: thresholds chosen on the tuning half and fixed before you run the report half, against a target error rate of 1 wrong value in 100 among straight-through fields; the reviewer minutes the queue costs per certificate.

## What you submit

A link to a **public GitHub repository** whose README reports field accuracy by field and the error rate among straight-through fields on the tuning half, the rejected certificates of both halves with reasons, and the automation rate on the report half, with your threshold justification (one page) and `out/run_log.jsonl` committed.

## How the report half is scored

The report half has no labels in this repository, on purpose: it is the held-out half, and you measure it once, at the end. Before your defence the assessor runs your pipeline's `process` on the 80 certificates and scores months 5 to 8 against labels kept by the course: field accuracy by field, the automation rate and the error rate among straight-through fields. So keep `process(raw, text, layer, segment, register, history)` and what it returns as the starter has them, and leave `data/` as the course published it. In the questions the assessor reads you the report-half numbers and may ask why they differ from your tuning half.

## The defence (10 minutes)

Seven minutes, including a **live run on an unseen certificate the assessor supplies** (`python starter.py --one ...`, with your changes), then three minutes of questions. Say what your pipeline did with the certificate and why.

## Rubric

| Criterion | Weight |
|---|---|
| Measured accuracy: field accuracy against the labels, by field, with the run log | 25 |
| Rules and checks: schema, field rules and cross-field checks, rejected records with reasons | 20 |
| Review routing: threshold chosen on one half and reported on the other, automation rate against error rate, queue cost | 20 |
| Responsible handling: redaction before any hosted call, the hidden-instruction test, the written threshold justification | 10 |
| Defence on the unseen certificate: the live run and the explanation of what the pipeline did with it | 25 |
