#!/usr/bin/env python3
"""SMTP mailbox verification (no message sent): MX -> EHLO -> MAIL FROM -> RCPT TO -> QUIT.
Also probes a random address on the domain to detect catch-all. Cached in verified.json.
Result: valid | invalid | catchall | unknown."""
import json, os, random, smtplib, socket, string, sys, concurrent.futures as cf
import dns.resolver
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "verified.json")
HELO, FROM = "mail.atlas-authority.com", "verify@atlas-authority.com"
cache = json.load(open(CACHE)) if os.path.exists(CACHE) else {}
_dom = {}
def mx(dom):
    try: return [str(r.exchange).rstrip(".") for r in sorted(dns.resolver.resolve(dom, "MX", lifetime=6), key=lambda r: r.preference)]
    except Exception: return []
def rcpt(host, addrs):
    s = smtplib.SMTP(timeout=12); s.connect(host, 25); s.ehlo(HELO)
    try:
        s.mail(FROM); out = [s.rcpt(a)[0] for a in addrs]
    finally:
        try: s.quit()
        except Exception: pass
    return out
def check(email):
    if email in cache: return email, cache[email]
    dom = email.split("@")[1]; hosts = mx(dom)
    if not hosts: return email, "invalid"
    junk = "".join(random.choices(string.ascii_lowercase + string.digits, k=14)) + "@" + dom
    res = "unknown"
    for h in hosts[:2]:
        try:
            c_real, c_junk = rcpt(h, [email, junk])
            if c_real >= 500: res = "invalid"
            elif c_real in (250, 251): res = "catchall" if c_junk in (250, 251) else "valid"
            else: res = "unknown"
            break
        except (socket.timeout, OSError, smtplib.SMTPException): continue
    return email, res
def verify_many(emails, workers=24):
    todo = [e for e in emails if e not in cache]
    with cf.ThreadPoolExecutor(workers) as ex:
        for e, r in ex.map(check, todo): cache[e] = r
    json.dump(cache, open(CACHE, "w"))
    return {e: cache[e] for e in emails}
if __name__ == "__main__":
    res = verify_many(sys.argv[1:])
    for e, r in res.items(): print(r, e)
