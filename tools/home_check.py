#!/usr/bin/env python3
"""The check for the home page (paste K4 and the AUDIT changes, 4 Dec 2026). Run: python3 -I tools/home_check.py

Exits 0 only when all five checks hold; prints one line per check.
  1. index.html carries the text word for word, and nothing else, on its visible text (main and footer): the
     three-month test, the two kinds of firm, what you send, what comes back, how you check us, what it costs (the price
     line only when build.py's PRICE_PER_MONTH_BEHIND is set, the cap line only when WEEKLY_CAP is), who we are,
     contact; then the footer.
  2. Every href and src is one of the allowed few (the pages in ALLOWED, the canonical, mailto:akhil@merchient.com,
     styles.css, fonts, icons), and each page in ALLOWED is linked; no link to /insurance/, /founding/, /accounting/,
     /how-it-works/ or any other page of the repo.
  3. No script, form, img, svg, iframe, og:, twitter:, external URL; the CSP meta has no script-src.
  4. sitemap.xml has exactly build.py's SITEMAP <loc>s, in order.
  5. sitemap.xml does not list /samples/ or example/ (robots.txt asks search engines not to crawl /samples/).
The S2/S3/site-d1203 home page (insurance agencies and accounting firms, the founding offer) is in git history.
"""
import os
import re
import sys
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import build  # noqa: E402

SITE = 'https://merchient.com/'
OFFER = ('Test us at no charge on 3 months of one client, from the bank and card statements and your chart of accounts, '
         'names covered. The result comes back within 48 hours.')  # the AUDIT changes' three-month test
TIES = 'every month ties to the bank statement to the cent, or we show the difference and why'  # AUDIT 6, K12
TRUE_SENTENCE = ("Your files are read by our software, which runs on Anthropic's Claude AI service, and by Akhil. "
                 'They are never sold, and deleted when you ask.')  # the paste's words, less "used only for your job" (R4)
PRICE, CAP = build.config()  # R3/R4: Akhil's price config
TERMS_LINE = build.TERMS[build.terms_case()]  # R4: the one sentence on Anthropic's terms
EXPECTED = [
    'Catch-up in 48 hours, not weeks',
    'We are a new service that does catch-up work for small accounting firms. When a client comes in months behind, '
    + TIES + '. Your reviewer approves every result.',
    'Test us at no charge',
    OFFER,
    'Choose the client: one whose catch-up you already finished, to check us against your own books, or one that is '
    'waiting, to save time now. We sign a confidentiality agreement first.',
] + (['We take up to %s %s a week, tests included, so that Akhil reads every result himself.'
      % (CAP, 'job' if CAP == '1' else 'jobs')] if CAP else []) + [
    'How the test works · Black out names in your browser',
    'If you prepare returns',
    'A client who comes in months behind holds up the return until the books are caught up. We catch them up in 48 '
    'hours, so the return can go ahead.',
    'More for firms that prepare returns',  # R5, stage 2
    'If bookkeeping is your main service',
    'A catch-up client months behind takes the hours of several regular ones. We do the catch-up in 48 hours; you '
    'review it and bill it.',
    'More for bookkeeping firms',  # R5, stage 2
    'What you send',
    "The bank and card statements for each month behind, and your chart of accounts, with names covered. If the client "
    "has a payroll register or a card-processor payout report, send that too. For the test we do not need the client's "
    "old books; for a full catch-up, send them if you have them: they help.",  # R2: K12's cut list
    'What comes back',
    'The books for those months: every month tied to the bank statement to the cent, or the difference shown and why. '
    'What the papers cannot settle comes back to you as a question, not a guess. The clock stops while we wait on you.',
    'See a two-page sample on two made-up businesses from our practice papers: a three-month test and a full catch-up.',
    'How you check us',
    'If you chose a client you already finished, compare ours with your own books.',
    'How we check our own work: what we measure, and the figures from our practice papers.',  # R2 /proof/
    'Our software does the first pass. Akhil Varma, our founder, checks every result before it goes back to you.',
    'Your reviewer approves every result. We do not prepare or file returns, and we do not give advice.',
    'What it costs',
    'The test is at no charge. After it, the catch-up is a flat price per month behind.',
] + (['The price: $%s per month behind. The three-month test is at no charge.' % PRICE] if PRICE else []) + [
    'Who we are',
    'Merchient is the trade name of Orbline LLC, registered in Wyoming, USA. Our founder, Akhil Varma, works from India.',
    TRUE_SENTENCE,
    TERMS_LINE,
    'When you email files, copies also sit in our mailbox and in the inbox of Instantly, the service our emails are '
    'sent through; once our handover link opens, files sent through it sit on its server. Deleting covers every one of '
    "them. What Anthropic's service keeps is set by Anthropic's terms, not by us.",  # K4b reviews 5 and 6
    'The catch-up, step by step · Your data · Client consent for work outside the US',
    'Contact',
    'Reply to the email you received, or write to akhil@merchient.com.',
    'Merchient is the trade name of Orbline LLC, 30 N Gould St, Ste R, Sheridan, WY 82801, USA.',
    ' '.join(label for _t, label in build.NAV),
]
ALLOWED = ('cleanup/', 'tax-firms/', 'bookkeeping-firms/', 'test-us/', 'proof/', 'questions/', 'blackout/', 'nda/', 'your-data/', 'security/', 'consent/', 'samples/year-cleanup/', 'samples/', 'privacy/', 'terms/')  # R3: terms; R5: the two kinds of firm
H2 = 9
OLD_NAMES = ('rescue', 'claims-watch', 'pricing', 'agencies', 'founder', 'method', 'cases', 'ingredients', 'index',
             'winning-lines', 'scan', 'start', 'connect', 'findings', 'privacy', 'terms', 'security', 'data-deletion',
             'welcome', 'sample-report', 'sample-morning', 'vera-month', 'shopify', 'previews', 'weekly', 'd',
             'insurance', 'founding', 'accounting', 'how-it-works')
ALLOWED_EXACT = {'/', './', SITE, 'mailto:akhil@merchient.com', 'styles.css'} | set(ALLOWED)
ALLOWED_PATTERNS = (r'fonts/[A-Za-z0-9._-]+', r'favicon[A-Za-z0-9._-]*\.(?:ico|svg|png)', r'apple-touch-icon[A-Za-z0-9._-]*\.png')


def collapse(s):
    return ' '.join(s.split())


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links, self.metas, self.header, self.body = [], [], [], []
        self.stack = []
        self.part = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        for k in ('href', 'src'):
            if k in a:
                self.links.append((tag, k, a[k]))
        if tag == 'meta':
            self.metas.append(a)
        if tag in ('header', 'main', 'footer'):
            self.part = tag
        if tag in ('script', 'style', 'title'):
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if self.stack and self.stack[-1] == tag:
            self.stack.pop()
        if tag in ('header', 'main', 'footer'):
            self.part = None

    def handle_data(self, data):
        if self.stack:
            return
        if self.part == 'header':
            self.header.append(data)
        elif self.part in ('main', 'footer'):
            self.body.append(data)


def repo_page_names():
    """Every .html file in the repo (name, stem, path) and every top-level folder that holds one, plus OLD_NAMES."""
    names = set(OLD_NAMES)
    for folder, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if not d.startswith('.')]
        for f in files:
            if f.endswith('.html'):
                rel = os.path.relpath(os.path.join(folder, f), ROOT)
                names.add(rel)
                names.add(rel[:-5])
                top = rel.split(os.sep)[0]
                if os.sep in rel:
                    names.add(top)
    return names


def main():
    results = []

    def check(name, problems):
        results.append((name, problems))

    with open(os.path.join(ROOT, 'index.html'), encoding='utf-8') as f:
        raw = f.read()
    page = Page()
    page.feed(raw)

    # 1. the text, word for word, in order, and nothing added
    visible = collapse(''.join(page.body))
    problems, at = [], 0
    for want in EXPECTED:
        i = visible.find(want, at)
        if i < 0:
            problems.append('missing or out of order: ' + want[:60])
        else:
            at = i + len(want)
    if visible != collapse(' '.join(EXPECTED)):
        problems.append('the page text differs from the K4 text (something added, left out or reworded)')
    if collapse(' '.join(page.header)) != 'Merchient':
        problems.append('the header is not the plain word "Merchient"')
    h1 = re.findall(r'<h1[ >]', raw)
    h2 = re.findall(r'<h2[ >]', raw)
    if len(h1) != 1 or len(h2) != H2:
        problems.append('want one h1 and %d h2, found %d and %d' % (H2, len(h1), len(h2)))
    check('text: the home page (K4 with the AUDIT changes) word for word (price line %s; cap line %s), nothing added'
          % ('$' + PRICE if PRICE else 'absent: no price set', CAP or 'absent: no cap set'), problems)

    # 2. every href and src
    pages = repo_page_names()
    problems = []
    for tag, k, v in page.links:
        ok = v in ALLOWED_EXACT or any(re.fullmatch(p, v) for p in ALLOWED_PATTERNS)
        bare = v.split('#')[0].split('?')[0].lstrip('./').strip('/')
        old = bare in pages or (bare + '.html') in pages or bare.split('/')[0] in pages
        if v.startswith('mailto:') or v in ('/', './', SITE) or v in ALLOWED:
            old = False
        if not ok or old:
            problems.append('<%s %s="%s">%s' % (tag, k, v, ' (a page of the repo)' if old else ''))
    if not page.links:
        problems.append('no links found (the parser read nothing)')
    missing = [p for p in ALLOWED if p not in [v for _t, _k, v in page.links]]
    if missing:
        problems.append('no link to %s' % ', '.join(missing))
    check('links: only /, ./, the canonical, mailto:akhil@merchient.com, styles.css, fonts, icons, and '
          + ', '.join(ALLOWED) + ' (all present) (%d checked, %d other pages and folders barred)' % (len(page.links), len(pages)), problems)

    # 3. nothing else on the page
    problems = []
    for t in ('<script', '<form', '<img', '<svg', '<iframe'):
        if t in raw.lower():
            problems.append(t + ' found')
    for m in page.metas:
        key = (m.get('property') or m.get('name') or '').lower()
        if key.startswith(('og:', 'twitter:')):
            problems.append('meta ' + key)
    csp = [m.get('content', '') for m in page.metas if (m.get('http-equiv') or '').lower() == 'content-security-policy']
    if len(csp) != 1:
        problems.append('want one Content-Security-Policy meta, found %d' % len(csp))
    elif 'script-src' in csp[0]:
        problems.append('the CSP has a script-src')
    for u in re.findall(r'https?://[^\s"\'<>]+', raw):
        if u != SITE:
            problems.append('external URL ' + u)
    check('page: no script, form, img, svg, iframe, og:, twitter:, external URL; the CSP has no script-src', problems)

    # 4. the sitemap
    want = [SITE + p for p in build.SITEMAP]
    with open(os.path.join(ROOT, 'sitemap.xml'), encoding='utf-8') as f:
        sm = f.read()
    locs = re.findall(r'<loc>([^<]*)</loc>', sm)
    check('sitemap: exactly the <loc>s ' + ', '.join(want), [] if locs == want else ['found %r' % locs])

    # 5. the sitemap leaves out /samples/ and example/
    problems = ['sitemap.xml mentions "%s"' % w for w in ('samples', 'example') if w in sm]
    check('sitemap: does not list /samples/ (robots.txt asks search engines not to crawl it) or example/', problems)

    bad = 0
    for name, problems in results:
        print(('ok    ' if not problems else 'FAIL  ') + name)
        for p in problems:
            print('        - ' + p)
        bad += bool(problems)
    print('words in the page text (main and footer): %d' % len(visible.split()))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
