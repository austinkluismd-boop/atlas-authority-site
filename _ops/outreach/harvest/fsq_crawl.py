#!/usr/bin/env python3
"""Crawl the Foursquare OS Places (Apache-2.0) US target extract: visit each business site with the same
robots/no-harvest/MX rules as build_list.py, write out/contacts_FSQ_<n>.csv in shards (resumable)."""
import csv, os, sys, time, concurrent.futures as cf
from build_list import site_emails, has_mx, OUT
SRC = os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else "~/dev/fsq/fsq_us_targets.csv")
PREFIX = sys.argv[2] if len(sys.argv) > 2 else "FSQ"
def cat_of(c, name=""):
    c, n = c.lower(), name.lower()
    import re as _r
    for k, pat in [("surgeon", r"plastic surg|cosmetic surg|facial plastic|facelift|oculoplastic|breast cent|body contour"),
                   ("medspa", r"med ?spa|medical spa|aesthetic"), ("lasik", r"lasik|refractive"), ("hair_restoration", r"hair restoration|hair transplant"),
                   ("fertility", r"fertility|ivf|reproductive"), ("bariatric", r"bariatric|weight loss surg"), ("vein", r"vein (center|clinic|institute)"),
                   ("implant_cosmetic_dentist", r"dental implant|implant cent|cosmetic dent|smile design"), ("orthodontist", r"orthodont|invisalign"),
                   ("pi_lawyer", r"injury (law|attorney|lawyer)|accident (law|attorney|lawyer)|personal injury"), ("dermatology", r"dermatolog|skin (institute|center)")]:
        if _r.search(pat, n): return k
    if "orthodont" in n: return "orthodontist"
    if any(k in n for k in ("med spa", "medspa", "medical spa", "aesthetic", "plastic surg", "cosmetic surg")) and "cosmetics store" not in c:
        return "surgeon" if "surg" in n else "medspa"
    for k, pats in [("surgeon", ["plastic surgeon", "cosmetic surgeon"]), ("medspa", ["med spa", "medical spa"]), ("dermatology", ["dermatolog"]),
                    ("orthodontist", ["orthodont"]), ("dentist", ["dentist"]), ("chiropractor", ["chiropract"]),
                    ("lawyer", ["lawyer", "law office", "attorney"]), ("kids_play", ["play area", "trampoline", "indoor play", "family entertainment"]),
                    ("private_equity", ["private equity", "investment firm"])]:
        if any(p in c for p in pats): return k
    return "other"
rows = list(csv.DictReader(open(SRC)))
seen, biz = set(), []
for r in rows:
    key = (r["website"] or "").lower().split("//")[-1].split("/")[0].removeprefix("www.") or (r["email"] or "").lower()
    if not key or key in seen: continue          # one crawl per website (chains collapse to one)
    seen.add(key); r["cat"] = cat_of(r["cats"], r["name"])
    if r["cat"] == "other": continue
    if r["state"].strip().lower() in ("ok", "oklahoma") and r["cat"] in ("surgeon", "medspa", "dermatology", "hair_restoration", "vein"): continue
    biz.append(r)
PRI = {"surgeon":0, "medspa":1, "lasik":2, "hair_restoration":2, "fertility":2, "bariatric":2, "implant_cosmetic_dentist":3, "pi_lawyer":3, "dermatology":4, "vein":4, "orthodontist":5, "dentist":6, "chiropractor":7, "lawyer":8, "kids_play":9, "private_equity":9}
biz.sort(key=lambda r: PRI[r["cat"]])
from collections import Counter; print(Counter(r["cat"] for r in biz), flush=True)
print(f"FSQ extract rows {len(rows)} -> {len(biz)} unique sites", flush=True)
SHARD = 500
for si in range(0, len(biz), SHARD):
    fn = os.path.join(OUT, f"contacts_{PREFIX}_{si//SHARD:03d}.csv")
    if os.path.exists(fn): continue
    part, t0, out = biz[si:si+SHARD], time.time(), []
    def work(b):
        emails = [((b["email"] or "").lower(), "fsq")] if b["email"] else []
        if b["website"]:
            try: emails += site_emails(b["website"])[0]
            except Exception: pass
        return b, emails
    with cf.ThreadPoolExecutor(64) as ex:
        for fut in cf.as_completed([ex.submit(work, b) for b in part]):
            b, emails = fut.result()
            for e, src in emails:
                if e and has_mx(e.split("@")[-1]):
                    out.append({"email": e, "name": b["name"], "category": b["cat"], "website": b["website"], "phone": b["phone"],
                                "city": b["city"], "state": b["state"], "source": src})
    with open(fn + ".tmp", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["email","name","category","website","phone","city","state","source"]); w.writeheader(); w.writerows(out)
    os.rename(fn + ".tmp", fn)
    print(f"shard {si//SHARD:03d}: {len(part)} sites -> {len(out)} emails ({time.time()-t0:.0f}s)", flush=True)
