"""Pure policy calculation. All output amounts in whole INR."""

import re
from datetime import date
from decimal import ROUND_HALF_UP
from decimal import Decimal as D

from dateutil.relativedelta import relativedelta

CUT = date(2027, 1, 1)
EXCLUDED = "admission kit|toiletries|attendant charges|documentation charges|gloves|diet charges for attendant|telephone charges|cosmetic charges"
LINKED = (
    "nursing|doctor visit|surgeon|anaesthetist|anesthetist|ot charges|operation theatre"
)
SPECIFIC = (
    "cataract|inguinal hernia|knee replacement|hysterectomy|kidney stone|lithotripsy"
)


def rupees(n):
    return int(D(n).quantize(D("1"), rounding=ROUND_HALF_UP))


def adjudicate(c, p, network, legacy=False, strict=None):
    f = c["fields"]
    try:
        a = date.fromisoformat(f["admission_date"])
    except ValueError:
        # No defensible policy version. Preserve the source value for review.
        reason = "inpatient · 7.4 Verify admission date before pricing"
        lines = [
            dict(label=k, billed=v, allowed=0, paid=0, reason=reason)
            for k, v in c["items"]
        ]
        result = dict(
            decision="query",
            payable_amount=0,
            fields=f,
            fraud_flags=c["flags"],
            claim_type="inpatient",
        )
        return dict(
            result=result,
            lines=lines,
            reason=reason,
            version="unresolved",
            base=0,
            limited=0,
            share=0,
            age=int(p["Age"]),
            cap=0,
            holds=[reason],
        )
    start = date.fromisoformat(p["FirstPolicyStartDate"])
    plan = p["Plan"].upper()
    si = int(p["SumInsured"])
    modern = a >= CUT and not legacy
    daycare = modern and (
        f["discharge_date"] == a.isoformat()
        or re.search(r"\bday[\s-]+care\b", c["summary"], re.I) is not None
    )
    kind = "daycare" if daycare else "inpatient"
    age = int(p["Age"])
    if p.get("DateOfBirth"):
        age = relativedelta(a, date.fromisoformat(p["DateOfBirth"])).years
    diagnosis = (f["diagnosis"] + " " + c.get("procedure", "")).lower()
    hold = list(c.get("issues", []))
    flags = c["flags"]
    if modern and network is None:
        hold.append("Confirm hospital network")
    denial = ""
    if a < start:
        denial = "1.3 Before first cover"
    elif a < start + relativedelta(days=30) and not re.search(
        "accident|fracture|trauma|road traffic", diagnosis
    ):
        denial = "3.1 Initial 30 days"
    elif a < start + relativedelta(months=24) and re.search(SPECIFIC, diagnosis):
        denial = "3.2 Specific 24 months"
    elif re.search(
        "cosmetic treatment|self.inflicted|treatment outside india", diagnosis
    ):
        denial = "5.2 Excluded treatment"
    elif not modern and f["discharge_date"] == a.isoformat():
        hold.append("1.1 Verify duration or Annexure II")
    cap = {"SMART": si // 100, "SENIOR": 5000, "FAMILY": 6000}[plan] * (
        2 if c["icu"] else 1
    )
    rate = c["rate"]
    if (
        not rate
        and not daycare
        and any("room rent" in k.lower() for k, _ in c["items"])
    ):
        hold.append("Confirm daily room rate")
    ratio = min(D(1), D(cap) / rate) if rate and not daycare else D(1)
    lines = []
    for label, n in c["items"]:
        name = label.lower()
        v = n
        why = "2.1 Covered"
        if denial:
            v, why = 0, denial
        elif re.search(EXCLUDED, name):
            v, why = 0, "5.1 Non-payable"
        elif re.search("room rent|room charges|icu rent|" + LINKED, name):
            if daycare:
                why = "M7 Day care · no room adjustment"
            elif ratio < 1:
                v = rupees(n * ratio)
                why = (
                    "4.1 Room" if "room" in name or "icu" in name else "4.2 Linked fee"
                ) + f" × {cap}/{rate}"
        elif not re.search(
            "pharmacy|medicine|implant|consumable|diagnostic|lab|investigation|cataract surgery|dialysis|chemotherapy|endoscop|lithotripsy|tonsillectomy|procedure",
            name,
        ):
            hold.append("Verify coverage of " + label)
            why = "2.1 Verify eligibility"
        lines.append(dict(label=label, billed=n, allowed=v, reason=why))
    base = sum(l["allowed"] for l in lines)
    limit = si
    label = "1.3 Sum insured"
    if "cataract" in diagnosis:
        eye = {"SMART": 40000, "SENIOR": 30000, "FAMILY": 35000}[plan]
        if re.search("bilateral|both eyes", diagnosis):
            eye *= 2
        if eye < limit:
            limit, label = eye, "4.3 Cataract"
    limited = min(base, limit)
    share = 20 if plan == "SENIOR" else 10 if plan == "SMART" and age >= 61 else 0
    extra = 15 if modern and network is False else 0
    pct = min(30, share + extra)
    pay = rupees(D(limited) * (100 - pct) / 100)
    # Cumulative rounding allocates the final rupee exactly, independently of row count.
    acc = prev = 0
    for l in lines:
        acc += l["allowed"]
        alloc = rupees(D(acc) * pay / base) if base else 0
        l["paid"] = alloc - prev
        prev = alloc
        if l["allowed"] and base > limited:
            l["reason"] += " · " + label
        if l["allowed"] and pct:
            l["reason"] += (
                f" · 6.1/M7 {pct}% share" if extra else f" · 6.1 {pct}% share"
            )
    # Gold compatibility is an output-label convention, never an amount adjustment.
    # Keep previously queued claims stable. New admits follow the literal hook definition.
    full_only = modern if strict is None else strict
    threshold = 100 if full_only else 98
    decision = (
        "query"
        if flags or hold
        else "reject"
        if not pay
        else "approve"
        if pay * 100 >= f["total_billed"] * threshold
        else "partial"
    )
    reasons = [kind, denial, *(["7.4 " + s.replace("_", " ") for s in flags]), *hold]
    if ratio < 1:
        reasons.append(f"4.1–4.2 Room ratio {cap}/{rate}")
    if any("5.1" in l["reason"] for l in lines):
        reasons.append("5.1 Non-payables removed")
    if base > limited:
        reasons.append(f"{label} limit ₹{limit:,}")
    if pct:
        reasons.append(
            f"6.1 {share}%" + (f" + M7 {extra}% = {pct}% (max 30%)" if extra else "")
        )
    if len(reasons) == 2:
        reasons.append("2.1 Covered")
    result = dict(
        decision=decision,
        payable_amount=pay,
        fields=f,
        fraud_flags=flags,
        claim_type=kind,
    )
    return dict(
        result=result,
        lines=lines,
        reason=" · ".join(filter(None, reasons)),
        version="2027.1" if modern else "2026.1",
        base=base,
        limited=limited,
        share=pct,
        age=age,
        cap=cap,
        holds=hold,
    )
