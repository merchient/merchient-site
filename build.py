#!/usr/bin/env python3
"""Builds what is generated on merchient.com: sitemap.xml, the footer links on every live page, and the price line.

Run it from this folder after adding or removing a page, or after setting the price:

    python3 build.py            writes sitemap.xml, the footers and the price lines
    python3 build.py --check    changes nothing, and fails if any of them is out of date or a listed page is missing

The pages are hand-written. Paste K4 (4 Dec 2026) made the site one message: catch-up and cleanup for accounting firms (AUDIT changes: the
firms' words, the three-month test).
  SITEMAP  the pages search engines are told about. /samples/ never goes in (robots.txt asks search engines not to
           crawl it, and its pages are noindex). /insurance/, /founding/ and the redirect pages are left out.
  FOOTED   the live pages that carry the footer; build.py writes the same links (NAV) into each of them, relative to
           the page (the 404 page's start at the site root, because GitHub Pages shows it at any depth).
  PRICE_PER_MONTH_BEHIND
           the price of the catch-up after the test, per month behind, in dollars, for example '120'. Akhil sets it.
           While it is empty, the pages show no number: the lines between <!-- price --> and <!-- /price --> stay empty
           (AUDIT changes, 4 Dec 2026: no number until the price config holds one).
  WEEKLY_CAP
           how many jobs (tests included) Akhil takes a week, so that he reads every result himself. While it is
           empty, the lines between <!-- cap --> and <!-- /cap --> stay empty.

Paste S3 (30 Nov 2026) retired the old products' pages and everything this script used to build for them. They are
all in git at the tag pre-retire-2026-11-30, with the build that made them.
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
SITE = 'https://merchient.com/'

PRICE_PER_MONTH_BEHIND = ''  # Akhil's to set, in dollars per month behind ('120' or '1,200'); empty shows no number
WEEKLY_CAP = ''  # Akhil's to set, a whole number of jobs a week ('5'); empty shows nothing

SITEMAP = ('', 'cleanup/', 'test-us/', 'proof/', 'blackout/', 'your-data/', 'nda/', 'consent/', 'privacy/', 'terms/')
NAV = (('cleanup/', 'Catch-up and cleanup'), ('test-us/', 'Test us'), ('proof/', 'How we check our work'), ('blackout/', 'Black out names'), ('your-data/', 'Your data'),
       ('nda/', 'Confidentiality agreement'), ('consent/', 'Client consent'), ('samples/', 'Sample'), ('privacy/', 'Privacy'), ('terms/', 'Terms'))
FOOTED = ('index.html', 'cleanup/index.html', 'test-us/index.html', 'proof/index.html', 'blackout/index.html', 'your-data/index.html',
          'nda/index.html',
          'consent/index.html', 'samples/index.html',
          'samples/year-cleanup/index.html', 'privacy/index.html', 'terms/index.html', '404.html')
PRICED = ('index.html', 'cleanup/index.html', 'terms/index.html')
CAPPED = ('index.html', 'cleanup/index.html', 'test-us/index.html')

NAV_RE = re.compile(r'<nav class="footer-links" aria-label="Site">.*?</nav>', re.S)
PRICE_RE = re.compile(r'(<!-- price -->)(.*?)(<!-- /price -->)', re.S)
CAP_RE = re.compile(r'(<!-- cap -->)(.*?)(<!-- /cap -->)', re.S)


def sitemap():
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + ''.join('  <url><loc>%s</loc></url>\n' % (SITE + p) for p in SITEMAP) + '</urlset>\n')


def footer_nav(rel):
    """The footer's links for the page at rel, each relative to it (the 404 page's from the site root)."""
    folder = '' if rel in ('index.html', '404.html') else rel[:-len('index.html')]
    links = []
    for target, label in NAV:
        if target == folder:
            links.append('<a href="./" aria-current="page">%s</a>' % label)
        elif rel == '404.html':
            links.append('<a href="/%s">%s</a>' % (target, label))
        else:
            links.append('<a href="%s%s">%s</a>' % ('../' * folder.count('/'), target, label))
    return '<nav class="footer-links" aria-label="Site">%s</nav>' % ' '.join(links)


def price_lines():
    p = PRICE_PER_MONTH_BEHIND.strip()
    if not p:
        return ''
    if not re.fullmatch(r'\d{1,3}(?:,\d{3})*(?:\.\d\d)?', p):
        sys.exit('build.py: PRICE_PER_MONTH_BEHIND must be a dollar amount such as 120 or 1,200, not %r' % p)
    return '\n    <p class="price-line">The price: $%s per month behind.</p>\n    ' % p


def cap_lines():
    c = WEEKLY_CAP.strip()
    if not c:
        return ''
    if not re.fullmatch(r'[1-9]\d{0,2}', c):
        sys.exit('build.py: WEEKLY_CAP must be a whole number of jobs such as 5, not %r' % c)
    return ('\n    <p class="cap-line">We take up to %s %s a week, tests included, so that Akhil reads every result '
            'himself.</p>\n    ' % (c, 'job' if c == '1' else 'jobs'))


def built(rel, text):
    """The page as build.py writes it."""
    if rel in FOOTED:
        found = NAV_RE.findall(text)
        if len(found) != 1:
            sys.exit('build.py: %s needs exactly one <nav class="footer-links" aria-label="Site">, found %d'
                     % (rel, len(found)))
        text = NAV_RE.sub(lambda m: footer_nav(rel), text)
    if rel in PRICED:
        if len(PRICE_RE.findall(text)) != 1:
            sys.exit('build.py: %s needs exactly one <!-- price --> ... <!-- /price --> pair' % rel)
        text = PRICE_RE.sub(lambda m: m.group(1) + price_lines() + m.group(3), text)
    if rel in CAPPED:
        if not CAP_RE.findall(text):
            sys.exit('build.py: %s needs at least one <!-- cap --> ... <!-- /cap --> pair' % rel)
        text = CAP_RE.sub(lambda m: m.group(1) + cap_lines() + m.group(3), text)
    return text


def main():
    args = sys.argv[1:]
    if args not in ([], ['--check']):
        sys.exit('usage: python3 build.py [--check]')
    missing = [p or '/' for p in SITEMAP if not os.path.isfile(os.path.join(ROOT, p, 'index.html'))]
    missing += [rel for rel in set(FOOTED) | set(PRICED) | set(CAPPED) if not os.path.isfile(os.path.join(ROOT, rel))]
    missing += [t for t, _l in NAV if not os.path.isfile(os.path.join(ROOT, t, 'index.html'))]
    if missing:
        sys.exit('build.py: a listed page does not exist: ' + ', '.join(sorted(set(missing))))
    wants = {'sitemap.xml': sitemap()}
    for rel in sorted(set(FOOTED) | set(PRICED) | set(CAPPED)):
        with open(os.path.join(ROOT, rel), encoding='utf-8') as f:
            wants[rel] = built(rel, f.read())
    stale = []
    for rel, want in wants.items():
        try:
            with open(os.path.join(ROOT, rel), encoding='utf-8') as f:
                same = f.read() == want
        except FileNotFoundError:
            same = False
        if not same:
            stale.append(rel)
    if args == ['--check']:
        if stale:
            print('build.py --check: out of date: ' + ', '.join(stale))
            sys.exit(1)
        print('build.py --check: up to date (sitemap.xml lists %d pages; %d footers; price %s; weekly cap %s)'
              % (len(SITEMAP), len(FOOTED), 'not set, so no number shows' if not PRICE_PER_MONTH_BEHIND.strip()
                 else '$' + PRICE_PER_MONTH_BEHIND.strip(), 'not set' if not WEEKLY_CAP.strip() else WEEKLY_CAP.strip()))
        return
    for rel in stale:
        with open(os.path.join(ROOT, rel), 'w', encoding='utf-8', newline='\n') as f:
            f.write(wants[rel])
    print('build.py: sitemap.xml lists %d pages; %d footers; %d file(s) written' % (len(SITEMAP), len(FOOTED), len(stale)))


if __name__ == '__main__':
    main()
