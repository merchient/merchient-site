#!/usr/bin/env python3
"""/security/: the accounts lane's written security plan on one page, in its own words (paste R5, stage 1, 4 Dec 2026).

    python3 -I tools/make_security.py           checks the page against the accounts lane's plan as it is now and, if it
                                                passes, records that version (its sha256 and time) in tools/security.json
    python3 -I tools/make_security.py --check   changes nothing. It fails if the page holds a line the plan marks "to
                                                confirm"; and, against the version tools/security.json records, if a
                                                sentence or heading of the page's main text is not in the plan word for
                                                word (Exam 2 of R5) or not among the words the plan's PDF draws, or if a
                                                line of the plan that says "not yet" is left off the page. If the plan
                                                has changed since, what no longer holds is a note, not a failure.

The page is a selection: every sentence on it is the plan's, but not every sentence of the plan is on it. A line the plan
marks "to confirm" is never on it: Akhil's rule (paste R5, QA's stage 2) keeps such a line out of anything a firm reads
until he confirms it. For the same reason the full plan is not published or linked yet; when Akhil has confirmed its
lines, copy security-plan.pdf to security/, link it from the page and add it to LIVE_FILES in tools/live_check.py.
The plan is ~/code/merchient-accounts/out/cleanup/security/security-plan.{md,pdf} (read only).
"""
import hashlib
import json
import os
import re
import sys
from datetime import datetime
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(os.path.expanduser('~'), 'code', 'merchient-accounts', 'out', 'cleanup', 'security')
SRC_MD = os.path.join(SRC, 'security-plan.md')
SRC_PDF = os.path.join(SRC, 'security-plan.pdf')
RECORD = os.path.join(ROOT, 'tools', 'security.json')
PAGE = os.path.join(ROOT, 'security', 'index.html')
UNCONFIRMED = 'to confirm'
# QA's lines (its K12 gate): a sentence of the plan QA marks CUT OR CHANGE stays off the page until the accounts lane
# corrects it in the plan. R6: what Instantly keeps after we delete is not known (gate of 5 Dec 2026, 00:48); the next
# sentence of the plan ("Its own terms ...") would have no subject without it, so it goes too.
CUT = {
    "Instantly, our email tool: it keeps a firm's email and attachments until we delete them.":
        "QA, K12 gate of 5 Dec 2026 00:48: what Instantly keeps after we delete is not known",
    "Its own terms on what it keeps: not read by us yet.": "its subject is the cut sentence above",
}


def norm(s):
    return ' '.join(s.replace('’', "'").replace('“', '"').replace('”', '"').split())


def split(text):
    return [s for s in re.split(r'(?<=[.!?])\s+(?=[A-Z0-9"(])', text) if s.strip()]


def prose(md):
    """The plan's words, less markdown and tables: one string."""
    return norm(' '.join(re.sub(r'^(#+ |- )', '', line) for line in md.split('\n') if not line.startswith('|')))


def sha(path):
    return hashlib.sha256(open(path, 'rb').read()).hexdigest()


class Units(HTMLParser):
    """The main text's blocks: headings, paragraphs and list items."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.depth, self.blocks, self.cur = 0, [], []

    def handle_starttag(self, tag, attrs):
        if tag == 'main':
            self.depth += 1
        if self.depth and tag in ('h1', 'h2', 'h3', 'p', 'li', 'th', 'td'):
            self.flush()

    def handle_endtag(self, tag):
        if self.depth and tag in ('h1', 'h2', 'h3', 'p', 'li', 'ul', 'th', 'td', 'main'):
            self.flush()
        if tag == 'main':
            self.depth -= 1

    def handle_data(self, data):
        if self.depth:
            self.cur.append(data)

    def flush(self):
        text = norm(''.join(self.cur))
        if text:
            self.blocks.append(text)
        self.cur = []


def page_sentences(path=None):
    u = Units()
    u.feed(open(path or PAGE, encoding='utf-8').read())
    return [s for b in u.blocks for s in split(b)]


def pdf_text(path):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import samples_check
    pages = samples_check.pdf_pages(path)
    # R6: a sentence can run across a page break, with the running header drawn between its words: drop what every page
    # repeats (the header) and the page numbers before joining the pages
    common = set.intersection(*[set(p) for p in pages]) if len(pages) > 1 else set()
    keep = [t for p in pages for t in p if t not in common and not re.fullmatch(r'Page \d+', t.strip())]
    return norm(' '.join(keep)), len(pages)


def against_plan(sents):
    """What does not hold against the plan as it is now: (problems, number of 'not yet' lines, PDF pages)."""
    md = open(SRC_MD, encoding='utf-8').read()
    plan = prose(md)
    pdf, pages = pdf_text(SRC_PDF)
    flat = pdf.replace(' ', '')
    problems = []
    for s in sents:
        if s not in plan:
            problems.append('not in the plan word for word: "%s"' % s)
        elif s.replace(' ', '') not in flat:
            problems.append('in the plan\'s text but not among the words its PDF draws: "%s"' % s)
    gaps = [g for g in split(plan) if 'not yet' in g and UNCONFIRMED not in g]
    text = ' '.join(sents)
    problems += ['the plan says "not yet" here, and the page leaves it out: "%s"' % g for g in gaps if g not in text]
    return problems, len(gaps), pages


def main(argv):
    page = argv[argv.index('--page') + 1] if '--page' in argv else None
    sents = page_sentences(page)
    always = ['a line the plan marks "to confirm" is on the page: "%s"' % s for s in sents if UNCONFIRMED in s]
    always += ['a sentence QA marked CUT OR CHANGE is on the page (%s): "%s"' % (CUT[s], s) for s in sents if s in CUT]
    if not (os.path.exists(SRC_MD) and os.path.exists(SRC_PDF)):
        for p in always:
            print('FAIL  ' + p)
        print('make_security --check: %d sentences; no "to confirm" line: %s' % (len(sents), 'yes' if not always else 'no'))
        print('make_security note: the accounts lane\'s plan is not on this computer; only the "to confirm" rule was checked.')
        return 1 if always else 0
    problems, gaps, pages = against_plan(sents)
    when = datetime.fromtimestamp(os.path.getmtime(SRC_MD)).strftime('%d %b %Y %H:%M')
    now = {'plan': 'merchient-accounts/out/cleanup/security/security-plan.md', 'written': when,
           'sha256_md': sha(SRC_MD), 'sha256_pdf': sha(SRC_PDF)}
    if '--check' not in argv:
        for p in always + problems:
            print('FAIL  ' + p)
        if always or problems:
            print('make_security: the page does not hold against the plan of %s; nothing recorded' % when)
            return 1
        with open(RECORD, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(now, f, indent=1)
            f.write('\n')
        print('make_security: %d sentences, each the plan\'s own words (its text and its %d-page PDF); its %d "not yet" '
              'lines on the page; no "to confirm" line; recorded the plan of %s' % (len(sents), pages, gaps, when))
        return 0
    rec = json.load(open(RECORD, encoding='utf-8'))
    same = rec.get('sha256_md') == now['sha256_md'] and rec.get('sha256_pdf') == now['sha256_pdf']
    fails = always + (problems if same else [])
    for p in fails:
        print('FAIL  ' + p)
    print('make_security --check: %d sentences, each the plan\'s own words (its text and its %d-page PDF); its %d "not yet" '
          'lines checked against the page; no "to confirm" line; %s' % (
              len(sents), pages, gaps, 'all well' if not fails else '%d problem(s)' % len(fails)))
    if not same:
        print('make_security note: the accounts lane changed its security plan (%s) since the version this page was checked '
              'against (%s). %s To take it: python3 -I tools/make_security.py, then python3 tools/check.py and the evidence '
              'review.' % (when, rec.get('written'), ('Against the new one: ' + '; '.join(problems) + '.') if problems
                          else 'The page still holds against the new one.'))
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
