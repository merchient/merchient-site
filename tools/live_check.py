#!/usr/bin/env python3
"""The check for the live site after paste S3 (30 Nov 2026). Run: python3 -I tools/live_check.py

Paste S3 retired every page of the old products; the site is the home page, /insurance/, /accounting/, /privacy/, the
404 page and /samples/, and three redirect pages at old addresses. Paste site-d1203 added the samples' index and their
web pages (tools/samples_check.py checks those against the PDFs). Exits 0 only when all seven checks hold; prints one
line per check.
  1. The published files (git ls-files: what a push to main publishes) are exactly LIVE_FILES, no more and no fewer.
  2. Every live page's footer is the one line with the address and, since paste site-d1203, five links: How it works,
     Your data, The founding offer, Samples, Privacy (there is no Terms page).
  3. No live page contains "Vera", "rejected ad", "Half", "$450", "$2,500", "$6,000" or "hello@merchient.com".
  4. Every href and src on a live page resolves to a published file (or is mailto:akhil@merchient.com); the 404 page's
     start at the site root, because GitHub Pages shows it at any depth. No script, form or iframe on any live page.
  5. The 404 page says "There is no page at this address." and links to the home page, /insurance/, /accounting/ and
     akhil@merchient.com, and is noindex.
  6. The privacy page says what the paste lists, and nothing else.
  7. privacy.html, terms.html and data-deletion.html (old addresses outside dashboards may hold) are redirect pages only:
     noindex, a meta refresh to /privacy/, one plain link to /privacy/ and no other text; no retired word.
"""
import os
import posixpath
import re
import subprocess
import sys
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = 'https://merchient.com'
LIVE_FILES = {
    '.gitignore', '.nojekyll', 'CNAME', 'README.md', 'build.py', 'robots.txt', 'sitemap.xml', 'styles.css',
    'favicon.ico', 'favicon.svg', 'apple-touch-icon.png',
    'index.html', '404.html', 'insurance/index.html', 'accounting/index.html', 'privacy/index.html',
    'fonts/Archivo-OFL.txt', 'fonts/Archivo-Narrow-OFL.txt',
    'fonts/archivo-latin-wght-normal.woff2', 'fonts/archivo-narrow-latin-700-normal.woff2',
    'samples/renewal-policy-check.pdf', 'samples/renewal-policy-check-page-1.png',
    'samples/month-end-close.pdf', 'samples/month-end-close-page-1.png',
    'tools/home_check.py', 'tools/live_check.py', 'tools/nofree.py', 'tools/noforbidden.py',
    'privacy.html', 'terms.html', 'data-deletion.html',
    # paste site-d1203: the samples as web pages, their index, and their check
    'samples/index.html', 'samples/renewal-policy-check/index.html', 'samples/month-end-close/index.html',
    'tools/samples_check.py',
    'how-it-works/index.html', 'your-data/index.html', 'founding/index.html',
}
REDIRECTS = ('privacy.html', 'terms.html', 'data-deletion.html')  # each sends the visitor on to /privacy/
PAGES = {  # each live page and the address it is served at
    'index.html': '/', 'insurance/index.html': '/insurance/', 'accounting/index.html': '/accounting/',
    'privacy/index.html': '/privacy/', '404.html': None,
    'samples/index.html': '/samples/', 'samples/renewal-policy-check/index.html': '/samples/renewal-policy-check/',
    'samples/month-end-close/index.html': '/samples/month-end-close/',
    'how-it-works/index.html': '/how-it-works/', 'your-data/index.html': '/your-data/', 'founding/index.html': '/founding/',
}
FOOTER = ('Merchient is the trade name of Orbline LLC, 30 N Gould St, Ste R, Sheridan, WY 82801, USA. '
          'How it works Your data The founding offer Samples Privacy')  # site-d1203: five links
FOOTER_TARGETS = ['how-it-works/index.html', 'your-data/index.html', 'founding/index.html', 'samples/index.html',
                  'privacy/index.html']
BANNED = ('Vera', 'rejected ad', 'Half', '$450', '$2,500', '$6,000', 'hello@merchient.com')
NOT_FOUND = ['Page not found', 'There is no page at this address.', 'The home page',
             'For insurance agencies: renewal policy checks', 'For accounting firms: month-end close',
             'Or write to akhil@merchient.com.']
NOT_FOUND_LINKS = ['/', '/insurance/', '/accounting/', 'mailto:akhil@merchient.com']
PRIVACY = ['Privacy', 'This site sets no cookies. It has no forms and no trackers.',
           'If you email us, we use your address to answer you.',
           'Documents sent to us for a job are used for that job only, are not shared, and are deleted when you ask.',
           'Contact: akhil@merchient.com']


def collapse(s):
    return ' '.join(s.split())


class Page(HTMLParser):
    """Links (tag, attribute, value), metas, and the text of main and footer, joined as written."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links, self.metas, self.main, self.footer, self.footer_links = [], [], [], [], []
        self.part, self.skip = None, 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        for k in ('href', 'src'):
            if k in a:
                self.links.append((tag, k, a[k]))
                if self.part == 'footer':
                    self.footer_links.append(a[k])
        if tag == 'meta':
            self.metas.append(a)
        if tag in ('main', 'footer'):
            self.part = tag
        if tag in ('script', 'style', 'title'):
            self.skip += 1

    def handle_endtag(self, tag):
        if tag in ('main', 'footer'):
            self.part = None
        if tag in ('script', 'style', 'title') and self.skip:
            self.skip -= 1

    def handle_data(self, data):
        if self.skip:
            return
        if self.part == 'main':
            self.main.append(data)
        elif self.part == 'footer':
            self.footer.append(data)


class Body(HTMLParser):
    """For the redirect pages: links, metas, and all text inside body."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links, self.metas, self.text, self.inside = [], [], [], False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        for k in ('href', 'src'):
            if k in a:
                self.links.append((tag, k, a[k]))
        if tag == 'meta':
            self.metas.append(a)
        if tag == 'body':
            self.inside = True

    def handle_endtag(self, tag):
        if tag == 'body':
            self.inside = False

    def handle_data(self, data):
        if self.inside:
            self.text.append(data)


def read(rel):
    with open(os.path.join(ROOT, rel), encoding='utf-8') as f:
        raw = f.read()
    page = Page()
    page.feed(raw)
    return raw, page


def target(page_url, value):
    """The published file a link reaches, or None when it leaves the site."""
    u = urlsplit(urljoin(SITE + page_url, value))
    if u.scheme != 'https' or u.netloc != 'merchient.com':
        return None
    path = posixpath.normpath(u.path) + ('/' if u.path.endswith('/') and u.path != '/' else '')
    path = path.lstrip('/')
    return path + 'index.html' if path == '' or path.endswith('/') else path


def main():
    results = []

    def check(name, problems):
        results.append((name, problems))

    # 1. the published files
    r = subprocess.run(['git', '-C', ROOT, 'ls-files'], capture_output=True, text=True)
    tracked = set(r.stdout.splitlines())
    problems = ['published but not in the live set: ' + p for p in sorted(tracked - LIVE_FILES)]
    problems += ['in the live set but not published: ' + p for p in sorted(LIVE_FILES - tracked)]
    if r.returncode != 0 or not tracked:
        problems.append('git ls-files read nothing')
    check('files: git ls-files is exactly the %d live files' % len(LIVE_FILES), problems)

    pages = {rel: read(rel) for rel in PAGES}

    # 2. the footer
    problems = []
    for rel, (raw, page) in pages.items():
        text = collapse(''.join(page.footer))
        if text != FOOTER:
            problems.append('%s: footer reads %r' % (rel, text))
        links = [target(PAGES[rel] or '/', v) for v in page.footer_links]
        if links != FOOTER_TARGETS:
            problems.append('%s: footer links %r' % (rel, page.footer_links))
    check('footer: every live page has the one line with the address, and the links How it works, Your data, '
          'The founding offer, Samples, Privacy', problems)

    # 3. the retired words. site-d1203: the renewal sample's wind deductible is $2,500 (as in its PDF and the email);
    # that page's text is pinned to the PDF by tools/samples_check.py, so "$2,500" is not the old setup price there.
    problems = []
    for rel, (raw, page) in pages.items():
        for word in BANNED:
            if word == '$2,500' and rel == 'samples/renewal-policy-check/index.html':
                continue
            if word in raw:
                problems.append('%s contains %r' % (rel, word))
    check('words: no live page contains ' + ', '.join('"%s"' % w for w in BANNED), problems)

    # 4. every link reaches a published file
    problems, n = [], 0
    for rel, (raw, page) in pages.items():
        for tag, k, v in page.links:
            n += 1
            if v.startswith('mailto:'):
                if v.split('?')[0] != 'mailto:akhil@merchient.com':
                    problems.append('%s: <%s %s="%s"> (another address)' % (rel, tag, k, v))
                continue
            if PAGES[rel] is None and not v.startswith('/'):
                problems.append('%s: <%s %s="%s"> (the 404 page needs links from the site root)' % (rel, tag, k, v))
                continue
            t = target(PAGES[rel] or '/', v)
            if t not in tracked:
                problems.append('%s: <%s %s="%s"> reaches %s, which is not published' % (rel, tag, k, v, t or 'outside the site'))
        low = raw.lower()
        for t in ('<script', '<form', '<iframe'):
            if t in low:
                problems.append('%s: %s found' % (rel, t))
    check('links: all %d hrefs and srcs on the live pages reach a published file or akhil@; no script, form or iframe' % n,
          problems)

    # 5. the 404 page
    raw, page = pages['404.html']
    problems = []
    text = collapse(''.join(page.main))
    if text != collapse(' '.join(NOT_FOUND)):
        problems.append('main text reads %r' % text)
    main_links = [v for _t, k, v in page.links if k == 'href' and v in NOT_FOUND_LINKS]
    for want in NOT_FOUND_LINKS:
        if want not in main_links:
            problems.append('no link to ' + want)
    robots = [(m.get('content') or '').lower() for m in page.metas if (m.get('name') or '').lower() == 'robots']
    if robots != ['noindex']:
        problems.append('robots meta is %r, not noindex' % robots)
    check('404: "There is no page at this address.", links to /, /insurance/, /accounting/, akhil@merchient.com; noindex',
          problems)

    # 6. the privacy page
    raw, page = pages['privacy/index.html']
    text = collapse(''.join(page.main))
    check('privacy: the paste\'s four points and the contact, nothing else',
          [] if text == collapse(' '.join(PRIVACY)) else ['main text reads %r' % text])

    # 7. the redirect pages at the old addresses
    problems = []
    for rel in REDIRECTS:
        with open(os.path.join(ROOT, rel), encoding='utf-8') as f:
            raw = f.read()
        page = Body()
        page.feed(raw)
        metas = page.metas
        robots = [(m.get('content') or '').lower() for m in metas if (m.get('name') or '').lower() == 'robots']
        refresh = [(m.get('content') or '').replace(' ', '') for m in metas
                   if (m.get('http-equiv') or '').lower() == 'refresh']
        hrefs = [v for _t, k, v in page.links if k == 'href' and _t == 'a']
        if robots != ['noindex']:
            problems.append('%s: robots meta is %r' % (rel, robots))
        if refresh != ['0;url=/privacy/']:
            problems.append('%s: refresh is %r' % (rel, refresh))
        if hrefs != ['/privacy/']:
            problems.append('%s: links %r' % (rel, hrefs))
        if collapse(''.join(page.text)) != 'Privacy':
            problems.append('%s: body text reads %r' % (rel, collapse(''.join(page.text))))
        for t in ('<script', '<form', '<iframe', '<img', '<link rel="stylesheet"'):
            if t in raw.lower():
                problems.append('%s: %s found' % (rel, t))
        for word in BANNED:
            if word in raw:
                problems.append('%s contains %r' % (rel, word))
    check('redirects: %s each noindex, a refresh to /privacy/, one link to /privacy/, no other text' % ', '.join(REDIRECTS),
          problems)

    bad = 0
    for name, problems in results:
        print(('ok    ' if not problems else 'FAIL  ') + name)
        for p in problems:
            print('        - ' + p)
        bad += bool(problems)
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
