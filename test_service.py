from fastapi.testclient import TestClient
from service import app
import pytest
import storage, service
from core import Core, matches
from demo import sample, pdf
from download import fetch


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
