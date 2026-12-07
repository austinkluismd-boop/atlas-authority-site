#!/usr/bin/env python3
"""Atlas Authority outreach sender. Dry-run by default; --live required to send.
Caps: Google Workspace = 2,000 msgs/day/user, 3,000 external recipients/day,
1,500/day via mail merge. This script hard-caps at 1,500/day and defaults to 300
(new sender warm-up). Stops on reply (any INBOX mail from the recipient's domain),
honours suppression.txt (emails or @domains), logs every send to sent_log.csv.
Usage:
  python3 outreach.py test  TO_ADDR                  # one personalised test
  python3 outreach.py run   contacts.csv [--limit N] [--live] [--from-alias]
contacts.csv columns: email,first_name,practice,finding  (finding may be blank)
"""
import csv, os, random, re, sys, time, datetime, imaplib, smtplib
from email.message import EmailMessage
from email.utils import formatdate, make_msgid, formataddr
sys.path.insert(0, "/Users/austinkluis/Desktop/TULSA_SURGICAL_ARTS copy/ATLAS_WORKSPACE_2026-08-18")
import atlas_mail as am

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, "email_v1.txt")
SUPP = os.path.join(HERE, "suppression.txt")
LOG = os.path.join(HERE, "sent_log.csv")
BOUNCED = os.path.join(HERE, "bounced.txt")
HARD_CAP, DEFAULT_CAP = 1500, 300
RAMP = [300, 500, 750, 1000]  # new-sender warm-up, then the 1,000/day goal
ALIAS = "founder@atlas-authority.com"

def load_template():
    raw = open(TEMPLATE).read()
    first, body = raw.split("\n", 1)
    return first.replace("SUBJECT:", "").strip(), body.lstrip("\n")

def render(body, row):
    f = (row.get("finding") or "").strip()
    row = dict(row, finding=f)
    out = body.format(first_name=(row.get("first_name") or "there").strip(),
                      practice=(row.get("practice") or "your practice").strip(), finding=f)
    import re as _re
    return _re.sub(r"\n{3,}", "\n\n", out)

def suppressed():
    s = set()
    if os.path.exists(SUPP):
        s = {l.strip().lower() for l in open(SUPP) if l.strip() and not l.startswith("#")}
    return s

def already_sent():
    if not os.path.exists(LOG): return set()
    return {r["email"].lower() for r in csv.DictReader(open(LOG))}

def sent_today():
    if not os.path.exists(LOG): return 0
    d = datetime.date.today().isoformat()
    return sum(1 for r in csv.DictReader(open(LOG)) if r["ts"].startswith(d))

def replied_domains(user, pw, keys):
    """One pass over INBOX senders since the campaign began; match exact address or domain locally."""
    from email.utils import parseaddr
    M = imaplib.IMAP4_SSL("imap.gmail.com", 993); M.login(user, pw); M.select("INBOX", readonly=True)
    t, d = M.search(None, 'SINCE', '07-Dec-2026')
    senders = set()
    ids = d[0].split()
    for k in range(0, len(ids), 200):
        t, x = M.fetch(b",".join(ids[k:k+200]), "(BODY.PEEK[HEADER.FIELDS (FROM)])")
        for part in x:
            if isinstance(part, tuple):
                a = parseaddr(part[1].decode("utf-8", "ignore").split(":", 1)[-1].strip())[1].lower()
                if "@" in a: senders.add(a); senders.add(a.split("@")[1])
    M.logout()
    return {k for k in keys if k in senders}

def ingest_bounces(user, pw):
    """Read today's bounce notices, add bounced addresses to suppression.txt and mark them in bounced.txt."""
    import email as _email
    sent = {r["email"].lower() for r in csv.DictReader(open(LOG))} if os.path.exists(LOG) else set()
    M = imaplib.IMAP4_SSL("imap.gmail.com", 993); M.login(user, pw); M.select('"[Gmail]/All Mail"', readonly=True)
    t, d = M.search(None, 'SINCE', datetime.date.today().strftime("%d-%b-%Y"), 'OR', 'FROM', 'mailer-daemon', 'FROM', 'postmaster')
    found = set()
    for mid in d[0].split():
        t, x = M.fetch(mid, "(RFC822)"); raw = x[0][1].decode("utf-8", "ignore").lower()
        for e in set(re.findall(r"[a-z0-9._%+\-]+@[a-z0-9.\-]+\.[a-z]{2,}", raw)):
            if e in sent: found.add(e)
    M.logout()
    old = set(open(BOUNCED).read().split()) if os.path.exists(BOUNCED) else set()
    new = found - old
    if new:
        open(BOUNCED, "a").write("".join(e + "\n" for e in new)); open(SUPP, "a").write("".join(e + "\n" for e in new))
    return len(new)

def bounce_rate(window=200):
    rows = [r for r in csv.DictReader(open(LOG)) if r["status"] == "sent" and r["ts"] >= "2026-12-07T16:20"][-window:]  # since SMTP verification went in
    if len(rows) < 40: return 0.0
    b = set(open(BOUNCED).read().split()) if os.path.exists(BOUNCED) else set()
    return sum(1 for r in rows if r["email"].lower() in b) / max(len(rows), 1)

def build(user, to, subject, body, use_alias):
    m = EmailMessage()
    sender = ALIAS if use_alias else user
    m["From"] = formataddr(("Austin Kluis, MD", sender))
    m["To"], m["Subject"], m["Date"] = to, subject, formatdate(localtime=True)
    m["Message-ID"] = make_msgid(domain="atlas-authority.com")
    m["Reply-To"] = sender
    m["List-Unsubscribe"] = "<mailto:%s?subject=unsubscribe>" % sender
    m.set_content(body)
    return m

def send(user, pw, msg):
    with smtplib.SMTP("smtp.gmail.com", 587, timeout=30) as s:
        s.starttls(); s.login(user, pw); s.send_message(msg)

def main():
    user, pw = am.creds()
    subject, tpl = load_template()
    if sys.argv[1] == "test":
        row = {"first_name": "Austin", "practice": "Tulsa Surgical Arts",
               "finding": "For Tulsa Surgical Arts: [sample finding - each recipient gets one measured line about their own site]."}
        msg = build(user, sys.argv[2], "[TEST] " + subject, render(tpl, row), "--from-alias" in sys.argv)
        send(user, pw, msg); print("TEST SENT to", sys.argv[2], "from", msg["From"]); return
    rows = list(csv.DictReader(open(sys.argv[2])))
    live = "--live" in sys.argv
    cap = DEFAULT_CAP
    if "--limit" in sys.argv: cap = int(sys.argv[sys.argv.index("--limit") + 1])
    if "--ramp" in sys.argv and os.path.exists(LOG):
        days = sorted({r["ts"][:10] for r in csv.DictReader(open(LOG)) if r["status"] == "sent"})
        today = datetime.date.today().isoformat()
        n = len([d for d in days if d < today])
        cap = min(cap, RAMP[min(n, len(RAMP) - 1)])
    cap = min(cap, HARD_CAP) - sent_today()
    supp, done = suppressed(), already_sent()
    todo = []
    for r in rows:
        e = r["email"].strip().lower(); dom = e.split("@")[-1]
        if e in supp or "@" + dom in supp or e in done: continue
        todo.append(r)
    FREE = {"gmail.com","outlook.com","hotmail.com","yahoo.com","aol.com","icloud.com","me.com","msn.com","live.com","earthlink.net","comcast.net","att.net","sbcglobal.net","cox.net","bellsouth.net","verizon.net","protonmail.com","charter.net"}
    def key(e):  # free-mail: match the exact sender; business domain: any reply from the practice counts
        e = e.strip().lower(); d = e.split("@")[-1]
        return e if d in FREE else d
    keys = {key(r["email"]) for r in todo}
    rep = replied_domains(user, pw, keys) if keys else set()
    todo = [r for r in todo if key(r["email"]) not in rep]
    if "--today-cap" in sys.argv:   # owner override for today only, still under Google's per-user limits
        cap = min(int(sys.argv[sys.argv.index("--today-cap") + 1]), HARD_CAP) - sent_today()
    print("eligible=%d replied_domains=%d candidates=%d cap_left=%d live=%s" % (len(rows), len(rep), len(todo), cap, live), flush=True)
    import verify
    def deliverable(r, status):
        if status == "valid": return True
        # catch-all domains only when the address was found live on the practice's own site and is a role inbox
        return status == "catchall" and r.get("source", "") not in ("fsq", "osm", "") and bool(re.match(ROLE, r["email"]))
    ROLE = r"^(info|office|contact|hello|frontdesk|admin|reception|appointments|marketing|team|practice)@"
    sendable, i = [], 0
    while i < len(todo) and len(sendable) < max(cap, 0):
        chunk = todo[i:i+60]; i += 60
        res = verify.verify_many([r["email"].strip().lower() for r in chunk])
        sendable += [r for r in chunk if deliverable(r, res[r["email"].strip().lower()])]
    todo = sendable[:max(cap, 0)]
    print("verified sendable=%d (checked %d)" % (len(todo), min(i, len(rows))), flush=True)
    new = not os.path.exists(LOG)
    with open(LOG, "a", newline="") as fh:
        w = csv.writer(fh)
        if new: w.writerow(["ts", "email", "practice", "status"])
        for i, r in enumerate(todo, 1):
            msg = build(user, r["email"].strip(), subject, render(tpl, r), "--from-alias" in sys.argv)
            if live:
                try: send(user, pw, msg); st = "sent"
                except Exception as ex: st = "error:%s" % ex; print(st); 
                w.writerow([datetime.datetime.now().isoformat(), r["email"], r.get("practice", ""), st]); fh.flush()
                if "421" in st or "550" in st: print("Google throttled; stopping."); break
                if i % 50 == 0:
                    b = ingest_bounces(user, pw)
                    rate = bounce_rate()
                    print("progress %d sent, bounce rate last 200 = %.1f%% (+%d new bounces)" % (i, rate * 100, b), flush=True)
                    if rate > 0.03: print("Bounce rate above 3%; stopping to protect the domain."); break
                time.sleep(random.uniform(14, 30))
            else:
                print("DRY %d %s" % (i, r["email"]))
if __name__ == "__main__":
    main()
