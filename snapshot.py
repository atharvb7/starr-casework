import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from core import core


def fetch(row):
    p = row["policy_number"]
    file = Path("data") / (p + ".json")
    if file.exists():
        return
    try:
        r = core.call("GetPolicy", PolicyNumber=p)
        if "Plan" in r:
            file.write_text(json.dumps(r))
        else:
            print(r, flush=True)
    except Exception as e:
        print(e, flush=True)


if __name__ == "__main__":
    Path("data").mkdir(exist_ok=True)
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(fetch, json.load(open(sys.argv[1] + "/claims_index.json"))))
