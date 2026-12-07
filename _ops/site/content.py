"""Single source for every figure and shared string used on atlas-authority.com pages.

Figures are copied from their instruments; each carries its window and source so a page can
print the provenance next to the number. Change a figure here, rebuild, and every page follows.
"""

FORM_URL = "https://ztbjdkcfmftzkskavycck2hgha0pllvh.lambda-url.us-east-2.on.aws/"
SITE = "https://www.atlas-authority.com"
EMAIL = "drkluis@atlas-authority.com"
UPDATED = "2026-12-06"

# --- Oklahoma Surgical Arts, measured (engine panel_daily = Google Search Console, final data) ---
OSA = {
    "clicks_now": 381, "clicks_yoy": 111,            # 28 d: 2026-11-07..12-04 vs 2025-11-08..12-05
    "impr_now": 56522, "impr_yoy": 1935,
    "clicks_pre": 229, "impr_pre": 8779,              # 28 d before launch: 2026-07-24..08-20
    "window_now": "Nov 7 – Dec 4, 2026",
    "window_yoy": "Nov 8 – Dec 5, 2025",
    "window_pre": "Jul 24 – Aug 20, 2026",
    "launch": "August 21, 2026",
    # Business Profile (Google's own Performance counts), Jun -> Oct 2026, read 2026-11-10
    "gbp_views_x": "7.6", "gbp_views_from": 174, "gbp_views_to": 1315,
    "gbp_web_x": "6.9", "gbp_web_from": 8, "gbp_web_to": 55,
    # Search Console page / query dimensions, same 28-day windows Oct 12–Nov 8 2025 vs Oct 11–Nov 7 2026
    "urls_from": 27, "urls_to": 890,
    # AACS study package (pre-launch 28 d vs 28 d to Nov 28, 2026); URL Inspection for indexing
    "top10_from": 154, "top10_to": 991,
    "indexed_from": "92 of 144", "indexed_to": "519 of 534",
}
# Clicks and impressions per day by calendar month (days with final data only)
OSA_MONTHS = [
    ("Oct ’25", 5.2, 50), ("Nov", 3.6, 59), ("Dec", 3.4, 103), ("Jan ’26", 5.0, 186),
    ("Feb", 4.9, 188), ("Mar", 6.0, 239), ("Apr", 5.6, 230), ("May", 5.2, 236),
    ("Jun", 6.3, 274), ("Jul", 8.1, 265), ("Aug", 8.4, 439), ("Sep", 8.5, 1203),
    ("Oct", 11.3, 1568), ("Nov", 11.7, 1775),
]
TSA = {"clicks_now": 2986, "clicks_yoy": 3059, "impr_now": 189761, "impr_yoy": 133752}


def pct(a, b):
    return f"{(a - b) / b * 100:+.0f}%"


def times(a, b, nd=1):
    return f"{a / b:.{nd}f}×"


FONT_CSS = """@font-face{font-family:'Cormorant Garamond';font-style:normal;font-weight:500 600;font-display:swap;src:url(/assets/fonts/cormorant.woff2) format('woff2')}
@font-face{font-family:'Cormorant Garamond';font-style:italic;font-weight:500;font-display:swap;src:url(/assets/fonts/cormorant-italic.woff2) format('woff2')}
@font-face{font-family:'Inter';font-style:normal;font-weight:400 600;font-display:swap;src:url(/assets/fonts/inter.woff2) format('woff2')}"""

INDUSTRY_OPTIONS = [
    ("plastic-cosmetic-surgery", "Plastic / cosmetic surgery"),
    ("med-spa", "Med spa / aesthetics"),
    ("dentistry", "Dentistry"),
    ("orthodontics", "Orthodontics"),
    ("chiropractic", "Chiropractic"),
    ("other-medical", "Other medical practice"),
    ("law-firm", "Law firm"),
    ("family-entertainment", "Indoor playground / family entertainment"),
    ("private-equity", "Private equity / multi-location group"),
    ("other", "Other"),
]


def form_html(source, preselect=None, heading_id="h-interest"):
    opts = "\n".join(
        f'          <option value="{v}"{" selected" if v == preselect else ""}>{l}</option>'
        for v, l in INDUSTRY_OPTIONS)
    return f"""<form class="interest" action="{FORM_URL}" method="post" accept-charset="utf-8" aria-labelledby="{heading_id}">
      <input type="hidden" name="source" value="{source}">
      <div class="hp" aria-hidden="true"><label><span class="lt">Leave this empty</span> <input type="text" name="company_url" tabindex="-1" autocomplete="off"></label></div>
      <div class="f2">
        <label><span class="lt">Your name</span><input type="text" name="name" required maxlength="120" autocomplete="name"></label>
        <label><span class="lt">Work email</span><input type="email" name="email" required maxlength="254" autocomplete="email"></label>
      </div>
      <div class="f2">
        <label><span class="lt">Business or practice</span><input type="text" name="business" required maxlength="160" autocomplete="organization"></label>
        <label><span class="lt">Your role <span class="opt">optional</span></span><input type="text" name="role" maxlength="80" autocomplete="organization-title"></label>
      </div>
      <div class="f2">
        <label><span class="lt">Industry</span>
          <select name="industry" required>
          <option value="" disabled{"" if preselect else " selected"}>Choose one</option>
{opts}
          </select>
        </label>
        <label><span class="lt">Website <span class="opt">optional</span></span><input type="text" name="website" maxlength="200" inputmode="url" placeholder="yourpractice.com"></label>
      </div>
      <div class="f2">
        <label><span class="lt">Locations <span class="opt">optional</span></span><input type="number" name="locations" min="1" max="999" inputmode="numeric"></label>
        <label><span class="lt">Phone <span class="opt">optional</span></span><input type="tel" name="phone" maxlength="40" autocomplete="tel"></label>
      </div>
      <label><span class="lt">What would you like to change? <span class="opt">optional</span></span><textarea name="message" rows="4" maxlength="2000"></textarea></label>
      <button class="btn btn-gold" type="submit">Request my free audit</button>
      <p class="formnote">The founder reads every request and replies from {EMAIL}, usually the same day. No mailing list; we never share what you send.</p>
    </form>"""


FORM_CSS = """.interest{max-width:760px;margin:2.6rem auto 0;text-align:left;display:grid;gap:16px}
.interest .f2{display:grid;grid-template-columns:1fr 1fr;gap:16px}
@media(max-width:640px){.interest .f2{grid-template-columns:1fr}}
.interest label{display:grid;gap:7px;font:600 11.5px var(--sans);letter-spacing:.12em;text-transform:uppercase;color:var(--ink-2)}
.interest .opt{font-weight:400;letter-spacing:.04em;text-transform:none;color:var(--muted)}
.interest input,.interest select,.interest textarea{font:400 16px/1.4 var(--sans);color:var(--ink);background:var(--panel);border:1px solid var(--line);border-radius:2px;padding:12px 14px;width:100%;letter-spacing:0;text-transform:none}
.interest input:focus,.interest select:focus,.interest textarea:focus{outline:2px solid var(--gold-hi);outline-offset:1px;border-color:var(--gold-dim)}
.interest select{appearance:none;background-image:linear-gradient(45deg,transparent 50%,var(--gold) 50%),linear-gradient(135deg,var(--gold) 50%,transparent 50%);background-position:calc(100% - 20px) 55%,calc(100% - 14px) 55%;background-size:6px 6px;background-repeat:no-repeat}
.interest .btn{border:0;cursor:pointer;justify-self:start;margin-top:6px}
.interest .hp{position:absolute;left:-10000px;width:1px;height:1px;overflow:hidden}
.formnote{font:400 13.5px/1.6 var(--sans);color:var(--muted);margin:0}"""
