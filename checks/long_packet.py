"""Long packet exercise with an opt-in synthetic sandbox write. Never point this at a real insurer."""

import argparse
import json
import random
import time
from pathlib import Path

import pymupdf
import requests

from judge import packet, poll

parser = argparse.ArgumentParser()
parser.add_argument("origin")
parser.add_argument("pack", type=Path)
parser.add_argument(
    "--sync-sandbox",
    action="store_true",
    help="Send an invented QUERY to the test core and repeat sync",
)
args = parser.parse_args()
base = args.origin.rstrip("/") + "/api"
m = json.loads((args.pack / "claims_index.json").read_text())[3]["policy_number"]
policy = json.load(open("data/" + m + ".json"))
files, fields = packet(
    policy,
    random.randrange(10000000, 99999999),
    [("Room rent", 8000), ("Nursing charges", 4000), ("Pharmacy", 2000)],
    {},
)
with pymupdf.open(stream=files[0], filetype="pdf") as doc:
    for i in range(38):
        page = doc.new_page()
        page.insert_text(
            (50, 60),
            "Laboratory report\n\nHaemoglobin\nPlatelets\nCollected: 2027-01-01\nPage "
            + str(i + 1),
            fontname="cour",
            fontsize=15,
            lineheight=1.6,
        )
    data = doc.tobytes()
t = time.monotonic()
post = requests.post(
    base + "/upload",
    files={"files": ("long-case.pdf", data)},
    data=dict(number=m),
    timeout=35,
)
print("upload", post.status_code, flush=True)
u = base + "/cases/" + post.json()["key"]
j = poll(u, False)
print(
    j["status"],
    round(time.monotonic() - t, 2),
    "s",
    len(j.get("pages", [])),
    len(json.dumps(j)),
    flush=True,
)
assert len(j["pages"]) == 40
assert j["analysis"]["result"]["decision"] == "query" and j["network"] is None
assert requests.get(u + "/files/1", timeout=20).content == data
for n in [0, 1, 39]:
    img = requests.get(u + f"/pages/{n}", timeout=20)
    print("page", n + 1, img.status_code, len(img.content), flush=True)
    assert img.content.startswith(b"\xff\xd8")
r = requests.post(u, json={"network": False}, timeout=35)
assert r.json()["job"]["analysis"]["result"]["payable_amount"] == 9350
print("network change ok", flush=True)
for amount, reason in [(9350, ""), (14001, "Above bill")]:
    assert (
        requests.post(
            u, json=dict(decision="partial", amount=amount, reason=reason), timeout=15
        ).status_code
        == 422
    )
print("invalid overrides blocked", flush=True)
r = requests.post(
    u,
    json=dict(
        decision="query",
        amount=9350,
        reason="Synthetic QA only. Review supporting evidence.",
    ),
    timeout=20,
)
print("override status", r.status_code, flush=True)
assert "Override" in r.json()["job"]["audit"][-1]["message"]
print("override logged", flush=True)
if not args.sync_sandbox:
    print("Done. No SOAP decision submitted.")
    raise SystemExit()
for attempt in range(2):
    s = requests.post(u + "/sync", json={}, timeout=100).json()
    print("sync", s.get("reconciled"), len(s["audit"]), flush=True)
    if attempt == 0:
        rid = s["request_id"]
        count = len(s["audit"])
    else:
        assert rid == s["request_id"] and len(s["audit"]) == count
assert s["reconciled"]
