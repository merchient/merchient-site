#!/usr/bin/env python3
"""The check for the home page (paste K4, 4 Dec 2026). Run: python3 -I tools/home_check.py

Exits 0 only when all five checks hold; prints one line per check.
  1. index.html carries the K4 text word for word, and nothing else, on its visible text (main and footer): the offer
     in the paste's words, what you send, what comes back, how you check us, what it costs (with the price line only
     when build.py's PRICE_PER_MONTH_OF_BOOKS is set), who we are, contact; then the footer.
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
OFFER = ('Send one cleanup you already finished last year, names blacked out. We redo it blind within 48 hours, '
         'reconciled to the bank statements to the cent. Compare ours with yours.')  # the paste's words
TRUE_SENTENCE = ("Your files are read by our software, which runs on Anthropic's Claude AI service, and by Akhil. "
                 'They are used only for your job, never sold, and deleted when you ask.')  # the paste's words
PRICE = build.PRICE_PER_MONTH_OF_BOOKS.strip()
EXPECTED = [
    'Year-end cleanup for accounting firms',
    'When a client arrives with a year of messy books, we clean them and reconcile them to the bank statements to the '
    'cent. Your reviewer approves every result.',
    'Test us on work you already finished',
    OFFER,
    'The first file is free. We sign a confidentiality agreement before you send it.',
    'How the test works · Black out names in your browser',
    'What you send',
    "The client's bank and card statements for the year, and the books as they reached you. For the test, black out "
    'the names and keep your finished version.',
    'What comes back',
    'The books, reconciled to the bank statements to the cent. What the papers cannot settle comes back to you as a '
    'question, not a guess.',
    'See an example on a made-up client. It shows one month; the full-year sample is not ready yet.',
    'How you check us',
    'On the test, you compare ours with the cleanup you already finished.',
    'Our software does the first pass. Akhil Varma, our founder, checks every result before it goes back to you.',
    'Your reviewer approves every result. We do not prepare or file returns, and we do not give advice.',
    'What it costs',
    'The first file is free. After that, the price is per month of books.',
] + (['The price: $%s per month of books.' % PRICE] if PRICE else []) + [
    'Who we are',
    'We are new. Merchient is the trade name of Orbline LLC, registered in Wyoming, USA. Our founder, Akhil Varma, '
    'works from India.',
    TRUE_SENTENCE,
    'The cleanup, step by step · Your data · Client consent for work outside the US',
    'Contact',
    'Reply to the email you received, or write to akhil@merchient.com.',
    'Merchient is the trade name of Orbline LLC, 30 N Gould St, Ste R, Sheridan, WY 82801, USA.',
    ' '.join(label for _t, label in build.NAV),
]
ALLOWED = ('cleanup/', 'test-us/', 'blackout/', 'nda/', 'your-data/', 'consent/', 'samples/year-cleanup/', 'samples/', 'privacy/')
H2 = 7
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
    check('text: the K4 home page word for word (price line %s), nothing added'
          % ('$' + PRICE if PRICE else 'absent: no price set'), problems)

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
