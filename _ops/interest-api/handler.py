"""Atlas Authority interest form: receive, store, notify.

POST from https://www.atlas-authority.com/#interest (a plain HTML form; no JavaScript needed).
- Validates and size-limits every field. A filled honeypot is answered as a success and dropped.
- Per-IP limit: HOURLY_LIMIT submissions per hour (salted IP hash, DynamoDB row with TTL).
- Stores the submission in DynamoDB, then emails the founder through SES with Reply-To = submitter.
- Never emails the submitter: a public form must not be usable to send mail to strangers.
- A browser form gets a 303 to /thanks/ (or /interest-error/); a JSON caller gets JSON.
"""
import base64
import hashlib
import json
import os
import re
import time
import uuid
from datetime import datetime, timezone
from urllib.parse import parse_qs

import boto3

TABLE = os.environ["TABLE"]
NOTIFY_TO = os.environ["NOTIFY_TO"]
NOTIFY_FROM = os.environ["NOTIFY_FROM"]
SITE = os.environ.get("SITE", "https://www.atlas-authority.com")
SALT = os.environ["IP_SALT"]
HOURLY_LIMIT = int(os.environ.get("HOURLY_LIMIT", "5"))

_ddb = None
_ses = None


def ddb():
    global _ddb
    if _ddb is None:
        _ddb = boto3.client("dynamodb")
    return _ddb


def ses():
    global _ses
    if _ses is None:
        _ses = boto3.client("sesv2")
    return _ses


EMAIL_RE = re.compile(r"^[^@\s<>\"(),;:]{1,64}@[A-Za-z0-9](?:[A-Za-z0-9-]{0,62}[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,62}[A-Za-z0-9])?)*\.[A-Za-z]{2,24}$")
INDUSTRIES = {
    "plastic-cosmetic-surgery": "Plastic / cosmetic surgery",
    "med-spa": "Med spa / aesthetics",
    "dentistry": "Dentistry",
    "orthodontics": "Orthodontics",
    "chiropractic": "Chiropractic",
    "other-medical": "Other medical practice",
    "law-firm": "Law firm",
    "family-entertainment": "Indoor playground / family entertainment",
    "private-equity": "Private equity / multi-location group",
    "other": "Other",
}
LIMITS = {"name": 120, "email": 254, "business": 160, "website": 200, "industry": 40,
          "locations": 6, "role": 80, "phone": 40, "message": 2000, "source": 40}
REQUIRED = ("name", "email", "business", "industry")
HONEYPOT = "company_url"


def _clean(value, limit):
    value = (value or "").replace("\r", " ").replace("\x00", "")
    value = re.sub(r"[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f]", "", value)
    return value.strip()[:limit]


def parse_body(event):
    raw = event.get("body") or ""
    if event.get("isBase64Encoded"):
        raw = base64.b64decode(raw).decode("utf-8", "replace")
    if len(raw) > 16000:
        raise ValueError("too_large")
    ctype = ""
    for k, v in (event.get("headers") or {}).items():
        if k.lower() == "content-type":
            ctype = v.lower()
    if "application/json" in ctype:
        data = json.loads(raw or "{}")
        if not isinstance(data, dict):
            raise ValueError("bad_json")
        return {k: str(v) for k, v in data.items() if isinstance(v, (str, int, float))}, False
    form = parse_qs(raw, keep_blank_values=True, max_num_fields=40)
    return {k: v[0] for k, v in form.items()}, True


def validate(data):
    out = {k: _clean(data.get(k), n) for k, n in LIMITS.items()}
    missing = [k for k in REQUIRED if not out[k]]
    if missing:
        return None, "missing:" + ",".join(missing)
    if not EMAIL_RE.match(out["email"]):
        return None, "email"
    if out["industry"] not in INDUSTRIES:
        return None, "industry"
    if out["website"] and not re.match(r"^(https?://)?[A-Za-z0-9.-]+\.[A-Za-z]{2,24}(/\S*)?$", out["website"]):
        return None, "website"
    if out["locations"] and not out["locations"].isdigit():
        return None, "locations"
    return out, None


def ip_hash(event):
    ip = ((event.get("requestContext") or {}).get("http") or {}).get("sourceIp", "0.0.0.0")
    return hashlib.sha256((SALT + ip).encode()).hexdigest()[:32]


def rate_limited(iph):
    hour = int(time.time() // 3600)
    resp = ddb().update_item(
        TableName=TABLE,
        Key={"pk": {"S": f"RATE#{iph}#{hour}"}},
        UpdateExpression="ADD n :one SET expires_at = :exp",
        ExpressionAttributeValues={":one": {"N": "1"}, ":exp": {"N": str((hour + 2) * 3600)}},
        ReturnValues="UPDATED_NEW",
    )
    return int(resp["Attributes"]["n"]["N"]) > HOURLY_LIMIT


def store(rec):
    item = {k: {"S": v} for k, v in rec.items() if v}
    ddb().put_item(TableName=TABLE, Item=item, ConditionExpression="attribute_not_exists(pk)")


def notify(rec):
    lines = [
        f"New Atlas Authority interest form submission ({rec['received_at']})",
        "",
        f"Name:       {rec['name']}",
        f"Email:      {rec['email']}",
        f"Business:   {rec['business']}",
        f"Industry:   {INDUSTRIES.get(rec['industry'], rec['industry'])}",
        f"Role:       {rec.get('role') or '-'}",
        f"Website:    {rec.get('website') or '-'}",
        f"Locations:  {rec.get('locations') or '-'}",
        f"Phone:      {rec.get('phone') or '-'}",
        f"Source:     {rec.get('source') or '-'}",
        "",
        "Message:",
        rec.get("message") or "-",
        "",
        f"Record id: {rec['pk']} (DynamoDB table {TABLE})",
        "Reply to this email to answer the sender directly.",
    ]
    subject = f"Atlas interest: {rec['business']} ({INDUSTRIES.get(rec['industry'], 'Other')})"
    ses().send_email(
        FromEmailAddress=NOTIFY_FROM,
        Destination={"ToAddresses": [NOTIFY_TO]},
        ReplyToAddresses=[rec["email"]],
        Content={"Simple": {
            "Subject": {"Data": subject[:200], "Charset": "UTF-8"},
            "Body": {"Text": {"Data": "\n".join(lines), "Charset": "UTF-8"}},
        }},
    )


def respond(is_form, ok, code=None):
    if is_form:
        target = f"{SITE}/thanks/" if ok else f"{SITE}/interest-error/"
        return {"statusCode": 303, "headers": {"Location": target, "Cache-Control": "no-store"}, "body": ""}
    body = {"ok": ok}
    if code:
        body["error"] = code
    return {"statusCode": 200 if ok else 400,
            "headers": {"Content-Type": "application/json", "Cache-Control": "no-store"},
            "body": json.dumps(body)}


def handler(event, context):
    method = ((event.get("requestContext") or {}).get("http") or {}).get("method", "POST")
    if method != "POST":
        return {"statusCode": 405, "headers": {"Allow": "POST"}, "body": ""}
    is_form = True
    try:
        data, is_form = parse_body(event)
    except Exception:
        return respond(is_form, False, "bad_request")
    if _clean(data.get(HONEYPOT), 200):
        return respond(is_form, True)  # bots get a quiet success and nothing is stored
    rec, err = validate(data)
    if err:
        return respond(is_form, False, err)
    iph = ip_hash(event)
    if rate_limited(iph):
        return respond(is_form, False, "rate_limited")
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    rec.update({"pk": f"LEAD#{now}#{uuid.uuid4().hex[:8]}", "received_at": now, "ip_hash": iph,
                "user_agent": _clean(((event.get("headers") or {}).get("user-agent")), 300)})
    store(rec)
    try:
        notify(rec)
    except Exception as exc:  # the lead is already stored; record the failure on it
        ddb().update_item(TableName=TABLE, Key={"pk": {"S": rec["pk"]}},
                          UpdateExpression="SET notify_error = :e",
                          ExpressionAttributeValues={":e": {"S": str(exc)[:500]}})
    return respond(is_form, True)
