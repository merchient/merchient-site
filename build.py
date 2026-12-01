#!/usr/bin/env python3
"""Builds the one generated file of merchient.com: sitemap.xml.

Run it from this folder after adding or removing a page:

    python3 build.py            writes sitemap.xml
    python3 build.py --check    changes nothing, and fails if sitemap.xml is out of date or a listed page is missing

The pages are hand-written. The sitemap lists the home page, /insurance/, /accounting/, /how-it-works/, /your-data/,
/founding/ and /privacy/. /samples/ never goes in (robots.txt asks search engines not to crawl it, and its pages are
noindex).

Paste S3 (30 Nov 2026) retired the old products' pages and everything this script used to build for them (the
ingredient guides, the ad index, Winning Lines, the scan box, the founding places and the configurator).
They are all in git at the tag pre-retire-2026-11-30, with the build that made them.
"""
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
SITE = 'https://merchient.com/'
PAGES = ('', 'insurance/', 'accounting/', 'how-it-works/', 'your-data/', 'founding/', 'privacy/')


def sitemap():
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + ''.join('  <url><loc>%s</loc></url>\n' % (SITE + p) for p in PAGES) + '</urlset>\n')


def main():
    args = sys.argv[1:]
    if args not in ([], ['--check']):
        sys.exit('usage: python3 build.py [--check]')
    missing = [p or '/' for p in PAGES if not os.path.isfile(os.path.join(ROOT, p, 'index.html'))]
    if missing:
        sys.exit('build.py: the sitemap lists a page that does not exist: ' + ', '.join(missing))
    path = os.path.join(ROOT, 'sitemap.xml')
    want = sitemap()
    try:
        with open(path, encoding='utf-8') as f:
            same = f.read() == want
    except FileNotFoundError:
        same = False
    if args == ['--check']:
        if not same:
            print('build.py --check: out of date: sitemap.xml')
            sys.exit(1)
        print('build.py --check: up to date (sitemap.xml lists %d pages)' % len(PAGES))
        return
    if not same:
        with open(path, 'w', encoding='utf-8', newline='\n') as f:
            f.write(want)
    print('build.py: sitemap.xml lists %d pages; %d file written' % (len(PAGES), 0 if same else 1))


if __name__ == '__main__':
    main()
