#!/usr/bin/env python3
"""Lead scoring from each practice's LIVE homepage (fetched today), on the gaps Atlas Authority closes.
Fit  = how much a won patient/case is worth and how search-driven the vertical is.
Need = measured gaps on the site: no structured data, no FAQ markup, no llms.txt, stale footer year,
       not mobile-ready, no HTTPS, heavy page, thin title/description, DIY builder.
Ability = high-ticket procedures named on the site, multiple locations.
Each finding sentence is only written from a gap actually measured. Cache: leads_cache.json."""
import csv, json, os, re, time, datetime, urllib.parse, concurrent.futures as cf, requests, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "harvest"))
from build_list import fetch_html, UA
HERE = os.path.dirname(os.path.abspath(__file__)); CACHE = os.path.join(HERE, "leads_cache.json")
FIT = {"surgeon": 40, "medspa": 30, "lasik": 32, "hair_restoration": 32, "fertility": 34, "bariatric": 32, "implant_cosmetic_dentist": 30,
       "pi_lawyer": 34, "dermatology": 24, "vein": 22, "orthodontist": 20, "dentist": 12, "chiropractor": 6, "lawyer": 8, "kids_play": 4, "private_equity": 10}
TICKET = re.compile(r"\b(?:facelift|deep plane|rhinoplasty|breast augment|mommy makeover|tummy tuck|abdominoplasty|liposuction|bbl|brazilian butt|blepharoplasty|"
                    r"all-on-4|all on 4|dental implant|veneers|invisalign|lasik|smile|ivf|egg freezing|gastric sleeve|bypass|hair transplant|fue|"
                    r"truck accident|wrongful death|catastrophic injury|morpheus8|coolsculpting|emsculpt|botox|filler)\b", re.I)
YEAR = re.compile(r"(?:©|&copy;|copyright)\s*(?:\d{4}\s*[-–]\s*)?(20\d\d)", re.I)
BUILDER = re.compile(r"wix\.com|squarespace|godaddy|weebly|site123|jimdo", re.I)
cache = json.load(open(CACHE)) if os.path.exists(CACHE) else {}
def host(site): return urllib.parse.urlparse(site if site.startswith("http") else "http://" + site).netloc.lower().removeprefix("www.")
def audit(site):
    h = host(site); base_https = "https://" + h
    out = {"host": h, "ok": False}
    html = None
    for base in (base_https, "http://" + h):
        try: html = fetch_html(base + "/", deadline=15)
        except Exception: html = None
        if html: out["https"] = base.startswith("https"); break
    if not html: return h, out
    lo = html.lower(); this_year = datetime.date.today().year
    years = [int(y) for y in YEAR.findall(html)]
    try:
        lr = requests.get(base_https + "/llms.txt", headers={"User-Agent": UA}, timeout=(5, 5))
        llms = lr.status_code == 200 and "text/plain" in lr.headers.get("content-type", "") and "<html" not in lr.text[:500].lower()
    except Exception: llms = False
    tm = re.search(r"<title[^>]*>(.*?)</title>", html, re.I | re.S); md = re.search(r'<meta[^>]+name=["\']description["\'][^>]*content=["\']([^"\']*)', html, re.I)
    out.update(ok=True, jsonld='application/ld+json' in lo, faq='"faqpage"' in lo or "'faqpage'" in lo,
               llms=llms, year=max(years) if years else None, viewport='name="viewport"' in lo or "name='viewport'" in lo,
               kb=len(html) // 1024, title=len(tm.group(1).strip()) if tm else 0, desc=len(md.group(1).strip()) if md else 0,
               builder=(BUILDER.search(lo).group(0) if BUILDER.search(lo) else ""), ticket=sorted({m.lower() for m in TICKET.findall(html)})[:6],
               locations=len(set(re.findall(r'href=["\'][^"\']*/locations?/[a-z0-9\-]+', lo))))
    out["stale"] = bool(out["year"] and out["year"] <= this_year - 2)
    return h, out
def gaps(a):
    g = []
    if not a.get("ok"): return g
    if not a["jsonld"]: g.append(("no structured data (schema markup), so Google and AI assistants can't read your services, doctors and reviews as facts", 14))
    elif not a["faq"]: g.append(("no FAQ markup, which is what AI answers like Google's AI Overviews and ChatGPT pull from", 8))
    if not a["llms"]: g.append(("no llms.txt file telling AI crawlers what your practice does", 5))
    if a["stale"]: g.append(("the footer still reads © %d" % a["year"], 9))
    if not a["viewport"]: g.append(("the homepage isn't set up for phones", 12))
    if a.get("https") is False: g.append(("the site still loads over plain http, without a secure connection", 12))
    if a["kb"] > 1500: g.append(("the homepage HTML alone is %d KB, which slows it down on phones" % a["kb"], 6))
    if a["desc"] == 0: g.append(("no meta description, so Google writes your search snippet for you", 6))
    if a["builder"]: g.append(("it's built on %s, which limits what can be tuned for search" % a["builder"].split(".")[0].title(), 6))
    return sorted(g, key=lambda x: -x[1])
def score(cat, a):
    g = gaps(a)
    need = min(sum(w for _, w in g), 40)
    ability = min(len(a.get("ticket", [])) * 4, 16) + min(a.get("locations", 0) * 2, 8)
    return FIT.get(cat, 5) + need + ability, g
def finding(a, g):
    if not g: return ""
    top = [t for t, _ in g[:2]]
    return "I looked at %s today: %s." % (a["host"], "; also, ".join(top))
if __name__ == "__main__":
    rows = list(csv.DictReader(open(os.path.join(HERE, "harvest/out/master_contacts.csv"))))
    sites = sorted({r["website"] for r in rows if r["website"] and host(r["website"]) not in cache and r["category"] in FIT and FIT[r["category"]] >= 20})
    print("auditing", len(sites), "sites", flush=True); t0 = time.time()
    with cf.ThreadPoolExecutor(48) as ex:
        for i, (h, a) in enumerate(ex.map(audit, sites), 1):
            cache[h] = a
            if i % 500 == 0: json.dump(cache, open(CACHE, "w")); print(i, round(time.time() - t0), flush=True)
    json.dump(cache, open(CACHE, "w")); print("done", len(cache), round(time.time() - t0))
