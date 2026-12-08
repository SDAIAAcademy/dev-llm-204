# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["pandas>=2.2"]
# ///
# %% [markdown]
# # Lab 2.2 · Add a review queue
#
# Day 2 · Session 2 (Confidence, abstention and review) · 105 min. Graded lab. AI-tutor: an assistant
# may explain code and errors; the threshold and its justification are yours.
#
# 600 supplier invoices, eight fields each, came out of the extractor with a confidence per field and
# the result of the field rules. The head of contracts and payments set a target: at most 1 wrong
# value in 100 among the fields that go straight through. You build the routing that meets it with
# the least review work: choose thresholds on one half of the invoices, report on the other half,
# price the queue in reviewer minutes, and justify the threshold in writing.
#
# **About the data.** `data/review/fields.csv` was written by the course: a stand-in extractor's
# confidence and correctness per field, simulated with a calibration chosen per segment. The method
# carries to real logs; the numbers do not.
#
# **Tasks**
# - [ ] 1 · The policy and the fields (8 min)
# - [ ] 2 · Error and automation at one threshold (15 min)
# - [ ] 3 · The curve, on the tuning half (15 min)
# - [ ] 4 · Is a confidence of 0.9 right nine times in ten? (15 min)
# - [ ] 5 · Rules first, then a threshold per segment (17 min)
# - [ ] 6 · Report on the half you did not tune on (10 min)
# - [ ] 7 · The queue in reviewer minutes (10 min)
# - [ ] 8 · Justify the threshold in writing (15 min)
# - [ ] ✱ Stretch · Route whole documents, not fields, and compare the cost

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

RV = U.DATA / "review"
POLICY = U.read_json(RV / "policy.json")
F = pd.read_csv(RV / "fields.csv")
F["rule_ok"] = F.rule_ok.astype(bool)
F["correct"] = F.correct.astype(bool)
F["segment"] = F.source + "/" + F.writing + "/" + F.lang
TUNE, REPORT = F[F.split == "tune"].copy(), F[F.split == "report"].copy()
TARGET = POLICY["target_error_rate"]

# %% [markdown]
# ## 1 · The policy and the fields (8 min)
#
# Read the policy, then look at the fields: how many abstained (no confidence), how many failed a
# rule, how often the extractor is wrong overall. The overall error rate is what you would ship with
# no review at all.

# %%
print(POLICY)
print(len(F), "fields ·", F.doc_id.nunique(), "invoices")
print("abstained:", int(F.confidence.isna().sum()), "· failed a rule:", int((~F.rule_ok).sum()),
      "· wrong overall:", round(1 - F.correct.mean(), 4))
print(F.groupby("segment").size())

# %% [markdown]
# ## 2 · Error and automation at one threshold (15 min)
#
# A field goes straight through when its confidence is at or above the threshold; every other field
# goes to a person. Automation rate: the share of fields that went through. Error rate: the share of
# the fields that went through that are wrong. (A reviewed field is assumed corrected.)
#
# ✏️ **Exercise** · `route(df, t)` returns a boolean Series, True for straight through (an abstained
# field never goes through); `rates(df, auto)` returns `(automation_rate, error_rate)`.

# %%
def route(df, t):
    # BEGIN SOLUTION
    return df.confidence.notna() & (df.confidence >= t)
    # END SOLUTION


def rates(df, auto):
    # BEGIN SOLUTION
    n_auto = int(auto.sum())
    err = float((~df.correct[auto]).sum() / n_auto) if n_auto else 0.0
    return n_auto / len(df), err
    # END SOLUTION

# %%
toy = pd.DataFrame({"confidence": [0.99, 0.8, None, 0.95], "correct": [True, False, True, False]})
try:
    a, e = rates(toy, route(toy, 0.9))
    U.check(a == 0.5 and e == 0.5, "two of four fields go through, one of them wrong")
except NotImplementedError:
    route = lambda df, t: df.confidence.notna() & (df.confidence >= t)
    rates = lambda df, auto: (auto.mean(), float((~df.correct[auto]).mean()) if auto.any() else 0.0)
    print("(safety net: given routing until you finish step 2)")
print("threshold 0.9 on the tuning half:", tuple(round(x, 4) for x in rates(TUNE, route(TUNE, 0.9))))

# %% [markdown]
# ## 3 · The curve, on the tuning half (15 min)
#
# Sweep the threshold and pick the lowest one whose error rate meets the target: the lowest threshold
# sends the most fields straight through.
#
# ✏️ **Exercise** · `lowest_threshold(df, target, grid)` returns the lowest threshold in the grid
# whose error rate is at or below the target.

# %%
GRID = [round(0.5 + i * 0.005, 3) for i in range(100)]


def lowest_threshold(df, target, grid=GRID, auto_fn=None):
    auto_fn = auto_fn or (lambda d, t: route(d, t))
    # BEGIN SOLUTION
    for t in grid:
        a, e = rates(df, auto_fn(df, t))
        if e <= target:
            return t
    return None
    # END SOLUTION

# %%
CURVE = pd.DataFrame([(t, *rates(TUNE, route(TUNE, t))) for t in GRID[::10]], columns=["threshold", "automation", "error"]).round(4)
print(CURVE.to_string(index=False))
try:
    T_GLOBAL = lowest_threshold(TUNE, TARGET)
except NotImplementedError:
    T_GLOBAL = 0.99
    print("(safety net: a fixed threshold until you finish step 3)")
print("one threshold for all fields:", T_GLOBAL, "·", tuple(round(x, 4) for x in rates(TUNE, route(TUNE, T_GLOBAL))))

# %% [markdown]
# ## 4 · Is a confidence of 0.9 right nine times in ten? (15 min)
#
# A threshold assumes the confidence means the same in every segment. Check: bin the confidence, and
# compare the mean confidence with the share correct, segment by segment.
#
# ✏️ **Exercise** · `reliability(df)` returns, per segment and confidence bin (0.5, 0.7, 0.8, 0.9,
# 0.95, 1.0], the count, the mean confidence and the share correct.

# %%
def reliability(df):
    # BEGIN SOLUTION
    d = df[df.confidence.notna()].copy()
    d["bin"] = pd.cut(d.confidence, [0.5, 0.7, 0.8, 0.9, 0.95, 1.0])
    return d.groupby(["segment", "bin"], observed=True).agg(n=("correct", "size"), confidence=("confidence", "mean"),
                                                            correct=("correct", "mean")).round(3)
    # END SOLUTION

# %%
try:
    REL = reliability(TUNE)
    print(REL[REL.n >= 10].to_string())
except NotImplementedError:
    REL = None
    print("(safety net: no reliability table until you finish step 4)")

# %% [markdown]
# **Look at** the bin 0.9 to 0.95 in each segment. In which segment is a 0.92 least trustworthy? That
# segment needs its own threshold, or a person every time.

# %% [markdown]
# ## 5 · Rules first, then a threshold per segment (17 min)
#
# Two refinements. A field that failed a rule goes to a person whatever its confidence. Then each
# segment gets the lowest threshold that meets the target within that segment (no threshold at all,
# so every field to a person, where none meets it).
#
# ✏️ **Exercise** · `segment_thresholds(df, target)` returns `{segment: threshold or None}` with the
# rule failures already sent to review; `route_v2(df, thresholds)` applies them.

# %%
def route_rules(df, t):
    return route(df, t) & df.rule_ok


def segment_thresholds(df, target):
    # BEGIN SOLUTION
    return {s: lowest_threshold(g, target, auto_fn=route_rules) for s, g in df.groupby("segment")}
    # END SOLUTION


def route_v2(df, thresholds):
    # BEGIN SOLUTION
    t = df.segment.map(lambda s: thresholds.get(s) if thresholds.get(s) is not None else 2.0)
    return df.confidence.notna() & (df.confidence >= t) & df.rule_ok
    # END SOLUTION

# %%
try:
    THRESHOLDS = segment_thresholds(TUNE, TARGET)
    AUTO_V2 = route_v2(TUNE, THRESHOLDS)
except NotImplementedError:
    THRESHOLDS = {s: T_GLOBAL for s in TUNE.segment.unique()}
    AUTO_V2 = route(TUNE, T_GLOBAL) & TUNE.rule_ok
    print("(safety net: the global threshold with rules until you finish step 5)")
print(THRESHOLDS)
try:
    T_RULES = lowest_threshold(TUNE, TARGET, auto_fn=route_rules)
except NotImplementedError:
    T_RULES = T_GLOBAL
COMPARE = pd.DataFrame({
    "one threshold": rates(TUNE, route(TUNE, T_GLOBAL)),
    "rules + one threshold": rates(TUNE, route_rules(TUNE, T_RULES)),
    "rules + per segment": rates(TUNE, AUTO_V2)}, index=["automation", "error"]).T.round(4)
print(COMPARE)

# %% [markdown]
# ## 6 · Report on the half you did not tune on (10 min)
#
# Thresholds chosen on the tuning half fit its noise. The number you report comes from the other half.

# %%
try:
    AUTO_REPORT = route_v2(REPORT, THRESHOLDS)
except NotImplementedError:
    AUTO_REPORT = route_rules(REPORT, T_GLOBAL)
REPORTED = pd.DataFrame({
    "one threshold": rates(REPORT, route(REPORT, T_GLOBAL)),
    "rules + one threshold": rates(REPORT, route_rules(REPORT, T_RULES)),
    "rules + per segment": rates(REPORT, AUTO_REPORT)}, index=["automation", "error"]).T.round(4)
print(REPORTED)
U.check(REPORTED.automation.between(0, 1).all(), "automation rates are shares")

# %% [markdown]
# **Look at** the error rate on the report half. Did every design keep the target? A miss by a little
# on 2,400 fields is a handful of values: say how many, and whether you would tighten the threshold or
# accept it with the head of contracts and payments.

# %% [markdown]
# ## 7 · The queue in reviewer minutes (10 min)
#
# A reviewer opens a document once (`review_minutes_per_document_opened`) and checks each routed field
# (`review_minutes_per_field`). Price a day of 300 invoices for your chosen design, from the report
# half, and compare with the reviewer minutes available.
#
# ✏️ **Exercise** · `minutes_per_day(df, auto)`.

# %%
def minutes_per_day(df, auto):
    # BEGIN SOLUTION
    routed = df[~auto]
    per_doc = POLICY["review_minutes_per_document_opened"] * routed.doc_id.nunique() + POLICY["review_minutes_per_field"] * len(routed)
    return per_doc * POLICY["invoices_per_day"] / df.doc_id.nunique()
    # END SOLUTION

# %%
CHOSEN = AUTO_REPORT
try:
    MIN = minutes_per_day(REPORT, CHOSEN)
except NotImplementedError:
    MIN = float("nan")
    print("(safety net: no cost until you finish step 7)")
print(f"review minutes a day: {MIN:.0f} of {POLICY['reviewer_minutes_per_day']} available for one reviewer")
print("documents fully straight through:", round(REPORT.assign(a=CHOSEN).groupby("doc_id").a.all().mean(), 3))

# %% [markdown]
# ## 8 · Justify the threshold in writing (15 min)
#
# The responsible-use part of this lab: the head of contracts and payments decides, and needs your
# reasons. The cell writes `out/2.2_threshold.md` with your numbers; complete it in the file, in at most
# one page:
#
# 1. The design you recommend and its thresholds; the automation and error rates on the report half.
# 2. Why not the cheaper design: which segment's confidence you would not trust, with the evidence.
# 3. What a wrong value that goes straight through costs here (a payment), and why 1 in 100 is the
#    owner's call, not yours.
# 4. What you will watch after go-live (a sample of straight-through fields checked each week), and
#    who reviews a change to a threshold.

# %%
U.OUT.mkdir(exist_ok=True)
(U.OUT / "2.2_threshold.md").write_text("\n".join([
    "# Review threshold · supplier invoices", "",
    f"Target: {TARGET} error rate among straight-through fields (set by the head of contracts and payments).", "",
    "Thresholds per segment (chosen on the tuning half):", "", str(THRESHOLDS), "",
    "Report half:", "", REPORTED.to_string(), "", f"Reviewer minutes a day: {MIN:.0f}", "",
    "## Recommendation and reasons", "", "- ...", "", "## Monitoring and change control", "", "- ...", ""]), encoding="utf-8")
REPORTED.to_csv(U.OUT / "2.2_automation_vs_error.csv")
U.log_run("2.2", thresholds=THRESHOLDS, report_half=REPORTED.to_dict(orient="index"), review_minutes_per_day=round(MIN, 1))

# %% [markdown]
# ## ✱ Stretch · Route documents, not fields
#
# Some desks route a whole invoice when any field needs a person. Compute automation (documents fully
# straight through), error rate and reviewer minutes for that design, and say when it is the better
# choice.

# %% [markdown]
# ## Checkpoint
#
# 1. Why choose the threshold on one half and report on the other?
#    <details><summary>Answer</summary>The lowest threshold that meets the target on a sample is tuned to that sample's luck; on new invoices the error rate is usually a little higher. The held-out half shows what to expect.</details>
# 2. A segment's fields are wrong far more often than their confidence says. What are the two
#    defensible choices?
#    <details><summary>Answer</summary>A higher threshold for that segment, or always a person for it; a single global threshold lets that segment's errors through on the strength of the others.</details>
# 3. Who decides the target error rate, and why not the engineer?
#    <details><summary>Answer</summary>The owner of the payment process: the target trades the cost of errors that reach payment against the cost of review, which is a business risk decision. The engineer measures and recommends.</details>
#
# **Carry forward:** `out/2.2_automation_vs_error.csv`, `out/2.2_threshold.md` and the line in
# `out/run_log.jsonl`. The capstone repeats this method on its own document type.
