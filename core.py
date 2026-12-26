"""SOAP 1.1 client. Only retry writes with a stable request identifier."""

import os
import threading
import time
from xml.etree import ElementTree as ET

import requests
from defusedxml.ElementTree import fromstring


class Core:
    def __init__(self):
        self.token = None
        self.lock = threading.Lock()

    def send(self, op, **fields):
        root = ET.Element(
            "soap:Envelope", {"xmlns:soap": "http://schemas.xmlsoap.org/soap/envelope/"}
        )
        call = ET.SubElement(
            ET.SubElement(root, "soap:Body"),
            op,
            xmlns="http://starrhealth.example/core/v1",
        )
        for k, v in fields.items():
            ET.SubElement(call, k).text = str(v)
        r = requests.post(
            os.getenv("CORE_URL", "https://d1zpa9eaxy19y4.cloudfront.net/core"),
            data=ET.tostring(root),
            headers={"Content-Type": "text/xml", "SOAPAction": op},
            timeout=(5, 14),
        )
        if b"Fault" not in r.content:
            r.raise_for_status()
        values = {
            e.tag.split("}")[-1]: e.text
            for e in fromstring(r.content).iter()
            if not len(e)
        }
        if b"Fault" in r.content:
            raise RuntimeError(str(values))
        return values

    def call(self, op, **kw):
        if op == "SubmitClaimDecision" and not kw.get("RequestId"):
            raise ValueError("Missing request ID")
        for attempt in range(4):
            token = None
            try:
                with self.lock:
                    if not self.token:
                        self.token = self.send(
                            "Login",
                            Username=os.environ["CORE_USER"],
                            Password=os.environ["CORE_PASSWORD"],
                        )["SessionToken"]
                    token = self.token
                return self.send(op, SessionToken=token, **kw)
            except RuntimeError as e:
                if "SESSION_EXPIRED" in str(e):
                    with self.lock:
                        if self.token == token:
                            self.token = None
                elif "SYSTEM_BUSY" not in str(e):
                    raise
                if attempt == 3:
                    raise
            except requests.RequestException:
                if attempt == 3:
                    raise
            time.sleep(0.4 * 2**attempt)


core = Core()


def matches(ack, check, amount):
    return bool(ack.get("ReferenceNumber")) and (
        ack["ReferenceNumber"] == check.get("ReferenceNumber")
        and float(check["PayableAmount"]) == amount
        and ack.get("Status") in ("RECORDED", "DECIDED")
        and check.get("Status") == "DECIDED"
    )
