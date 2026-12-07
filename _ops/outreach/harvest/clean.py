#!/usr/bin/env python3
"""Merge out/contacts_*.csv -> out/master_contacts.csv with strict quality rules.
Keep an address only if (a) its domain is the business's own website domain, or
(b) it is a free-mail address whose local part clearly belongs to the business (shares a 5+ char run
with the website host or business name). Drops placeholders, tracker/font/theme-author addresses, dupes."""
import csv, glob, os, re, urllib.parse
from build_list import FREEMAIL
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
JUNK = re.compile(r"(example|domain\.com|sentry|wixpress|info\.com$|test@|user@|email@|yourname|name@|mysite|godaddy|squarespace|wordpress)", re.I)
def alnum(s): return re.sub(r"[^a-z0-9]", "", s.lower())
def shares(a, b, n=5):
    return any(a[i:i+n] in b for i in range(max(0, len(a)-n+1))) if len(a) >= n else False
rows, seen, drops = [], set(), {}
for fn in sorted(glob.glob(os.path.join(OUT, "contacts_*.csv"))):
    for r in csv.DictReader(open(fn)):
        e = r["email"].strip().lower().replace("%20", "")
        e = re.sub(r"^(u003[ce]|x3[ce]|mailto:)+", "", e)
        e = re.sub(r"^[^a-z0-9]+", "", e)
        if e in seen or "@" not in e: continue
        lp, dom = e.split("@", 1)
        host = urllib.parse.urlparse(r["website"] if r["website"].startswith("http") else "http://" + r["website"]).netloc.lower().removeprefix("www.") if r["website"] else ""
        reason = None
        if JUNK.search(e): reason = "placeholder/tracker"
        elif dom in FREEMAIL:
            if not (shares(alnum(lp), alnum(host)) or shares(alnum(lp), alnum(r["name"]))): reason = "freemail_unrelated"
        elif host and not (dom == host or host.endswith("." + dom) or dom.endswith("." + host)): reason = "foreign_domain"
        elif not host: reason = None if r["source"] == "osm" else "no_site"
        if reason: drops[reason] = drops.get(reason, 0) + 1; continue
        seen.add(e); r["email"] = e; rows.append(r)
with open(os.path.join(OUT, "master_contacts.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=["email","name","category","website","phone","city","state","source"]); w.writeheader(); w.writerows(rows)
cats, biz = {}, set()
for r in rows: cats[r["category"]] = cats.get(r["category"], 0) + 1; biz.add((r["name"], r["state"]))
print(f"kept {len(rows)} emails at {len(biz)} businesses; by category {cats}; dropped {drops}")
