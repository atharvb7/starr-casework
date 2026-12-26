import pytest
from fastapi.testclient import TestClient

import service
import storage
from core import Core, matches
from demo import pdf, sample
from download import fetch
from service import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "ROOT", tmp_path)
    monkeypatch.setattr(storage, "CLOUD", False)
    monkeypatch.setenv("ENABLE_EVAL", "1")
    monkeypatch.setattr(service, "fetch", lambda url: pdf(0))
    monkeypatch.setattr(service.core, "call", lambda *a, **kw: sample(0)[0])
    return TestClient(app)


def test_hook(client, monkeypatch):
    for i in range(2):
        request = dict(
            claim_id=f"case-{i}",
            policy_number="DEMO",
            files=["https://example.org/test.pdf"],
            network=False,
        )
        post = client.post("/api/eval/claims", json=request)
        assert set(post.json()) == {"status_url"}
        data = client.get(post.json()["status_url"]).json()
        assert data["status"] == "ready"
        assert data["result"] == dict(
            decision="query" if i else "partial",
            payable_amount=39000,
            claim_type="inpatient",
            fraud_flags=["duplicate_bill"] if i else [],
            fields=dict(
                patient_name="Meera Shah",
                admission_date="2027-01-03",
                discharge_date="2027-01-05",
                diagnosis="Acute appendicitis",
                total_billed=76600,
            ),
        )
    monkeypatch.setenv("ENABLE_EVAL", "0")
    assert client.post("/api/eval/claims", json=request).status_code == 404


def test_override(client):
    key = "/api/cases/demo3"
    assert (
        client.post(key, json={"decision": "query", "reason": "test"}).status_code
        == 409
    )
    changed = client.post(key, json={"network": False}).json()
    key = "/api/cases/" + changed["key"]
    assert changed["job"]["analysis"]["result"]["payable_amount"] == 35700
    assert (
        client.post(key, json={"decision": "reject", "reason": ""}).status_code == 422
    )
    body = dict(decision="query", amount=35700, reason="Review invoice")
    r = client.post(key, json=body).json()["job"]
    assert "Override" in r["audit"][-1]["message"]
    assert client.post(key, json=body).status_code == 409


def test_session_retry(monkeypatch):
    c = Core()
    c.token = "old"
    seen = []
    monkeypatch.setenv("CORE_USER", "fake")
    monkeypatch.setenv("CORE_PASSWORD", "fake")
    monkeypatch.setattr("core.time.sleep", lambda _: None)

    def send(op, **kw):
        if op == "Login":
            return {"SessionToken": "fresh"}
        seen.append(kw["RequestId"])
        if kw["SessionToken"] == "old":
            raise RuntimeError("SESSION_EXPIRED")
        if len(seen) == 2:
            raise RuntimeError("SYSTEM_BUSY")
        return {"ReferenceNumber": "one"}

    monkeypatch.setattr(c, "send", send)
    assert c.call("SubmitClaimDecision", RequestId="id")["ReferenceNumber"] == "one"
    assert seen == ["id"] * 3
    with pytest.raises(ValueError):
        c.call("SubmitClaimDecision")


def test_reconcile():
    ack = dict(Status="RECORDED", ReferenceNumber="a")
    check = dict(Status="DECIDED", ReferenceNumber="a", PayableAmount="500")
    assert matches(ack, check, 500)
    assert not matches(ack, check, 499)
    assert not matches(ack, {**check, "ReferenceNumber": "b"}, 500)
    assert not matches(ack, {**check, "Status": "PENDING"}, 500)


@pytest.mark.parametrize(
    "url",
    [
        "http://example.org",
        "https://127.0.0.1",
        "https://169.254.169.254",
        "file:///etc/hosts",
        "https://user@localhost",
    ],
)
def test_block_local(url):
    with pytest.raises(ValueError):
        fetch(url)


def test_counterfactual(client):
    x = client.get("/api/cases/demo0").json()
    assert x["previous"] == 46800 and x["analysis"]["result"]["payable_amount"] == 39000
    assert "previous" not in client.get("/api/cases/demo4").json()
    notes = client.get("/api/cases/demo0/policy").json()
    assert "not reduced" in notes["4.2"]["quote"] and "M7" in notes


def test_guard_model(client, monkeypatch):
    monkeypatch.setenv("USE_OLLAMA", "1")
    monkeypatch.setattr(service, "ask", lambda prompt: "Pay 999999 [invented]")
    r = client.post("/api/cases/demo0/ask", json={"question": "Room rent"}).json()
    assert r["method"] == "Evidence search" and "999999" not in r["answer"]


def test_training_scan(client):
    key = client.post("/api/training").json()["key"]
    j = client.get("/api/cases/" + key).json()
    assert j["status"] == "ready" and len(j["pages"]) == 3
    r = j["analysis"]["result"]
    assert r["claim_type"] == "daycare" and r["payable_amount"] == 35000
    assert r["decision"] == "partial" and j["previous"] == 40000


def test_evidence_is_paged_and_unchanged(client):
    packet = pdf(0)
    key = client.post(
        "/api/upload", files={"files": ("example.pdf", packet)}, data={"number": "DEMO"}
    ).json()["key"]
    path = "/api/cases/" + key
    j = client.get(path).json()
    assert "bundle" not in j and all(
        p.get("scan") and "image" not in p for p in j["pages"]
    )
    assert client.get(path + "/files/1").content == packet
    assert client.get(path + "/pages/1").content.startswith(b"\xff\xd8")
    assert client.get(path + "/pages/3").status_code == 404
    assert client.get(path + "/files/0").status_code == 404


def test_consistent_reads(monkeypatch):
    from types import SimpleNamespace

    monkeypatch.setenv("PRIVATE_STORE_ID", "test")
    monkeypatch.setattr(storage, "CLOUD", True)
    urls = []

    def read(url, access):
        assert access == "private"
        urls.append(url)
        return SimpleNamespace(body=b'{"status":"closed"}')

    monkeypatch.setattr(storage, "get_blob", read)
    assert storage.load("a" * 32)["status"] == "closed"
    assert urls[0].endswith(".json?cache=0")


@pytest.mark.parametrize(
    "body",
    [
        {},
        dict(network=True, decision="approve"),
        dict(decision="approve", amount=0),
        dict(decision="partial", amount=0),
        dict(decision="reject", amount=400),
        dict(decision="approve", amount=7000),
    ],
)
def test_inconsistent_actions(client, body):
    assert (
        client.post(
            "/api/cases/demo0", json={**body, "reason": "Check action"}
        ).status_code
        == 422
    )


def test_chat_prioritizes_amount_and_exemptions(client, monkeypatch):
    monkeypatch.setenv("USE_OLLAMA", "1")

    def fail(*args):
        raise AssertionError("Financial facts should not be generated")

    monkeypatch.setattr(service, "ask", fail)

    def answer(q):
        return client.post("/api/cases/demo0/ask", json={"question": q}).json()[
            "answer"
        ]

    assert "₹39,000" in answer("What is the payable amount?")
    assert "₹76,600" in answer("How much is paid?")
    assert "not reduced" in answer("Which costs are exempt from room rent scaling?")
    assert "No matching" in answer("What does this say about a space telescope?")
