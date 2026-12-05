#!/usr/bin/env python3
"""Three more samples, one page each: a building contractor, an online seller, a dental office (paste R8, stage 2,
5 Dec 2026).

    python3 -I tools/make_kind_samples.py           copies each of the practice lane's one-page samples (PDF, byte for
                                                    byte) to samples/<kind>-sample.pdf and writes samples/<kind>/,
                                                    its article from that PDF's own words (tools/make_sample.py's reader)
    python3 -I tools/make_kind_samples.py --check   changes nothing. It fails if a page is not what its PDF gives, if a
                                                    person is named, or if a figure on it is not what the run's own facts
                                                    give: the sample's JSON beside the practice lane's PDF (read only),
                                                    used only while that PDF is still the site's copy. If the practice
                                                    lane rebuilt a sample, it says so in a note and checks the site's copy
                                                    alone. tools/samples_check.py also checks each page word for word.

Every figure checked against the JSON: the lines in the ledger; the lines categorized, the accounts and their dollars; the
lines moved between the client's own accounts; the lines held, their questions and dollars; the questions that only
confirm; each line of "What this business's statements held"; every row of "Where the lines went"; every question shown;
the account-months that tie and that are named; the files sent and the statement lines; the score against the answer
key; the minutes.
"""
import json
import os
import re
import shutil
import sys
from datetime import datetime
from html import escape, unescape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_sample  # noqa: E402  (blocks, article, named: the site's own reader of the practice lane's samples)
import samples_check  # noqa: E402
sys.path.insert(0, ROOT)
import build  # noqa: E402  (the footer and the next step, as build.py writes every page)

SRC = os.path.join(os.path.expanduser('~'), 'code', 'merchient-practice', 'delivery', 'samples')
KINDS = (('online-seller', 'online seller'), ('dental-office', 'dental office'))
# Held, not published, while QA's K12 gate (11:16) marks a sentence of it CUT OR CHANGE, the practice lane's words, which
# the site cannot reword. Put it back in KINDS (and build.py FOOTED, live_check, samples_check, the links) once QA passes it.
HELD = {'building-contractor': ('building contractor', 'QA cut "What the firm sent: 13 files: ..." (its gate of 11:16)')}
TEMPLATE = os.path.join(ROOT, 'samples', 'year-cleanup', 'index.html')


def paths(kind):
    return (os.path.join(SRC, '%s-sample.pdf' % kind), os.path.join(SRC, '%s-sample.json' % kind),
            os.path.join(ROOT, 'samples', '%s-sample.pdf' % kind), os.path.join(ROOT, 'samples', kind, 'index.html'))


def money(cents):
    return '{:,.2f}'.format(cents / 100.0)


def page(kind, words, art):
    """The whole page: the main sample page's head, header and footer, this kind's words, its article."""
    t = open(TEMPLATE, encoding='utf-8').read()
    head = t[:t.index('<body>')]
    head = re.sub(r'<title>[^<]*</title>', '<title>Catch-up: a three-month sample on a made-up %s · Merchient</title>'
                  % words, head)
    plus = re.search(r'\(plus ([^)]*)\)', art)  # R8 review: the papers beyond the statements, as the sample's heading names them
    extra = (', plus %s' % plus.group(1).replace('&#x27;', "'")) if plus else ''
    head = re.sub(r'<meta name="description" content="[^"]*">', lambda m: '<meta name="description" content="A one-page '
                  'sample on a made-up %s from our practice papers: the three-month test, from the bank and card statements '
                  'and the chart of accounts%s. It is not advice.">' % (words, escape(extra)), head)
    head = re.sub(r'<link rel="canonical" href="[^"]*">', '<link rel="canonical" href="https://merchient.com/samples/%s/">'
                  % kind, head)
    others = ' · '.join('<a href="../%s/">a%s %s</a>' % (k, 'n' if w[0] in 'aeiou' else '', w)
                        for k, w in KINDS if k != kind)
    foot = t[t.index('<footer class="site-footer">'):]
    return (head + '''<body>

<!-- Paste R8, stage 2 (5 Dec 2026): the practice lane's one-page sample on a made-up %(words)s, its PDF copied byte for
     byte by tools/make_kind_samples.py and the article below written by it from that PDF's own words. Every figure is
     checked against the run's own facts (the sample's JSON) and, word for word, by tools/samples_check.py. -->

<header class="site-header">
  <div class="wrap header-inner">
    <a class="brand" href="../../">Merchient</a>
  </div>
</header>

<main id="main" class="legal">
  <div class="wrap wide">
    <p class="kicker">Sample, on a made-up business</p>
    <h1>Catch-up: a three-month sample on a made-up %(words)s</h1>
    <div class="made-up">
      <p><strong>This business is made up.</strong> It comes from our practice papers: its name, people and every amount are invented, and we checked our work against its answer key. It is not advice.</p>
      <p>This page shows what the PDF shows. <a href="../%(kind)s-sample.pdf">Download the PDF</a> · <a href="../">Back</a> · <a href="../../cleanup/">Catch-up and cleanup for accounting firms</a></p>
    </div>

%(art)s
    <p><a href="../year-cleanup/">The two-page sample</a> · %(others)s · <a href="../../watch/">Watch one job, step by step</a></p>
  </div>
</main>

<!-- next --><!-- /next -->

''' % {'words': words, 'kind': kind, 'art': art, 'others': others}) + foot


def expected(j, text, art):
    """What the run's facts say the page must hold: [(what, phrase)], and the table rows."""
    t = j['three_month_test']
    cs, qs, am, g = t['categorized_summary'], t['question_split'], t['account_months'], t['grade']
    out = [
        ('ledger lines', '%d lines in a clean ledger' % t['ledger_lines']),
        ('categorized', '%d categorized to %d accounts of the firm\'s chart (%s)' % (cs['lines'], cs['accounts'],
                                                                                money(cs['dollars']))),
        ('transfers', '%d moved between the client\'s own accounts' % cs['transfer_lines']),
        ('held', '%d held for %d questions instead of a guess (%s)' % (qs['held_lines'], qs['held_questions'],
                                                                      money(cs['asked_dollars']))),
        ('ties', '%d account-months tie, %d show the difference and why' % (am['tie'], am['named'])),
        ('files', 'What the firm sent: %d files' % t['files_received']),
        ('statement lines', 'Before: %d bank and card lines' % t['statement_lines']),
        ('score', '%d of %d lines categorized right; %d of %d planted problems found; %d right lines changed wrongly; '
                  '%d of %d account-months right; %d guesses' % (g['cat_right'], g['cat_total'], g['found'],
                                                                 g['planted'], g['false_fixes'], g['am_ok'],
                                                                 g['am_total'], g['guessed'])),
        ('minutes', '%.1f minutes of machine work, %.1f more for a second, independent check; %.1f minutes from papers to '
                    'a checked result' % (t['worker_minutes'], t['checker_minutes'], t['wall_minutes'])),
    ]
    if qs['confirm_questions']:
        out.append(('confirm', '%d more question%s you to confirm what we did: %d lines' % (
            qs['confirm_questions'], ' asks' if qs['confirm_questions'] == 1 else 's ask', qs['confirm_lines'])))
    for h in j.get('statements_held_figures', []):
        if 'label' in h:
            out.append(('statements held', '%s: %d lines, %s' % (h['label'], h['lines'], money(h['cents']))))
        elif h.get('entry') == 'processor_fees':
            out.append(('fees added back', '%s, and booked them to %s' % (money(h['cents']), h['accounts'][0])))
        elif h.get('entry') == 'refunds_gross_up':
            out.append(('refunds moved', '%s, out of sales to %s' % (money(h['cents']), h['accounts'][0])))
        else:
            out.append(('an entry the page has no words for', repr(h)))
    shown = t['questions_shown'][:t['top_questions']]  # the PDF shows the first few and counts the rest
    for q in shown:
        out.append(('question', q))
    more = len(t['questions_shown']) - len(shown)
    if more:
        out.append(('more questions', '... and %d more, all in the full result' % more))
    rows = []
    for c in t['categorized']:
        rows.append((c['category'], str(c['lines']), money(c['money_in']) if c['money_in'] else '',
                     money(c['money_out']) if c['money_out'] else ''))
    return out, rows


def table_rows(art):
    """The records of the page's "Where the lines went" table (two records to a row, as the PDF draws them)."""
    out = []
    for tr in re.findall(r'<tr>(.*?)</tr>', art):
        cells = [unescape(c) for c in re.findall(r'<td[^>]*>(.*?)</td>', tr)]
        for i in range(0, len(cells) - 3, 4):
            rec = tuple(cells[i:i + 4])
            if rec[0] and rec[1].isdigit():
                out.append(rec)
    return out


def check_kind(kind, words):
    src_pdf, src_json, pdf, rel = paths(kind)
    problems, notes = [], []
    pages = make_sample.blocks(pdf)
    art = make_sample.article(pages)
    if open(rel, encoding='utf-8').read() != build.built(os.path.relpath(rel, ROOT), page(kind, words, art)):
        problems.append('the page is not what its PDF gives: run python3 -I tools/make_kind_samples.py')
    people = make_sample.named(pages)
    if people:
        problems.append('a person is named: %r' % people)
    n = 0
    if not (os.path.exists(src_pdf) and os.path.exists(src_json)):
        notes.append('the practice lane\'s %s sample is not on this computer; its figures were not compared' % words)
    elif open(src_pdf, 'rb').read() != open(pdf, 'rb').read():
        when = datetime.fromtimestamp(os.path.getmtime(src_pdf)).strftime('%d %b %Y %H:%M')
        notes.append('the practice lane rebuilt its %s sample (%s); the site\'s copy was checked alone. To take it: '
                     'python3 -I tools/make_kind_samples.py, then the checks and the review' % (words, when))
    else:
        text = ' '.join(' '.join(p) for p in samples_check.pdf_pages(pdf))
        text = ' '.join(text.split())
        phrases, rows = expected(json.load(open(src_json, encoding='utf-8')), text, art)
        for what, phrase in phrases:
            n += 1
            if ' '.join(phrase.split()) not in text:
                problems.append('%s: the run says "%s", which the page does not' % (what, phrase))
        labels = {r[0] for r in rows}
        have = sorted((next((c for c in labels if r[0] == c or r[0].startswith(c + ' (')), r[0]),) + r[1:]
                      for r in table_rows(art))  # the PDF writes "Ask the firm (asked below)"
        if have != sorted(rows):
            problems.append('the table of where the lines went is not the run\'s: only on the page %r; only in the run %r'
                            % (sorted(set(have) - set(rows))[:3], sorted(set(rows) - set(have))[:3]))
        n += len(rows)
    return problems, notes, n, sum(len(p) for p in pages)


def main(argv):
    if '--check' in argv:
        bad, notes = 0, []
        for kind, words in KINDS:
            problems, kn, n, blocks = check_kind(kind, words)
            for p in problems:
                print('FAIL  %s: %s' % (kind, p))
            print('make_kind_samples --check: samples/%s/ is its PDF word for word (%d blocks); %d figures and lines '
                  'equal the run\'s facts; %s' % (kind, blocks, n, 'all well' if not problems else '%d problem(s)'
                                                  % len(problems)))
            bad += bool(problems)
            notes += kn
        for n in notes:
            print('make_kind_samples note: ' + n)
        return 1 if bad else 0
    for kind, words in KINDS:
        src_pdf, src_json, pdf, rel = paths(kind)
        if not os.path.exists(src_pdf):
            sys.exit('make_kind_samples: %s is not on this computer' % src_pdf)
        pages = make_sample.blocks(src_pdf)
        if make_sample.named(pages):
            sys.exit('make_kind_samples: the %s sample names a person, not copied' % words)
        shutil.copyfile(src_pdf, pdf)
        os.makedirs(os.path.dirname(rel), exist_ok=True)
        with open(rel, 'w', encoding='utf-8', newline='\n') as f:
            f.write(build.built(os.path.relpath(rel, ROOT), page(kind, words, make_sample.article(make_sample.blocks(pdf)))))
        print('make_kind_samples: copied the %s sample and wrote samples/%s/' % (words, kind))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
