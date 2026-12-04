#!/usr/bin/env python3
"""Every sentence of the trust pages, traced (paste R3, 4 Dec 2026).

    python3 -I tools/trust_check.py

/your-data/ and /terms/ may say only what a file says, or "not yet". For each page, TRACE (tools/trust_trace.py) lists every sentence of its
<main> (headings aside) with its kind:
  - 'source': one or more (file, quote) pairs; the quote must be in that file (spaces and case aside);
  - 'not yet': the sentence says what we do not have, and must contain "yet";
  - 'frame': it claims nothing (a lede, a link's words).
A promise also lists FACTS: the words the accounts lane's data sheet must hold for the page to say it (any one of each
group). Exam 1 of R3: no page promises what the data sheet does not.

It fails (exit 1) on a sentence of a page that TRACE does not list, a sentence TRACE lists that the page no longer
holds, a 'not yet' sentence without "yet", and, once the data sheet exists, a promise whose facts it does not hold.
A quote that is no longer in its file (another lane changed it) or a missing data sheet is a note: it never stops a
push, and prepush.py prints it.
"""
import glob
import os
import re
import sys
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_SHEET_GLOB = os.path.join(os.path.expanduser('~'), 'code', 'merchient-accounts', '**', '*data*sheet*')  # the sheet, not its sources file
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from trust_trace import TRACE  # noqa: E402  (every sentence, its kind, its sources, its facts)

# Lines build.py writes from its config: allowed as they come (the price only when PRICE_PER_MONTH_BEHIND holds one).
BUILT = (re.compile(r'The price: \$[\d,]+ per month behind\.'), re.compile(r'The three-month test is at no charge\.'))


class Main(HTMLParser):
    """The sentences of <main>, headings aside; <strong> lead-ins ("When you email them:") stay in their sentence."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.depth, self.head, self.blocks, self.cur = 0, 0, [], []

    def handle_starttag(self, tag, attrs):
        if tag == 'main':
            self.depth += 1
        if self.depth and tag in ('h1', 'h2', 'h3'):
            self.head += 1
        if self.depth and tag in ('p', 'li'):
            self.flush()

    def handle_endtag(self, tag):
        if self.depth and tag in ('h1', 'h2', 'h3'):
            self.head -= 1
        if self.depth and tag in ('p', 'li', 'ul', 'main'):
            self.flush()
        if tag == 'main':
            self.depth -= 1

    def handle_data(self, data):
        if self.depth and not self.head:
            self.cur.append(data)

    def flush(self):
        text = ' '.join(''.join(self.cur).split())
        if text:
            self.blocks.append(text)
        self.cur = []


def sentences(path):
    m = Main()
    m.feed(open(path, encoding='utf-8').read())
    out = []
    for block in m.blocks:
        out += [s for s in re.split(r'(?<=[.!?])\s+(?=[A-Z0-9])', block) if s]
    return out


def norm(s):
    return ' '.join(s.replace('’', "'").split()).lower()


def data_sheet():
    found = [f for f in glob.glob(DATA_SHEET_GLOB, recursive=True)
             if os.path.isfile(f) and os.path.splitext(f)[1].lower() in ('.md', '.txt', '.html') and '/.git/' not in f
             and 'sources' not in os.path.basename(f)]
    return max(found, key=os.path.getmtime) if found else None


def main(argv):
    fails, notes, promises, traced = [], [], [], 0
    texts = {}
    for page, rows in TRACE.items():
        have = sentences(os.path.join(ROOT, page))
        listed = {r[0] for r in rows}
        for s in have:
            if s not in listed and not any(b.fullmatch(s) for b in BUILT):
                fails.append('%s: a sentence with no trace: %r' % (page, s))
        for sentence, kind, sources, facts in rows:
            if sentence not in have:
                fails.append('%s: TRACE lists a sentence the page no longer holds: %r' % (page, sentence))
                continue
            traced += 1
            if kind == 'not yet' and 'yet' not in sentence:
                fails.append('%s: a "not yet" sentence without "yet": %r' % (page, sentence))
            for path, quote in (sources or []):
                if not os.path.exists(path):
                    notes.append('%s: the source of %r is not on this computer (%s)' % (page, sentence[:50], path))
                    continue
                if path not in texts:
                    texts[path] = norm(open(path, encoding='utf-8', errors='replace').read())
                if norm(quote) not in texts[path]:
                    notes.append('%s: %r no longer holds the quote %r (for %r)' % (
                        page, path.replace(os.path.expanduser('~'), '~'), quote, sentence[:50]))
            if facts:
                promises.append((page, sentence, facts))
    sheet = data_sheet()
    compared = 0
    if sheet:
        body = norm(open(sheet, encoding='utf-8', errors='replace').read())
        for page, sentence, facts in promises:
            missing = [g for g in facts if not any(norm(f) in body for f in g)]
            compared += 1
            if missing:
                fails.append('%s promises what the data sheet (%s) does not hold: %r lacks %s' % (
                    page, sheet.replace(os.path.expanduser('~'), '~'), sentence,
                    ' and '.join('/'.join(g) for g in missing)))
    else:
        notes.append('the accounts lane\'s data sheet does not exist yet (%s): %d promise sentences not compared' % (
            DATA_SHEET_GLOB.replace(os.path.expanduser('~'), '~'), len(promises)))
    for f in fails:
        print('FAIL  ' + f)
    for n in notes:
        print('trust_check note: ' + n)
    print('trust_check: %d sentences traced on %d pages; %d promises%s; %d failure(s), %d note(s)' % (
        traced, len(TRACE), len(promises),
        ' compared with the data sheet' if sheet else ' (no data sheet yet)', len(fails), len(notes)))
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
