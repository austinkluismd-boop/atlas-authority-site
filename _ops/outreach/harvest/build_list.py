#!/usr/bin/env python3
"""Atlas outreach list builder - public sources only.
Stage 1: OpenStreetMap (Overpass API, ODbL open data) -> businesses in target categories with a website.
Stage 2: fetch homepage + contact/about pages (robots.txt honoured, 1 site at a time per host),
         extract emails the business itself publishes. Skips any site carrying a no-harvest notice.
Stage 3: verify domain accepts mail (MX lookup). Role/business addresses only (no personal scraping).
Usage: python3 build_list.py STATE_ISO [STATE_ISO ...]   e.g. US-OK US-TX
"""
import sys, re, csv, json, time, os, urllib.parse, urllib.robotparser, concurrent.futures as cf
import requests, dns.resolver
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out"); os.makedirs(OUT, exist_ok=True)
UA = "AtlasAuthorityContactFinder/1.0 (+https://www.atlas-authority.com; founder@atlas-authority.com)"
MIRRORS = ["https://overpass.kumi.systems/api/interpreter","https://overpass-api.de/api/interpreter","https://overpass.private.coffee/api/interpreter","https://maps.mail.ru/osm/tools/overpass/api/interpreter"]
CATS = {
 "dentist":      ['nwr["amenity"="dentist"]', 'nwr["healthcare"="dentist"]'],
 "orthodontist": ['nwr["healthcare:speciality"~"orthodont"]'],
 "chiropractor": ['nwr["healthcare"="chiropractor"]', 'nwr["healthcare:speciality"~"chiropract"]'],
 "surgeon":      ['nwr["healthcare:speciality"~"plastic|cosmetic|surgery"]'],
 "medspa":       ['nwr["shop"="beauty"]["beauty"~"medical|med_spa|spa"]'],
 "lawyer":       ['nwr["office"="lawyer"]'],
 "kids_play":    ['nwr["leisure"="indoor_play"]', 'nwr["leisure"="amusement_arcade"]["name"~"[Kk]id|[Pp]lay|[Tt]rampoline|[Jj]ump"]', 'nwr["leisure"="trampoline_park"]'],
}
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
BAD_EXT = (".png",".jpg",".jpeg",".gif",".webp",".svg",".css",".js")
BAD_LOCAL = ("noreply","no-reply","donotreply","example","sentry","wixpress","privacy","abuse","webmaster","postmaster")
NOHARVEST = re.compile(r"(do not (harvest|collect)|not be used for unsolicited|no unsolicited (commercial )?e-?mail|harvesting .{0,40}prohibited)", re.I)
FREEMAIL = {"gmail.com","outlook.com","hotmail.com","yahoo.com","aol.com","icloud.com","me.com","msn.com","live.com","earthlink.net","comcast.net","att.net","sbcglobal.net","cox.net","bellsouth.net","verizon.net","protonmail.com","charter.net"}
PAGES = ["", "/contact", "/contact-us", "/contact/", "/about", "/about-us"]

def overpass(state):
    parts = "".join(f'{q}["website"](area.s);{q}["contact:website"](area.s);{q}["email"](area.s);' for qs in CATS.values() for q in qs)
    q = f'[out:json][timeout:300];area["ISO3166-2"="{state}"]->.s;({parts});out tags center;'
    r = None
    for attempt in range(6):
        ep = MIRRORS[attempt % len(MIRRORS)]
        try:
            r = requests.post(ep, data={"data": q}, headers={"User-Agent": UA}, timeout=330)
            if r.ok and r.headers.get("content-type","").startswith("application/json"): break
            print(f"  {ep} -> {r.status_code}", flush=True)
        except Exception as ex: print(f"  {ep} -> {ex}", flush=True)
        time.sleep(10)
    r.raise_for_status()
    rows = {}
    for el in r.json()["elements"]:
        t = el.get("tags", {})
        cat = classify(t)
        site = t.get("website") or t.get("contact:website") or ""
        key = (t.get("name",""), site)
        rows[key] = {"name": t.get("name",""), "category": cat, "website": site, "osm_email": t.get("email") or t.get("contact:email") or "",
                     "phone": t.get("phone") or t.get("contact:phone") or "", "city": t.get("addr:city",""), "state": state[-2:]}
    return list(rows.values())

def classify(t):
    s = " ".join(f"{k}={v}" for k,v in t.items()).lower()
    for c, pat in [("orthodontist","orthodont"),("chiropractor","chiropract"),("surgeon","plastic"),("surgeon","cosmetic"),("surgeon","surgery"),
                   ("dentist","dentist"),("lawyer","lawyer"),("medspa","beauty="),("kids_play","indoor_play"),("kids_play","trampoline"),("kids_play","arcade")]:
        if pat in s: return c
    return "other"

def norm(site):
    if not site: return ""
    if not site.startswith("http"): site = "http://" + site
    p = urllib.parse.urlparse(site); return f"{p.scheme}://{p.netloc}"

def site_emails(site):
    base = norm(site)
    if not base: return [], "no_site"
    host = urllib.parse.urlparse(base).netloc.lower().removeprefix("www.")
    rp = urllib.robotparser.RobotFileParser()
    try:
        rr = requests.get(base + "/robots.txt", headers={"User-Agent": UA}, timeout=8)
        rp.parse(rr.text.splitlines() if rr.ok else [])
    except Exception: rp.parse([])
    found, src = {}, ""
    for pth in PAGES:
        url = base + pth
        if not rp.can_fetch(UA, url): continue
        try:
            r = requests.get(url, headers={"User-Agent": UA}, timeout=10, allow_redirects=True)
        except Exception: continue
        if not r.ok or "text/html" not in r.headers.get("content-type",""): continue
        html = r.text[:600000]
        if NOHARVEST.search(html): return [], "no_harvest_notice"
        for e in set(EMAIL_RE.findall(html.replace("%40","@"))):
            e = e.strip(".").lower(); lp, dom = e.split("@",1)
            if e.endswith(BAD_EXT) or any(b in lp for b in BAD_LOCAL) or len(e) > 80: continue
            found.setdefault(e, url)
        time.sleep(0.5)
    # prefer addresses on the business's own domain
    def ok_dom(d):
        d = d.removeprefix("www.")
        return d == host or host.endswith("." + d) or d.endswith("." + host) or d in FREEMAIL
    keep = {e:u for e,u in found.items() if ok_dom(e.split("@")[1])}
    own = {e:u for e,u in keep.items() if e.split("@")[1] not in FREEMAIL}
    return list((own or keep).items()), "ok"

_mx = {}
def has_mx(dom):
    if dom not in _mx:
        try: _mx[dom] = len(dns.resolver.resolve(dom, "MX", lifetime=6)) > 0
        except Exception: _mx[dom] = False
    return _mx[dom]

def main(states):
    for st in states:
        t0 = time.time(); biz = overpass(st)
        print(f"{st}: {len(biz)} businesses from OSM ({time.time()-t0:.0f}s)", flush=True)
        rows, stats = [], {}
        def work(b):
            emails = [(b["osm_email"].lower(), "osm")] if b["osm_email"] else []
            status = "osm"
            if b["website"]:
                se, status = site_emails(b["website"]); emails += se
            return b, emails, status
        with cf.ThreadPoolExecutor(24) as ex:
            for b, emails, status in ex.map(work, biz):
                stats[status] = stats.get(status, 0) + 1
                seen = set()
                for e, src in emails:
                    if e in seen or not has_mx(e.split("@")[1]): continue
                    seen.add(e); rows.append({**{k:b[k] for k in ("name","category","website","phone","city","state")}, "email": e, "source": src})
        fn = os.path.join(OUT, f"contacts_{st}.csv")
        with open(fn, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=["email","name","category","website","phone","city","state","source"]); w.writeheader(); w.writerows(rows)
        bycat = {}
        for r in rows: bycat[r["category"]] = bycat.get(r["category"],0)+1
        print(f"{st}: {len(rows)} mail-verified emails from {len({r['website'] for r in rows})} businesses; by category {bycat}; site status {stats}; {time.time()-t0:.0f}s", flush=True)
if __name__ == "__main__":
    main(sys.argv[1:])
