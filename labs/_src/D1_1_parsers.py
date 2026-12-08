# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["pandas>=2.2", "rapidfuzz>=3.9"]
# ///
# %% [markdown]
# # Lab 1.1 · Score three parsers on 40 pages
#
# Day 1 · Session 1 (Parsing pages and scoring the parse) · 105 min. Graded lab. AI-tutor: an
# assistant may explain code and errors; the numbers and the selection note are yours.
#
# The consultancy's document desk receives tender forms, invoices and progress reports, in Arabic,
# English or both, born-digital or scanned. Before anyone extracts a field, you score the parse on
# its own: characters with an edit distance, tables with a tree edit distance, by page type and
# language. Then you write the one-page note that says which parser reads which page.
#
# **About the parsers.** P1 (a pipeline parser: the text layer, character recognition when there is
# none), P2 (a small document model) and P3 (a general vision-language model) are stand-ins written
# by the course. Their outputs in `data/parsing/runs/` imitate the failures of each family; they are
# not measurements of any real tool. The scoring code you write works unchanged on real outputs.
#
# **Tasks**
# - [ ] 1 · Five sample pages, three parses (10 min)
# - [ ] 2 · Normalise before you score (15 min)
# - [ ] 3 · Character error rate (15 min)
# - [ ] 4 · A table-structure score (20 min)
# - [ ] 5 · Score 40 pages, three parsers (15 min)
# - [ ] 6 · Read the worst pages (10 min)
# - [ ] 7 · Write the selection note (20 min)
# - [ ] ✱ Stretch · A routing rule that picks a parser from the page itself, scored

# %%
import os, sys, subprocess
from pathlib import Path

IN_COLAB = "google.colab" in sys.modules
if IN_COLAB:
    REPO_URL = "https://github.com/SDAIAAcademy/dev-llm-204.git"
    if not Path("/content/dev-llm-204").exists():
        subprocess.run(["git", "clone", "-q", REPO_URL, "/content/dev-llm-204"], check=True)
    os.chdir("/content/dev-llm-204/labs")
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-r", "requirements-colab.txt"], check=True)
else:
    while not Path("_tools").exists() and Path.cwd() != Path.cwd().parent:
        os.chdir("..")  # solutions/ notebooks run from labs/
sys.path.insert(0, os.getcwd())

import unicodedata
import pandas as pd
from rapidfuzz.distance import Levenshtein
import docai as U

PARSING = U.DATA / "parsing"
PAGES = pd.DataFrame(U.read_jsonl(PARSING / "pages.jsonl"))
PARSERS = ["P1", "P2", "P3"]
REF = {p: U.read_json(PARSING / "reference" / f"{p}.json") for p in PAGES.page}
RUN = {(k, p): U.read_json(PARSING / "runs" / k / f"{p}.json") for k in PARSERS for p in PAGES.page}
print(PAGES.groupby(["doc_type", "source"]).size().unstack(), "\n")
print(PAGES.groupby("lang").size())

# %% [markdown]
# ## 1 · Five sample pages, three parses (10 min)
#
# These five pages are your LO1 sample: one of each kind of trouble. Look at each picture, then at
# what P1, P2 and P3 returned. Before you compute anything, note in one line per page which parser
# you would trust for it, and why. Keep the lines: step 7 starts from them.

# %%
SAMPLE = ["P-0001", "P-0002", "P-0005", "P-0004", "P-0003"]
for pid in SAMPLE[:U.pick(5, 2)]:
    row = PAGES.set_index("page").loc[pid]
    print(f"\n===== {pid} · {row.doc_type} · {row.source} · {row.lang} · table: {row.has_table} · stamp: {row.has_stamp}")
    U.show(PARSING / "pages" / f"{pid}.svg", width=360)
    for k in PARSERS:
        print(f"--- {k}:\n" + "\n".join(RUN[(k, pid)]["text"].split("\n")[:6]))

# %% [markdown]
# **Look at** P-0001 under P1: the Arabic letters look right on screen but the words come in the
# wrong order, and the characters are not the ones the reference holds. Two problems, one of them a
# convention and one an error. Which is which?

# %% [markdown]
# ## 2 · Normalise before you score (15 min)
#
# A score should count what the parser got wrong, not a convention both sides could share. Write
# `normalise(text)`:
#
# - Unicode NFKC (it maps Arabic presentation forms, U+FB50 to U+FEFF, back to the base letters);
# - remove tatweel (U+0640) and Arabic diacritics (U+064B to U+0652);
# - map Arabic-Indic digits (٠ to ٩) to 0 to 9;
# - collapse every run of whitespace inside a line to one space, and strip each line.
#
# Do **not** merge taa marbuta with haa, or alif maqsura with yaa: on these pages those are misreads.
#
# ✏️ **Exercise**

# %%
def normalise(text: str) -> str:
    # BEGIN SOLUTION
    t = unicodedata.normalize("NFKC", text)
    t = t.replace("ـ", "")
    t = "".join(ch for ch in t if not ("ً" <= ch <= "ْ"))
    t = t.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))
    return "\n".join(" ".join(line.split()) for line in t.split("\n")).strip()
    # END SOLUTION

# %%
# Check on toy strings (not on the lab's pages). A safety net keeps later cells running.
try:
    toy = normalise("ﺭﻗﻢ  الفاتـورة: ١٢٣\n")
    U.check(toy == "رقم الفاتورة: 123", "presentation forms, tatweel, digits and spaces normalised")
    U.check(normalise("فاتورة") != normalise("فاتوره"), "taa marbuta is not merged with haa")
except NotImplementedError:
    normalise = U.fallback_normalise
    print("(safety net: a cruder normaliser is in use until you finish step 2)")

# %% [markdown]
# ## 3 · Character error rate (15 min)
#
# CER = edit distance between the normalised reference and the normalised parse, divided by the
# length of the normalised reference. An empty parse scores 1.0. Insertions count, so a parse that
# adds text (a stamp read into the body, a sentence that is not on the page) can score above 1.
#
# ✏️ **Exercise** · Use `Levenshtein.distance(a, b)`.

# %%
def cer(reference: str, hypothesis: str) -> float:
    # BEGIN SOLUTION
    r, h = normalise(reference), normalise(hypothesis)
    if not h:
        return 1.0
    return Levenshtein.distance(r, h) / max(1, len(r))
    # END SOLUTION

# %%
try:
    U.check(abs(cer("Total: 100.00", "Tota1: 100.00") - 1 / 13) < 1e-9, "one substitution in 13 characters")
    U.check(cer("abc", "") == 1.0, "an empty parse scores 1.0")
except NotImplementedError:
    cer = U.fallback_cer
    print("(safety net: CER without your normaliser)")

# %% [markdown]
# ## 4 · A table-structure score (20 min)
#
# TEDS (Zhong and others, 2019) turns each table into a tree, table › rows › cells, and scores
# 1 − TED / max(nodes), where TED is the tree edit distance: insert or delete a node costs 1;
# renaming a cell costs 1 when the colspans differ, otherwise the normalised edit distance of the
# two cells' text. Row and table nodes rename at 0 when the labels match. TEDS-S ignores the text and
# scores structure only.
#
# `U.tree_edit_distance(a, b, rename_cost)` is given. You write the tree and the score.
#
# ✏️ **Exercise** · `table_tree(rows)` builds the tree from a list of rows, each a list of cells
# `{"t": text, "cs": colspan}` (colspan 1 when the key is missing). `teds(ref_rows, hyp_rows,
# structure_only)` returns the score in [0, 1].

# %%
def table_tree(rows) -> U.Node:
    # BEGIN SOLUTION
    return U.Node("table", [U.Node("tr", [U.Node("td", colspan=c.get("cs", 1), text=normalise(c["t"])) for c in r]) for r in rows])
    # END SOLUTION


def teds(ref_rows, hyp_rows, structure_only=False) -> float:
    # BEGIN SOLUTION
    a, b = table_tree(ref_rows), table_tree(hyp_rows)

    def rename(x, y):
        if x.label != y.label:
            return 1.0
        if x.label != "td":
            return 0.0
        if x.colspan != y.colspan:
            return 1.0
        if structure_only:
            return 0.0
        return Levenshtein.normalized_distance(x.text, y.text)
    return 1 - U.tree_edit_distance(a, b, rename) / max(a.size(), b.size())
    # END SOLUTION

# %%
toy_ref = [[{"t": "Item"}, {"t": "Amount", "cs": 2}], [{"t": "B-01"}, {"t": "4"}, {"t": "40.00"}]]
toy_lost_span = [[{"t": "Item"}, {"t": "Amount"}, {"t": ""}], [{"t": "B-01"}, {"t": "4"}, {"t": "40.00"}]]
try:
    U.check(teds(toy_ref, toy_ref) == 1.0, "a table scores 1.0 against itself")
    U.check(abs(teds(toy_ref, toy_lost_span, structure_only=True) - (1 - 2 / 9)) < 1e-9,
            "a lost span costs a rename and an insertion: TEDS-S 7/9 on the toy table")
except NotImplementedError:
    teds = None
    print("(safety net: tables are left out of the scores until you finish step 4)")

# %% [markdown]
# ## 5 · Score 40 pages, three parsers (15 min)
#
# One row per page and parser: CER, and the mean TEDS and TEDS-S of the page's tables (empty when the
# page has none). Then the comparison the outcome asks for: by page type and by language.

# %%
rows = []
for page in PAGES.itertuples():
    ref = REF[page.page]
    for k in PARSERS:
        out = RUN[(k, page.page)]
        rec = {"page": page.page, "parser": k, "doc_type": page.doc_type, "source": page.source,
               "lang": page.lang, "has_table": page.has_table, "CER": cer(ref["text"], out["text"])}
        if teds and ref["tables"]:
            pairs = list(zip(ref["tables"], out["tables"] + [[]] * (len(ref["tables"]) - len(out["tables"]))))
            rec["TEDS"] = sum(teds(r, h) for r, h in pairs) / len(pairs)
            rec["TEDS_S"] = sum(teds(r, h, structure_only=True) for r, h in pairs) / len(pairs)
        rows.append(rec)
SCORES = pd.DataFrame(rows)
by_source_lang = SCORES.pivot_table(index=["source", "lang"], columns="parser", values="CER", aggfunc="mean").round(3)
print("CER by source and language (lower is better)\n", by_source_lang, "\n")
if teds:
    by_type = SCORES.pivot_table(index=["doc_type", "source"], columns="parser", values=["TEDS", "TEDS_S"], aggfunc="mean").round(3)
    print("Table scores by page type and source (higher is better)\n", by_type)
U.OUT.mkdir(exist_ok=True)
SCORES.round(4).to_csv(U.OUT / "1.1_scores.csv", index=False)

# %%
U.check(len(SCORES) == 3 * len(PAGES), "one score per page and parser")
U.check(SCORES.CER.between(0, 5).all(), "every CER is a number between 0 and 5")
overall = SCORES.groupby("parser").CER.mean()
U.log_run("1.1", cer_by_parser=overall.round(4).to_dict(),
          teds_by_parser=(SCORES.groupby("parser").TEDS.mean().round(4).to_dict() if teds else None))

# %% [markdown]
# **Look at** the two tables side by side. Does any parser win every row? Which average would mislead
# a manager who reads only the bottom line?

# %% [markdown]
# ## 6 · Read the worst pages (10 min)
#
# Numbers say where; pages say why. For each parser, print its worst page and the first lines that
# differ from the reference. Name the failure in a few words: reading order, a misread letter, a stamp
# read into the text, a line dropped, a sentence added, a table column merged.

# %%
for k in PARSERS:
    worst = SCORES[SCORES.parser == k].sort_values("CER", ascending=False).iloc[0]
    ref_lines = normalise(REF[worst.page]["text"]).split("\n")
    hyp_lines = normalise(RUN[(k, worst.page)]["text"]).split("\n")
    print(f"\n{k} worst page {worst.page} ({worst.source}, {worst.lang}) CER {worst.CER:.3f}")
    shown = 0
    for i in range(max(len(ref_lines), len(hyp_lines))):
        r = ref_lines[i] if i < len(ref_lines) else "(none)"
        h = hyp_lines[i] if i < len(hyp_lines) else "(none)"
        if r != h and shown < 3:
            print(f"  ref: {r}\n  {k}:  {h}")
            shown += 1

# %% [markdown]
# ## 7 · Write the selection note (20 min)
#
# One page, for the head of contracts and payments, who decides. Start from your five lines of step 1
# and correct them with your numbers. The cell below writes a skeleton to `out/1.1_selection_note.md`
# with your tables in it; complete it in the file:
#
# 1. Which parser for which kind of page (born-digital English, born-digital Arabic, scanned, tables),
#    each with the number that justifies it.
# 2. What each choice costs per 1,000 pages and how long a page takes (`runs/parsers.json`, the
#    course's assumed figures).
# 3. The risk you accept with each choice, and the check that catches it downstream.
# 4. Who decides, and who reviews the note before it is adopted.
#
# An assistant may help with the wording. Every number must come from your run.

# %%
meta = U.read_json(PARSING / "runs" / "parsers.json")
note = ["# Parser selection note · the document desk", "",
        "Prepared by: the document intelligence engineer (participant code). Decision: the head of contracts and payments. "
        "Reviewed by: a second engineer.", "",
        "## Scores from my run (stand-in parsers, synthetic pages)", "",
        "CER by source and language:", "", by_source_lang.to_string(), ""]
if teds:
    note += ["Mean TEDS by parser:", "", SCORES.groupby("parser")[["TEDS", "TEDS_S"]].mean().round(3).to_string(), ""]
note += ["## Cost and time (course's assumed figures)", ""]
note += [f"- {k}: {meta[k]['family']}; {meta[k]['seconds_per_page']} s a page; {meta[k]['cost_per_1000_pages']} per 1,000 pages" for k in PARSERS]
note += ["", "## Choice by kind of page", "", "- Born-digital English: ...", "- Born-digital Arabic: ...", "- Scanned: ...",
         "- Tables: ...", "", "## Risks accepted and the check that catches each", "", "- ...", ""]
(U.OUT / "1.1_selection_note.md").write_text("\n".join(note), encoding="utf-8")
print("written: out/1.1_selection_note.md")

# %% [markdown]
# ## ✱ Stretch · A routing rule from the page itself
#
# At run time there is no reference. Write `route(page_row, p1_text)` that picks a parser from what
# you can see without one: the source, whether the P1 text layer holds presentation forms
# (U+FB50 to U+FEFF), whether the page has a table. Score the routed choice against each single
# parser. Does routing beat the best single parser on CER and on TEDS together?

# %% [markdown]
# ## Checkpoint
#
# 1. Why must a parse be scored before any field is extracted from it?
#    <details><summary>Answer</summary>An extraction error can come from the parse or from the extractor. Scored apart, you know which to fix; scored together, a good extractor hides a bad parser on easy pages and the blame lands on the wrong component.</details>
# 2. P1's born-digital Arabic pages score badly even after NFKC. What is left, and would a different
#    normaliser fix it?
#    <details><summary>Answer</summary>The word order: the text layer stores the line in visual order. No normaliser should reorder words, because that would hide a real reading-order failure that breaks extraction.</details>
# 3. Why report CER by source and language instead of one mean per parser?
#    <details><summary>Answer</summary>The mean mixes easy born-digital English pages with hard scanned Arabic ones; each parser wins somewhere and the mean hides both the wins and the failures.</details>
#
# **Carry forward:** `out/1.1_scores.csv` and `out/1.1_selection_note.md` are your graded evidence for
# this lab, with the line in `out/run_log.jsonl`.
