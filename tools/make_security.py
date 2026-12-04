#!/usr/bin/env python3
"""/security/: the accounts lane's written security plan on one page, in its own words (paste R5, stage 1, 4 Dec 2026).

    python3 -I tools/make_security.py           copies the accounts lane's plan (its text and its PDF, byte for byte) to
                                                security/merchient-security-plan.{md,pdf}, writes the page's table of
                                                what comes next from the plan's own table, then checks the page
    python3 -I tools/make_security.py --check   changes nothing; reads only this folder. It fails if a sentence, heading
                                                or table cell of the page's main text is not in the site's copy of the
                                                plan word for word (Exam 2 of R5), or not among the words the plan's PDF
                                                draws; if a line of the plan that says "not yet" is left off the page; or
                                                if the table is not the plan's. If the accounts lane's plan differs from
                                                the site's copy, it says so in a note and does not fail.

The page is a selection: every sentence on it is the plan's, but not every sentence of the plan is on it (the full plan
is linked). The only words of the page's main text that are not the plan's are the link line in FRAME.
The source is ~/code/merchient-accounts/out/cleanup/security/security-plan.{md,pdf} (read only).
"""
import os
import re
import shutil
import sys
from datetime import datetime
from html import escape
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(os.path.expanduser('~'), 'code', 'merchient-accounts', 'out', 'cleanup', 'security')
SRC_MD = os.path.join(SRC, 'security-plan.md')
SRC_PDF = os.path.join(SRC, 'security-plan.pdf')
MD = os.path.join(ROOT, 'security', 'merchient-security-plan.md')
PDF = os.path.join(ROOT, 'security', 'merchient-security-plan.pdf')
PAGE = os.path.join(ROOT, 'security', 'index.html')
NEXT = re.compile(r'(<!-- next -->)(.*?)(<!-- /next -->)', re.S)
NEXT_HEAD = 'What comes next'
FRAME = ['The full plan (PDF) · the same as plain text']  # the link line: the page's only words that are not the plan's


def norm(s):
    return ' '.join(s.replace('’', "'").replace('“', '"').replace('”', '"').split())


def split(text):
    return [s for s in re.split(r'(?<=[.!?])\s+(?=[A-Z0-9"(])', text) if s.strip()]


def prose(md):
    """The plan's words, less markdown and tables: one string."""
    out = []
    for line in md.split('\n'):
        if line.startswith('|'):
            continue
        out.append(re.sub(r'^(#+ |- )', '', line))
    return norm(' '.join(out))


def table_rows(md, heading=NEXT_HEAD):
    """The rows of the table under the plan's heading that ends with `heading`: [[cell, ...], ...], header first."""
    rows, inside = [], False
    for line in md.split('\n'):
        if line.startswith('## '):
            inside = line.rstrip().endswith(heading)
            continue
        if inside and line.startswith('|') and not re.fullmatch(r'\|[-| ]+\|', line.strip()):
            rows.append([norm(c) for c in line.strip().strip('|').split('|')])
    return rows


def next_block(md):
    rows = table_rows(md)
    head, body = rows[0], rows[1:]
    L = ['', '    <div class="rb-wrap">', '      <table class="rb">',
         '        <thead><tr>%s</tr></thead>' % ''.join('<th scope="col">%s</th>' % escape(h, quote=False) for h in head),
         '        <tbody>']
    for r in body:
        L.append('          <tr>%s</tr>' % ''.join('<td data-label="%s">%s</td>' % (escape(h), escape(c, quote=False))
                                                   for h, c in zip(head, r)))
    L += ['        </tbody>', '      </table>', '    </div>', '    ']
    return '\n'.join(L)


class Units(HTMLParser):
    """The main text's blocks: headings, paragraphs, list items and table cells; cells are kept whole."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.depth, self.blocks, self.cells, self.cur = 0, [], [], []

    def handle_starttag(self, tag, attrs):
        if tag == 'main':
            self.depth += 1
        if self.depth and tag in ('h1', 'h2', 'h3', 'p', 'li', 'th', 'td'):
            self.flush()

    def handle_endtag(self, tag):
        if self.depth and tag in ('h1', 'h2', 'h3', 'p', 'li', 'ul', 'th', 'td', 'main'):
            self.flush(cell=tag in ('th', 'td'))
        if tag == 'main':
            self.depth -= 1

    def handle_data(self, data):
        if self.depth:
            self.cur.append(data)

    def flush(self, cell=False):
        text = norm(''.join(self.cur))
        if text:
            (self.cells if cell else self.blocks).append(text)
        self.cur = []


def page_units(path=None):
    u = Units()
    u.feed(open(path or PAGE, encoding='utf-8').read())
    sents = []
    for b in u.blocks:
        sents += [b] if b in FRAME else split(b)
    return sents, u.cells


def pdf_text(path=None):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import samples_check
    pages = samples_check.pdf_pages(path or PDF)
    return norm(' '.join(t for p in pages for t in p)), len(pages)


def check(page=None):
    md = open(MD, encoding='utf-8').read()
    plan = prose(md)
    pdf, n_pages = pdf_text()
    pdf_flat = pdf.replace(' ', '')
    sents, cells = page_units(page)
    problems = []
    for s in sents:
        if s in FRAME:
            continue
        if s not in plan:
            problems.append('not in the plan word for word: "%s"' % s)
        elif s.replace(' ', '') not in pdf_flat:
            problems.append('in the plan\'s text but not among the words its PDF draws: "%s"' % s)
    plan_cells = {c for r in table_rows(md) for c in r}
    problems += ['a table cell not in the plan\'s table: "%s"' % c for c in cells if c not in plan_cells]
    text = ' '.join(sents)
    gaps = [s for s in split(plan) if 'not yet' in s]
    problems += ['the plan says "not yet" here, and the page leaves it out: "%s"' % s for s in gaps if s not in text]
    m = NEXT.search(open(page or PAGE, encoding='utf-8').read())
    if not m or m.group(2) != next_block(md):
        problems.append('the table of what comes next is not the plan\'s: run python3 -I tools/make_security.py')
    return problems, len(sents) - len([s for s in sents if s in FRAME]), len(cells), len(gaps), n_pages


def source_note():
    if not (os.path.exists(SRC_MD) and os.path.exists(SRC_PDF)):
        return 'make_security note: the accounts lane\'s plan is not on this computer; the site\'s copy was checked alone.'
    if open(SRC_MD, 'rb').read() == open(MD, 'rb').read() and open(SRC_PDF, 'rb').read() == open(PDF, 'rb').read():
        return None
    when = datetime.fromtimestamp(os.path.getmtime(SRC_MD)).strftime('%d %b %Y %H:%M')
    return ('make_security note: the accounts lane changed its security plan (%s) and it differs from the site\'s copy. The '
            'site publishes its own copy, which the checks passed. To take the new one: python3 -I tools/make_security.py, '
            'then python3 tools/check.py and the evidence review.' % when)


def report(problems, n, cells, gaps, pages):
    for p in problems:
        print('FAIL  ' + p)
    print('make_security --check: %d sentences and %d table cells, each the plan\'s own words (its text and its %d-page PDF); '
          'the plan\'s %d lines that say "not yet" checked against the page; %s' % (
              n, cells, pages, gaps, 'all well' if not problems else '%d problem(s)' % len(problems)))


def main(argv):
    if '--check' in argv:
        result = check(argv[argv.index('--page') + 1] if '--page' in argv else None)
        report(*result)
        note = source_note()
        if note:
            print(note)
        return 1 if result[0] else 0
    if not (os.path.exists(SRC_MD) and os.path.exists(SRC_PDF)):
        print('make_security: the accounts lane\'s plan is not on this computer (%s); nothing written' % SRC)
        return 1
    shutil.copyfile(SRC_MD, MD)
    shutil.copyfile(SRC_PDF, PDF)
    page = open(PAGE, encoding='utf-8').read()
    m = NEXT.search(page)
    if not m:
        sys.exit('make_security: security/index.html needs one <!-- next --> ... <!-- /next --> pair')
    page = page[:m.start(2)] + next_block(open(MD, encoding='utf-8').read()) + page[m.end(2):]
    with open(PAGE, 'w', encoding='utf-8', newline='\n') as f:
        f.write(page)
    print('make_security: copied the accounts lane\'s plan (text and PDF) and wrote the table of what comes next')
    result = check()
    report(*result)
    return 1 if result[0] else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
