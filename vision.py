import cv2, numpy as np, pymupdf, tesserocr, threading, os
from PIL import Image

local = threading.local()
cv2.setNumThreads(1)
pdf_lock = threading.Lock()


def images(raw):
    if raw.startswith(b"%PDF"):
        with pdf_lock:
            doc = pymupdf.open(stream=raw, filetype="pdf")
            if len(doc) > 50:
                raise ValueError("PDF too long")
        for n in range(len(doc)):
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
    if kind == "bill" and sum(n for _, n in charges(text)) != total(text):
        # Accept an alternate pass only with independent agreement on the total.
        alt = ocr(cv2.GaussianBlur(a, (5, 5), 1))
        if total(alt) == total(text) > 0 and sum(n for _, n in charges(alt)) == total(
            alt
        ):
            text = alt
    return dict(text=text, type=kind)
