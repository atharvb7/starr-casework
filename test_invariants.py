"""Check invariants across plan, network, age, stay type and rounding boundaries."""

from copy import deepcopy
from itertools import product

from rules import adjudicate
from test_rules import case


def test_payment_conservation():
    for plan, network, age, daycare, fee in product(
        ["FAMILY", "SMART", "SENIOR"],
        [True, False],
        [60, 61],
        [False, True],
        [
            1,
            99,
            100,
            4999,
            5000,
            5001,
            6000,
            6001,
            9999,
            10000,
            10001,
            20000,
            42001,
            700000,
        ],
    ):
        items = [
            ("Room rent", fee),
            ("Nursing charges", 1301),
            ("Diagnostics", 987),
            ("Gloves", 300),
        ]
        c, p = case(
            plan=plan,
            age=age,
            rate=fee,
            items=items,
            summary="Day care" if daycare else "",
        )
        original = deepcopy((c, p))
        a = adjudicate(c, p, network)
        assert original == (c, p)
        assert sum(l["paid"] for l in a["lines"]) == a["result"]["payable_amount"]
        assert all(
            0 <= l["paid"] <= l["allowed"] <= l["billed"] and l["reason"]
            for l in a["lines"]
        )
        assert a["lines"][2]["allowed"] == 987 and a["lines"][3]["allowed"] == 0
        base_share = {"FAMILY": 0, "SMART": 10 if age >= 61 else 0, "SENIOR": 20}[plan]
        assert a["share"] == min(30, base_share + (0 if network else 15))
        assert a["limited"] <= p["SumInsured"]
        if daycare:
            assert a["base"] == fee + 1301 + 987
        else:
            limit = 6000 if plan == "FAMILY" else 5000
            assert a["lines"][0]["allowed"] == min(fee, limit)


def test_waiting_calendar_and_exclusions():
    for dx in [
        "Cataract",
        "Inguinal hernia",
        "Knee replacement",
        "Hysterectomy",
        "Kidney stones",
    ]:
        c, p = case(
            day="2027-02-28", end="2027-02-28", diagnosis=dx, start="2025-03-01"
        )
        assert adjudicate(c, p, True)["result"]["decision"] == "reject"
        p["FirstPolicyStartDate"] = "2025-02-28"
        assert adjudicate(c, p, True)["result"]["decision"] == "approve"
    for dx in [
        "Cosmetic treatment",
        "Self-inflicted injury",
        "Treatment outside India",
    ]:
        c, p = case(diagnosis=dx)
        assert adjudicate(c, p, True)["result"]["payable_amount"] == 0
