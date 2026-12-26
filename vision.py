import os

os.environ.setdefault("OPENCV_IO_MAX_IMAGE_PIXELS", "20000000")
import cv2, numpy as np, pymupdf, tesserocr, threading
from PIL import Image

local = threading.local()
cv2.setNumThreads(1)
pdf_lock = threading.Lock()


def images(raw, only=None):
    if raw.startswith(b"%PDF"):
        with pdf_lock:
            doc = pymupdf.open(stream=raw, filetype="pdf")
            if len(doc) > 50:
                raise ValueError("PDF too long")
            selected = range(len(doc)) if only is None else [only]
        for n in selected:
            with pdf_lock:
                p = doc[n]
                pix = p.get_pixmap(
                    matrix=pymupdf.Matrix(1800 / max(p.rect), 1800 / max(p.rect)),
                    colorspace=pymupdf.csGRAY,
                )
                a = np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.width)
            yield a
    else:
        a = cv2.imdecode(np.frombuffer(raw, np.uint8), 0)
        if a is None:
            raise ValueError("Unreadable image")
        yield a


def ocr(a):
    if not hasattr(local, "api"):
        local.api = tesserocr.PyTessBaseAPI(
            path=os.getenv("TESSDATA", "models"), lang="eng", psm=6
        )
    api = local.api
    h, w = a.shape
    if min(h, w) < 20 or max(h, w) > 10 * min(h, w):
        raise ValueError("Unsupported scan dimensions")
    x, y, b, d = cv2.boundingRect((a > 190).astype("uint8"))
    if b > w * 0.55 and d > h * 0.55:
        a = a[y : y + d, x : x + b]
    # Straighten text using horizontal projection sharpness
    small = cv2.resize(a, (700, int(700 * a.shape[0] / a.shape[1])))
    h, w = small.shape
    ink = (small < 140).astype("uint8")
    ink[: int(h * 0.04)] = 0
    ink[:, :30] = ink[:, -30:] = 0

    def score(angle):
        m = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1)
        return np.square(cv2.warpAffine(ink, m, (w, h), flags=0).sum(1)).sum()

    angle = max(np.arange(-4, 4.1, 0.2), key=score)
    h, w = a.shape
    a = cv2.warpAffine(
        a, cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1), (w, h), borderValue=255
    )
    a[a > 190] = 255
    api.SetImage(Image.fromarray(a))
    return api.GetUTF8Text()


def read_page(a):
    from extract import classify, charges, total

    text = ocr(a)
    kind = classify(text)
    rotation = 0
    if kind == "other":
        # Try quarter turns only when the upright text has no document anchors.
        import re

        if not re.search(r"lab|haemoglobin|platelets|creatinine|collected", text, re.I):
            for k in (1, 3, 2):
                candidate = ocr(np.ascontiguousarray(np.rot90(a, k)))
                if classify(candidate) != "other":
                    rotation = k
                    text = candidate
                    kind = classify(text)
                    a = np.ascontiguousarray(np.rot90(a, k))
                    break
    if kind == "bill" and sum(n for _, n in charges(text)) != total(text):
        from collections import Counter
        import re

        # Confirm a second read or vote by label, without deriving any value from the discrepancy.
        passes = [text]
        for sigma in (1, 0.8, 1.4, 0.6):
            alt = ocr(cv2.GaussianBlur(a, (5, 5), sigma))
            if total(alt) == total(text) > 0 and len(charges(alt)) == len(
                charges(text)
            ):
                if sum(n for _, n in charges(alt)) == total(alt):
                    return dict(text=alt, type=kind, rotation=rotation)
                passes.append(alt)
        vote = {}
        for label, value in charges(text):
            counts = Counter(dict(charges(t)).get(label) for t in passes)
            best, n = counts.most_common(1)[0]
            if best and n > len(passes) / 2 and best != value:
                vote[label] = best
        if vote and sum(vote.get(k, v) for k, v in charges(text)) == total(text):
            for key, n in vote.items():
                text = re.sub(
                    r"^" + re.escape(key) + r"\s+[\d, .]+$",
                    key + f" {n:,}.00",
                    text,
                    flags=re.M,
                )
    return dict(text=text, type=kind, rotation=rotation)
