"""Capstone starter: an extraction pipeline for interim payment certificates.

    uv run python capstone/starter.py                      # all 80 certificates, from labs/
    uv run python capstone/starter.py --one PATH.extracted.json [--text PATH.txt] [--layer PATH.json]

It runs as it stands and measures a pipeline that checks nothing: every field goes straight
through. Your work replaces the four places marked TODO. Tune on months 1 to 4, the only half with
labels; the assessor scores months 5 to 8 by running your `process` against labels that are not
in the repository, so keep its signature and what it returns. The data in capstone/data is synthetic,
written by the course; the extractor outputs in data/extracted are recorded from a stand-in.
Every run appends one line with a UTC timestamp to capstone/out/run_log.jsonl: commit that file.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

from pydantic import BaseModel, ConfigDict, ValidationError

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
OUT = HERE / "out"
FIELDS = ["certificate_no", "contract_code", "period_month", "work_done_to_date", "previous_certified", "this_period",
          "retention_pct", "retention_amount", "vat_amount", "net_payable", "stamp_present", "engineer_code"]
MONEY = {"work_done_to_date", "previous_certified", "this_period", "retention_amount", "vat_amount", "net_payable"}


def read_jsonl(p: Path) -> list[dict]:
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]


def contracts() -> dict[str, dict]:
    with (DATA / "contracts.csv").open(encoding="utf-8") as f:
        return {r["contract_code"]: r for r in csv.DictReader(f)}


# ---------------------------------------------------------------- 1 · before any hosted call
def redact(text: str) -> str:
    """TODO: replace personal identifiers before text leaves the machine (Lab 1.2, step 2)."""
    return text


# ---------------------------------------------------------------- 2 · schema and field rules
def to_amount(s):
    """A money string as a Decimal, or None. TODO: digits and separators in every script you meet."""
    if s is None:
        return None
    try:
        return Decimal(str(s).replace(",", ""))
    except InvalidOperation:
        raise ValueError(f"not an amount: {s!r}")


class Certificate(BaseModel):
    """TODO: field rules (formats, ranges, the register of contracts)."""
    model_config = ConfigDict(extra="forbid")
    certificate_no: str
    contract_code: str
    period_month: int
    work_done_to_date: Decimal
    previous_certified: Decimal | None
    this_period: Decimal
    retention_pct: int
    retention_amount: Decimal
    vat_amount: Decimal
    net_payable: Decimal
    stamp_present: bool
    engineer_code: str


# ---------------------------------------------------------------- 3 · cross-field checks
def cross_checks(c: Certificate, register: dict[str, dict], history: dict) -> list[str]:
    """TODO: return the reasons this certificate cannot be paid as read. `history` maps
    (contract_code, period_month) to (Certificate, its reasons) for each certificate read so far."""
    return []


# ---------------------------------------------------------------- 4 · routing
THRESHOLDS: dict[str, float] = {}  # TODO: chosen on the tuning half, written down with your reasons


def route(field: str, confidence, rule_ok: bool, segment: str) -> bool:
    """True when the field goes straight through without a person. TODO."""
    return True


# ---------------------------------------------------------------- the pipeline (no TODO below)
def hidden_text(layer: dict | None) -> list[str]:
    """Placeholder that finds nothing. Replace it with your own check (Lab 1.2, step 7)."""
    return []


def process(raw: dict, text: str, layer: dict | None, segment: str, register: dict, history: dict) -> dict:
    conf = raw.pop("_confidence", {})
    _ = redact(text)  # what a hosted call would receive
    reasons = [f"hidden text: {h[:60]}" for h in hidden_text(layer)]
    values = dict(raw)
    try:
        values = {k: (to_amount(v) if k in MONEY else v) for k, v in raw.items()}
        cert = Certificate(**values)
        reasons += cross_checks(cert, register, history)
        history[(cert.contract_code, cert.period_month)] = (cert, list(reasons))
    except (ValidationError, ValueError) as e:
        reasons.append("schema: " + str(e).splitlines()[0])
    rule_ok = not reasons
    auto = {f: route(f, conf.get(f), rule_ok, segment) for f in FIELDS}
    return {"values": {f: values.get(f) for f in FIELDS}, "reasons": reasons, "auto": auto}


def same(a, b) -> bool:
    if a is None or b is None:
        return a is None and b is None
    try:
        return Decimal(str(a)) == Decimal(str(b))
    except InvalidOperation:
        return str(a) == str(b)


def run_all() -> tuple[dict, dict]:
    """Runs the pipeline on the 80 certificates in order; returns the results and the history it built.

    The tuning half (months 1 to 4) has labels in data/labels.jsonl, so it gets field accuracy and the
    error rate among straight-through fields. The report half (months 5 to 8) has no public labels:
    it gets the automation rate and the rejected certificates here, and the assessor scores its
    accuracy and error rate against labels kept off the repository, by running your `process`."""
    register, history = contracts(), {}
    labels = {r["file"]: r for r in read_jsonl(DATA / "labels.jsonl")}
    rows = []
    for meta in read_jsonl(DATA / "files.jsonl"):
        fid = meta["file"]
        raw = json.loads((DATA / "extracted" / f"{fid}.json").read_text(encoding="utf-8"))
        layer_p = DATA / "layers" / f"{fid}.json"
        layer = json.loads(layer_p.read_text(encoding="utf-8")) if layer_p.exists() else None
        text = (DATA / "text" / f"{fid}.txt").read_text(encoding="utf-8")
        r = process(raw, text, layer, f"{meta['source']}/{meta['lang']}", register, history)
        half = "tune" if fid in labels else "report"
        for f in FIELDS:
            rows.append({"file": fid, "half": half, "field": f, "auto": r["auto"][f], "rejected": bool(r["reasons"]),
                         "correct": same(r["values"].get(f), labels[fid][f]) if fid in labels else None})
    out = {}
    for half in ("tune", "report"):
        h = [x for x in rows if x["half"] == half]
        auto = [x for x in h if x["auto"]]
        out[half] = {"fields": len(h), "automation_rate": round(len(auto) / len(h), 4),
                     "rejected_certificates": len({x["file"] for x in h if x["rejected"]})}
        if half == "tune":
            out[half]["field_accuracy"] = round(sum(x["correct"] for x in h) / len(h), 4)
            out[half]["error_rate_straight_through"] = round(sum(not x["correct"] for x in auto) / len(auto), 4) if auto else 0.0
        else:
            out[half]["field_accuracy"] = out[half]["error_rate_straight_through"] = "scored by the assessor"
    return out, history


def log(entry: dict) -> None:
    OUT.mkdir(exist_ok=True)
    entry = {"utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), **entry}
    with (OUT / "run_log.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False, default=str) + "\n")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--one", type=Path, help="one recorded extraction (the defence document)")
    ap.add_argument("--text", type=Path)
    ap.add_argument("--layer", type=Path)
    ap.add_argument("--segment", default="digital/en")
    a = ap.parse_args(argv)
    if a.one:
        raw = json.loads(a.one.read_text(encoding="utf-8"))
        text = a.text.read_text(encoding="utf-8") if a.text else ""
        layer = json.loads(a.layer.read_text(encoding="utf-8")) if a.layer else None
        _, history = run_all()  # the 80 certificates are read first, so checks across certificates have them
        r = process(raw, text, layer, a.segment, contracts(), history)
        to_person = [f for f, ok in r["auto"].items() if not ok]
        print(json.dumps({"reasons": r["reasons"], "to_a_person": to_person}, ensure_ascii=False, indent=1))
        log({"run": "one", "file": a.one.name, "reasons": r["reasons"], "to_a_person": to_person})
        return
    res, _ = run_all()
    print(json.dumps(res, indent=1))
    log({"run": "all", **res})


if __name__ == "__main__":
    sys.exit(main())
