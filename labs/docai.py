"""Helpers shared by the DEV-LLM-204 labs: loading the case data, showing pages, a tree edit
distance for table scores, a small BM25 index, the stand-in extraction gateway, and run logs.

Everything here runs on a laptop processor with the standard library and pandas. Nothing
downloads a model. The parsers, the extractor and the vision embedding the labs use are
stand-ins written by the course: their outputs are recorded files under data/, not
measurements of any real tool.
"""
from __future__ import annotations

import csv
import json
import math
import os
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

LABS = Path(__file__).resolve().parent
DATA = LABS / "data"
OUT = LABS / "out"
QUICK = os.environ.get("DOCAI_QUICK") == "1"


def pick(full, quick):
    """The small value in quick mode (DOCAI_QUICK=1), the full value otherwise."""
    return quick if QUICK else full


# ------------------------------------------------------------------ files

def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def read_jsonl(path):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def read_csv(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def read_text(path):
    return Path(path).read_text(encoding="utf-8")


def show(path, width=430):
    """Show a page image (an SVG file) in the notebook, or print where it is."""
    path = Path(path)
    try:
        from IPython import get_ipython
        from IPython.display import HTML, display
        if get_ipython() is None:
            raise ImportError
        svg = path.read_text(encoding="utf-8")
        display(HTML(f'<div style="width:{width}px;border:1px solid #ccc">{svg.replace("<svg ", "<svg style=\"width:100%;height:auto\" ", 1)}</div>'))
    except ImportError:
        print(f"(open {path.relative_to(LABS)} in a browser to see the page)")


def check(condition, message):
    """Stop with the message when the condition is false; print it when true."""
    if not condition:
        raise AssertionError(message)
    print("ok ·", message)


# ------------------------------------------------------------------ run logs (kept, not committed)

def log_run(lab: str, **metrics):
    """Append one line to out/run_log.jsonl: the lab, the metrics you report, when it ran."""
    OUT.mkdir(exist_ok=True)
    row = {"lab": lab, "ran_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), **metrics}
    with open(OUT / "run_log.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")
    print("logged to out/run_log.jsonl:", lab)


# ------------------------------------------------------------------ tree edit distance (Zhang and Shasha)

class Node:
    """A labelled tree node. For tables: 'table' > 'tr' > 'td' with colspan and text."""

    def __init__(self, label, children=None, colspan=1, text=""):
        self.label, self.children, self.colspan, self.text = label, list(children or []), colspan, text

    def size(self):
        return 1 + sum(c.size() for c in self.children)


def _postorder(root):
    nodes, lmd = [], []

    def walk(n):
        first = None
        for c in n.children:
            f = walk(c)
            first = f if first is None else first
        nodes.append(n)
        idx = len(nodes) - 1
        lmd.append(first if first is not None else idx)
        return lmd[idx]
    walk(root)
    return nodes, lmd


def tree_edit_distance(a: Node, b: Node, rename_cost) -> float:
    """Exact tree edit distance with unit insert and delete costs and rename_cost(x, y) in [0, 1]."""
    A, la = _postorder(a)
    B, lb = _postorder(b)
    kr_a = sorted({max(i for i in range(len(A)) if la[i] == l) for l in set(la)})
    kr_b = sorted({max(j for j in range(len(B)) if lb[j] == l) for l in set(lb)})
    td = [[0.0] * len(B) for _ in range(len(A))]
    for i in kr_a:
        for j in kr_b:
            li, lj = la[i], lb[j]
            m, n = i - li + 2, j - lj + 2
            fd = [[0.0] * n for _ in range(m)]
            for x in range(1, m):
                fd[x][0] = fd[x - 1][0] + 1
            for y in range(1, n):
                fd[0][y] = fd[0][y - 1] + 1
            for x in range(1, m):
                for y in range(1, n):
                    ia, jb = li + x - 1, lj + y - 1
                    if la[ia] == li and lb[jb] == lj:
                        fd[x][y] = min(fd[x - 1][y] + 1, fd[x][y - 1] + 1, fd[x - 1][y - 1] + rename_cost(A[ia], B[jb]))
                        td[ia][jb] = fd[x][y]
                    else:
                        p, q = la[ia] - li, lb[jb] - lj
                        fd[x][y] = min(fd[x - 1][y] + 1, fd[x][y - 1] + 1, fd[p][q] + td[ia][jb])
    return td[len(A) - 1][len(B) - 1]


# ------------------------------------------------------------------ BM25 (a small lexical index)

TOKEN = re.compile(r"[\w\-]+")
STOP = set("the a an of in on was which what project projects shows show with by for and is to has had page did where "
           "whose that this as at from more than over under were".split()) | {"أي", "التي", "في", "من", "على", "الذي", "مشروع", "يظهر", "تظهر", "عن", "مع"}


def tokenize(text: str):
    return [t for t in TOKEN.findall(text.lower()) if t not in STOP]


class BM25:
    """Okapi BM25 over a dict {doc_id: text}. search(query, k) returns [(doc_id, score)]."""

    def __init__(self, docs: dict, k1=1.2, b=0.75):
        self.ids = list(docs)
        self.toks = {d: tokenize(t) for d, t in docs.items()}
        self.avg = sum(len(t) for t in self.toks.values()) / max(1, len(self.toks))
        df = Counter(w for t in self.toks.values() for w in set(t))
        n = len(self.ids)
        self.idf = {w: math.log(1 + (n - f + 0.5) / (f + 0.5)) for w, f in df.items()}
        self.tf = {d: Counter(t) for d, t in self.toks.items()}
        self.k1, self.b = k1, b

    def score(self, query, d):
        s, L = 0.0, len(self.toks[d])
        for w in tokenize(query):
            f = self.tf[d].get(w, 0)
            if f:
                s += self.idf[w] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * L / self.avg))
        return s

    def search(self, query, k=10):
        ranked = sorted(((d, self.score(query, d)) for d in self.ids), key=lambda x: (-x[1], x[0]))
        return ranked[:k]


# ------------------------------------------------------------------ the stand-in extraction gateway

FORM_ID = re.compile(r"\bForm (F-\d{4})\b")


class StandInGateway:
    """Stands in for a hosted vision-language model asked to fill the tender-form schema.

    extract(text) records exactly what was sent (self.sent) and returns the course's recorded
    answer for that form, from data/forms/extracted/. The answers were written by the course:
    some fields are wrong on purpose, and on one form the stand-in was scripted to follow an
    instruction hidden in the document, as a real model may. Nothing leaves this computer.
    """

    def __init__(self, folder=DATA / "forms" / "extracted"):
        self.folder = Path(folder)
        self.sent = []

    def extract(self, text: str) -> dict:
        self.sent.append(text)
        m = FORM_ID.search(text)
        if not m:
            raise ValueError("the request names no form (Form F-0000 on the first line)")
        return read_json(self.folder / f"{m.group(1)}.json")


# ------------------------------------------------------------------ fallbacks for skipped exercises
# Deliberately cruder versions, so later cells still run when an exercise is not done yet.
# Their numbers differ from a finished exercise: report only numbers from your own code.

def fallback_normalise(text: str) -> str:
    return " ".join(text.split())


def fallback_cer(ref: str, hyp: str) -> float:
    from rapidfuzz.distance import Levenshtein
    return Levenshtein.distance(ref, hyp) / max(1, len(ref))
