import re
from datetime import date
from difflib import SequenceMatcher


def find(pattern, text, default=""):
    m = re.search(pattern, text, re.I | re.M)
    return m[1].strip() if m else default


def classify(t):
    for name, rx in [
        ("bill", "final bill|invoice|room rent|particulars"),
        ("discharge", "discharge summary|date of admission|diagnosis:"),
        ("id", "member:|sum insured|DOB:"),
        ("prescription", "MBBS|prescription|Rx "),
    ]:
        if re.search(rx, t, re.I):
            return name
    return "other"


def money(t):
    s = re.sub(r"\s", "", t)
    return int(re.sub("[^0-9]", "", re.sub("[.,]\\d{2}$", "", s)) or 0)


def charges(t):
    out = []
    for row in t.splitlines():
        m = re.match(
            r"^([A-Za-z][A-Za-z &()/.-]+?)\s*[:;]?\s+([\d, ]+[.,]\s*\d{2})\s*\.?$",
            row.strip(),
        )
        if m and not re.search("total|amount|balance|discount|bill date", m[1], re.I):
            out.append((m[1].strip(), money(m[2])))
    return out


def total(t):
    return money(find(r"^(?:grand )?total\s*:?\s*(?:rs\.?|₹)?\s*([\d, .]+)", t))


def norm(s):
    return re.sub("[^a-z]", "", s.lower()).replace("l", "i")


def extract(pages, p):
    def docs(k):
        return [i for i, t in enumerate(pages) if t["type"] == k]

    bills = docs("bill")
    sums = docs("discharge")
    if not bills or not sums:
        raise ValueError("Missing bill or summary")
    i, j = bills[0], sums[0]
    b, s = pages[i]["text"], pages[j]["text"]
    items = charges(b)
    billed = total(b)
    summary_name = find(r"^Name\s*:\s*(.+)", s)
    patient = summary_name or find(r"^Patient:\s*(.+)", b)
    sources = dict(patient_name=j if summary_name else i, diagnosis=j, total_billed=i)
    if norm(patient) == norm(p["MemberName"]):
        patient = p["MemberName"]
    diag = find(r"^Diagnosis\s*:\s*(.+)", s).split("(")[0].strip()
    flags = []
    issues = []
    fields = dict(patient_name=patient, diagnosis=diag, total_billed=billed)
    bill_dates = []
    for key, word, alt in [
        ("admission_date", "admission", "Admitted"),
        ("discharge_date", "discharge", "Discharged"),
    ]:
        x = find(r"Date of " + word + r"\s*:\s*([\d-]+)", s)
        y = find(alt + r"\s*:\s*([\d-]+)", b)
        if x and y and x != y:
            issues.append("Conflicting " + word + " dates")
        fields[key] = x or y
        sources[key] = j if x else i
        bill_dates.append(y)
    try:
        for d in [*bill_dates, fields["admission_date"], fields["discharge_date"]]:
            if d:
                date.fromisoformat(d)
        invalid = False
    except ValueError:
        invalid = True
    if (
        invalid
        or (all(bill_dates) and bill_dates[0] > bill_dates[1])
        or (
            fields["discharge_date"]
            and fields["admission_date"] > fields["discharge_date"]
        )
    ):
        flags.append("impossible_dates")
    if sum(v for _, v in items) != billed:
        flags.append("total_mismatch")
    names = [p["MemberName"]]
    ages = [int(p["Age"])]
    for pg in pages:
        t = pg["text"]
        if pg["type"] == "prescription":
            continue
        name = (
            find(r"^(?:Name|Member|Patient)\s*:\s*(.+)", t)
            .split("Collected")[0]
            .strip()
        )
        if name:
            names.append(name)
        age = find(r"^Age(?:\s*/\s*Sex)?\s*:\s*(\d+)", t)
        if age:
            ages.append(int(age))
        dob = find(r"^DOB:\s*([\d-]{10})", t)
        if dob and dob != p.get("DateOfBirth"):
            issues.append("Verify birth date")
    if (
        any(
            SequenceMatcher(None, norm(n), norm(names[0])).ratio() < 0.88 for n in names
        )
        or max(ages) - min(ages) > 1
        or len(set(ages[1:])) > 1
    ):
        flags.append("name_age_mismatch")
    if not all(fields.values()) or not items:
        issues.append("Incomplete documents")
    room = find(r"^Room\s*:(.+)", b)
    rate = money(find(r"([\d, ]+)\s*/\s*day", room))

    number = find(r"Bi.l No\s*[:;]?\s*([\w/-]+)", b)
    if len({find(r"Bi.l No\s*[:;]?\s*([\w/-]+)", pages[k]["text"]) for k in bills}) > 1:
        issues.append("Multiple invoices")
    hospital = b.strip().splitlines()[0]
    network = (
        False
        if re.search(
            r"non[- ]?network|out of network|network hospital\s*:\s*no", b + s, re.I
        )
        else True
        if re.search(r"in[- ]network|network hospital\s*:\s*yes", b + s, re.I)
        else None
    )
    return dict(
        fields=fields,
        items=items,
        summary=s,
        procedure=find(r"Procedure:\s*(.+)", s),
        rate=rate,
        icu="icu" in room.lower(),
        flags=flags,
        issues=issues,
        bill=number,
        hospital=hospital,
        network=network,
        copies=len(bills) - 1,
        sources=sources,
    )
