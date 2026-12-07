import json, os, sys, urllib.parse
os.environ.update(TABLE="t", NOTIFY_TO="a@atlas-authority.com", NOTIFY_FROM="f@atlas-authority.com", IP_SALT="s")
sys.path.insert(0, os.path.dirname(__file__))
import handler as h


class FakeDDB:
    def __init__(self): self.items, self.counts, self.updates = [], {}, []
    def update_item(self, **kw):
        k = kw["Key"]["pk"]["S"]
        if k.startswith("RATE#"):
            self.counts[k] = self.counts.get(k, 0) + 1
            return {"Attributes": {"n": {"N": str(self.counts[k])}}}
        self.updates.append(kw); return {}
    def put_item(self, **kw): self.items.append(kw["Item"])


class FakeSES:
    def __init__(self, fail=False): self.sent, self.fail = [], fail
    def send_email(self, **kw):
        if self.fail: raise RuntimeError("ses down")
        self.sent.append(kw)


def ev(fields, ctype="application/x-www-form-urlencoded", ip="1.2.3.4"):
    body = urllib.parse.urlencode(fields) if "form" in ctype else json.dumps(fields)
    return {"body": body, "headers": {"content-type": ctype, "user-agent": "t"},
            "requestContext": {"http": {"method": "POST", "sourceIp": ip}}}


GOOD = {"name": "Jane Roe", "email": "jane@example.com", "business": "Roe Dental", "industry": "dentistry",
        "website": "roedental.com", "locations": "2", "message": "Hi\r\nthere", "company_url": ""}


def setup(fail=False):
    h._ddb, h._ses = FakeDDB(), FakeSES(fail)


def test_good_form():
    setup(); r = h.handler(ev(GOOD), None)
    assert r["statusCode"] == 303 and r["headers"]["Location"].endswith("/thanks/")
    assert len(h._ddb.items) == 1 and len(h._ses.sent) == 1
    assert h._ses.sent[0]["ReplyToAddresses"] == ["jane@example.com"]
    assert h._ses.sent[0]["Destination"]["ToAddresses"] == ["a@atlas-authority.com"]


def test_honeypot_drops():
    setup(); r = h.handler(ev({**GOOD, "company_url": "http://spam"}), None)
    assert r["headers"]["Location"].endswith("/thanks/") and not h._ddb.items and not h._ses.sent


def test_bad_email_and_missing():
    setup()
    assert h.handler(ev({**GOOD, "email": "nope"}), None)["headers"]["Location"].endswith("/interest-error/")
    assert h.handler(ev({**GOOD, "business": ""}), None)["headers"]["Location"].endswith("/interest-error/")
    assert h.handler(ev({**GOOD, "industry": "casino"}), None)["headers"]["Location"].endswith("/interest-error/")
    assert h.handler(ev({**GOOD, "email": "a@b.com\nBcc: x@y.com"}), None)["headers"]["Location"].endswith("/interest-error/")
    assert not h._ddb.items


def test_rate_limit():
    setup()
    codes = [h.handler(ev(GOOD), None)["headers"]["Location"] for _ in range(7)]
    assert sum(c.endswith("/thanks/") for c in codes) == 5


def test_json_and_ses_failure_keeps_lead():
    setup(fail=True); r = h.handler(ev(GOOD, "application/json"), None)
    assert r["statusCode"] == 200 and json.loads(r["body"])["ok"] is True
    assert len(h._ddb.items) == 1 and h._ddb.updates and "notify_error" in h._ddb.updates[0]["UpdateExpression"]


def test_get_refused_and_oversize():
    setup(); e = ev(GOOD); e["requestContext"]["http"]["method"] = "GET"
    assert h.handler(e, None)["statusCode"] == 405
    big = ev({**GOOD, "message": "x" * 20000})
    assert h.handler(big, None)["headers"]["Location"].endswith("/interest-error/")


def test_lengths_capped():
    setup(); h.handler(ev({**GOOD, "message": "y" * 5000}), None)
    assert len(h._ddb.items[0]["message"]["S"]) == 2000
