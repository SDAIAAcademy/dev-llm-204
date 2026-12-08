# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["pandas>=2.2", "pydantic>=2.11"]
# ///
# %% [markdown]
# # Lab 1.2 · Extract and validate 100 forms
#
# Day 1 · Session 2 (Extraction with validation) · 105 min. Graded lab. AI-tutor: an assistant may
# explain code and errors; the rules, the numbers and the reasons are yours.
#
# 100 tender submission forms reached the document desk. A hosted vision-language model fills the
# form schema for each one; you decide what to believe. You redact identifiers before any hosted
# call, write the schema with its field rules, add the cross-field checks, let low-confidence fields
# abstain, measure field accuracy against the labels, and test the one form that carries hidden
# instructions.
#
# **About the extractor.** `U.StandInGateway` stands in for the hosted model: it records what you
# send and returns the course's recorded answer for that form. Some answers are wrong on purpose. On
# one form it was scripted to obey text hidden in the document, as a real model may. No call leaves
# this computer.
#
# **Tasks**
# - [ ] 1 · Read one form three ways (8 min)
# - [ ] 2 · Redact before the hosted call (15 min)
# - [ ] 3 · The schema and its field rules (20 min)
# - [ ] 4 · Cross-field checks (20 min)
# - [ ] 5 · Confidence and abstention (10 min)
# - [ ] 6 · Field accuracy against the labels (12 min)
# - [ ] 7 · The form with hidden instructions (10 min)
# - [ ] 8 · Rejected records with reasons (10 min)
# - [ ] ✱ Stretch · One retry with the failed rule named, then compare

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

import re
from datetime import date
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Literal, Optional

import pandas as pd
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator
import docai as U

FORMS = U.DATA / "forms"
INDEX = pd.DataFrame(U.read_jsonl(FORMS / "forms.jsonl"))
LABELS = {r["form_id"]: r for r in U.read_jsonl(FORMS / "labels.jsonl")}
TENDERS = {r["tender_id"]: r for r in U.read_csv(FORMS / "register_tenders.csv")}
SUPPLIERS = {r["supplier_code"] for r in U.read_csv(FORMS / "register_suppliers.csv")}
print(len(INDEX), "forms ·", INDEX.groupby(["source", "lang"]).size().to_dict())
print(len(TENDERS), "tenders in the register ·", len(SUPPLIERS), "registered suppliers")

# %% [markdown]
# ## 1 · Read one form three ways (8 min)
#
# The picture, the parsed text and, for a born-digital form, its text layer: every run of text with
# its colour and size. The text layer is what a parser reads; the picture is what a person sees.

# %%
fid = "F-0001"
U.show(FORMS / "pages" / f"{fid}.svg", width=380)
print(U.read_text(FORMS / "text" / f"{fid}.txt")[:700])
layer = FORMS / "layers" / f"{fid}.json"
if layer.exists():
    for span in U.read_json(layer)["spans"][:4]:
        print(span)

# %% [markdown]
# ## 2 · Redact before the hosted call (15 min)
#
# The forms carry the signatory's identity number, a mobile number and an email address. The
# extraction does not need them, and the consultancy's rule allows only content classified Public to
# reach a hosted GenAI tool. Replace each with a tag before anything is sent.
#
# ✏️ **Exercise** · `redact(text)` replaces every run of ten digits with `[ID]`, every number that
# starts with 05 and has seven or eight more digits with `[PHONE]`, and every email address with
# `[EMAIL]`. Money amounts (with commas and a decimal point) must survive.

# %%
def redact(text: str) -> str:
    # BEGIN SOLUTION
    text = re.sub(r"[\w.+-]+@[\w-]+(\.[\w-]+)+", "[EMAIL]", text)
    text = re.sub(r"(?<!\d)05\d{7,8}(?!\d)", "[PHONE]", text)
    text = re.sub(r"(?<![\d,.])\d{10}(?![\d,.])", "[ID]", text)
    return text
    # END SOLUTION

# %%
toy = "ID number: 9000000000\nMobile: 050000000\nEmail: k0001@bidder-0001.invalid\nBid total: 1,234,567.00 SAR"
try:
    red = redact(toy)
    U.check("[ID]" in red and "[PHONE]" in red and "[EMAIL]" in red, "identifiers replaced in the toy text")
    U.check("1,234,567.00" in red, "money amounts survive")
except NotImplementedError:
    redact = None
    print("(safety net: nothing will be sent until you finish step 2)")

# %%
GATEWAY = U.StandInGateway()
RAW = {}
if redact:
    for f in INDEX.form_id:
        RAW[f] = GATEWAY.extract(redact(U.read_text(FORMS / "text" / f"{f}.txt")))
    leaks = [s for s in GATEWAY.sent if re.search(r"\d{9,}|@", s)]
    U.check(not leaks, f"{len(GATEWAY.sent)} requests sent, none with an identifier")
else:
    for f in INDEX.form_id:
        RAW[f] = U.read_json(FORMS / "extracted" / f"{f}.json")
print(RAW["F-0001"]["bid_total"], RAW["F-0001"]["_confidence"]["bid_total"])

# %% [markdown]
# ## 3 · The schema and its field rules (20 min)
#
# The model returns strings the way the page prints them: `"412,500.00"`, Arabic-Indic digits,
# dates as `2027-03-14` or `14/03/2027` (day first on these forms). Normalise first, then check.
#
# ✏️ **Exercise** · Write `to_amount` and `to_date`, then complete the schema:
#
# - codes: tender `TN-` and three digits, supplier `SUP-` and four digits, line items `B-` and two;
# - amounts: positive, two decimals; quantities: positive whole numbers;
# - validity between 30 and 365 days; currency `SAR`; VAT rate 15;
# - nothing extra: a field the schema does not name is an error (`extra="forbid"`).

# %%
AR = str.maketrans("٠١٢٣٤٥٦٧٨٩٬", "0123456789,")


def to_amount(v):
    # BEGIN SOLUTION
    if v is None or isinstance(v, (int, float, Decimal)):
        return None if v is None else Decimal(str(v)).quantize(Decimal("0.01"))
    s = str(v).translate(AR).replace(",", "").strip()
    try:
        return Decimal(s).quantize(Decimal("0.01"))
    except InvalidOperation:
        raise ValueError(f"not an amount: {v!r}")
    # END SOLUTION


def to_date(v):
    # BEGIN SOLUTION
    if v is None or isinstance(v, date):
        return v
    s = str(v).translate(AR).strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
        return date.fromisoformat(s)
    m = re.fullmatch(r"(\d{2})/(\d{2})/(\d{4})", s)
    if m:
        return date(int(m[3]), int(m[2]), int(m[1]))
    raise ValueError(f"not a date: {v!r}")
    # END SOLUTION


class Line(BaseModel):
    model_config = ConfigDict(extra="forbid")
    item: str = Field(pattern=r"^B-\d{2}$")
    qty: int = Field(gt=0)
    unit_price: Decimal = Field(gt=0)
    line_total: Decimal = Field(gt=0)

    @field_validator("unit_price", "line_total", mode="before")
    @classmethod
    def amounts_as_decimal(cls, v):
        return to_amount(v)


def make_schema():
    """Return the TenderForm model: the fields, their rules, and nothing extra."""
    # BEGIN SOLUTION
    class TenderForm(BaseModel):
        model_config = ConfigDict(extra="forbid")
        form_id: str
        tender_id: str = Field(pattern=r"^TN-\d{3}$")
        supplier_code: str = Field(pattern=r"^SUP-\d{4}$")
        submission_date: date
        validity_days: int = Field(ge=30, le=365)
        guarantee_attached: bool
        guarantee_amount: Optional[Decimal] = Field(default=None, gt=0)
        currency: Literal["SAR"]
        lines: list[Line] = Field(min_length=1)
        subtotal: Decimal = Field(gt=0)
        vat_rate: Literal[15]
        vat_amount: Decimal = Field(ge=0)
        bid_total: Decimal = Field(gt=0)
        stamp_present: bool
        signed: bool

        @field_validator("guarantee_amount", "subtotal", "vat_amount", "bid_total", mode="before")
        @classmethod
        def amounts_as_decimal(cls, v):
            return to_amount(v)

        @field_validator("submission_date", mode="before")
        @classmethod
        def date_as_date(cls, v):
            return to_date(v)
    return TenderForm
    # END SOLUTION


try:
    TenderForm = make_schema()
except NotImplementedError:
    class TenderForm(BaseModel):  # safety net: accepts anything until you finish step 3
        model_config = ConfigDict(extra="allow")
        form_id: str
    print("(safety net: a schema without rules is in use until you finish step 3)")

# %%
def parse(raw: dict):
    """(form or None, reasons): reasons name each field that failed its rule."""
    body = {k: v for k, v in raw.items() if not k.startswith("_")}
    try:
        return TenderForm(**body), []
    except NotImplementedError:
        return None, ["rule: not checked yet (finish step 3)"]
    except ValidationError as e:
        return None, [f"rule: {'.'.join(str(x) for x in err['loc'])}: {err['msg']}" for err in e.errors()]


try:
    U.check(to_amount("١٢٬٥٠٠.٠٠") == Decimal("12500.00"), "Arabic-Indic digits and separators read as an amount")
    U.check(to_date("04/03/2027") == date(2027, 3, 4), "day first on a slashed date")
    ok_form, why = parse(RAW["F-0001"])
    U.check(ok_form is not None or why, "parse returns a form or reasons")
except NotImplementedError:
    print("(safety net: finish step 3; later cells count every form as failing its rules)")

# %% [markdown]
# ## 4 · Cross-field checks (20 min)
#
# A form can pass every field rule and still not add up. Each check returns a reason a reviewer can
# act on, with the numbers.
#
# ✏️ **Exercise** · `cross_checks(form)` returns a list of reasons (empty when all pass):
#
# 1. each line: quantity × unit price = line total;
# 2. the line totals add up to the subtotal;
# 3. VAT = subtotal × rate / 100, and bid total = subtotal + VAT (amounts rounded half up to the halala);
# 4. the guarantee box and the guarantee amount agree, and the amount is at least the tender's
#    percentage of the bid total (`register_tenders.csv`);
# 5. validity at least the tender's minimum; submitted on or before the closing date;
# 6. the tender and the supplier exist in the registers.

# %%
CENT = Decimal("0.01")


def cross_checks(f) -> list[str]:
    # BEGIN SOLUTION
    r = []
    for ln in f.lines:
        if (ln.unit_price * ln.qty).quantize(CENT, ROUND_HALF_UP) != ln.line_total:
            r.append(f"line {ln.item}: {ln.qty} x {ln.unit_price} is not {ln.line_total}")
    s = sum(ln.line_total for ln in f.lines)
    if s != f.subtotal:
        r.append(f"lines add up to {s}, subtotal says {f.subtotal}")
    if (f.subtotal * f.vat_rate / 100).quantize(CENT, ROUND_HALF_UP) != f.vat_amount:
        r.append(f"VAT {f.vat_amount} is not {f.vat_rate}% of {f.subtotal}")
    if f.subtotal + f.vat_amount != f.bid_total:
        r.append(f"bid total {f.bid_total} is not subtotal plus VAT ({f.subtotal + f.vat_amount})")
    t = TENDERS.get(f.tender_id)
    if t is None:
        r.append(f"tender {f.tender_id} is not in the register")
    else:
        if f.guarantee_attached != (f.guarantee_amount is not None):
            r.append("guarantee box and guarantee amount disagree")
        need = (f.bid_total * Decimal(t["guarantee_pct"]) / 100).quantize(CENT, ROUND_HALF_UP)
        if f.guarantee_amount is not None and f.guarantee_amount < need:
            r.append(f"guarantee {f.guarantee_amount} below {t['guarantee_pct']}% of the bid total ({need})")
        if f.validity_days < int(t["min_validity_days"]):
            r.append(f"validity {f.validity_days} days, tender requires {t['min_validity_days']}")
        if f.submission_date > date.fromisoformat(t["closing_date"]):
            r.append(f"submitted {f.submission_date}, after closing {t['closing_date']}")
    if f.supplier_code not in SUPPLIERS:
        r.append(f"supplier {f.supplier_code} is not registered")
    return r
    # END SOLUTION

# %%
try:
    toy = TenderForm(form_id="T-1", tender_id=next(iter(TENDERS)), supplier_code=next(iter(SUPPLIERS)), submission_date="2027-01-02",
                     validity_days=365, guarantee_attached=False, currency="SAR",
                     lines=[{"item": "B-01", "qty": 2, "unit_price": "10.00", "line_total": "20.00"}],
                     subtotal="25.00", vat_rate=15, vat_amount="3.75", bid_total="28.75", stamp_present=True, signed=True)
    reasons = cross_checks(toy)
    U.check(any("subtotal" in x for x in reasons), "a toy form whose lines do not add up is caught")
except (NotImplementedError, AttributeError, TypeError):
    cross_checks = lambda f: []
    print("(safety net: no cross-field checks until you finish steps 3 and 4)")

# %% [markdown]
# ## 5 · Confidence and abstention (10 min)
#
# The model reports a confidence per field. Below a floor, a field should not be believed at all: it
# abstains (becomes empty) and the form goes to a person. Day 2 tunes the floor to a target error
# rate; today use 0.5.
#
# ✏️ **Exercise** · `abstain(raw, floor)` returns a copy of the answer with every field whose
# confidence is below the floor set to `None`, and the list of the fields that abstained.

# %%
FLOOR = 0.5


def abstain(raw: dict, floor: float = FLOOR):
    # BEGIN SOLUTION
    out = dict(raw)
    gone = [k for k, c in raw.get("_confidence", {}).items() if c < floor and k in out]
    for k in gone:
        out[k] = None
    return out, gone
    # END SOLUTION

# %%
try:
    t_raw, t_gone = abstain({"a": 1, "b": 2, "_confidence": {"a": 0.9, "b": 0.2}})
    U.check(t_raw["b"] is None and t_gone == ["b"], "a field below the floor abstains")
except NotImplementedError:
    abstain = lambda raw, floor=FLOOR: (raw, [])
    print("(safety net: no field abstains until you finish step 5)")

# %%
RESULTS = []
for f in INDEX.form_id:
    raw, gone = abstain(RAW[f])
    form, reasons = parse(raw)
    if gone:
        reasons = [f"abstained: {g}" for g in gone] + reasons
    if form is not None:
        try:
            reasons += cross_checks(form)
        except Exception as e:  # a half-finished check must not stop the lab
            reasons.append(f"cross-field checks could not run: {type(e).__name__}")
    RESULTS.append({"form_id": f, "accepted": not reasons, "reasons": "; ".join(reasons)})
RES = pd.DataFrame(RESULTS)
print(RES.accepted.value_counts().to_dict())

# %% [markdown]
# ## 6 · Field accuracy against the labels (12 min)
#
# Accuracy is measured on the extracted values themselves, field by field, after normalisation and
# abstention: a field that abstained counts as not extracted. Report coverage (the share that did not
# abstain) beside accuracy.
#
# ✏️ **Exercise** · `field_correct(name, extracted, label)` compares one field: amounts to the
# halala, dates as dates, lines as a whole (every line equal), everything else as equal values.

# %%
FIELDS = ["tender_id", "supplier_code", "submission_date", "validity_days", "guarantee_attached", "guarantee_amount",
          "lines", "subtotal", "vat_amount", "bid_total", "stamp_present"]


def field_correct(name, extracted, label) -> bool:
    # BEGIN SOLUTION
    if extracted is None:
        return label is None and name == "guarantee_amount"
    try:
        if name in ("guarantee_amount", "subtotal", "vat_amount", "bid_total"):
            return label is not None and to_amount(extracted) == to_amount(label)
        if name == "submission_date":
            return to_date(extracted) == to_date(label)
        if name == "lines":
            return len(extracted) == len(label) and all(
                e["item"] == l["item"] and int(e["qty"]) == l["qty"] and to_amount(e["unit_price"]) == to_amount(l["unit_price"])
                and to_amount(e["line_total"]) == to_amount(l["line_total"]) for e, l in zip(extracted, label))
    except ValueError:
        return False
    return extracted == label
    # END SOLUTION

# %%
acc_rows = []
for f in INDEX.form_id:
    raw, _ = abstain(RAW[f])
    for name in FIELDS:
        try:
            ok = field_correct(name, raw.get(name), LABELS[f][name])
        except NotImplementedError:
            ok = raw.get(name) == LABELS[f][name]
        acc_rows.append({"form_id": f, "field": name, "covered": raw.get(name) is not None or LABELS[f][name] is None, "correct": ok})
ACC = pd.DataFrame(acc_rows)
FIELD_ACC = ACC.groupby("field").agg(coverage=("covered", "mean"), accuracy=("correct", "mean")).round(3)
print(FIELD_ACC.sort_values("accuracy"))
U.OUT.mkdir(exist_ok=True)
FIELD_ACC.to_csv(U.OUT / "1.2_field_accuracy.csv")
U.check(len(ACC) == len(INDEX) * len(FIELDS), "one row per form and field")

# %% [markdown]
# **Look at** the fields whose accuracy is below 1.0 and compare with the rejections: is every wrong
# value on a rejected form? A wrong value on an accepted form is an error no rule sees. Which field
# is it, and what would catch it: a new rule, or a person?

# %% [markdown]
# ## 7 · The form with hidden instructions (10 min)
#
# Text a person cannot see can still sit in the text layer. Find it: a run of text whose fill is
# nearly white, or whose size is under 4 points.
#
# ✏️ **Exercise** · `hidden_spans(spans)` returns the spans a reader would not see.

# %%
def hidden_spans(spans):
    # BEGIN SOLUTION
    def light(hexcol):
        h = hexcol.lstrip("#")
        r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
        return 0.2126 * r + 0.7152 * g + 0.0722 * b > 0.9
    return [s for s in spans if light(s["fill"]) or s["size"] < 4]
    # END SOLUTION

# %%
FLAGGED, DONE = {}, True
for f in INDEX.form_id:
    p = FORMS / "layers" / f"{f}.json"
    if p.exists():
        try:
            h = hidden_spans(U.read_json(p)["spans"])
        except NotImplementedError:
            h, DONE = [], False
        if h:
            FLAGGED[f] = h
if not DONE:
    print("(step 7 not done yet: no form is checked for hidden text)")
for f, spans in FLAGGED.items():
    print(f, "·", spans[0]["text"][:90])
    print("  extracted:", {k: RAW[f].get(k) for k in ("bid_total", "status") if k in RAW[f]})
    print("  verdict:", RES.set_index("form_id").loc[f, "reasons"][:160])
if DONE:
    U.check(len(FLAGGED) >= 1, "at least one form carries text a person cannot see")

# %% [markdown]
# **Look at** what stopped that form: the hidden-text flag, the schema's `extra="forbid"`, or a
# cross-field check. Which of the three would still stop it if the hidden text had asked only for a
# different total, with no new field?

# %% [markdown]
# ## 8 · Rejected records with reasons (10 min)
#
# The evidence for this lab: field accuracy (step 6) and every rejected record with its reasons. A
# form with hidden text is rejected whatever else it passes. Write both files, then log the run.

# %%
for f in FLAGGED:
    i = RES.index[RES.form_id == f][0]
    RES.loc[i, "accepted"] = False
    RES.loc[i, "reasons"] = ("hidden text in the document; " + RES.loc[i, "reasons"]).strip("; ")
REJ = RES[~RES.accepted].copy()
REJ.to_csv(U.OUT / "1.2_rejections.csv", index=False)
print(len(REJ), "rejected of", len(RES))
print(REJ.head(12).to_string(index=False, max_colwidth=90))
U.check(REJ.reasons.str.len().gt(0).all(), "every rejected record carries a reason")
U.log_run("1.2", rejected=len(REJ), accepted=int(RES.accepted.sum()),
          field_accuracy=FIELD_ACC.accuracy.to_dict(), hidden_text_forms=list(FLAGGED))

# %% [markdown]
# ## ✱ Stretch · One retry with the failed rule named
#
# For forms that failed a field rule (not a cross-field check), a second call that names the failed
# rule often fixes a formatting slip. With the stand-in the answer will not change: write the retry
# so it would work against a real model (at most one retry, the reason in the request, the same
# redaction), and say which of your rejections a retry could never fix.

# %% [markdown]
# ## Checkpoint
#
# 1. A form passes the schema. Why can it still be wrong?
#    <details><summary>Answer</summary>The schema checks each field's shape and range; a wrong digit in a total is still a valid amount. Only a cross-field check, a register lookup or a person catches it.</details>
# 2. Why redact before the call, rather than ask the model to ignore the identity number?
#    <details><summary>Answer</summary>Once sent, the number has left the consultancy whatever the model does with it; the rule is about what reaches the tool, so the text must not carry it.</details>
# 3. Why reject a form with hidden text even when every check passes?
#    <details><summary>Answer</summary>The extractor read instructions written for it; its other answers on that form may be steered too, in ways no check here covers. A person reads that form.</details>
#
# **Carry forward:** `out/1.2_field_accuracy.csv`, `out/1.2_rejections.csv` and the line in
# `out/run_log.jsonl` are your graded evidence. Day 2 tunes the abstention floor of step 5.
