# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["pandas>=2.2"]
# ///
# %% [markdown]
# # Lab 2.1 · Compare text-only and image retrieval
#
# Day 2 · Session 1 (Page images as retrieval units) · 105 min. Graded lab. AI-tutor: an assistant
# may explain code and errors; the scoring and the comparison are yours.
#
# The project controls lead asks questions of 60 monthly report pages from 12 projects. Many answers
# sit in charts, and the parser keeps only a chart's caption. You build a text-only index, score the
# page images with late interaction, fuse the two, and measure recall with and without images on 30
# labelled queries, by kind of query and by language.
#
# **About the image vectors.** `data/retrieval/vectors/` holds the recorded output of a stand-in for
# a vision-language embedding model, written by the course: one vector per region of each page image
# (header, body lines, table rows, chart parts), built from the words a vision model could read in
# that region, with noise, and reading small body print less well. It is not a real model and its
# recall is not a benchmark. The scoring you write is the same for a real multi-vector model.
#
# **Tasks**
# - [ ] 1 · One chart page, two views (8 min)
# - [ ] 2 · A text-only index and recall at k (15 min)
# - [ ] 3 · Late interaction over page regions (20 min)
# - [ ] 4 · One vector per page instead (10 min)
# - [ ] 5 · Recall by kind of query and language (15 min)
# - [ ] 6 · Fuse the two rankings (15 min)
# - [ ] 7 · What the image index costs (10 min)
# - [ ] 8 · Write the comparison (12 min)
# - [ ] ✱ Stretch · Route each query to text, images or both, and score the router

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

import pandas as pd
import docai as U

R = U.DATA / "retrieval"
PAGES = pd.DataFrame(U.read_jsonl(R / "pages.jsonl"))
QUERIES = U.read_jsonl(R / "queries.jsonl")
TEXT = {p: U.read_text(R / "text" / f"{p}.txt") for p in PAGES.page}
PV = U.read_json(R / "vectors" / "pages.json")
QV = U.read_json(R / "vectors" / "queries.json")
PAGE_VECS = {p: [[x / 127 for x in v] for v in vs] for p, vs in PV["vectors"].items()}
QUERY_VECS = {q: [[x / 127 for x in v] for v in vs] for q, vs in QV["vectors"].items()}
print(len(PAGES), "pages ·", len(QUERIES), "queries ·", pd.Series([q["kind"] for q in QUERIES]).value_counts().to_dict())
print("regions per page:", pd.Series({p: len(v) for p, v in PAGE_VECS.items()}).describe()[["min", "mean", "max"]].round(1).to_dict())

# %% [markdown]
# ## 1 · One chart page, two views (8 min)
#
# Look at a progress-curve page, then at what the parser kept. Then read a chart query. Which words of
# the query does the parsed text hold?

# %%
pid = PAGES[PAGES.kind == "progress"].page.iloc[0]
U.show(R / "pages" / f"{pid}.svg", width=380)
print(TEXT[pid])
print("regions:", PV["regions"][pid])
print(next(q for q in QUERIES if q["kind"] == "chart")["text"])

# %% [markdown]
# ## 2 · A text-only index and recall at k (15 min)
#
# `U.BM25` is a small lexical index (lexical search in depth is DEV-LLM-203). Recall at k is the share
# of a query's relevant pages found in its top k; averaged over queries.
#
# ✏️ **Exercise** · `recall_at_k(ranked_ids, relevant_ids, k)`.

# %%
def recall_at_k(ranked, relevant, k) -> float:
    # BEGIN SOLUTION
    rel = set(relevant)
    return len(rel & set(ranked[:k])) / len(rel)
    # END SOLUTION

# %%
try:
    U.check(recall_at_k(["a", "b", "c"], ["c"], 2) == 0.0 and recall_at_k(["a", "b", "c"], ["c"], 3) == 1.0, "recall at k on a toy ranking")
except NotImplementedError:
    recall_at_k = lambda ranked, relevant, k: float(bool(set(relevant) & set(ranked[:k])))
    print("(safety net: a hit-or-miss recall until you finish step 2)")

K = [1, 3, 5]
BM = U.BM25(TEXT)
RANK = {"text": {q["query"]: [d for d, _ in BM.search(q["text"], k=60)] for q in QUERIES}}


def recall_table(system):
    return {f"R@{k}": sum(recall_at_k(RANK[system][q["query"]], q["relevant"], k) for q in QUERIES) / len(QUERIES) for k in K}


print("text only:", {k: round(v, 3) for k, v in recall_table("text").items()})

# %% [markdown]
# ## 3 · Late interaction over page regions (20 min)
#
# A multi-vector model keeps one vector per query token and one per page region. The page's score is
# the sum, over the query vectors, of the best dot product with any region of the page (MaxSim, the
# scoring of ColBERT and ColPali).
#
# ✏️ **Exercise** · `maxsim(query_vecs, page_vecs)` with plain Python lists.

# %%
def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def maxsim(query_vecs, page_vecs) -> float:
    # BEGIN SOLUTION
    return sum(max(dot(q, p) for p in page_vecs) for q in query_vecs)
    # END SOLUTION

# %%
try:
    U.check(abs(maxsim([[1, 0], [0, 1]], [[1, 0], [0.5, 0.5]]) - 1.5) < 1e-9, "MaxSim on a toy pair")
except NotImplementedError:
    maxsim = lambda qv, pv: dot([sum(c) for c in zip(*qv)], [sum(c) for c in zip(*pv)])
    print("(safety net: a pooled score until you finish step 3)")


def rank_images(score):
    return {q["query"]: sorted(PAGE_VECS, key=lambda p: (-score(QUERY_VECS[q["query"]], PAGE_VECS[p]), p)) for q in QUERIES}


RANK["images"] = rank_images(maxsim)
print("images (multi-vector):", {k: round(v, 3) for k, v in recall_table("images").items()})

# %% [markdown]
# ## 4 · One vector per page instead (10 min)
#
# The cheaper design keeps one vector per page and one per query (the mean of their vectors).
#
# ✏️ **Exercise** · `pooled_score(query_vecs, page_vecs)`: the dot product of the two means.

# %%
def mean_vec(vs):
    return [sum(c) / len(vs) for c in zip(*vs)]


def pooled_score(query_vecs, page_vecs) -> float:
    # BEGIN SOLUTION
    return dot(mean_vec(query_vecs), mean_vec(page_vecs))
    # END SOLUTION

# %%
try:
    RANK["images_pooled"] = rank_images(pooled_score)
except NotImplementedError:
    RANK["images_pooled"] = RANK["images"]
    print("(safety net: pooled ranking equals the multi-vector one until you finish step 4)")
print("images (one vector):", {k: round(v, 3) for k, v in recall_table("images_pooled").items()})

# %% [markdown]
# ## 5 · Recall by kind of query and language (15 min)
#
# A mean over 30 queries hides where each index fails. Break recall at 3 down by kind (text, table,
# chart) and by language.

# %%
def breakdown(systems, k=3):
    rows = []
    for q in QUERIES:
        for s in systems:
            rows.append({"system": s, "kind": q["kind"], "lang": q["lang"], "query": q["query"],
                         f"R@{k}": recall_at_k(RANK[s][q["query"]], q["relevant"], k)})
    return pd.DataFrame(rows)


BD = breakdown(["text", "images", "images_pooled"])
print(BD.pivot_table(index="kind", columns="system", values="R@3", aggfunc="mean").round(3), "\n")
print(BD.pivot_table(index="lang", columns="system", values="R@3", aggfunc="mean").round(3))

# %% [markdown]
# **Look at** the chart queries under text-only. What did BM25 return instead, and why? Print the top
# page of one failed chart query and read its text.

# %% [markdown]
# ## 6 · Fuse the two rankings (15 min)
#
# Reciprocal rank fusion adds 1 / (k + rank) from each ranking (k = 60 is the usual constant). It
# needs no score calibration between a lexical score and a dot product.
#
# ✏️ **Exercise** · `rrf(rankings, k=60)` takes a list of ranked id lists and returns one fused list.

# %%
def rrf(rankings, k=60):
    # BEGIN SOLUTION
    score = {}
    for ranked in rankings:
        for r, d in enumerate(ranked, start=1):
            score[d] = score.get(d, 0.0) + 1 / (k + r)
    return sorted(score, key=lambda d: (-score[d], d))
    # END SOLUTION

# %%
try:
    U.check(rrf([["a", "b"], ["b", "a"]])[0] in ("a", "b") and rrf([["a", "b"], ["b", "c"]])[0] == "b", "RRF on toy rankings")
    RANK["fused"] = {q: rrf([RANK["text"][q], RANK["images"][q]]) for q in RANK["text"]}
except NotImplementedError:
    RANK["fused"] = RANK["images"]
    print("(safety net: fused equals images until you finish step 6)")
SYSTEMS = ["text", "images", "images_pooled", "fused"]
SUMMARY = pd.DataFrame({s: recall_table(s) for s in SYSTEMS}).T.round(3)
print(SUMMARY)
BD = breakdown(SYSTEMS)
BY_KIND = BD.pivot_table(index="kind", columns="system", values="R@3", aggfunc="mean").round(3)[SYSTEMS]
print(BY_KIND)

# %% [markdown]
# ## 7 · What the image index costs (10 min)
#
# Count what each index stores for these 60 pages, at 2 bytes a number (16-bit floats) for the
# vectors. Multi-vector models on real pages keep hundreds to about a thousand patch vectors a page;
# the stand-in keeps one per region, so scale your number before you quote it.
#
# ✏️ **Exercise** · `index_bytes()` returns a dict: text (the UTF-8 bytes of the parsed text),
# multi-vector and one-vector (number of vectors × dimension × 2).

# %%
def index_bytes():
    # BEGIN SOLUTION
    dim = PV["dim"]
    return {"text": sum(len(t.encode("utf-8")) for t in TEXT.values()),
            "multi-vector": sum(len(v) for v in PAGE_VECS.values()) * dim * 2,
            "one-vector": len(PAGE_VECS) * dim * 2}
    # END SOLUTION

# %%
try:
    SIZES = index_bytes()
    print({k: f"{v/1024:.1f} KiB" for k, v in SIZES.items()})
    U.check(SIZES["multi-vector"] > SIZES["one-vector"], "multi-vector storage grows with regions per page")
except NotImplementedError:
    SIZES = {}
    print("(safety net: no sizes until you finish step 7)")

# %% [markdown]
# ## 8 · Write the comparison (12 min)
#
# The evidence for this lab: recall with and without images. The cell writes your tables to
# `out/2.1_recall.csv` and a skeleton note to `out/2.1_comparison.md`; complete the note: which index
# answers which kind of question, what fusion adds, what the image index costs, and when you would
# not build it.

# %%
U.OUT.mkdir(exist_ok=True)
out = SUMMARY.copy()
for kind in BY_KIND.index:
    out[f"R@3 {kind}"] = BY_KIND.loc[kind]
out.to_csv(U.OUT / "2.1_recall.csv")
(U.OUT / "2.1_comparison.md").write_text("\n".join([
    "# Text-only against image retrieval · report pages", "",
    "Stand-in image vectors (course-made); 60 synthetic pages; 30 queries.", "",
    SUMMARY.to_string(), "", "Recall at 3 by kind of query:", "", BY_KIND.to_string(), "",
    f"Index sizes: {SIZES}", "", "## What I conclude", "", "- ...", ""]), encoding="utf-8")
U.check(set(SUMMARY.index) == set(SYSTEMS), "recall for every system")
U.log_run("2.1", recall=SUMMARY.to_dict(orient="index"), recall_at_3_by_kind=BY_KIND.to_dict())

# %% [markdown]
# ## ✱ Stretch · Route each query
#
# Searching both indexes doubles the work. Write a rule that sends a query to text, images or both
# from its words alone (a chart word such as curve, chart or peak, a number with month), score the
# routed system, and count how many image searches it saves.

# %% [markdown]
# ## Checkpoint
#
# 1. Why does text-only retrieval miss the chart queries even with a perfect lexical index?
#    <details><summary>Answer</summary>The words the query needs were never indexed: the parser kept the caption and dropped what the chart shows, so no ranking function can find them.</details>
# 2. MaxSim and the pooled vector see the same regions. Why does pooling lose queries?
#    <details><summary>Answer</summary>The mean blends the one region that matches with every region that does not; MaxSim lets each query token find its best region.</details>
# 3. Fusion helps here. When would you still not build the image index?
#    <details><summary>Answer</summary>When the questions are answered by text and tables, or the storage and the embedding cost per page outweigh the queries it rescues: measure the share of chart questions first.</details>
#
# **Carry forward:** `out/2.1_recall.csv`, `out/2.1_comparison.md` and the line in `out/run_log.jsonl`.
