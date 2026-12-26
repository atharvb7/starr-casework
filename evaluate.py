"""Blind extraction first. Load labels only at scoring time."""

import collections
import json
import os
import statistics
import sys
import time
from pathlib import Path

from core import core
from extract import extract
from rules import adjudicate
from vision import images, read_page


def run(folder, live=False):
    results = {}
    times = collections.defaultdict(list)
    counts = collections.Counter()
    flags = collections.Counter()
    decisions = collections.Counter()
    seen = {}
    copies = 0
    drift = []
    for row in json.loads((folder / "claims_index.json").read_text()):
        ref = row["claim_id"]
        number = row["policy_number"]
        t = time.monotonic()
        p = (
            core.call("GetPolicy", PolicyNumber=number)
            if live
            else json.loads(Path("data", number + ".json").read_text())
        )
        u = time.monotonic()
        pages = [
            read_page(a)
            for f in row["files"]
            for a in images((folder / "claims" / ref / f).read_bytes())
        ]
        v = time.monotonic()
        c = extract(pages, p)
        if c["bill"] and c["bill"] in seen:
            c["flags"].append("duplicate_bill")
        seen[c["bill"]] = ref
        copies += c["copies"]
        r = adjudicate(c, p, True)["result"]
        if r != adjudicate(c, p, True, legacy=True)["result"]:
            drift.append(ref)
        results[ref] = (r, adjudicate(c, p, True, strict=True)["result"]["decision"])
        times["policy"].append(u - t)
        times["ocr"].append(v - u)
        times["rules_and_parse"].append(time.monotonic() - v)
        counts.update(x["type"] for x in pages)
        flags.update(c["flags"])
        decisions.update([r["decision"]])
        if c["flags"] or c["issues"]:
            print(ref, c["flags"], c["issues"], flush=True)
    print(counts, flags, decisions, "copies", copies)
    scores = collections.Counter()
    errs = []
    mismatches = []
    gold = json.loads((folder / "gold_set_20.json").read_text())
    for g in gold:
        ref = g["claim_id"]
        r, strict = results[ref]
        for k, x in dict(
            **r["fields"], decision=r["decision"], payable_amount=r["payable_amount"]
        ).items():
            scores[k] += int(x == g[k])
            if x != g[k]:
                mismatches.append((ref, k))
        scores["strict"] += int(strict == g["decision"])
        errs.append(abs(r["payable_amount"] - g["payable_amount"]))
    print(
        "matches /",
        len(gold),
        scores,
        "MAE",
        statistics.mean(errs),
        "mismatches",
        mismatches,
    )
    fields = (
        "patient_name",
        "admission_date",
        "discharge_date",
        "diagnosis",
        "total_billed",
    )
    # One slot per claim and field. Incorrect answers count as both FP and FN.
    print("Exact field F1", {k: round(scores[k] / len(gold), 4) for k in fields})
    print("Micro F1", sum(scores[k] for k in fields) / (len(gold) * len(fields)))
    print("Changed from legacy across", len(results), "cases", drift)
    for k, values in times.items():
        print(
            k,
            "mean/p95",
            statistics.mean(values),
            sorted(values)[int(0.95 * len(values)) - 1],
        )
    print(
        "Estimated INR per claim at configured worker rate:",
        sum(map(sum, times.values()))
        * float(os.getenv("INR_PER_HOUR", "0"))
        / 3600
        / len(results),
    )


if __name__ == "__main__":
    run(Path(sys.argv[1]), "--live" in sys.argv)
