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
import csv, os, random, sys, time, datetime, imaplib, smtplib
from email.message import EmailMessage
from email.utils import formatdate, make_msgid, formataddr
sys.path.insert(0, "/Users/austinkluis/Desktop/TULSA_SURGICAL_ARTS copy/ATLAS_WORKSPACE_2026-08-18")
import atlas_mail as am

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, "email_v1.txt")
SUPP = os.path.join(HERE, "suppression.txt")
LOG = os.path.join(HERE, "sent_log.csv")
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

def replied_domains(user, pw, domains):
    M = imaplib.IMAP4_SSL("imap.gmail.com", 993); M.login(user, pw); M.select("INBOX", readonly=True)
    hit = set()
    for d in domains:
        typ, data = M.search(None, 'FROM', '"%s"' % (d if "@" in d else "@" + d))
        if typ == "OK" and data[0].split(): hit.add(d)
    M.logout(); return hit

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
    todo = [r for r in todo if key(r["email"]) not in rep][:max(cap, 0)]
    print("eligible=%d replied_domains=%d sending=%d live=%s" % (len(rows), len(rep), len(todo), live))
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
                time.sleep(random.uniform(25, 60))
            else:
                print("DRY %d %s" % (i, r["email"]))
if __name__ == "__main__":
    main()
