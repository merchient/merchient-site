#!/usr/bin/env python3
"""Every link on the site answers (paste R6, stage 5, 4 to 5 Dec 2026). Run: python3 -I tools/link_check.py

Reads only this folder: every published page (git ls-files *.html, what a push publishes). For every href and src, and
every redirect page's refresh target, it fails (exit 1) unless:
  - a link inside the site (relative, or https://merchient.com/...) reaches a published file, as GitHub Pages serves it
    (a folder serves its index.html), and its #part, if any, is an id on that page;
  - a mailto: link is akhil@merchient.com;
  - a link outside the site is one of the official sources the pages name (OUTSIDE), each of which is checked by hand
    for an answer when it changes (reports/2026-12-05-R6.md: curl, status 200).
"""
import os
import posixpath
import re
import subprocess
import sys
from html.parser import HTMLParser
from urllib.parse import urlsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = 'https://merchient.com/'
OUTSIDE = {  # the official sources /consent/ rests on (live_check's EXTERNAL); nothing is loaded from them
    'https://www.law.cornell.edu/uscode/text/26/7216',
    'https://www.ecfr.gov/current/title-26/chapter-I/subchapter-F/part-301',
    'https://www.irs.gov/irb/2013-03_IRB',
    'https://www.irs.gov/tax-professionals/section-7216-information-center',
}
sys.path.insert(0, ROOT)
import build  # noqa: E402
if build.UPLOAD == 'open':  # R6: the upload page, once Akhil opens it (build.py UPLOAD); /test-us/ links to it
    OUTSIDE.add('https://files.merchient.com/w')


class Links(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links, self.ids = [], set()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get('id'):
            self.ids.add(a['id'])
        if tag == 'a' and a.get('name'):
            self.ids.add(a['name'])
        for k in ('href', 'src'):
            if a.get(k):
                self.links.append(a[k])
        if tag == 'meta' and (a.get('http-equiv') or '').lower() == 'refresh':
            m = re.search(r'url=(.+)$', a.get('content') or '', re.I)
            if m:
                self.links.append(m.group(1).strip())


def parse(rel):
    p = Links()
    p.feed(open(os.path.join(ROOT, rel), encoding='utf-8').read())
    return p


def target(page, value, published):
    """The published file a link inside the site reaches, or None."""
    parts = urlsplit(value)
    if value.startswith(SITE) or value.startswith(SITE[:-1]):
        path = parts.path.lstrip('/')
    elif parts.path.startswith('/'):
        path = parts.path.lstrip('/')
    else:
        path = posixpath.normpath(posixpath.join(posixpath.dirname(page), parts.path)) if parts.path else page
        if path == '.':
            path = ''
    if path == '' or path.endswith('/') or path + '/index.html' in published:
        path = (path.rstrip('/') + '/index.html').lstrip('/')
    return path if path in published else None


def main():
    published = set(subprocess.run(['git', 'ls-files'], cwd=ROOT, capture_output=True, text=True).stdout.split())
    pages = sorted(f for f in published if f.endswith('.html'))
    ids = {}
    problems, count, outside = [], 0, set()
    for rel in pages:
        p = parse(rel)
        for value in p.links:
            count += 1
            if value.startswith('mailto:'):
                if value != 'mailto:akhil@merchient.com':
                    problems.append('%s: a mail link to %s' % (rel, value))
                continue
            if re.match(r'https?://', value) and not value.startswith(SITE[:-1]):
                if value not in OUTSIDE:
                    problems.append('%s: a link outside the site that is not a listed source: %s' % (rel, value))
                outside.add(value)
                continue
            t = target(rel, value, published)
            if not t:
                problems.append('%s: %s reaches no published file' % (rel, value))
                continue
            frag = urlsplit(value).fragment
            if frag:
                if t not in ids:
                    ids[t] = parse(t).ids if t.endswith('.html') else set()
                if frag not in ids[t]:
                    problems.append('%s: %s: %s has no id "%s"' % (rel, value, t, frag))
    for pr in problems:
        print('FAIL  ' + pr)
    print('link_check: %d links on %d published pages; every one inside the site reaches a published file and its #part; '
          'mail only to akhil@merchient.com; %d outside the site, all listed sources; %s' % (
              count, len(pages), len(outside), 'all well' if not problems else '%d problem(s)' % len(problems)))
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
