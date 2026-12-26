import pytest

from rules import adjudicate


def case(
    plan="FAMILY",
    age=51,
    day="2027-01-01",
    end="2027-01-02",
    summary="",
    diagnosis="Dengue",
    start="2020-01-01",
    items=None,
    rate=8000,
):
    items = items or [("Room rent", 8000), ("Nursing", 4000), ("Pharmacy", 2000)]
    c = dict(
        fields=dict(
            admission_date=day,
            discharge_date=end,
            diagnosis=diagnosis,
            total_billed=sum(n for _, n in items),
        ),
        summary=summary,
        items=items,
        flags=[],
        icu=False,
        rate=rate,
    )
    p = dict(Plan=plan, Age=age, FirstPolicyStartDate=start, SumInsured=500000)
    return c, p


cases = [
    ("Dec admission", case(day="2026-12-31", end="2027-01-01"), False, 11000, 11000),
    ("Jan admission", case(), False, 11000, 9350),
    ("Same date", case(end="2027-01-01"), True, 11000, 14000),
    ("Day-care + outside", case(summary="Day-care"), False, 11000, 11900),
    (
        "Senior ceiling",
        case(
            "SENIOR", summary="day care", items=[("Dialysis", 50000), ("Gloves", 2000)]
        ),
        False,
        40000,
        35000,
    ),
    (
        "Cataract",
        case(
            diagnosis="Cataract",
            rate=0,
            summary="Day care",
            items=[("Surgeon", 30000), ("Pharmacy", 10000)],
        ),
        False,
        35000,
        29750,
    ),
    ("Smart 61", case("SMART", 61, items=[("Pharmacy", 40000)]), False, 36000, 30000),
    ("Smart 60", case("SMART", 60, items=[("Pharmacy", 40000)]), False, 40000, 34000),
    (
        "Waiting",
        case(diagnosis="Cataract", summary="DAY CARE", start="2025-01-02"),
        False,
        0,
        0,
    ),
]


@pytest.mark.parametrize("name,args,network,before,after", cases)
def test_change(name, args, network, before, after):
    for old, expected in [(True, before), (False, after)]:
        a = adjudicate(*args, network, legacy=old)
        assert (
            sum(x["paid"] for x in a["lines"])
            == a["result"]["payable_amount"]
            == expected
        )
        assert (a["result"]["claim_type"] == "daycare") == (
            not old
            and name
            in [
                "Same date",
                "Day-care + outside",
                "Senior ceiling",
                "Cataract",
                "Waiting",
            ]
        )


def test_unknown():
    assert adjudicate(*case(), None)["result"]["decision"] == "query"


def test_boundaries():
    for dx, start, pay in [
        ("Cataract", "2025-01-01", 11000),
        ("Fever", "2026-12-02", 11000),
        ("Fever", "2026-12-03", 0),
        ("Accident", "2026-12-30", 11000),
    ]:
        assert (
            adjudicate(*case(diagnosis=dx, start=start), True)["result"][
                "payable_amount"
            ]
            == pay
        )


def test_icu():
    c, p = case()
    c["icu"] = True
    assert adjudicate(c, p, True)["result"]["payable_amount"] == 14000
