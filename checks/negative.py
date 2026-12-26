"""Verify validation, status isolation and terminal failures in the synthetic deployment."""

import json
import sys
import time
from pathlib import Path

import requests

base = sys.argv[1].rstrip("/") + "/api"
index = json.loads((Path(sys.argv[2]) / "claims_index.json").read_text())
p = dict(
    claim_id="CHECK-QA-MISSING",
    policy_number=index[0]["policy_number"],
    network=False,
    files=[base + "/example.pdf"],
)
for key, xx in [
    ("empty", {"files": []}),
    ("bad network", {"network": "true"}),
    ("null network", {"network": None}),
    ("blank id", {"claim_id": ""}),
    ("missing files", {"files": None}),
]:
    r = requests.post(base + "/eval/claims", json={**p, **xx}, timeout=25)
    print(key, r.status_code, flush=True)
    assert r.status_code == 422
for key in ["demo0", "9" * 32]:
    r = requests.get(base + "/eval/claims/" + key, timeout=25)
    print("unknown job", r.status_code, flush=True)
    assert r.status_code == 404
for k, xx in [
    ("invalid member", dict(policy_number="AUDITINVALID")),
    ("missing document", dict(files=[base + "/audit-missing.pdf"])),
]:
    r = requests.post(base + "/eval/claims", json={**p, **xx}, timeout=25)
    u = r.json()["status_url"]
    for _ in range(25):
        data = requests.get(u, timeout=25).json()
        if data["status"] in ["ready", "failed"]:
            break
        time.sleep(2)
    assert data == dict(status="failed", result=None)
    print(k, data["status"], data["result"] is None, flush=True)
