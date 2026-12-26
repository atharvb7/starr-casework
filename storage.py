"""Random capability keys. One object per claim, isolated from the public queue."""

import json
import os
import re
import tempfile
import time
from pathlib import Path

from vercel.blob import BlobNotFoundError
from vercel.blob.sync import get_blob, put_blob

CLOUD = bool(os.getenv("VERCEL"))
ROOT = Path("data/jobs")


def store(k, x, once=False):
    assert re.fullmatch("[a-f0-9]{32,64}", k)
    body = json.dumps(x).encode()
    if CLOUD:
        put_blob(
            k + ".json",
            body,
            access="private",
            allow_overwrite=not once,
            cache_control_max_age=0,
            content_type="application/json",
        )
    else:
        ROOT.mkdir(exist_ok=True, parents=True)
        if once:
            with (ROOT / k).open("xb") as f:
                f.write(body)
        else:
            with tempfile.NamedTemporaryFile(dir=ROOT, delete=False) as f:
                f.write(body)
            os.replace(f.name, ROOT / k)


def load(k):
    if not re.fullmatch("[a-f0-9]{32,64}", k):
        return None
    target = k + ".json"
    # A just-closed case must not revert to the previous CDN snapshot at sync.
    if CLOUD and (sid := os.getenv("PRIVATE_STORE_ID")):
        target = f"https://{sid}.private.blob.vercel-storage.com/{target}?read={time.time_ns()}"
    try:
        return json.loads(
            get_blob(target, access="private").body
            if CLOUD
            else (ROOT / k).read_bytes()
        )
    except (FileNotFoundError, BlobNotFoundError):
        return None
