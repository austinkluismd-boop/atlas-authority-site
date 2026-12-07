"""Patch index.html in place: results, services, industries, engagement, FAQ, interest form, schema.

Idempotent guard: refuses to run twice (looks for the results section id).
Every replacement must match exactly once, or the script stops without writing.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from content import (EMAIL, FORM_CSS, OSA, SITE, TSA, UPDATED, form_html, pct, times)  # noqa: E402
from industries import INDUSTRIES  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
P = ROOT / "index.html"
s = P.read_text()
if 'id="results"' in s:
    sys.exit("index.html already patched; nothing to do")


def rep(old, new):
    global s
    n = s.count(old)
    if n != 1:
        sys.exit(f"expected 1 match, found {n}: {old[:80]!r}")
    s = s.replace(old, new)


# ---------- head ----------
rep('<title>Atlas Authority™ — Physician Authority Infrastructure</title>',
    '<title>Atlas Authority™ — Be the answer on Google and AI search | Practice growth engine</title>')
rep('<meta name="description" content="The authority, attribution &amp; growth operating system for healthcare practices — baseline first, deliberate intervention, honest causal measurement.">',
    '<meta name="description" content="Atlas Authority rebuilds your website and runs an autonomous engine for SEO, AI search (AIO/GEO), maps, reviews, CRM and EMR-linked attribution. Measured at Oklahoma Surgical Arts: Google clicks 3.4× year over year. Free audit.">')

faq = [
    ("What is Atlas Authority?",
     "Atlas Authority is a growth engine for medical, dental and aesthetic practices and other trust-driven local businesses. It rebuilds the website, then runs an autonomous engine that publishes and repairs content, structured data, listings and AI-search signals every day, and measures what each change did against a frozen baseline."),
    ("How is Atlas different from an SEO or marketing agency?",
     "An agency sells hours and a monthly report. Atlas is software that works daily: every change is written to a ledger before it ships, results are graded against a baseline frozen before work starts, and a figure is labelled measured only when it comes straight from Google, the practice's own systems or the engine's instruments."),
    ("What results has Atlas produced?",
     f"At Oklahoma Surgical Arts, Google Search clicks were {OSA['clicks_now']} in the 28 days to December 4, 2026, against {OSA['clicks_yoy']} in the same 28 days a year earlier ({times(OSA['clicks_now'], OSA['clicks_yoy'])}); impressions rose from {OSA['impr_yoy']:,} to {OSA['impr_now']:,}. Atlas ran no paid ads. The full case study, with windows and sources, is at {SITE}/results/oklahoma-surgical-arts/."),
    ("What does Atlas build and run?",
     "A redesigned, fast website; SEO, AI-answer (AIO) and generative-engine (GEO) optimisation; Google Business Profile and directory work; review and social programs; CRM connection; paid-ad tracking; and, where the EMR or CRM vendor exposes an API, read-only links that tie an inquiry to a consult and a procedure."),
    ("Does Atlas touch patient or client data?",
     "Marketing measurement never needs identities. Where an EMR or CRM link is used, it reads counts by stage, not records, and anything that would identify a person stays inside the practice's own systems."),
    ("How is Atlas priced?",
     "Two ways: a fixed build fee plus a flat monthly fee, or a prove-it start in which the larger fee is due only after the day-60 metrics agreed in writing are met. Fees are flat. Atlas never takes a percentage of a practice's or firm's professional fees."),
    ("Who is Atlas for?",
     "Plastic and cosmetic surgeons, med spas, dentists, orthodontists, chiropractors, law firms, indoor playgrounds and family venues, and private-equity groups that own several of them."),
    ("How fast does it work?",
     "The rebuild and baseline come first, typically within weeks. Indexing and impressions usually move before clicks do: at Oklahoma Surgical Arts, impressions per day rose from 265 in July to 1,203 in September, and clicks per day from 8.1 in July to 11.7 in November. Each engagement sets its own day-60 metrics in writing before work starts."),
]
graph_extra = [
    {"@type": "Service", "@id": f"{SITE}/#service", "name": "Atlas Authority growth engine",
     "serviceType": "Website rebuild, SEO, AI-search (AIO/GEO) optimisation, local search, CRM and EMR-linked attribution",
     "provider": {"@id": f"{SITE}/#org"}, "areaServed": {"@type": "Country", "name": "United States"},
     "audience": {"@type": "BusinessAudience", "audienceType": "Medical, dental and aesthetic practices; law firms; family entertainment venues; private-equity groups"},
     "url": f"{SITE}/"},
    {"@type": "FAQPage", "@id": f"{SITE}/#faq", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]},
]
old_ld_tail = '''      "primaryImageOfPage": "https://www.atlas-authority.com/og.png"
    }
  ]'''
new_items = ",\n".join("    " + json.dumps(x, ensure_ascii=False) for x in graph_extra)
rep(old_ld_tail, '''      "primaryImageOfPage": "https://www.atlas-authority.com/og.png",
      "dateModified": "''' + UPDATED + '''"
    },
''' + new_items + '''
  ]''')

# ---------- css ----------
rep('/* Contact */', FORM_CSS + '''
/* Results band */
.res-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:0;border-top:1px solid var(--line);margin-top:3rem}
.res-grid .stat{padding:1.9rem 1.6rem 1.9rem 1.6rem;border-bottom:1px solid var(--line)}
.res-grid .stat:nth-child(3n+1){border-left:none;padding-left:0}
.res-grid .n{color:var(--gold)}
@media(max-width:860px){.res-grid{grid-template-columns:1fr 1fr}.res-grid .stat{border-left:1px solid var(--line);padding-left:1.6rem}.res-grid .stat:nth-child(odd){border-left:none;padding-left:0}}
@media(max-width:480px){.res-grid{grid-template-columns:1fr}.res-grid .stat{border-left:none;padding-left:0}}
.textlink{color:var(--gold-hi);text-decoration:none;border-bottom:1px solid var(--gold-dim)}
.textlink:hover{color:var(--ink)}
.ind{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin-top:3rem}
@media(max-width:960px){.ind{grid-template-columns:1fr 1fr}}
@media(max-width:560px){.ind{grid-template-columns:1fr}}
.ind a{display:block;background:var(--panel);border:1px solid var(--line);border-radius:2px;padding:22px 22px 20px;text-decoration:none;transition:border-color .24s,transform .24s}
.ind a:hover{border-color:var(--gold-dim);transform:translateY(-2px)}
.ind h3{font:600 12.5px var(--sans);letter-spacing:.16em;text-transform:uppercase;color:var(--ink);margin:0 0 .6rem}
.ind p{font:400 14.5px/1.55 var(--sans);color:var(--ink-2);margin:0}
.svc{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin-top:3rem}
@media(max-width:960px){.svc{grid-template-columns:1fr 1fr}}
@media(max-width:560px){.svc{grid-template-columns:1fr}}
.engage{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-top:3rem}
@media(max-width:760px){.engage{grid-template-columns:1fr}}
.faq{margin-top:2.6rem;border-top:1px solid var(--line)}
.faq details{border-bottom:1px solid var(--line);padding:1.2rem 0}
.faq summary{cursor:pointer;font:500 1.3rem/1.35 var(--serif);color:var(--ink);list-style:none}
.faq summary::-webkit-details-marker{display:none}
.faq summary::after{content:"+";float:right;color:var(--gold);font:400 1.4rem var(--sans)}
.faq details[open] summary::after{content:"\\2212"}
.faq details p{color:var(--ink-2);max-width:70ch;margin:.8rem 0 0}

/* Contact */''')

# ---------- nav + hero ----------
rep('''      <a href="#platform">Platform</a>
      <a href="#discipline">Discipline</a>
      <a href="#privacy">Privacy</a>
      <a class="nav-contact" href="#contact">Contact</a>''',
    '''      <a href="#results">Results</a>
      <a href="#services">Services</a>
      <a href="#industries">Industries</a>
      <a href="#faq">FAQ</a>
      <a class="nav-contact" href="#interest">Free audit</a>''')
rep('<p class="sub">The authority, attribution &amp; growth operating system for healthcare practices.</p>',
    '<p class="sub">The authority, attribution &amp; growth operating system for practices&nbsp;&mdash; medical, dental, aesthetic, legal&nbsp;&mdash; and the local businesses that compete on trust.</p>')
rep('''        <a class="btn btn-gold" href="mailto:drkluis@atlas-authority.com?subject=Atlas%20Authority%20inquiry">Write the founder</a>
        <a class="btn btn-ghost" href="#platform">See how it works</a>''',
    '''        <a class="btn btn-gold" href="#interest">Request a free audit</a>
        <a class="btn btn-ghost" href="#results">See the results</a>''')

# ---------- results section (after problem) ----------
results = f'''  <!-- ============ RESULTS ============ -->
  <section id="results" class="proof" aria-labelledby="h-results">
    <div class="wrap">
      <p class="kicker kicker-l">Measured, Not Claimed</p>
      <h2 id="h-results">Oklahoma Surgical Arts: Google clicks {times(OSA['clicks_now'], OSA['clicks_yoy'])} year over year.</h2>
      <p class="prose">Atlas rebuilt the practice&rsquo;s web presence and went live on {OSA['launch']}. No paid ads were run by Atlas. Every figure below is Google&rsquo;s own count, with its window.</p>
      <div class="res-grid">
        <div class="stat"><span class="chip">Measured</span><span class="n">{OSA['clicks_yoy']}&rarr;{OSA['clicks_now']}</span><span class="l">Google Search clicks in 28 days, year over year ({pct(OSA['clicks_now'], OSA['clicks_yoy'])}).</span><span class="s">{OSA['window_yoy']} vs {OSA['window_now']} &middot; Search Console</span></div>
        <div class="stat"><span class="chip">Measured</span><span class="n">{times(OSA['impr_now'], OSA['impr_yoy'], 0)}</span><span class="l">Google Search impressions, same windows ({OSA['impr_yoy']:,} &rarr; {OSA['impr_now']:,}).</span><span class="s">Search Console</span></div>
        <div class="stat"><span class="chip">Measured</span><span class="n">{OSA['top10_from']}&rarr;{OSA['top10_to']}</span><span class="l">Searches where the site averages a top-10 position.</span><span class="s">28 days before launch vs 28 days to Nov 28, 2026</span></div>
        <div class="stat"><span class="chip">Measured</span><span class="n">{OSA['urls_from']}&rarr;{OSA['urls_to']}</span><span class="l">Pages Google showed in results (language versions included).</span><span class="s">Oct 12&ndash;Nov 8, 2025 vs Oct 11&ndash;Nov 7, 2026</span></div>
        <div class="stat"><span class="chip">Measured</span><span class="n">{OSA['gbp_views_x']}&times;</span><span class="l">Google Business Profile views ({OSA['gbp_views_from']} &rarr; {OSA['gbp_views_to']:,} a month).</span><span class="s">June vs October 2026 &middot; Google&rsquo;s Performance report</span></div>
        <div class="stat"><span class="chip">Measured</span><span class="n">{OSA['gbp_web_x']}&times;</span><span class="l">Website clicks from the Business Profile ({OSA['gbp_web_from']} &rarr; {OSA['gbp_web_to']} a month).</span><span class="s">June vs October 2026</span></div>
      </div>
      <p class="tests">Against the 28 days before launch ({OSA['window_pre']}), clicks rose from <strong>{OSA['clicks_pre']}</strong> to <strong>{OSA['clicks_now']}</strong> and impressions from <strong>{OSA['impr_pre']:,}</strong> to <strong>{OSA['impr_now']:,}</strong>. At the larger, established Tulsa Surgical Arts, impressions rose {pct(TSA['impr_now'], TSA['impr_yoy'])} year over year while clicks held ({pct(TSA['clicks_now'], TSA['clicks_yoy'])}).</p>
      <p class="provenance">Before/after comparisons are not a controlled trial: search demand, seasonality and the practice&rsquo;s own activity also move these numbers, and clicks at OSA were already rising before launch. That is why Atlas reports windows and sources and never a bare multiple. <a class="textlink" href="/results/oklahoma-surgical-arts/">Read the full case study &rarr;</a></p>
    </div>
  </section>

  <!-- ============ THE PLATFORM ============ -->'''
rep('  <!-- ============ THE PLATFORM ============ -->', results)

# ---------- services + industries (after platform) ----------
svc = [
    ("Website rebuild", "A fast, modern, accessible site designed for patients and for machines: clean structure, schema, multilingual twins where they pay."),
    ("Autonomous engine", "Daily sensing of search, maps, reviews and AI answers; drafts, repairs and publishes under the rules you approve."),
    ("SEO, AIO &amp; GEO", "Rank in Google, get cited in AI Overviews, ChatGPT, Perplexity and Gemini: entity data, answer pages, llms.txt, crawler access."),
    ("Local &amp; reviews", "Business Profile categories, listings consistency, map-pack grid tracking and a review program that follows platform rules."),
    ("CRM, ads &amp; social", "CRM connection and lead routing, ad and pixel tracking with consent, and social and video feeds that feed search."),
    ("Closed-loop attribution", "Where your EMR or CRM exposes an API, read-only links tie an inquiry to a consult and a case, so the report ends in revenue, not traffic."),
]
svc_cards = "\n".join(f'        <div class="card"><h3>{t}</h3><p>{d}</p></div>' for t, d in svc)
ind_cards = "\n".join(
    f'        <a href="/{i["slug"]}/"><h3>{i["short"]}</h3><p>{i["card"]}</p></a>' for i in INDUSTRIES)
services = f'''  <!-- ============ SERVICES ============ -->
  <section id="services" aria-labelledby="h-services">
    <div class="wrap">
      <p class="kicker kicker-l">What We Build and Run</p>
      <h2 id="h-services">Your whole back end, rebuilt and run every day.</h2>
      <p class="prose">One engagement replaces the stack of vendors most practices pay separately. Atlas rebuilds the foundation first, then the engine keeps working on it&nbsp;&mdash; with a named person approving anything that touches your live presence.</p>
      <div class="svc">
{svc_cards}
      </div>
    </div>
  </section>

  <!-- ============ INDUSTRIES ============ -->
  <section id="industries" aria-labelledby="h-industries">
    <div class="wrap">
      <p class="kicker kicker-l">Who It&rsquo;s For</p>
      <h2 id="h-industries">Built in a surgical practice. Built for any business people choose by trust.</h2>
      <div class="ind">
{ind_cards}
      </div>
    </div>
  </section>

  <!-- ============ THE DISCIPLINE ============ -->'''
rep('  <!-- ============ THE DISCIPLINE ============ -->', services)

# ---------- engagement + faq (before contact) ----------
faq_html = "\n".join(f'        <details><summary>{q}</summary><p>{a}</p></details>' for q, a in faq)
engage = f'''  <!-- ============ ENGAGEMENT ============ -->
  <section id="engage" aria-labelledby="h-engage">
    <div class="wrap">
      <p class="kicker kicker-l">How Engagement Works</p>
      <h2 id="h-engage">Pay for proof, not promises.</h2>
      <p class="prose">Every engagement starts with a free audit and a written baseline. Then you choose how to pay.</p>
      <div class="engage">
        <div class="card"><span class="idx">A</span><h3>Fixed</h3><p>One build fee for the rebuild and engine setup, then a flat monthly fee. Predictable, and below what most practices pay a specialist agency.</p></div>
        <div class="card"><span class="idx">B</span><h3>Prove-it</h3><p>A small start fee. The larger fee is due only if the day-60 metrics we agree in writing are met. If they are not, you owe nothing more.</p></div>
      </div>
      <p class="note">Fees are flat, set in advance and never a percentage of your professional fees or tied to the number of patients or clients you see.</p>
    </div>
  </section>

  <!-- ============ FAQ ============ -->
  <section id="faq" aria-labelledby="h-faq">
    <div class="wrap">
      <p class="kicker kicker-l">Questions</p>
      <h2 id="h-faq">What practices ask first.</h2>
      <div class="faq">
{faq_html}
      </div>
    </div>
  </section>

  <!-- ============ CONTACT ============ -->'''
rep('  <!-- ============ CONTACT ============ -->', engage)

# ---------- contact -> interest form ----------
rep('''      <div class="cta-row">
        <a class="btn btn-gold" href="mailto:drkluis@atlas-authority.com?subject=Atlas%20Authority%20inquiry">Write the founder</a>
      </div>
      <p class="direct">''',
    '''      <h3 id="interest" class="kicker" style="margin-top:2.6rem">Request your free audit</h3>
    ''' + form_html("site-home", heading_id="interest") + '''
      <p class="direct">''')

# ---------- footer ----------
links = " &middot; ".join(f'<a href="/{i["slug"]}/">{i["short"]}</a>' for i in INDUSTRIES)
rep('<p class="meta"><a href="mailto:drkluis@atlas-authority.com">drkluis@atlas-authority.com</a><br>',
    f'<p class="meta"><a href="/results/oklahoma-surgical-arts/">OSA case study</a> &middot; {links} &middot; <a href="/privacy.html">Privacy</a> &middot; <a href="/terms.html">Terms</a><br><a href="mailto:{EMAIL}">{EMAIL}</a><br>')
rep('This page is self-contained&nbsp;&mdash; no third-party scripts, no cookies, no trackers, zero external requests.',
    'This page has no third-party scripts, no cookies and no trackers, and makes zero external requests until you submit the audit form.')

P.write_text(s)
print("patched", P, len(s))
