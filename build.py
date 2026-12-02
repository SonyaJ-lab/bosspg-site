"""Build bosspg.com into docs/ (served by GitHub Pages).

    python build.py

Edit page wording in src/pages/*.html, shared styles in src/site.css,
then rebuild. Everything in docs/ is generated; do not edit it by hand.
"""
import html
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).parent
SRC = ROOT / "src"
OUT = ROOT / "docs"
SITE = "https://www.bosspg.com"
# Set BASE=/bosspg-site to build the GitHub preview address instead of the live domain.
import os
BASE = os.environ.get("BASE", "").rstrip("/")

# Google Apps Script web app that receives form posts (writes the Google
# Sheet, emails info@bosspg.com, posts to Slack). Set after deploying it.
FORM_ENDPOINT = (SRC / "form_endpoint.txt").read_text(encoding="utf-8").strip() \
    if (SRC / "form_endpoint.txt").exists() else ""

PHONE = "(470) 570-3320"
TEL = "tel:+14705703320"
EMAIL = "info@bosspg.com"

CONSENT = (
    'By checking this box, you consent to receive marketing communications from Boss Property Group '
    'via SMS messages. Message frequency may vary. We won\'t share your details with any third parties. '
    'Consent is not a condition for any purchase. Standard message &amp; data rates may apply. You can '
    'opt out at any time by replying "STOP". For assistance, reply with "HELP" or contact us at '
    '(470) 570-3320. By providing your details, you acknowledge and agree to our '
    '<a href="/terms-of-use/">Terms of Use</a> and <a href="/privacy-policy/">Privacy Policy</a>.'
)

NAV = [("/", "Home"), ("/sellers/", "Sellers"), ("/buyers/", "Buyers"), ("/about-us/", "About Us")]


def field(name, label, kind="text", required=True, placeholder="", auto=""):
    req = " required" if required else ""
    star = "*" if required else ""
    ph = ' placeholder="%s"' % placeholder if placeholder else ""
    ac = ' autocomplete="%s"' % auto if auto else ""
    fid = "f-" + name
    if kind == "textarea":
        return ('<div class="field"><label for="%s">%s%s</label><textarea id="%s" name="%s"%s%s></textarea></div>'
                % (fid, label, star, fid, name, ph, req))
    return ('<div class="field"><label for="%s">%s%s</label><input id="%s" name="%s" type="%s"%s%s%s></div>'
            % (fid, label, star, fid, name, kind, ph, ac, req))


def form(form_name, title, sub, rows, button, note=""):
    body = "\n".join(rows)
    note_html = '<p class="fnote">%s</p>' % note if note else ""
    # title and sub-line already sit above the form in the page source
    return f"""<form class="lead-form" data-form="{form_name}" novalidate>
        <input type="hidden" name="form" value="{form_name}">
        <div class="hp" aria-hidden="true"><label>Leave this empty<input name="website" tabindex="-1" autocomplete="off"></label></div>
        {body}
        <label class="consent" for="f-sms-{form_name}"><input type="checkbox" id="f-sms-{form_name}" name="sms_consent" value="yes"><span>{CONSENT}</span></label>
        <button class="btn btn-dark" type="submit">{button}</button>
        {note_html}
        <p class="form-status" role="status" aria-live="polite"></p>
      </form>"""


def row2(a, b):
    return '<div class="row2">%s%s</div>' % (a, b)


FORMS = {
    "home": form(
        "cash-offer", "Get your cash offer", "Takes about a minute. No obligation.",
        [row2(field("first_name", "First name", auto="given-name"), field("last_name", "Last name", auto="family-name")),
         row2(field("phone", "Phone", "tel", auto="tel"), field("email", "Email", "email", auto="email")),
         field("address", "Property address", placeholder="Street, city, ZIP", auto="street-address"),
         field("notes", "Anything we should know? (optional)", "textarea", required=False,
               placeholder="Condition, timeline, your situation")],
        "See My Offer", "We respond within 24 to 48 hours."),
    "sellers": form(
        "home-valuation", "Get your free home valuation", "No cost, no obligation.",
        [row2(field("first_name", "First name", auto="given-name"), field("last_name", "Last name", auto="family-name")),
         row2(field("phone", "Phone", "tel", auto="tel"), field("email", "Email", "email", auto="email")),
         field("address", "Property address", placeholder="Street, city, ZIP", auto="street-address")],
        "See My Home's Value"),
    "buyers": form(
        "home-search", "Tell us what you're looking for", "We'll follow up within one business day.",
        [row2(field("first_name", "First name", auto="given-name"), field("last_name", "Last name", auto="family-name")),
         row2(field("phone", "Phone", "tel", auto="tel"), field("email", "Email", "email", required=False, auto="email")),
         row2(field("areas", "Areas you like", required=False, placeholder="Cumming, Alpharetta..."),
              field("budget", "Budget range", required=False, placeholder="$350K to $450K"))],
        "Get Matched with Homes"),
}

ORG = {
    "@context": "https://schema.org",
    "@type": "RealEstateAgent",
    "@id": SITE + "/#org",
    "name": "Boss Property Group",
    "url": SITE + "/",
    "logo": SITE + "/assets/logo.svg",
    "image": SITE + "/assets/logo.svg",
    "telephone": "+1-470-570-3320",
    "email": EMAIL,
    "description": "Local home buyers and licensed Georgia brokers serving Metro Atlanta. Sell your house direct "
                   "for cash or list it with an agent. Serving Fulton, Gwinnett, Cobb, Hall and Forsyth counties.",
    "address": {"@type": "PostalAddress", "streetAddress": "12850 Hwy 9N, Ste. 600-331",
                "addressLocality": "Alpharetta", "addressRegion": "GA", "postalCode": "30004", "addressCountry": "US"},
    "areaServed": [{"@type": "AdministrativeArea", "name": c + " County, GA"}
                   for c in ["Fulton", "Gwinnett", "Cobb", "Hall", "Forsyth"]],
    "knowsAbout": ["Selling a house for cash", "Probate and inherited property", "Pre-foreclosure options",
                   "Home valuation", "Listing a home in Metro Atlanta", "Buyer representation"],
}

PAGES = [
    # slug, source, title, description, nav key
    ("", "home", "Sell Your House Fast for Cash in Metro Atlanta | Boss Property Group",
     "Get a fair, no-obligation cash offer in 24 to 48 hours for your house in Fulton, Gwinnett, Cobb, Hall "
     "or Forsyth County. No repairs, no commissions. Or list with a licensed broker.", "/"),
    ("sellers", "sellers", "Sell Your Home in Metro Atlanta | Free Home Valuation | Boss Property Group",
     "Thinking about listing your home in Metro Atlanta? Get a free home valuation and a pricing and marketing "
     "plan from a licensed Georgia Associate Broker.", "/sellers/"),
    ("buyers", "buyers", "Buy a Home in Metro Atlanta | Buyer's Agent | Boss Property Group",
     "Full-service buyer representation in Metro Atlanta from a licensed Associate Broker with an MBA and "
     "10 years of local experience. MLS access, pricing insight and negotiation on your side.", "/buyers/"),
    ("about-us", "about", "About Boss Property Group | Local Metro Atlanta Real Estate",
     "Boss Property Group is a locally owned real estate company serving Fulton, Gwinnett, Cobb, Hall and "
     "Forsyth counties, led by licensed Georgia Associate Broker Sonya Johnson.", "/about-us/"),
    ("privacy-policy", "privacy", "Privacy Policy | Boss Property Group",
     "How Boss Property Group collects, uses and protects your information.", ""),
    ("terms-of-use", "terms", "Terms of Use | Boss Property Group",
     "Terms of use for bosspg.com, including our optional SMS program.", ""),
    ("renters-faq", "renters", "Renters FAQ | Boss Property Group",
     "Answers for Boss Property Group residents: rent payments, mailing address and how to reach us.", ""),
]

REDIRECTS = {"we-buy-houses": "/", "residents": "/renters-faq/", "default-page": "/"}


def faq_schema(body):
    qa = re.findall(r"<summary>(.*?)</summary><div class=\"a\">(.*?)</div>", body, re.S)
    if not qa:
        return None
    strip = lambda s: html.unescape(re.sub(r"<[^>]+>", "", s)).strip()
    return {"@context": "https://schema.org", "@type": "FAQPage",
            "mainEntity": [{"@type": "Question", "name": strip(q),
                            "acceptedAnswer": {"@type": "Answer", "text": strip(a)}} for q, a in qa]}


def header(active):
    links = "\n    ".join('<a href="%s"%s>%s</a>' % (h, ' class="on" aria-current="page"' if h == active else "", t)
                          for h, t in NAV)
    return f"""<div class="topbar"><div class="wrap">
  <span>Local home buyers and licensed brokers in Metro Atlanta</span>
  <span>Call or text <a href="{TEL}"><strong>{PHONE}</strong></a></span>
</div></div>
<header class="site"><div class="wrap">
  <a class="brand" href="/"><img src="/assets/logo.svg" alt="Boss Property Group" width="64" height="64"></a>
  <nav class="menu" aria-label="Site menu">
    {links}
    <a class="btn btn-purple btn-sm" href="/#offer">Get My Cash Offer</a>
  </nav>
</div></header>"""


FOOTER = f"""<footer class="site"><div class="wrap">
  <div class="fgrid">
    <div>
      <img class="flogo" src="/assets/logo.svg" alt="Boss Property Group" width="84" height="84">
      <p class="blurb">Local home buyers and licensed brokers serving Metro Atlanta. Sell direct for cash or list with an agent.</p>
    </div>
    <div>
      <h5>Pages</h5>
      <ul>
        <li><a href="/">Home</a></li>
        <li><a href="/sellers/">Sellers</a></li>
        <li><a href="/buyers/">Buyers</a></li>
        <li><a href="/about-us/">About Us</a></li>
        <li><a href="/renters-faq/">Renters</a></li>
      </ul>
    </div>
    <div>
      <h5>We can help</h5>
      <ul>
        <li><a href="/#offer">Inherited or probate</a></li>
        <li><a href="/#offer">Behind on payments</a></li>
        <li><a href="/#offer">Tired landlord</a></li>
        <li><a href="/#offer">Needs major repairs</a></li>
      </ul>
    </div>
    <div>
      <h5>Get in touch</h5>
      <ul>
        <li><a href="{TEL}">{PHONE}</a></li>
        <li><a href="mailto:{EMAIL}">Info@bosspg.com</a></li>
        <li>12850 Hwy 9N, Ste. 600-331<br>Alpharetta, GA 30004</li>
        <li>Serving Fulton, Gwinnett, Cobb, Hall and Forsyth counties</li>
      </ul>
    </div>
  </div>
  <div class="fbottom">
    <p>Boss Property Group is led by a licensed Georgia Associate Broker, License #374232, with Keller Williams Realty Atlanta Partners. When Boss Property Group buys property for its own account, that licensed status is disclosed to every seller in writing as part of the offer.</p>
    <div class="legal"><span>&copy; 2026 Boss Property Group. All rights reserved.</span><span><a href="/privacy-policy/">Privacy Policy</a> &middot; <a href="/terms-of-use/">Terms of Use</a> &middot; <a href="/renters-faq/">Renters</a></span></div>
  </div>
</div></footer>"""


def page(slug, title, desc, active, body, schemas):
    url = SITE + "/" + (slug + "/" if slug else "")
    ld = "\n".join('<script type="application/ld+json">%s</script>' % json.dumps(s, ensure_ascii=False)
                   for s in schemas)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Boss Property Group">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}/assets/og.png">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/assets/logo.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Cormorant:wght@500;600;700&family=Manrope:wght@400;500;600;700;800&display=swap">
<link rel="stylesheet" href="/assets/site.css">
{ld}
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
{ICONS}
{header(active)}
<main id="main">
{body}
</main>
{FOOTER}
<script>window.BOSS_FORM_ENDPOINT = {json.dumps(FORM_ENDPOINT)};</script>
<script src="/assets/site.js" defer></script>
</body>
</html>
"""


def redirect_page(target):
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>Boss Property Group</title>
<link rel="canonical" href="{SITE}{target}">
<meta name="robots" content="noindex">
<meta http-equiv="refresh" content="0; url={target}">
</head><body><p><a href="{target}">Continue to Boss Property Group</a></p></body></html>
"""


ICONS = (SRC / "icons.svg").read_text(encoding="utf-8").strip()


def build():
    if OUT.exists():
        # clear files, keep folders (a running preview server or OneDrive may hold them open)
        for p in sorted(OUT.rglob("*"), reverse=True):
            if p.is_file():
                p.unlink()
            else:
                try:
                    p.rmdir()
                except OSError:
                    pass
    (OUT / "assets").mkdir(parents=True, exist_ok=True)
    (OUT / "assets" / "site.css").write_text(
        (SRC / "site.css").read_text(encoding="utf-8") + "\n" + (SRC / "site-extra.css").read_text(encoding="utf-8"),
        encoding="utf-8")
    for f in (ROOT / "assets").iterdir():
        shutil.copy(f, OUT / "assets" / f.name)
    shutil.copy(SRC / "site.js", OUT / "assets" / "site.js")

    urls = []
    for slug, src, title, desc, active in PAGES:
        body = (SRC / "pages" / (src + ".html")).read_text(encoding="utf-8")
        if "{{FORM}}" in body:
            body = body.replace("{{FORM}}", FORMS[src])
        schemas = [ORG] if src == "home" else []
        fs = faq_schema(body)
        if fs:
            schemas.append(fs)
        dest = OUT / slug if slug else OUT
        dest.mkdir(parents=True, exist_ok=True)
        (dest / "index.html").write_text(page(slug, title, desc, active, body, schemas), encoding="utf-8")
        urls.append(SITE + "/" + (slug + "/" if slug else ""))

    for slug, target in REDIRECTS.items():
        (OUT / slug).mkdir(parents=True, exist_ok=True)
        (OUT / slug / "index.html").write_text(redirect_page(target), encoding="utf-8")

    nf = (SRC / "pages" / "404.html").read_text(encoding="utf-8")
    (OUT / "404.html").write_text(page("404", "Page not found | Boss Property Group",
                                       "This page has moved.", "", nf, []), encoding="utf-8")

    if BASE:
        # preview build served from a sub-folder: prefix every site-root link, and don't claim the domain
        for f in OUT.rglob("*.html"):
            t = f.read_text(encoding="utf-8")
            t = re.sub(r'(href|src)="/(?!/)', r'\1="%s/' % BASE, t)
            t = t.replace('url=/', 'url=%s/' % BASE)
            f.write_text(t, encoding="utf-8")
    else:
        (OUT / "CNAME").write_text("www.bosspg.com\n", encoding="utf-8")
    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    (OUT / "robots.txt").write_text("User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\n" % SITE, encoding="utf-8")
    sm = "\n".join("  <url><loc>%s</loc></url>" % u for u in urls)
    (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n'
                                     '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n%s\n</urlset>\n' % sm,
                                     encoding="utf-8")
    shutil.copy(SRC / "llms.txt", OUT / "llms.txt")
    print("built", len(urls), "pages; form endpoint", "SET" if FORM_ENDPOINT else "NOT SET")


if __name__ == "__main__":
    build()
