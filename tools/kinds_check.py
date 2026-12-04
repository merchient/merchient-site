#!/usr/bin/env python3
"""A page for each kind of firm, with no new claim (paste R5, stage 2, 4 Dec 2026).

    python3 -I tools/kinds_check.py

/tax-firms/ and /bookkeeping-firms/ say the offer in the words of tonight's emails for that kind of firm. Every
sentence and heading of each page's <main>, and every sentence of its meta description, must be one of:
  - a sentence of that kind's emails, as QUOTES holds it (the emails' {{companyName}} reads "your firm" on the page);
  - a sentence or heading already on another page of this site (build.py's FOOTED pages, less these two), word for
    word, so it says nothing the site does not already say;
  - a frame in FRAME: words that claim nothing (a kicker, a heading).
It fails (exit 1) on any other sentence, and on a quote in QUOTES that its page no longer holds.
It reads only this folder. It also looks at the email kit's copy-ready emails
(~/code/merchient-emailkit/out/campaign/cleanup/{tax,books}/step-*.txt, read only): if a quote is no longer in them,
or they are not on this computer, it prints a note and does not fail.
"""
import glob
import os
import re
import sys
from html import unescape
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import build  # noqa: E402  (FOOTED, KINDS)

EMAILS = os.path.join(os.path.expanduser('~'), 'code', 'merchient-emailkit', 'out', 'campaign', 'cleanup')
PAGES = {'tax-firms/index.html': 'tax', 'bookkeeping-firms/index.html': 'books'}
# The emails' sentences each page uses, as the page has them; QA's K12 gate of 4 Dec 2026 passed every one.
QUOTES = {
    'tax': [  # tax/step-1a.txt, tax/step-1b.txt
        'Catch-up clients before the return',  # step 1a's subject
        'When a client lands at your firm six or twelve months behind, the return waits on the catch-up.',  # 1b
        "We're a new service that does this catch-up in 48 hours, not weeks: every month tied to the bank statement to "
        'the cent, or we show the difference and why.',  # 1b
        'Test us at no charge on 3 months of one client, names covered.',  # 1b
        "Pick one you finished, to check us, or one that's holding up a return.",  # 1a
    ],
    'books': [  # books/step-1a.txt, books/step-1b.txt
        'More catch-up clients than hours?',  # step 1a's subject
        'A catch-up client six months behind takes the hours of several regular ones.',  # 1a
        "We're a new service that does that catch-up in 48 hours, not weeks: every month tied to the bank statement to "
        'the cent, or we show the difference and why.',  # 1a
        'You review and bill it.',  # 1a and 1b
        "Test us at no charge on 3 months of one client, names covered: one you finished, to check us, or one that's "
        'waiting.',  # 1b
    ],
}
FRAME = {
    'tax-firms/index.html': ['For accounting firms that prepare returns', 'See one first'],
    'bookkeeping-firms/index.html': ['For accounting firms whose main service is bookkeeping', 'See one first'],
}


class Blocks(HTMLParser):
    """The text blocks of <main>: each heading, paragraph and list item."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.depth, self.blocks, self.cur = 0, [], []

    def handle_starttag(self, tag, attrs):
        if tag == 'main':
            self.depth += 1
        if self.depth and tag in ('h1', 'h2', 'h3', 'p', 'li'):
            self.flush()

    def handle_endtag(self, tag):
        if self.depth and tag in ('h1', 'h2', 'h3', 'p', 'li', 'ul', 'ol', 'main'):
            self.flush()
        if tag == 'main':
            self.depth -= 1

    def handle_data(self, data):
        if self.depth:
            self.cur.append(data)

    def flush(self):
        text = ' '.join(''.join(self.cur).split())
        if text:
            self.blocks.append(text)
        self.cur = []


def norm(s):
    return ' '.join(s.replace('’', "'").split())


def units(rel, description=False):
    """Each heading, and each sentence of every other block, of a page's <main>; with description, also each sentence
    of its meta description (the words a search result shows)."""
    text = open(os.path.join(ROOT, rel), encoding='utf-8').read()
    p = Blocks()
    p.feed(text)
    blocks = list(p.blocks)
    m = re.search(r'<meta name="description" content="([^"]*)">', text)
    if description and m:
        blocks.append(unescape(m.group(1)))
    out = []
    for block in blocks:
        out += [norm(s) for s in re.split(r'(?<=[.!?])\s+(?=[A-Z0-9])', block) if s.strip()]
    return out


def email_note(kind):
    files = sorted(glob.glob(os.path.join(EMAILS, kind, 'step-*.txt')))
    if not files:
        return 'kinds_check note: the email kit\'s %s emails are not on this computer; the page was checked alone.' % kind
    text = norm(' '.join(open(f, encoding='utf-8').read() for f in files))
    gone = [q for q in QUOTES[kind] if norm(q.replace('your firm', '{{companyName}}')) not in text]
    if not gone:
        return None
    return ('kinds_check note: %d sentence(s) of the %s page are no longer in the email kit\'s %s emails (it changed them): '
            '%s. The page keeps the words QA\'s K12 gate passed on 4 Dec 2026; take the new ones and run the evidence review.'
            % (len(gone), kind, kind, ' | '.join(gone)))


def main():
    others = set()
    for rel in build.FOOTED:
        if rel not in PAGES:
            others.update(units(rel))
    problems, counts, notes = [], [], []
    for rel, kind in PAGES.items():
        have = units(rel, description=True)
        quotes = [norm(q) for q in QUOTES[kind]]
        frame = [norm(f) for f in FRAME[rel]]
        n = {'email': 0, 'site': 0, 'frame': 0}
        for u in have:
            if u in quotes:
                n['email'] += 1
            elif u in others:
                n['site'] += 1
            elif u in frame:
                n['frame'] += 1
            else:
                problems.append('%s: a sentence in neither the %s emails nor another page of the site: "%s"' % (rel, kind, u))
        problems += ['%s: QUOTES lists a sentence the page no longer holds: "%s"' % (rel, q) for q in quotes if q not in have]
        counts.append('%s %d (%d from the %s emails, %d already on the site, %d frame)'
                      % (rel.split('/')[0], len(have), n['email'], kind, n['site'], n['frame']))
        note = email_note(kind)
        if note:
            notes.append(note)
    for p in problems:
        print('FAIL  ' + p)
    print('kinds_check: %s; %s' % ('; '.join(counts), 'no new claim' if not problems else '%d problem(s)' % len(problems)))
    for n in notes:
        print(n)
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
