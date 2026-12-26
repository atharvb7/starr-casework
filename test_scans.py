import pytest

from extract import charges, extract
from judge import packet
from rules import adjudicate
from vision import images, read_page


@pytest.mark.parametrize(
    "opt",
    [dict(rotation=True), dict(local_dates=True), dict(whole=True), dict(split=True)],
)
def test_unseen_invoice_variants(opt):
    policy = dict(
        MemberName="Asha Roy",
        DateOfBirth="1955-01-01",
        FirstPolicyStartDate="2021-01-01",
        Age=72,
        Plan="SENIOR",
        SumInsured=500000,
    )
    files, fields = packet(
        policy, 393933, [("Dialysis", 50000), ("Gloves", 2000)], dict(same=True, **opt)
    )
    pages = [read_page(a) for file in files for a in images(file)]
    c = extract(pages, policy)
    assert c["fields"] == fields
    assert adjudicate(c, policy, False)["result"] == dict(
        decision="partial",
        payable_amount=35000,
        fields=fields,
        fraud_flags=[],
        claim_type="daycare",
    )


def test_charges():
    assert charges(
        "Age: 62\nParticulars\nPharmacy Rs 1,25,000\nDialysis INR 2500\nGloves 250.00\nTOTAL 127750\nPage 1"
    ) == [("Pharmacy", 125000), ("Dialysis", 2500), ("Gloves", 250)]


def test_cataract_line():
    from test_rules import case

    x = adjudicate(
        *case(
            "SENIOR",
            diagnosis="Cataract",
            items=[("Cataract surgery", 55000)],
            end="2027-01-01",
        ),
        False,
    )
    assert (
        x["result"]["payable_amount"] == 21000 and x["result"]["decision"] == "partial"
    )
