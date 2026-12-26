"""Exercise actual hook endpoints with file transport and SOAP replaced by synthetic pack snapshots."""

import collections
import json
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

import pymupdf
import service
import storage

folder = Path(sys.argv[1])
gold = {x["claim_id"]: x for x in json.loads((folder / "gold_set_20.json").read_text())}


def member(op, **kw):
    assert op == "GetPolicy"
    return json.loads(Path("data", kw["PolicyNumber"] + ".json").read_text())


os.environ["ENABLE_EVAL"] = "1"
if storage.CLOUD:
    raise SystemExit("Replay is local only")
os.environ.pop("PUBLIC_ORIGIN", None)
os.environ.pop("STRICT_DECISIONS", None)
score = collections.Counter()
with (
    tempfile.TemporaryDirectory() as folder2,
    patch.object(storage, "ROOT", Path(folder2)),
    patch.object(service.core, "call", member),
    TestClient(service.app) as api,
):
    for row in json.loads((folder / "claims_index.json").read_text()):
        cid = row["claim_id"]
        urls = {
            "https://audit.example/" + x: folder / "claims" / cid / x
            for x in row["files"]
        }
        with patch.object(service, "fetch", lambda u: urls[u].read_bytes()):
            req = api.post(
                "/api/eval/claims",
                json={**row, "files": list(reversed(urls)), "network": False},
            )
            assert set(req.json()) == {"status_url"}
            body = api.get(req.json()["status_url"]).json()
            assert body["status"] == "ready", cid
            result = body["result"]
            assert set(result) == {
                "fields",
                "payable_amount",
                "decision",
                "claim_type",
                "fraud_flags",
            }
            score["ready"] += 1
            score.update(result["fraud_flags"])
            if cid in gold:
                for k in ["decision", "payable_amount"]:
                    score[k] += result[k] == gold[cid][k]
                score["fields"] += sum(
                    v == gold[cid][k] for k, v in result["fields"].items()
                )
        if score["ready"] % 10 == 0:
            print(score, flush=True)

assert score["ready"] == len(json.loads((folder / "claims_index.json").read_text()))
assert score["decision"] == len(gold) == score["payable_amount"]
assert score["fields"] >= 0.98 * len(gold) * 5


checked = 0
for plan, clauses in service.library.items():
    with pymupdf.open(
        folder / "policies" / (plan.lower() + "_policy_wording.pdf")
    ) as doc:
        wording = " ".join(doc[0].get_text().split())
    for ref, entry in clauses.items():
        assert ref + " " + entry["quote"] in wording, (plan, ref)
        checked += 1
print("Verified policy excerpts", checked)
