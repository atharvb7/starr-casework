"""Invented training cases. No organizer records or member data."""

import pymupdf


def sample(n):
    plan, name, hospital, dx, day, end, net, age = [
        (
            "SMART",
            "Meera Shah",
            "Lotus Medical Centre",
            "Acute appendicitis",
            "2027-01-03",
            "2027-01-05",
            False,
            62,
        ),
        (
            "SENIOR",
            "Arun Bose",
            "Riverside Hospital",
            "Cataract",
            "2027-01-01",
            "2027-01-01",
            False,
            69,
        ),
        (
            "FAMILY",
            "Nisha Roy",
            "City General Hospital",
            "Pneumonia",
            "2026-12-28",
            "2026-12-31",
            True,
            33,
        ),
        (
            "FAMILY",
            "Ravi Sen",
            "Unity Clinic",
            "Kidney stones",
            "2027-01-06",
            "2027-01-06",
            None,
            42,
        ),
        (
            "SMART",
            "Zoya Ali",
            "Sunrise Hospital",
            "Dengue fever",
            "2026-12-31",
            "2027-01-03",
            False,
            29,
        ),
        (
            "SENIOR",
            "Vijay Das",
            "Lakeview Centre",
            "Inguinal hernia",
            "2027-01-04",
            "2027-01-06",
            True,
            67,
        ),
        (
            "SENIOR",
            "Uma Rao",
            "Harbour Renal Centre",
            "Chronic kidney disease",
            "2027-01-01",
            "2027-01-01",
            False,
            68,
        ),
    ][n]
    start = "2026-05-12" if n == 5 else "2022-03-10"
    p = dict(
        Plan=plan,
        Age=age,
        MemberName=name,
        PolicyNumber="DEMO-81" + str(n),
        SumInsured=500000,
        FirstPolicyStartDate=start,
    )
    items = [
        ("Room rent", 16000),
        ("Nursing charges", 3200),
        ("Doctor visit charges", 4800),
        ("Surgeon fees", 28000),
        ("OT charges", 12000),
        ("Pharmacy", 8400),
        ("Diagnostics", 3600),
        ("Gloves", 600),
    ]
    if n in (1, 3):
        items = [("Surgeon fees", 34000), ("Pharmacy", 8000), ("Gloves", 250)]
    if n in (2, 4):
        items = [
            ("Room rent", 12000),
            ("Doctor visit charges", 3000),
            ("Pharmacy", 6200),
            ("Diagnostics", 2600),
        ]
    if n == 6:
        items = [("Dialysis", 50000), ("Gloves", 2000)]
    room = (
        ""
        if day == end
        else "Room: Single room @ Rs "
        + ("4,000/day x 3" if n in (2, 4) else "8,000/day x 2")
    )
    rows = "\n".join(f"{k:<28}{v:>12,.2f}" for k, v in items)
    billed = sum(v for _, v in items) + (10000 if n == 2 else 0)
    bill = f"""{hospital}
FINAL BILL / INVOICE
Bill No: SIM/882{n}
Patient: {name}
Age / Sex: {age}
Admitted: {day}
Discharged: {end}
{room}
Particulars                  Amount (Rs)
{rows}
TOTAL                       {billed:>12,.2f}"""
    summary = f"""{hospital}
DISCHARGE SUMMARY
Name: {name}
Age: {age} years
Date of admission: {day}
Date of discharge: {end}
Diagnosis: {dx}
Procedure: {["Appendectomy", "Day-care cataract surgery", "Medical management", "Lithotripsy", "Medical management", "Hernia repair", "Day-care dialysis"][n]}"""
    pages = [
        dict(text=bill, type="bill"),
        dict(text=summary, type="discharge"),
        dict(
            text=f"Member: {name}\nPolicy No: {p['PolicyNumber']}\nPlan: {plan}",
            type="id",
        ),
    ]
    return p, pages, net


def pdf(n):
    doc = pymupdf.open()
    for t in sample(n)[1]:
        page = doc.new_page()
        page.insert_text(
            (55, 80), t["text"], fontsize=15, fontname="cour", lineheight=1.6
        )
    return doc.tobytes()
