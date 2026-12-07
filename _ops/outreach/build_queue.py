#!/usr/bin/env python3
"""master_contacts.csv -> queue.csv, ordered by fit. Prime candidates first:
cosmetic/plastic surgery, med spa, dermatology -> orthodontist, dentist -> chiropractor -> lawyer -> kids play -> PE.
Max 3 addresses per business (role inboxes like info/office/marketing first). Oklahoma surgery/med-spa/derm
excluded (TSA's local market)."""
import csv, re
import json, os, leads
CACHE = json.load(open(leads.CACHE)) if os.path.exists(leads.CACHE) else {}
PRI = {k: v for k, v in leads.FIT.items() if v >= 12}   # national outreach: high-ticket, search-driven verticals only
ROLE = re.compile(r"^(marketing|info|office|contact|hello|frontdesk|front\.desk|admin|manager|practice|reception|appointments|team|owner)")
OK_NAMES = {"ok", "oklahoma"}
rows = [r for r in csv.DictReader(open("harvest/out/master_contacts.csv")) if r["category"] in PRI]
rows = [r for r in rows if not (r["state"].strip().lower() in OK_NAMES and r["category"] in ("surgeon","medspa","dermatology"))]
def rank(r):
    a = CACHE.get(leads.host(r["website"])) if r["website"] else None
    if a is None: return (1, -PRI[r["category"]], 0, "")            # not yet audited: after audited leads
    if not a.get("ok"): return (9, 0, 0, "")                         # site dead today: stale lead, skip
    sc, g = leads.score(r["category"], a)
    r["score"], r["finding"] = sc, leads.finding(a, g)
    return (0, -sc, 0 if ROLE.match(r["email"]) else 1, (r["website"] or "").lower())
for r in rows: r["_rank"] = rank(r)
rows = [r for r in rows if r["_rank"][0] != 9]
rows.sort(key=lambda r: r["_rank"])
per, out = {}, []
for r in rows:
    k = (r["website"] or r["name"]).lower()
    if per.get(k, 0) >= 3: continue
    per[k] = per.get(k, 0) + 1; out.append(r)
CRED = re.compile(r"\b(MD|M\.D\.|DO|DDS|DMD|FACS|PA|PC|PLLC)\b\.?", re.I)
def greet(name):
    words = [w for w in re.split(r"[\s,]+", CRED.sub(" ", name)) if w]
    if re.search(r"\b(MD|M\.D\.|DDS|DMD|DO|FACS)\b", name) and 1 < len(words) <= 4 and not re.search(r"(?i)center|clinic|group|associates|institute|surgery|dental|plastic|&", name):
        last = words[-1] if not re.fullmatch(r"[A-Z]\.?", words[-1]) else words[0]
        # FSQ often lists "Last First M" for practitioners
        if re.fullmatch(r"[A-Z][a-z]+ [A-Z][a-z]+ [A-Z]", " ".join(words)): last = words[0]
        return "Dr. " + last.strip(".").title()
    return ""
def safe_greet(r):
    g = greet(r["name"])
    if not g: return ""
    last = re.sub(r"[^a-z]", "", g.split(" ", 1)[1].lower())
    hay = re.sub(r"[^a-z]", "", (r["email"] + r["website"]).lower())
    return g if len(last) >= 3 and last in hay else ""   # only greet by name when the listing and the site agree
with open("queue.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=["email","first_name","practice","finding","category","source","score"]); w.writeheader()
    for r in out: w.writerow({"email": r["email"], "first_name": safe_greet(r), "practice": r["name"], "finding": r.get("finding", ""), "category": r["category"], "source": r["source"], "score": r.get("score", "")})
cats = {}
for r in out: cats[r["category"]] = cats.get(r["category"], 0) + 1
print("audited+scored in queue:", sum(1 for r in out if r.get("score") != ""))
print("queue", len(out), "businesses", len(per), cats)
