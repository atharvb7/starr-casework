"""Black-box contract audit. Use only the synthetic pack and a test deployment."""

import argparse
import json
import random
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

import pymupdf
import requests
from dateutil.relativedelta import relativedelta


def scenarios():
    room = [("Room rent", 8000), ("Nursing charges", 4000), ("Pharmacy", 2000)]
    return [
        (
            "boundary",
            4,
            room,
            11000,
            "partial",
            dict(start="2026-12-31", end="2027-01-01"),
        ),
        ("inpatient", 4, room, 9350, "partial", dict(split=True)),
        ("wording", 4, room, 11900, "partial", dict(procedure="Day-care endoscopy")),
        ("same_date", 4, room, 14000, "approve", dict(same=True, network=True)),
        (
            "senior",
            9,
            [("Dialysis", 50000), ("Gloves", 2000)],
            35000,
            "partial",
            dict(same=True, whole=True),
        ),
        ("smart", 53, [("Pharmacy", 40000)], 30000, "partial", dict()),
        (
            "cataract",
            13,
            [("Cataract surgery", 55000)],
            21000,
            "partial",
            dict(same=True, dx="Cataract"),
        ),
        (
            "waiting",
            9,
            [("Surgeon fees", 45000)],
            0,
            "reject",
            dict(same=True, dx="Cataract"),
        ),
        (
            "identity",
            4,
            room,
            9350,
            "query",
            dict(age_delta=5, flag="name_age_mismatch"),
        ),
        (
            "bad_dates",
            4,
            room,
            9350,
            "query",
            dict(end="2026-12-31", flag="impossible_dates"),
        ),
        ("bad_total", 4, room, 9350, "query", dict(extra=3000, flag="total_mismatch")),
        (
            "small_exclusion",
            4,
            [("Pharmacy", 49500), ("Gloves", 500)],
            49500,
            "partial",
            dict(network=True),
        ),
        ("rotated", 4, room, 9350, "partial", dict(rotation=True)),
        ("copies", 4, room, 9350, "partial", dict(copies=True)),
        ("alt_dates", 4, room, 9350, "partial", dict(local_dates=True)),
    ]


def packet(p, invoice, items, config):
    start = config.get("start", "2027-01-01")
    end = start if config.get("same") else config.get("end", "2027-01-02")
    age = relativedelta(
        date.fromisoformat(start), date.fromisoformat(p["DateOfBirth"])
    ).years
    dx = config.get("dx", "Pneumonia")
    name = p["MemberName"]
    total = sum(v for _, v in items) + config.get("extra", 0)

    def fmt(d):
        return (
            date.fromisoformat(d).strftime("%d/%m/%Y")
            if config.get("local_dates")
            else d
        )

    def amount(x):
        return f"{x:,}" if config.get("whole") else f"{x:,.2f}"

    rows = [f"{k:<25}{amount(n):>13}" for k, n in items]
    room = (
        ["Room: Single room @ Rs 8,000/day x 1"] if items[0][0] == "Room rent" else []
    )
    bill = [
        "Audit Hospital",
        "FINAL BILL / INVOICE",
        f"Bill No: QA/{invoice}",
        f"Patient: {name}",
        f"Age / Sex: {age}",
        f"Admitted: {fmt(start)}",
        f"Discharged: {fmt(end)}",
        *room,
        "Particulars                Amount (Rs)",
        *rows,
        "TOTAL " + amount(total),
    ]
    summary = [
        "Audit Hospital",
        "DISCHARGE SUMMARY",
        f"Name: {name}",
        f"Age: {age + config.get('age_delta', 0)} years",
        f"Date of admission: {fmt(start)}",
        f"Date of discharge: {fmt(end)}",
        f"Diagnosis: {dx}",
        "Procedure: " + config.get("procedure", "Medical management"),
    ]

    def render(pages):
        with pymupdf.open() as doc:
            for lines in pages:
                page = doc.new_page()
                page.insert_text(
                    (50, 60),
                    "\n".join(lines),
                    fontname="cour",
                    fontsize=15,
                    lineheight=1.6,
                )
                if config.get("rotation"):
                    page.set_rotation(90)
            return doc.tobytes()

    if config.get("split"):
        with pymupdf.open(stream=render([summary]), filetype="pdf") as doc:
            photo = doc[0].get_pixmap(matrix=pymupdf.Matrix(2, 2)).tobytes("jpeg")
        files = [photo, render([bill])]
    else:
        files = [render([bill, summary] + ([bill] if config.get("copies") else []))]
    fields = dict(
        patient_name=name,
        admission_date=start,
        discharge_date=end,
        diagnosis=dx,
        total_billed=total,
    )
    return files, fields


def poll(url, hook):
    deadline = time.monotonic() + 125
    while time.monotonic() < deadline:
        r = requests.get(url, timeout=35)
        r.raise_for_status()
        obj = r.json()
        if hook:
            assert set(obj) == {"status", "result"}
        if obj["status"] in ("ready", "failed"):
            return obj
        assert obj["status"] in ("processing", "queued")
        time.sleep(2)
    raise TimeoutError("job not ready")


def run(base, pack, subset):
    index = json.loads((pack / "claims_index.json").read_text())
    jobs = []
    batch = random.randrange(100000, 999999)
    for i, (name, number, items, pay, label, opts) in enumerate(scenarios()):
        if subset and name not in subset:
            continue
        member = index[number - 1]["policy_number"]
        p = json.loads(Path("data", member + ".json").read_text())
        files, fields = packet(p, batch * 100 + i, items, opts)
        expected = dict(
            fields=fields,
            claim_type="daycare"
            if opts.get("same") or opts.get("procedure")
            else "inpatient",
            decision=label,
            payable_amount=pay,
            fraud_flags=[opts["flag"]] if "flag" in opts else [],
        )
        jobs.append((name, member, files, opts.get("network", False), expected))

    def stage(job):
        name, member, files, network, expected = job
        r = requests.post(
            base + "/upload",
            data=dict(number=member, network=str(network).lower()),
            files=[
                ("files", ("doc.pdf" if f.startswith(b"%PDF") else "photo.jpg", f))
                for f in files
            ],
            timeout=45,
        )
        r.raise_for_status()
        url = base + "/cases/" + r.json()["key"]
        j = poll(url, False)
        if j["status"] != "ready":
            return name, None, expected
        links = [url + "/files/" + str(i + 1) for i in range(len(files))]
        return (
            name,
            dict(
                claim_id=f"AUD-{batch}-{name}",
                policy_number=member,
                network=network,
                files=links,
            ),
            expected,
        )

    def check(name, payload, expected):
        t = time.monotonic()
        res = requests.post(base + "/eval/claims", json=payload, timeout=45)
        res.raise_for_status()
        assert set(res.json()) == {"status_url"}
        url = res.json()["status_url"]
        assert url.startswith(base + "/eval/claims/")
        elapsed = time.monotonic() - t
        got = poll(url, True)["result"]
        diff = (
            ["no result"]
            if not got
            else [k for k in set(got) | set(expected) if got.get(k) != expected.get(k)]
        )
        if "fields" in diff:
            diff += [
                k for k, v in expected["fields"].items() if got["fields"].get(k) != v
            ]
        print(
            name,
            "PASS" if not diff else "FAIL " + ",".join(diff),
            round(elapsed, 2),
            round(time.monotonic() - t, 2),
            flush=True,
        )
        return int(bool(diff))

    failures = 0
    with ThreadPoolExecutor(2) as pool:
        for name, payload, expected in pool.map(stage, jobs):
            if not payload:
                print(name, "FAIL upload", flush=True)
                failures += 1
                continue
            failures += check(name, payload, expected)
            if name == "inpatient":
                failures += check("retry", payload, expected)
                failures += check(
                    "duplicate",
                    {**payload, "claim_id": payload["claim_id"] + "-B"},
                    {
                        **expected,
                        "decision": "query",
                        "fraud_flags": ["duplicate_bill"],
                    },
                )
    return failures


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("origin")
    parser.add_argument("pack", type=Path)
    parser.add_argument("names", nargs="*")
    args = parser.parse_args()
    raise SystemExit(run(args.origin.rstrip("/") + "/api", args.pack, args.names))
