"""The numbers on the slides, computed. They come from a parallel example, the consultancy's
equipment hire desk (hire receipts, rate tables, utilisation reports), so the labs' own pages,
forms and invoices stay to be solved. Everything here is simulated with fixed seeds; nothing is a
measurement of a real parser or model.

    uv run python _tools/slide_examples.py          # from labs/
"""
from __future__ import annotations

import random
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import docai as U  # noqa: E402


def lev(a: str, b: str) -> int:
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def norm(t: str) -> str:
    t = unicodedata.normalize("NFKC", t).replace("ـ", "")
    t = "".join(ch for ch in t if not ("ً" <= ch <= "ْ"))
    t = t.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))
    return " ".join(t.split())


def cer(r, h, normalise=True):
    if normalise:
        r, h = norm(r), norm(h)
    return lev(r, h) / max(1, len(r))


def section(title):
    print(f"\n== {title}")


# ------------------------------------------------------------------ 1 normalisation
section("1 · One receipt line, scored before and after normalisation")
ref = "رقم الإيصال: 2045"
hyp = "ﺭﻗﻢ ﺍﻹﻳﺼﺎﻝ: ٢٠٤٥"   # presentation forms and Arabic-Indic digits: the same text to a reader
print("raw CER", round(cer(ref, hyp, normalise=False), 3), "· normalised CER", round(cer(ref, hyp), 3))

# ------------------------------------------------------------------ 2 averages hide a script
section("2 · 30 hire receipts, two parsers: the average against the Arabic pages")
rng = random.Random(7101)
pages = ["en"] * 24 + ["ar"] * 6
prof = {"A": {"en": (0.01, 0.006), "ar": (0.34, 0.06)}, "B": {"en": (0.06, 0.02), "ar": (0.07, 0.02)}}
for p in ("A", "B"):
    vals = {"en": [], "ar": []}
    for lang in pages:
        m, s = prof[p][lang]
        vals[lang].append(max(0.0, rng.gauss(m, s)))
    allv = vals["en"] + vals["ar"]
    print(p, "mean CER all", round(sum(allv) / len(allv), 3), "· English", round(sum(vals["en"]) / 24, 3),
          "· Arabic", round(sum(vals["ar"]) / 6, 3))

# ------------------------------------------------------------------ 3 a table loses its span
section("3 · A rate table whose spanned header is lost")
ref_rows = [[("Equipment", 1), ("Rate (SAR)", 2)], [("", 1), ("Daily", 1), ("Weekly", 1)],
            [("EQ-14", 1), ("450.00", 1), ("2,700.00", 1)], [("EQ-22", 1), ("380.00", 1), ("2,280.00", 1)]]
lost = [[("Equipment", 1), ("Rate (SAR)", 1), ("", 1)]] + ref_rows[1:]


def tree(rows):
    return U.Node("table", [U.Node("tr", [U.Node("td", colspan=cs, text=t) for t, cs in r]) for r in rows])


def teds(a_rows, b_rows, structure_only):
    a, b = tree(a_rows), tree(b_rows)

    def rename(x, y):
        if x.label != y.label or (x.label == "td" and x.colspan != y.colspan):
            return 1.0
        if x.label != "td" or structure_only:
            return 0.0
        return lev(x.text, y.text) / max(1, len(x.text), len(y.text))
    return 1 - U.tree_edit_distance(a, b, rename) / max(a.size(), b.size())


print("cells identical in text:", "yes", "· TEDS-S", round(teds(ref_rows, lost, True), 3), "· TEDS", round(teds(ref_rows, lost, False), 3))
print("text-only CER of the flattened table:", round(cer(" ".join(t for r in ref_rows for t, _ in r), " ".join(t for r in lost for t, _ in r)), 3))

# ------------------------------------------------------------------ 4 valid but wrong
section("4 · A receipt that passes its schema and is still wrong")
days, rate, total_read = 6, 450.00, 2070.00
print(f"{days} days x {rate:,.2f} = {days * rate:,.2f}; read {total_read:,.2f}; difference {days * rate - total_read:,.2f}")

# ------------------------------------------------------------------ 5 index size
section("5 · Index size per 10,000 report pages (vectors per page from the ColPali paper: 1,030 of 128 dimensions)")
pages_n, vecs, dims, bytes_per = 10_000, 1030, 128, 2
multi = pages_n * vecs * dims * bytes_per
single = pages_n * 1 * dims * bytes_per
print(f"multi-vector {multi / 1e9:.2f} GB · one vector per page {single / 1e6:.2f} MB · ratio {multi // single}")

# ------------------------------------------------------------------ 6 calibration and thresholds
section("6 · 4,000 hire-receipt fields, typed and handwritten: confidence against the share correct")
rng = random.Random(7106)
rows = []
for i in range(4000):
    seg = "handwritten" if rng.random() < 0.12 else "typed"
    c = min(0.999, max(0.5, rng.betavariate(9, 1.2)))
    p_right = min(1.0, c + 0.08) if seg == "typed" else max(0.0, c - 0.12)   # typed: a little underconfident; handwritten: overconfident
    rows.append({"half": "tune" if rng.random() < 0.5 else "report", "seg": seg, "c": c, "ok": rng.random() < p_right})


def rates(rs, thr):
    auto = [r for r in rs if r["c"] >= thr(r)]
    return len(auto) / len(rs), (sum(not r["ok"] for r in auto) / len(auto) if auto else 0.0)


for seg in ("typed", "handwritten"):
    b = [r for r in rows if r["seg"] == seg and 0.9 <= r["c"] < 0.95]
    print(seg, "fields at 0.90 to 0.95:", len(b), "· mean confidence", round(sum(r["c"] for r in b) / len(b), 3),
          "· share correct", round(sum(r["ok"] for r in b) / len(b), 3))
TARGET = 0.02
grid = [round(0.5 + i * 0.005, 3) for i in range(100)]
tune = [r for r in rows if r["half"] == "tune"]
report = [r for r in rows if r["half"] == "report"]
g = next((t for t in grid if rates(tune, lambda r, t=t: t)[1] <= TARGET), None)
print("target", TARGET, "· one threshold chosen on the tuning half:", g)
print("  tuning half (automation, error):", tuple(round(x, 3) for x in rates(tune, lambda r: g)))
print("  report half (automation, error):", tuple(round(x, 3) for x in rates(report, lambda r: g)))
seg_t = {}
for seg in ("typed", "handwritten"):
    sub = [r for r in tune if r["seg"] == seg]
    seg_t[seg] = next((t for t in grid if rates(sub, lambda r, t=t: t)[1] <= TARGET), None)
print("per segment thresholds:", seg_t)
thr = lambda r: seg_t[r["seg"]] if seg_t[r["seg"]] is not None else 2.0  # noqa: E731
print("  report half per segment (automation, error):", tuple(round(x, 3) for x in rates(report, thr)))

# ------------------------------------------------------------------ 7 the queue in minutes
section("7 · The queue in reviewer minutes: 120 receipts a day, 6 fields each")
per_field, per_doc = 0.4, 1.0
for share_fields, share_docs in ((0.05, 0.25), (0.15, 0.55)):
    minutes = 120 * 6 * share_fields * per_field + 120 * share_docs * per_doc
    print(f"{share_fields:.0%} of fields routed, {share_docs:.0%} of receipts opened: {minutes:.0f} reviewer minutes a day")
