#!/usr/bin/env python3
"""master_contacts.csv -> queue.csv, ordered by fit. Prime candidates first:
cosmetic/plastic surgery, med spa, dermatology -> orthodontist, dentist -> chiropractor -> lawyer -> kids play -> PE.
Max 3 addresses per business (role inboxes like info/office/marketing first). Oklahoma surgery/med-spa/derm
excluded (TSA's local market)."""
import csv, re
PRI = {"surgeon":0, "medspa":1, "dermatology":2, "orthodontist":3, "dentist":4, "chiropractor":5, "lawyer":6, "kids_play":7, "private_equity":8}
ROLE = re.compile(r"^(marketing|info|office|contact|hello|frontdesk|front\.desk|admin|manager|practice|reception|appointments|team|owner)")
OK_NAMES = {"ok", "oklahoma"}
rows = [r for r in csv.DictReader(open("harvest/out/master_contacts.csv")) if r["category"] in PRI]
rows = [r for r in rows if not (r["state"].strip().lower() in OK_NAMES and r["category"] in ("surgeon","medspa","dermatology"))]
rows.sort(key=lambda r: (PRI[r["category"]], (r["website"] or r["name"]).lower(), 0 if ROLE.match(r["email"]) else 1))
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
with open("queue.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=["email","first_name","practice","finding","category","source"]); w.writeheader()
    for r in out: w.writerow({"email": r["email"], "first_name": greet(r["name"]), "practice": r["name"], "finding": "", "category": r["category"], "source": r["source"]})
cats = {}
for r in out: cats[r["category"]] = cats.get(r["category"], 0) + 1
print("queue", len(out), "businesses", len(per), cats)
