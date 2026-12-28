"""Build the subpages of atlas-authority.com from content.py + industries.py.

Writes (relative to the repo root): assets/site.css, <slug>/index.html for each industry,
results/oklahoma-surgical-arts/index.html, thanks/index.html, interest-error/index.html,
llms.txt, sitemap.xml and the IndexNow key file. Pages use same-origin fonts only.
"""
import html
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from content import (EMAIL, FONT_CSS, FORM_CSS, OSA, OSA_MONTHS, SITE, TSA, UPDATED,  # noqa: E402
                     form_html, pct, times)
from industries import INDUSTRIES  # noqa: E402

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[2]
INDEXNOW_KEY = "98fc79d0dee18d7abb95200f314d51d0"

BASE_CSS = FONT_CSS + """
:root{--canvas:#0B0B0C;--black:#000;--panel:#141416;--panel-2:#1B1B1E;--line:#2A2A2E;--ink:#F4F1E9;--ink-2:#C9C5B9;--muted:#9a968c;--gold:#C8A45C;--gold-hi:#E3C57E;--gold-dim:#8F7434;--serif:'Cormorant Garamond',Georgia,'Times New Roman',serif;--sans:'Inter',-apple-system,'Segoe UI',Roboto,Helvetica,Arial,sans-serif}
*,*::before,*::after{box-sizing:border-box}
body{margin:0;background:var(--canvas);color:var(--ink);font:400 17px/1.65 var(--sans);-webkit-font-smoothing:antialiased}
a{color:inherit}
:focus-visible{outline:2px solid var(--gold-hi);outline-offset:3px;border-radius:2px}
.skip{position:absolute;left:-9999px;top:0;background:var(--gold);color:#141416;padding:10px 18px;font:600 13px var(--sans);z-index:99}
.skip:focus{left:12px;top:12px}
.wrap{max-width:1120px;margin-inline:auto;padding-inline:clamp(20px,5vw,48px)}
header{position:sticky;top:0;z-index:50;background:rgba(11,11,12,.92);border-bottom:1px solid var(--line)}
.bar{display:flex;align-items:center;justify-content:space-between;height:64px}
.wordmark{font:600 17px/1 var(--serif);letter-spacing:.22em;text-transform:uppercase;text-decoration:none;color:var(--ink);white-space:nowrap}
.wordmark .tm{font:600 9px var(--sans);letter-spacing:0;vertical-align:super;color:var(--muted)}
nav{display:flex;gap:clamp(14px,3vw,30px)}
nav a{font:600 11.5px var(--sans);letter-spacing:.16em;text-transform:uppercase;text-decoration:none;color:var(--ink-2);padding:6px 0;border-bottom:1px solid transparent}
nav a:hover{color:var(--ink);border-color:var(--gold-dim)}
@media(max-width:720px){nav a:not(.nav-cta){display:none}}
.crumbs{font:400 13px var(--sans);color:var(--muted);margin:2.2rem 0 0}
.crumbs a{text-decoration:none;border-bottom:1px solid var(--line)}
.hero{padding:2.4rem 0 3.2rem}
.kicker{font:600 12px var(--sans);letter-spacing:.2em;text-transform:uppercase;color:var(--ink-2);margin:0 0 1.1rem}
h1{font:500 clamp(2.3rem,5.4vw,3.8rem)/1.1 var(--serif);margin:0 0 1.2rem}
h1 em{font-style:italic;color:var(--gold)}
h2{font:500 clamp(1.7rem,3.4vw,2.4rem)/1.18 var(--serif);margin:0 0 1.1rem}
h3{font:600 13px var(--sans);letter-spacing:.16em;text-transform:uppercase;margin:0 0 .7rem}
.lede{font:400 1.12rem/1.7 var(--sans);color:var(--ink-2);max-width:62ch;margin:0}
section{padding-block:clamp(3rem,7vh,5rem);border-top:1px solid var(--line)}
.prose{color:var(--ink-2);max-width:68ch}
ul.list{margin:1.2rem 0 0;padding:0;list-style:none;max-width:72ch}
ul.list li{padding:.85rem 0 .85rem 1.6rem;border-bottom:1px solid var(--line);color:var(--ink-2);position:relative}
ul.list li::before{content:"";position:absolute;left:0;top:1.45rem;width:8px;height:1px;background:var(--gold)}
.panel{background:var(--panel);border:1px solid var(--line);border-radius:2px;padding:24px 26px;max-width:76ch;color:var(--ink-2)}
.btn{display:inline-flex;align-items:center;justify-content:center;height:52px;padding:0 34px;border-radius:2px;font:600 13px var(--sans);letter-spacing:.12em;text-transform:uppercase;text-decoration:none}
.btn-gold{background:var(--gold);color:#141416}
.btn-gold:hover{background:var(--gold-hi)}
.btn-ghost{border:1px solid var(--line);color:var(--ink)}
.textlink{color:var(--gold-hi);text-decoration:none;border-bottom:1px solid var(--gold-dim)}
.faq{border-top:1px solid var(--line);margin-top:1.6rem}
.faq details{border-bottom:1px solid var(--line);padding:1.1rem 0}
.faq summary{cursor:pointer;font:500 1.25rem/1.35 var(--serif);list-style:none}
.faq summary::-webkit-details-marker{display:none}
.faq details p{color:var(--ink-2);max-width:70ch;margin:.7rem 0 0}
.stats{display:grid;grid-template-columns:repeat(3,1fr);border-top:1px solid var(--line);margin-top:2rem}
.stat{padding:1.6rem 1.4rem 1.6rem 0;border-bottom:1px solid var(--line)}
.stat .n{font:600 clamp(1.9rem,3.4vw,2.6rem)/1 var(--serif);color:var(--gold);display:block;margin-bottom:.5rem}
.stat .l{font:400 14.5px/1.5 var(--sans);color:var(--ink-2);display:block}
.stat .s{font:400 12px/1.5 var(--sans);color:var(--muted);display:block;margin-top:.5rem}
@media(max-width:760px){.stats{grid-template-columns:1fr}}
table.data{border-collapse:collapse;width:100%;max-width:820px;margin-top:1.4rem;font:400 14.5px/1.5 var(--sans)}
table.data th,table.data td{border-bottom:1px solid var(--line);padding:.7rem .6rem;text-align:right}
table.data th:first-child,table.data td:first-child{text-align:left}
table.data th{font:600 11px var(--sans);letter-spacing:.14em;text-transform:uppercase;color:var(--muted)}
.chart{margin-top:1.6rem;max-width:860px}
.chart svg{width:100%;height:auto;display:block}
.chart .col{fill:#5c5547}.chart .col.post{fill:var(--gold)}
.chart text{fill:var(--muted);font:400 11px var(--sans)}
.chart .val{fill:var(--ink-2);font:600 11px var(--sans)}
.chart .launch{stroke:var(--gold-hi);stroke-dasharray:4 4}
.small{font:400 13px/1.65 var(--sans);color:var(--muted);max-width:80ch}
.cta{text-align:center}
footer{background:var(--black);border-top:1px solid #1a1a1c;padding:3rem 0;text-align:center}
footer p{font:400 12.5px/1.9 var(--sans);color:var(--muted);margin:.6rem auto 0;max-width:80ch}
footer a{color:var(--ink-2);text-decoration:none;border-bottom:1px solid var(--line)}
""" + FORM_CSS


def page(path, title, description, body, ld, noindex=False):
    canonical = f"{SITE}/{path}" if path else f"{SITE}/"
    robots = '<meta name="robots" content="noindex">' if noindex else ""
    ind_links = " &middot; ".join(f'<a href="/{i["slug"]}/">{i["short"]}</a>' for i in INDUSTRIES)
    doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(description)}">
<link rel="canonical" href="{canonical}">
{robots}<meta name="theme-color" content="#0B0B0C">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Atlas Authority">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(description)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{SITE}/og.png">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/favicon.ico" sizes="48x48">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="preload" href="/assets/fonts/inter.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/assets/site.css">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header><div class="wrap bar">
  <a class="wordmark" href="/" aria-label="Atlas Authority home">Atlas&nbsp;Authority<span class="tm">™</span></a>
  <nav aria-label="Primary"><a href="/results/oklahoma-surgical-arts/">Results</a><a href="/#industries">Industries</a><a href="/#faq">FAQ</a><a class="nav-cta" href="#interest">Free audit</a></nav>
</div></header>
<main id="main">
{body}
</main>
<footer><div class="wrap">
  <p><a href="/">Atlas Authority™</a> &middot; <a href="/results/oklahoma-surgical-arts/">OSA case study</a> &middot; {ind_links}</p>
  <p><a href="mailto:{EMAIL}">{EMAIL}</a> &middot; <a href="/privacy.html">Privacy</a> &middot; <a href="/terms.html">Terms</a><br>&copy; 2026 Atlas Authority&trade;. No third-party scripts, no cookies, no trackers.</p>
</div></footer>
</body>
</html>
"""
    out = ROOT / path / "index.html" if path else ROOT / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(doc)
    return out


def org_ref():
    return {"@id": f"{SITE}/#org"}


def crumbs_ld(items):
    return {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": n + 1, "name": name, "item": url} for n, (name, url) in enumerate(items)]}


def form_section(source, preselect=None):
    return f"""<section class="cta" aria-labelledby="interest">
  <div class="wrap">
    <h2 id="interest">Request your free audit</h2>
    <p class="prose" style="margin-inline:auto">A written baseline of where you stand in Google, the map and AI answers, and what we would change first.</p>
    {form_html(source, preselect, heading_id="interest")}
  </div>
</section>"""


def build_industry(i):
    path = i["slug"] + "/"
    url = f"{SITE}/{path}"
    find = "\n".join(f"      <li>{html.escape(x)}</li>" for x in i["find"])
    do = "\n".join(f"      <li>{html.escape(x)}</li>" for x in i["do"])
    faq = "\n".join(f"      <details><summary>{html.escape(q)}</summary><p>{html.escape(a)}</p></details>" for q, a in i["faq"])
    body = f"""<div class="wrap">
  <p class="crumbs"><a href="/">Atlas Authority</a> / <a href="/#industries">Industries</a> / {html.escape(i['short'])}</p>
  <div class="hero">
    <p class="kicker">{html.escape(i['short'])}</p>
    <h1>{html.escape(i['h1'])}</h1>
    <p class="lede">{html.escape(i['intro'])}</p>
    <p style="margin-top:2rem"><a class="btn btn-gold" href="#interest">Request a free audit</a> <a class="btn btn-ghost" href="/results/oklahoma-surgical-arts/">See measured results</a></p>
  </div>
</div>
<section><div class="wrap">
  <h2>How people find you now</h2>
  <ul class="list">
{find}
  </ul>
</div></section>
<section><div class="wrap">
  <h2>What Atlas builds and runs for you</h2>
  <ul class="list">
{do}
  </ul>
  <p class="prose" style="margin-top:1.6rem">Every change is written to a ledger before it ships and graded against a baseline frozen before work starts. A number is called measured only when it comes straight from Google, your own systems or the engine&rsquo;s instruments.</p>
</div></section>
<section><div class="wrap">
  <h2>The rules we build around</h2>
  <p class="panel">{html.escape(i['rules'])}</p>
</div></section>
<section><div class="wrap">
  <h2>Measured at a cosmetic surgery practice</h2>
  <div class="stats">
    <div class="stat"><span class="n">{times(OSA['clicks_now'], OSA['clicks_yoy'])}</span><span class="l">Google Search clicks, year over year ({OSA['clicks_yoy']} &rarr; {OSA['clicks_now']}).</span><span class="s">Oklahoma Surgical Arts &middot; 28 days to Dec 4, 2026</span></div>
    <div class="stat"><span class="n">{times(OSA['impr_now'], OSA['impr_yoy'], 0)}</span><span class="l">Google Search impressions, same windows.</span><span class="s">Search Console</span></div>
    <div class="stat"><span class="n">{OSA['top10_from']}&rarr;{OSA['top10_to']}</span><span class="l">Searches averaging a top-10 position.</span><span class="s">28 days before launch vs 28 days to Nov 28</span></div>
  </div>
  <p class="small" style="margin-top:1.2rem">Before/after figures, not a controlled trial. <a class="textlink" href="/results/oklahoma-surgical-arts/">Full case study, windows and caveats &rarr;</a></p>
</div></section>
<section><div class="wrap">
  <h2>Questions</h2>
  <div class="faq">
{faq}
  </div>
</div></section>
{form_section('site-' + i['slug'], i['form'])}"""
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "WebPage", "@id": url + "#page", "url": url, "name": i["title"], "isPartOf": {"@id": f"{SITE}/#website"},
         "about": {"@id": url + "#service"}, "dateModified": UPDATED},
        {"@type": "Service", "@id": url + "#service", "name": i["title"], "provider": org_ref(),
         "areaServed": {"@type": "Country", "name": "United States"}, "audience": {"@type": "BusinessAudience", "audienceType": i["short"]},
         "description": i["intro"]},
        {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in i["faq"]]},
        crumbs_ld([("Atlas Authority", f"{SITE}/"), ("Industries", f"{SITE}/#industries"), (i["short"], url)]),
    ]}
    desc = f"{i['title']}: {i['card']} Measured at Oklahoma Surgical Arts: Google clicks {times(OSA['clicks_now'], OSA['clicks_yoy'])} year over year. Free audit."
    return page(path, f"{i['title']} | Atlas Authority™", desc[:300], body, ld)


def bar_chart(series_idx, label, fmt):
    vals = [m[series_idx] for m in OSA_MONTHS]
    W, H, L, B, T = 860, 300, 10, 40, 24
    n = len(vals)
    bw = (W - L * 2) / n
    vmax = max(vals) * 1.12
    out = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{html.escape(label)}">']
    launch_x = None
    for k, ((mon, _, _), v) in enumerate(zip(OSA_MONTHS, vals)):
        x = L + k * bw + bw * 0.15
        h = (H - B - T) * v / vmax
        y = H - B - h
        post = k >= 11  # Sep 2026 onward = first full months after the Aug 21 launch
        if k == 10:
            launch_x = L + k * bw + bw * (21 / 31)
        out.append(f'<rect class="col{" post" if post else ""}" x="{x:.1f}" y="{y:.1f}" width="{bw*0.7:.1f}" height="{h:.1f}"><title>{mon}: {fmt(v)}</title></rect>')
        out.append(f'<text class="val" x="{x + bw*0.35:.1f}" y="{y - 6:.1f}" text-anchor="middle">{fmt(v)}</text>')
        out.append(f'<text x="{x + bw*0.35:.1f}" y="{H - B + 18}" text-anchor="middle">{html.escape(mon)}</text>')
    out.append(f'<line class="launch" x1="{launch_x:.1f}" x2="{launch_x:.1f}" y1="{T - 8}" y2="{H - B}"/>')
    out.append(f'<text x="{launch_x + 6:.1f}" y="{T}" class="val">Atlas live Aug 21</text>')
    out.append("</svg>")
    return "\n".join(out)


def build_results():
    path = "results/oklahoma-surgical-arts/"
    url = f"{SITE}/{path}"
    rows = "\n".join(f"<tr><td>{html.escape(m)}</td><td>{c:.1f}</td><td>{i:,}</td></tr>" for m, c, i in OSA_MONTHS)
    body = f"""<div class="wrap">
  <p class="crumbs"><a href="/">Atlas Authority</a> / <a href="/#results">Results</a> / Oklahoma Surgical Arts</p>
  <div class="hero">
    <p class="kicker">Case study &middot; cosmetic surgery &middot; Oklahoma City</p>
    <h1>Oklahoma Surgical Arts: Google clicks <em>{times(OSA['clicks_now'], OSA['clicks_yoy'])}</em> year over year.</h1>
    <p class="lede">Atlas rebuilt the practice&rsquo;s web presence and put it on the Atlas engine on {OSA['launch']}. Atlas ran no paid ads. This page shows what Google&rsquo;s own instruments recorded, with every window stated, and what the numbers cannot tell you.</p>
  </div>
</div>
<section><div class="wrap">
  <h2>The headline numbers</h2>
  <div class="stats">
    <div class="stat"><span class="n">{OSA['clicks_yoy']}&rarr;{OSA['clicks_now']}</span><span class="l">Google Search clicks in 28 days ({pct(OSA['clicks_now'], OSA['clicks_yoy'])}).</span><span class="s">{OSA['window_yoy']} vs {OSA['window_now']}</span></div>
    <div class="stat"><span class="n">{OSA['impr_yoy']:,}&rarr;{OSA['impr_now']:,}</span><span class="l">Google Search impressions, same windows ({times(OSA['impr_now'], OSA['impr_yoy'], 0)}).</span><span class="s">Search Console, final data</span></div>
    <div class="stat"><span class="n">{OSA['top10_from']}&rarr;{OSA['top10_to']}</span><span class="l">Searches where the site averages a top-10 position.</span><span class="s">28 days before launch vs 28 days to Nov 28, 2026</span></div>
    <div class="stat"><span class="n">{OSA['urls_from']}&rarr;{OSA['urls_to']}</span><span class="l">Pages Google showed in results, language versions included.</span><span class="s">Oct 12&ndash;Nov 8, 2025 vs Oct 11&ndash;Nov 7, 2026</span></div>
    <div class="stat"><span class="n">92&rarr;519</span><span class="l">URLs indexed by Google (92 of 144 inspected before launch; 519 of 534 in November).</span><span class="s">URL Inspection, before launch vs Nov 2026</span></div>
    <div class="stat"><span class="n">{OSA['gbp_views_x']}&times; / {OSA['gbp_web_x']}&times;</span><span class="l">Business Profile views ({OSA['gbp_views_from']}&rarr;{OSA['gbp_views_to']:,}) and website clicks from it ({OSA['gbp_web_from']}&rarr;{OSA['gbp_web_to']}) a month.</span><span class="s">June vs October 2026, Google&rsquo;s Performance report</span></div>
  </div>
</div></section>
<section><div class="wrap">
  <h2>Clicks per day, by month</h2>
  <p class="prose">Google Search clicks per day for oklahomasurgicalarts.com. Gold bars are full months after launch.</p>
  <div class="chart">{bar_chart(1, "Google Search clicks per day by month, October 2025 to November 2026", lambda v: f"{v:.1f}")}</div>
  <h2 style="margin-top:3rem">Impressions per day, by month</h2>
  <div class="chart">{bar_chart(2, "Google Search impressions per day by month, October 2025 to November 2026", lambda v: f"{v:,.0f}")}</div>
  <table class="data"><thead><tr><th>Month</th><th>Clicks / day</th><th>Impressions / day</th></tr></thead><tbody>
{rows}
  </tbody></table>
  <p class="small" style="margin-top:1rem">Search Console date dimension, final data, averaged over the days Google returned (a few September and October days are missing from the export and are left out, not counted as zero).</p>
</div></section>
<section><div class="wrap">
  <h2>What Atlas did</h2>
  <ul class="list">
    <li>Rebuilt the site: procedure, surgeon and answer pages, with Spanish and Vietnamese versions, structured data and a fast, accessible build.</li>
    <li>Consolidated legacy domains so their history pointed at one site.</li>
    <li>Corrected the Google Business Profile category and listing details, and began map-grid tracking.</li>
    <li>Opened the site to AI crawlers and published answer pages the major AI engines can cite.</li>
    <li>Ran the engine daily: every change written to a ledger first, every result graded against the frozen baseline.</li>
  </ul>
</div></section>
<section><div class="wrap">
  <h2>What these numbers cannot tell you</h2>
  <div class="panel">
    <p style="margin-top:0">This is a before/after comparison, not a controlled trial. Search demand, seasonality, the practice&rsquo;s own marketing and Google&rsquo;s changes all move these figures. Clicks at OSA were already rising before launch (from 3.6 a day in November 2025 to 8.1 in July 2026), so the year-over-year multiple includes growth that predates Atlas. Against the 28 days just before launch ({OSA['window_pre']}), clicks rose from {OSA['clicks_pre']} to {OSA['clicks_now']} ({pct(OSA['clicks_now'], OSA['clicks_pre'])}) and impressions from {OSA['impr_pre']:,} to {OSA['impr_now']:,}.</p>
    <p>Impressions grew much faster than clicks, partly because Google now answers more searches on the results page itself. That is why Atlas also tracks map position, AI-answer citations and, where systems allow, consultations and cases.</p>
    <p style="margin-bottom:0">For comparison, at the larger and long-established Tulsa Surgical Arts, impressions rose {pct(TSA['impr_now'], TSA['impr_yoy'])} year over year in the same 28 days while clicks held ({TSA['clicks_yoy']:,} &rarr; {TSA['clicks_now']:,}).</p>
  </div>
</div></section>
{form_section('site-osa-case-study')}"""
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "Article", "@id": url + "#article", "headline": f"Oklahoma Surgical Arts: Google clicks {times(OSA['clicks_now'], OSA['clicks_yoy'])} year over year",
         "url": url, "datePublished": UPDATED, "dateModified": UPDATED, "author": {"@type": "Person", "name": "Austin M. Kluis, MD"},
         "publisher": org_ref(), "about": {"@type": "MedicalBusiness", "name": "Oklahoma Surgical Arts", "url": "https://oklahomasurgicalarts.com/"},
         "description": f"Measured Search Console and Business Profile results after Atlas Authority went live on {OSA['launch']}."},
        crumbs_ld([("Atlas Authority", f"{SITE}/"), ("Results", f"{SITE}/#results"), ("Oklahoma Surgical Arts", url)]),
    ]}
    desc = (f"Case study: after Atlas went live, Oklahoma Surgical Arts recorded {OSA['clicks_now']} Google clicks in 28 days vs "
            f"{OSA['clicks_yoy']} a year earlier, and {OSA['impr_now']:,} impressions vs {OSA['impr_yoy']:,}. Windows, sources and caveats.")
    return page(path, "Oklahoma Surgical Arts case study: Google clicks 3.4× | Atlas Authority™", desc, body, ld)


def build_simple(path, title, h1, text, ok):
    body = f"""<div class="wrap"><div class="hero" style="padding-top:5rem;min-height:50vh">
  <p class="kicker">{'Received' if ok else 'Not sent'}</p>
  <h1>{h1}</h1>
  <p class="lede">{text}</p>
  <p style="margin-top:2rem"><a class="btn btn-gold" href="/">Back to Atlas Authority</a></p>
</div></div>"""
    ld = {"@context": "https://schema.org", "@type": "WebPage", "name": title}
    out = page(path, title, title, body, ld, noindex=True)
    # these pages have no form, so drop the in-page form anchor from the nav
    out.write_text(out.read_text().replace('href="#interest">Free audit', 'href="/#interest">Free audit'))
    return out


def build_assets():
    (ROOT / "assets").mkdir(exist_ok=True)
    (ROOT / "assets" / "site.css").write_text(BASE_CSS)
    (ROOT / f"{INDEXNOW_KEY}.txt").write_text(INDEXNOW_KEY)
    urls = [("", "1.0"), ("results/oklahoma-surgical-arts/", "0.9")] + [(i["slug"] + "/", "0.8") for i in INDUSTRIES]
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u, p in urls:
        sm.append(f"  <url><loc>{SITE}/{u}</loc><lastmod>{UPDATED}</lastmod><priority>{p}</priority></url>")
    for u in ("privacy.html", "terms.html"):
        sm.append(f"  <url><loc>{SITE}/{u}</loc><priority>0.2</priority></url>")
    sm.append("</urlset>")
    (ROOT / "sitemap.xml").write_text("\n".join(sm) + "\n")
    ind = "\n".join(f"- [{i['title']}]({SITE}/{i['slug']}/): {i['card']}" for i in INDUSTRIES)
    llms = f"""# Atlas Authority

> Atlas Authority rebuilds a practice's or local business's website and runs an autonomous engine for SEO, AI search (AI Overviews, ChatGPT, Perplexity, Gemini), maps, reviews, CRM connection and, where vendors expose an API, EMR/CRM-linked attribution from inquiry to consult to case. Founded by Austin M. Kluis, MD. Contact: {EMAIL}.

Every figure Atlas publishes carries its window and source. Fees are flat and never a percentage of a practice's or firm's professional fees.

## Measured results
- [Oklahoma Surgical Arts case study]({SITE}/results/oklahoma-surgical-arts/): Google Search clicks {OSA['clicks_now']} in 28 days ({OSA['window_now']}) vs {OSA['clicks_yoy']} a year earlier ({OSA['window_yoy']}), {times(OSA['clicks_now'], OSA['clicks_yoy'])}; impressions {OSA['impr_now']:,} vs {OSA['impr_yoy']:,}; searches averaging top 10: {OSA['top10_from']} to {OSA['top10_to']}. Live {OSA['launch']}; no paid ads run by Atlas. Before/after, not a controlled trial.

## Industries
{ind}

## Engagement
- Free audit and written baseline first.
- Fixed: build fee plus flat monthly fee.
- Prove-it: small start fee; the larger fee is due only if day-60 metrics agreed in writing are met.
- Request an audit: {SITE}/#interest

## Full text
- Every public page as plain text: {SITE}/llms-full.txt
"""
    (ROOT / "llms.txt").write_text(llms)


class _MainText(__import__("html.parser").parser.HTMLParser):
    """The words a reader sees inside <main> of one built page (no script, style, picture, form or menu)."""
    SKIP = {"script", "style", "svg", "form", "nav", "noscript", "template"}
    BLOCK = {"p", "div", "section", "article", "tr", "dt", "dd", "blockquote", "figcaption", "summary", "details", "table", "ul", "ol", "br"}

    def __init__(self, container="main"):
        super().__init__(convert_charrefs=True)
        self.container = container   # a page with no <main> is read from its <body>, without the header and footer
        self.skip_tags = self.SKIP | ({"header", "footer"} if container != "main" else set())
        self.main = 0; self.skip = 0; self.out = []; self.title = []; self.in_title = False

    def handle_starttag(self, tag, attrs):
        if tag == "title" and not self.title and not self.main: self.in_title = True   # the page's own title, never a chart's
        if tag == self.container: self.main += 1
        if not self.main: return
        if tag in self.skip_tags: self.skip += 1
        if self.skip: return
        if tag in ("h1", "h2", "h3", "h4"): self.out.append("\n\n" + "#" * (int(tag[1]) + 2) + " ")
        elif tag == "li": self.out.append("\n- ")
        elif tag in self.BLOCK: self.out.append("\n\n")
        elif tag in ("span", "small", "label", "time", "cite", "button"): self.out.append(" ")   # the cells of a figure card sit side by side

    def handle_endtag(self, tag):
        if tag == "title": self.in_title = False
        if self.main and tag in self.skip_tags: self.skip = max(0, self.skip - 1)
        if self.main and not self.skip and tag in ("h1", "h2", "h3", "h4", "p", "li"): self.out.append("\n")
        if tag == self.container: self.main = max(0, self.main - 1)

    def handle_data(self, data):
        if self.in_title: self.title.append(data)
        if self.main and not self.skip: self.out.append(data)


def build_llms_full():
    """llms-full.txt: every page of the sitemap as plain text, taken from the built pages - so it can say nothing a page does not."""
    import re as _re
    paths = [""] + ["results/oklahoma-surgical-arts/"] + [i["slug"] + "/" for i in INDUSTRIES] + ["privacy.html", "terms.html"]
    parts = ["# Atlas Authority - full text of every public page",
             f"> The words of each page in {SITE}/sitemap.xml, in the sitemap's order. Short index: {SITE}/llms.txt"]
    for u in paths:
        f = ROOT / u / "index.html" if (not u or u.endswith("/")) else ROOT / u
        html = f.read_text(encoding="utf-8")
        p = _MainText("main" if "<main" in html else "body"); p.feed(html); p.close()
        text = "".join(p.out)
        text = _re.sub(r"[ \t\r\f\v]+", " ", text)
        text = "\n".join(line.strip() for line in text.split("\n"))
        text = _re.sub(r"\n{3,}", "\n\n", text).strip()
        if not text: raise SystemExit(f"llms-full: no text read from {f}")
        parts.append(f"## {' '.join(''.join(p.title).split())}\nURL: {SITE}/{u}\n\n{text}")
    out = ROOT / "llms-full.txt"
    out.write_text("\n\n".join(parts) + "\n", encoding="utf-8")
    return out


if __name__ == "__main__":
    build_assets()
    written = [build_industry(i) for i in INDUSTRIES]
    written.append(build_results())
    written.append(build_simple("thanks/", "Thank you | Atlas Authority™", "Thank you. Your request is in.",
                                f"The founder reads every request and will reply from {EMAIL}, usually the same day.", True))
    written.append(build_simple("interest-error/", "Request not sent | Atlas Authority™", "That didn&rsquo;t go through.",
                                f"Please check that your name, work email, business and industry are filled in and try again, or write directly to <a class=\"textlink\" href=\"mailto:{EMAIL}\">{EMAIL}</a>.", False))
    written.append(build_llms_full())   # last: it reads the pages written above
    for w in written:
        print("wrote", w.relative_to(ROOT))
