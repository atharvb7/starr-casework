"""Use approved policy text only. Model output has no route back to calculation."""

import json
import os
import re
import sys
from pathlib import Path

import requests


def ask(prompt, image=None):
    r = requests.post(
        os.getenv("OLLAMA_URL", "http://127.0.0.1:11434") + "/api/chat",
        json=dict(
            model=os.getenv("MODEL", "qwen3.5:4b"),
            stream=False,
            think=False,
            options={"temperature": 0, "num_predict": 130},
            messages=[
                dict(role="user", content=prompt, images=[image] if image else [])
            ],
        ),
        timeout=70,
    )
    r.raise_for_status()
    return r.json()["message"]["content"].strip()


def review(plan, k, note):
    # Two unsafe generalizations seen in local model output during review.
    if k == "4.2":
        return "Scale only nursing, doctor visits, surgeon, anaesthetist and OT fees when rent exceeds the cap. Leave pharmacy, implants, consumables and diagnostics unchanged."
    if k == "6.1" and plan == "FAMILY":
        return "There is no base co-pay. Check the separate admission-year network amendment and any exclusions."
    return note


def prepare(folder):
    import pymupdf

    out = {}
    cache = {}
    for path in sorted(Path(folder).glob("*.pdf")):
        text = " ".join(pymupdf.open(path)[0].get_text().split())
        plan = path.name.split("_")[0].upper()
        parts = re.split(r"\s(\d\.\d)\s", text)
        out[plan] = {}
        for k, s in zip(parts[1::2], parts[2::2]):
            if k not in (
                "1.1",
                "1.3",
                "2.1",
                "3.1",
                "3.2",
                "4.1",
                "4.2",
                "4.3",
                "5.1",
                "5.2",
                "6.1",
                "7.4",
            ):
                continue
            quote = re.split(r" \d\. [A-Z]", s)[0]
            if quote not in cache:
                cache[quote] = ask(
                    "You support a hospital insurance claims officer. In one short plain English sentence, explain what to check under ONLY this clause. Do not add advice or facts. No headings. "
                    + quote
                )
                print(k, cache[quote], flush=True)
            out[plan][k] = dict(quote=quote, note=review(plan, k, cache[quote]))
    Path("data/draft.json").write_text(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    prepare(sys.argv[1])
