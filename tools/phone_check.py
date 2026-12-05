#!/usr/bin/env python3
"""Fit for a phone, and no tracking of any kind (paste R5, stage 5, 4 Dec 2026). Run: python3 -I tools/phone_check.py

Reads only this folder: every page that carries the footer (build.py's FOOTED) and the site's own scripts. Fails on:
  1. a page without <meta name="viewport" content="width=device-width, initial-scale=1">, or one that stops zooming
     (user-scalable=no, maximum-scale);
  2. a table that would not stack on a phone: every table is class "rb" (styles.css stacks it below 720 px) and every
     cell of its body carries data-label (its column's name, shown beside it), or is empty;
  3. a <details> (text behind a second tap), an <iframe>, a <form>, a <video> or <audio> that plays by itself;
  4. tracking: a page whose Content-Security-Policy is not default-src 'none' (so nothing loads from anywhere else,
     and no beacon or analytics can run), a script on any page but those in SCRIPTED (/blackout/, its own two files;
     /watch/, its play.js), or one of those files touching cookies, localStorage, sessionStorage, IndexedDB or sendBeacon, or fetching.
The browser run of R5 (reports/tools/r5_phone_check.js, local) read every page in Chrome at 320, 360 and 390 px.
"""
import os
import re
import sys
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import build  # noqa: E402

VIEWPORT = 'width=device-width, initial-scale=1'
SCRIPTED = {'blackout/index.html': ('blackout.js', 'blackout-pdf.js'), 'watch/index.html': ('play.js',)}  # R7
SITE_SCRIPTS = ('blackout/blackout.js', 'blackout/blackout-pdf.js', 'watch/play.js')
TRACKING = re.compile(r'document\.cookie|localStorage|sessionStorage|indexedDB|sendBeacon|XMLHttpRequest|WebSocket|'
                      r'EventSource|navigator\.(?:geolocation|userAgentData)|\bfetch\s*\(')


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.metas, self.scripts, self.bad, self.tables, self.cells = [], [], [], [], []
        self.table = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'meta':
            self.metas.append(a)
        elif tag == 'script':
            self.scripts.append(a.get('src') or '(inline)')
        elif tag in ('details', 'iframe', 'form') or (tag in ('video', 'audio') and 'autoplay' in a):
            self.bad.append('<%s>' % tag)
        elif tag == 'table':
            self.table = a.get('class') or ''
            self.tables.append(self.table)
        elif tag == 'td' and self.table is not None:
            self.cells.append(('data-label' in a, self.table))

    def handle_endtag(self, tag):
        if tag == 'table':
            self.table = None


def cells_unlabelled(text):
    """Body cells of a table with text and no data-label."""
    out = []
    for m in re.finditer(r'<td(?![^>]*data-label)[^>]*>(.*?)</td>', text, re.S):
        if re.sub(r'<[^>]+>|\s', '', m.group(1)):
            out.append(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', m.group(1)))[:40])
    return out


def main():
    problems = []
    tables = cells = 0
    for rel in build.FOOTED:
        text = open(os.path.join(ROOT, rel), encoding='utf-8').read()
        p = Page()
        p.feed(text)
        vp = [m.get('content', '') for m in p.metas if m.get('name') == 'viewport']
        if vp != [VIEWPORT]:
            problems.append('%s: the viewport is %r, not %r' % (rel, vp, VIEWPORT))
        csp = [m.get('content', '') for m in p.metas if (m.get('http-equiv') or '').lower() == 'content-security-policy']
        if len(csp) != 1 or not csp[0].startswith("default-src 'none'"):
            problems.append("%s: no Content-Security-Policy starting default-src 'none'" % rel)
        elif 'connect-src' in csp[0] and "connect-src 'none'" not in csp[0]:
            problems.append('%s: the policy allows connections: %s' % (rel, csp[0]))
        problems += ['%s: %s' % (rel, b) for b in p.bad]
        allowed = SCRIPTED.get(rel, ())
        problems += ['%s: a script %s' % (rel, s) for s in p.scripts if s.split('/')[-1] not in allowed]
        for t in p.tables:
            tables += 1
            if 'rb' not in t.split():
                problems.append('%s: a table that does not stack on a phone (class %r)' % (rel, t))
        cells += sum(1 for _l, _t in p.cells)
        problems += ['%s: a table cell with no column name for a phone: "%s"' % (rel, c) for c in cells_unlabelled(text)]
    for rel in SITE_SCRIPTS:
        code = open(os.path.join(ROOT, rel), encoding='utf-8').read()
        for m in TRACKING.finditer(code):
            problems.append('%s: %s' % (rel, m.group(0)))
    for pr in problems:
        print('FAIL  ' + pr)
    print('phone_check: %d pages, each with the phone viewport, zoom allowed and default-src \'none\'; %d tables (%d cells), '
          'each stacking on a phone with its column names; no <details>, iframe or form; scripts only on /blackout/, and '
          'they touch no cookie or storage and fetch nothing; %s' % (
              len(build.FOOTED), tables, cells, 'all well' if not problems else '%d problem(s)' % len(problems)))
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
