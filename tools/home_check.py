#!/usr/bin/env python3
"""The check for the home page (site 54, paste S2, paste S3). Run: python3 -I tools/home_check.py

Exits 0 only when all five checks hold; prints one line per check.
  1. index.html carries the S2 text word for word, and nothing else, on its visible text; since paste S3 the footer is
     the one line with the address and a link to Privacy.
  2. Every href and src is one of the allowed few: /, ./, the canonical, mailto:akhil@merchient.com, styles.css, fonts,
     icons, insurance/, accounting/, privacy/, how-it-works/, your-data/, founding/ and samples/ (all present); none
     points at any other page or page folder.
  3. No script, form, img, svg, iframe, og:, twitter:, external URL; the CSP meta has no script-src.
  4. sitemap.xml has exactly the seven <loc>s: the home page, /insurance/, /accounting/, /how-it-works/, /your-data/,
     /founding/, /privacy/ (paste site-d1203 added the middle three).
  5. sitemap.xml does not list /samples/ or example/ (robots.txt asks search engines not to crawl /samples/).
Paste S3 (30 Nov 2026) retired the old product pages and removed the checks that tested only them: d/ and its template
unchanged (old check 5), every old .html page still there (old check 6), and the checks on example/outbound/ (old
checks 7, 9, 10, 11 and 12). tools/live_check.py checks the rest of the live site.
"""
import os
import re
import sys
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = 'https://merchient.com/'

HEADING = 'For insurance agencies and accounting firms'
EXPECTED = [  # paste S2's home page text, word for word (every fact from the paste's story list)
    HEADING,
    'We start with one job for each.',
    'Insurance agencies: renewal policy checks. You send a renewal and the expiring policy. '
    'Within 24 hours you get every difference with its page number.',
    'Accounting firms: month-end close. You send one month of bank and card activity for one client. '
    'Within 24 hours you get every transaction categorized and each account reconciled to its statement.',
    'How we work',
    'First job: no charge. One job on your own work, with the client name removed if you prefer. No contract.',
    'The founding offer. We will choose two agencies and two accounting firms by 10 December 2026. No setup fee. '
    'Nothing to pay until your own reviewer signs off. Then $1,500 a month, fixed for 12 months.',
    'How we check our work',
    'Software does the first pass on every job. Akhil Varma, our founder, checks every result before it goes back to you. '
    'Nothing goes to your client, or to a carrier.',
    'How it works · Your data · Samples on made-up accounts',  # paste site-d1203: links to the new pages
    'Contact',
    'Reply to the email you received, or write to akhil@merchient.com.',
    # Paste S3 (30 Nov 2026): the footer line on every live page, and a link to Privacy (there is no Terms page).
    'Merchient is the trade name of Orbline LLC, 30 N Gould St, Ste R, Sheridan, WY 82801, USA.',
    'How it works Your data The founding offer Samples Privacy',  # paste site-d1203: the footer's five links
]
FOOTER = EXPECTED[-2]
NEW_PAGES = ('insurance/', 'accounting/', 'privacy/',  # paste S2: the two pages the home page links; S3: privacy/
             'how-it-works/', 'your-data/', 'founding/', 'samples/')  # paste site-d1203
SITEMAP = [SITE] + [SITE + p for p in ('insurance/', 'accounting/', 'how-it-works/', 'your-data/', 'founding/',
                                       'privacy/')]  # paste site-d1203: three more pages
OLD_NAMES = ('rescue', 'claims-watch', 'pricing', 'agencies', 'founder', 'method', 'cases', 'ingredients', 'index',
             'winning-lines', 'scan', 'start', 'connect', 'findings', 'privacy', 'terms', 'security', 'data-deletion',
             'welcome', 'sample-report', 'sample-morning', 'vera-month', 'shopify', 'previews', 'weekly', 'd')
ALLOWED_EXACT = {'/', './', SITE, 'mailto:akhil@merchient.com', 'styles.css'} | set(NEW_PAGES)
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
    visible = collapse(''.join(page.body))  # S2: joined as written, so "akhil@merchient.com." keeps its full stop
    problems, at = [], 0
    for want in EXPECTED:
        i = visible.find(want, at)
        if i < 0:
            problems.append('missing or out of order: ' + want[:50])
        else:
            at = i + len(want)
    if visible != collapse(' '.join(EXPECTED)):
        problems.append('the page text differs from the S2 text (something added, left out or reworded)')
    if collapse(' '.join(page.header)) != 'Merchient':
        problems.append('the header is not the plain word "Merchient"')
    h1 = re.findall(r'<h1[ >]', raw)
    h2 = re.findall(r'<h2[ >]', raw)
    if len(h1) != 1 or len(h2) != 3:
        problems.append('want one h1 and three h2, found %d and %d' % (len(h1), len(h2)))
    check('text: the S2 paragraphs, headings and footer line word for word, nothing added', problems)

    # 2. every href and src
    pages = repo_page_names()
    problems = []
    for tag, k, v in page.links:
        ok = v in ALLOWED_EXACT or any(re.fullmatch(p, v) for p in ALLOWED_PATTERNS)
        bare = v.split('#')[0].split('?')[0].lstrip('./').strip('/')
        old = bare in pages or (bare + '.html') in pages or bare.split('/')[0] in pages
        if v.startswith('mailto:') or v in ('/', './', SITE) or v in NEW_PAGES:
            old = False
        if not ok or old:
            problems.append('<%s %s="%s">%s' % (tag, k, v, ' (a page of the repo)' if old else ''))
    if not page.links:
        problems.append('no links found (the parser read nothing)')
    missing = [p for p in NEW_PAGES if p not in [v for _t, _k, v in page.links]]
    if missing:
        problems.append('no link to %s' % ', '.join(missing))
    check('links: only /, ./, the canonical, mailto:akhil@merchient.com, styles.css, fonts, icons, and '
          + ', '.join(NEW_PAGES) + ' (all present) (%d checked, %d other pages and folders barred)' % (len(page.links), len(pages)), problems)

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
    with open(os.path.join(ROOT, 'sitemap.xml'), encoding='utf-8') as f:
        locs = re.findall(r'<loc>([^<]*)</loc>', f.read())
    check('sitemap: exactly the <loc>s ' + ', '.join(SITEMAP), [] if locs == SITEMAP else ['found %r' % locs])

    # 5. the sitemap leaves out /samples/ and example/
    with open(os.path.join(ROOT, 'sitemap.xml'), encoding='utf-8') as f:
        sm = f.read()
    problems = []
    for word in ('samples', 'example'):
        if word in sm:
            problems.append('sitemap.xml mentions "%s"' % word)
    check('sitemap: does not list /samples/ (robots.txt asks search engines not to crawl it) or example/', problems)

    bad = 0
    for name, problems in results:
        print(('ok    ' if not problems else 'FAIL  ') + name)
        for p in problems:
            print('        - ' + p)
        bad += bool(problems)
    print('words in the page text (main and footer): %d; the S2 text: %d' % (
        len(visible.split()), len(' '.join(EXPECTED).split())))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
