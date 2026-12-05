#!/usr/bin/env python3
"""QA's lines: no sentence QA has judged untrue, or cut or change, is on the site (paste R6, 5 Dec 2026).

    python3 -I tools/qa_check.py

QA judges every sentence a firm can read, file by file, in its table ~/code/merchient-qa/state/cleanup/judged.tsv (read
only; its K12 gate is built from it). This check takes every row QA holds for a file of this site whose verdict is
"not shown: cut or change" or "untrue: ...", and fails (exit 1) if that sentence is still on any published page or PDF
of the site, in its text or its attributes (a description, a title), spaces, quotes and case aside. So a line QA has cut
cannot stay, or come back on another page, before a push.
If QA's table is not on this computer, it says so in a note and does not fail.
"""
import os
import re
import subprocess
import sys
from datetime import datetime
from html import unescape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QA = os.path.join(os.path.expanduser('~'), 'code', 'merchient-qa', 'state', 'cleanup', 'judged.tsv')
FAILING = re.compile(r'^(not shown|untrue)')


def norm(s):
    s = unescape(s).replace('’', "'").replace('“', '"').replace('”', '"').lower()
    return ' '.join(re.sub(r'[^a-z0-9$%\' ]+', ' ', s).split())


def page_text(rel):
    path = os.path.join(ROOT, rel)
    if rel.endswith('.pdf'):
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import samples_check
        return norm(' '.join(t for p in samples_check.pdf_pages(path) for t in p))
    html = open(path, encoding='utf-8').read()
    html = re.sub(r'<!--.*?-->', ' ', html, flags=re.S)
    attrs = ' '.join(re.findall(r'(?:content|alt|title|aria-label)="([^"]*)"', html))
    text = re.sub(r'<[^>]+>', ' ', html)
    return norm(text + ' ' + attrs)


def published():
    out = subprocess.run(['git', 'ls-files'], cwd=ROOT, capture_output=True, text=True).stdout.split()
    return [f for f in out if f.endswith('.html') or f.endswith('.pdf')]


def main():
    if not os.path.exists(QA):
        print('qa_check: 0 sentences checked')
        print('qa_check note: QA\'s judged table is not on this computer; QA\'s lines were not checked.')
        return 0
    rows = [l.rstrip('\n').split('\t') for l in open(QA, encoding='utf-8')]
    site = [r for r in rows[1:] if len(r) >= 6 and r[1].startswith('merchient-site/')]
    cut = {}
    for r in site:
        if FAILING.match(r[4]):
            cut.setdefault(r[5], (r[1][len('merchient-site/'):], r[2], r[4]))
    pages = {rel: page_text(rel) for rel in published()}
    problems = []
    for sentence, (rel, where, verdict) in sorted(cut.items()):
        n = norm(sentence)
        hits = [p for p, text in pages.items() if n and n in text]
        for p in hits:
            problems.append('%s still says what QA judged "%s" (in %s, %s): "%s"' % (p, verdict, rel, where, sentence))
    for p in problems:
        print('FAIL  ' + p)
    when = datetime.fromtimestamp(os.path.getmtime(QA)).strftime('%d %b %Y %H:%M')
    print('qa_check: QA\'s table (written %s) holds %d rows for this site, %d of them cut or untrue; %d published pages and '
          'PDFs read; %s' % (when, len(site), len(cut), len(pages),
                             'none of those sentences is on the site' if not problems else '%d problem(s)' % len(problems)))
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
