#!/usr/bin/env python3
"""/watch/ plays itself: the 45-second proof (paste R7, stage 1, 5 Dec 2026).

    python3 -I tools/make_play.py           writes the play section of watch/index.html (between <!-- play --> and
                                            <!-- /play -->) and its six timings in styles.css (between /* play */ and
                                            /* /play */), every figure read from page 2 of the site's sample PDF
    python3 -I tools/make_play.py --check   changes nothing; reads only this folder. It fails if a figure on the page is
                                            not what the PDF gives, if the section or the timings are not what this
                                            script writes, or if a caption holds a number that is not one of the figures

Six steps in 45 seconds, once, no sound: CSS plays them (styles.css); watch/play.js, the site's own file, adds a "Play
again" button and, for ?frame=1, shows the steps alone in a 16 by 9 frame for recording. With no script the steps
still play once; with reduced motion they show as a list.

The captions are the content lane's file (CAPTIONS_FILE, its R7 stage 4, word for word, taken in R8; a note says when it
changes); before it came, the offer kit's table (~/code/merchient-emailkit/out/offer-kit-2026-12-05.md,
section 6), word for word, with each figure filled from page 2 of samples/year-cleanup-sample.pdf.
"""
import glob
import os
import re
import sys
from html import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import samples_check  # noqa: E402  (the site's PDF reader)

PDF = os.path.join(ROOT, 'samples', 'year-cleanup-sample.pdf')
PAGE = os.path.join(ROOT, 'watch', 'index.html')
CSS = os.path.join(ROOT, 'styles.css')
HOME = os.path.join(ROOT, 'index.html')
BLOCK = re.compile(r'(<!-- play -->)(.*?)(<!-- /play -->)', re.S)
CSS_BLOCK = re.compile(r'(/\* play \*/)(.*?)(/\* /play \*/)', re.S)
CAPTIONS_FILE = os.path.join(os.path.expanduser('~'), 'code', 'merchient-content', 'copy', 'cleanup', '2026-12-04', 'r7',
                             'watch-captions.json')
# R8: the content lane's captions (its R7 stage 4, 10:23), taken word for word: each step's template, its figures
# filled from the site's own PDF. CAPTIONS_SHA is the file taken; a newer one is a note.
CAPTIONS_SHA = '48ece42c5035b30400b32c013633b8ab9fc5e1446d1a1eb1d5a3a412c3f602ad'
# Each figure: a pattern on page 2's text (spaces collapsed) whose group is the number, and how it is written.
FIGURES = {
    'months': (r'The full catch-up: (\d+) months behind', 'plain'),
    'files': (r'What the firm sent: (\d+) files', 'plain'),
    'lines': (r'Before: (\d+) bank and card lines', 'comma'),
    'notin': (r"(\d+) of them not in the client's books at all", 'comma'),
    'tie': (r'(\d+) account-months tie', 'plain'),
    # R10: the rebuilt sample (practice lane, 6 Dec 00:05) says "2 cannot be tied: no balance printed" (QA's K12 gate)
    'named': (r'(\d+) cannot be tied: no balance printed', 'plain'),
    'dup': (r'duplicate entries in the books removed: (\d+)', 'plain'),
    'stax': (r'sales tax payments booked as expense: (\d+)', 'plain'),
    'draw': (r'owner draws booked as expense: (\d+)', 'plain'),
    'xfer': (r'transfers that were booked as income: (\d+)', 'plain'),
    'held': (r'(\d+) held for \d+ questions', 'plain'),
    'checks': (None, 'word'),  # the checks one question names (Checks 1063 (...), ... cleared ... with no payee)
    'hours': (r'Our promise is (\d+) hours', 'plain'),
}
# The offer's own terms, said on the home page, not figures of the sample
OFFER = {'test_months': ('Test us at no charge on (\\d+) months of one client', 'plain')}
# The kit's table, section 6: (from second, to second, caption with its figures as {name}). R7's evidence review
# changed three: step 4 says whose books had the errors, step 5 quotes the sample's question exactly, step 6 keeps
# the 48 hours' condition. The kit needs the same changes (reports/2026-12-05-R7.md).
KIT = [
    (0, 6, 'A client {months} months behind. A made-up business, a real run.'),
    (6, 14, 'What came in: {files} files. {lines} bank and card lines, {notin} of them not in the books at all.'),
    (14, 24, 'The grid of months. {tie} account-months tie to the bank statement to the cent. {named} show the '
             'difference and why.'),
    (24, 32, 'What we fixed: {dup} duplicates removed. The client\'s books had {stax} sales tax payments and {draw} '
             'owner draws as expenses, and {xfer} transfers as income: all put right.'),
    (32, 39, 'What we ask instead of guessing: {held} lines wait for the firm\'s answer. {checks} checks cleared with no '
             'payee: "Who was each paid to and what for?"'),
    (39, 45, 'Back in {hours} hours (the clock stops while we wait on you). You review and bill it. Test us on '
             '{test_months} months of one client, at no charge. merchient.com'),
]
WORDS = ['Zero', 'One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight', 'Nine', 'Ten', 'Eleven', 'Twelve']


def page2():
    pages = samples_check.pdf_pages(PDF)
    return ' '.join(' '.join(pages[1]).split())


def figures():
    """Every figure, as the page writes it, read from page 2 of the site's sample PDF (and the offer's terms)."""
    t = page2()
    out = {}
    for name, (pattern, how) in FIGURES.items():
        if name == 'checks':
            m = re.search(r'Checks (.*?) cleared operating checking \d+ with no payee', t)
            if not m:
                sys.exit('make_play: page 2 names no checks cleared with no payee')
            n = len(re.findall(r'\b\d{3,5} \(', m.group(1)))
        else:
            m = re.search(pattern, t)
            if not m:
                sys.exit('make_play: page 2 of the sample PDF has no %r' % pattern)
            n = int(m.group(1))
        out[name] = WORDS[n] if how == 'word' else ('{:,}'.format(n) if how == 'comma' else str(n))
    home = ' '.join(re.sub(r'<[^>]+>', ' ', open(HOME, encoding='utf-8').read()).split())
    for name, (pattern, _how) in OFFER.items():
        m = re.search(pattern, home)
        if not m:
            sys.exit('make_play: the home page does not say %r' % pattern)
        out[name] = m.group(1)
    return out


# The content lane's file, as taken (CAPTIONS_SHA): (from, to, template, the file's own filled caption)
CONTENT = [
    (0, 6, 'A made-up business, {months} months behind, with its own messy books. A real run.', 'A made-up business, 12 months behind, with its own messy books. A real run.'),
    (6, 14, "{files} files in. {lines} bank and card lines, {notin} not in the client's books.", "42 files in. 4,025 bank and card lines, 2,347 not in the client's books."),
    # R10: step 3 is the content lane's caption 3 (copy/cleanup/2026-12-04/r9/site-asks.json, 06 Dec 00:13, sha256
    # 6bc993f2...9e63), word for word; QA's table of 06 Dec 00:36 judges it "true and shown" (caption3-carried)
    (14, 24, 'Statements: {tie} account-months tie; {named} card months had no closing balance printed and carry to the next, which ties.', 'Statements: 34 account-months tie; 2 card months had no closing balance printed and carry to the next, which ties.'),
    (24, 32, "What we fixed in the client's books: {dup} duplicates, {stax} sales tax payments expensed.", "What we fixed in the client's books: 6 duplicates, 4 sales tax payments expensed."),
    (32, 39, "{held} lines wait for the firm's answer instead of a guess.", "9 lines wait for the firm's answer instead of a guess."),
    (39, 45, 'A made-up business. Our promise: {hours} hours, not counting time we wait on you.', 'A made-up business. Our promise: 48 hours, not counting time we wait on you.'),
]


# Where QA cut a caption, the sentence QA passes instead. R8 put the sample's page 2 sentence on step 3; QA's K12 gate of
# 6 Dec 00:37 cut that too ("2 show the difference": the 2 are card months with no balance printed). R10 takes the
# content lane's caption 3 into CONTENT, so nothing is overridden now.
OVERRIDE = {}


def captions():
    """The content lane's captions (R8), each filled from the site's PDF, but where QA cut one (OVERRIDE)."""
    figs = figures()
    return [(a, b, OVERRIDE.get(i, text).format(**figs)) for i, (a, b, text, _filled) in enumerate(CONTENT, 1)], figs


def content_note():
    import hashlib
    if not os.path.exists(CAPTIONS_FILE):
        return None
    if hashlib.sha256(open(CAPTIONS_FILE, 'rb').read()).hexdigest() == CAPTIONS_SHA:
        return None
    return ('make_play note: the content lane changed its captions (%s); take them into CONTENT, word for word, then '
            'python3 -I tools/make_play.py and the evidence review.' % CAPTIONS_FILE.replace(os.path.expanduser('~'), '~'))


def numbers_ok(steps, figs):
    """Every number in a caption is one of the figures (or a time); a caption with any other number fails."""
    allowed = {v.replace(',', '') for v in figs.values()} | {w.lower() for w in WORDS if w in figs.values()}
    bad = []
    for _a, _b, text in steps:
        for n in re.findall(r'\d[\d,]*', text):
            if n.replace(',', '') not in allowed:
                bad.append('%s (in "%s")' % (n, text))
    return bad


def block(steps):
    L = ['', '    <section class="play" aria-labelledby="play-title">',
         '      <h2 id="play-title">In 45 seconds: the full catch-up</h2>',
         '      <p class="play-note">Page 2 of our two-page sample: a different made-up business from the three-month '
         'test walked through below. It plays once, with no sound.</p>',
         '      <div class="play-stage" role="group" aria-label="The full catch-up in six steps">',
         '        <div class="play-bar"></div>']
    for i, (_a, _b, text) in enumerate(steps, 1):
        L.append('        <div class="play-step s%d"><p class="play-count">%d of %d</p><p class="play-caption">%s</p></div>'
                 % (i, i, len(steps), escape(text, quote=False)))
    L += ['      </div>', '    </section>', '    ']
    return '\n'.join(L)


def css(steps):
    total = steps[-1][1]
    L = ['', '/* written by tools/make_play.py (R7): the six steps of /watch/\'s play, %d seconds, once */' % total]
    for i, (a, b, _t) in enumerate(steps, 1):
        last = i == len(steps)
        L.append('.play-step.s%d { animation: %s %ds linear %ds 1 both; }' % (i, 'play-last' if last else 'play-step', b - a, a))
    L.append('.play-bar { animation: play-bar %ds linear 0s 1 both; }' % total)
    L.append('')
    return '\n'.join(L)


def main(argv):
    steps, figs = captions()
    want_block, want_css = block(steps), css(steps)
    page, style = open(PAGE, encoding='utf-8').read(), open(CSS, encoding='utf-8').read()
    m, c = BLOCK.search(page), CSS_BLOCK.search(style)
    if not m or not c:
        sys.exit('make_play: watch/index.html needs <!-- play --> ... <!-- /play --> and styles.css /* play */ ... /* /play */')
    problems = ['a caption holds a number that is not a figure of the sample: ' + b for b in numbers_ok(steps, figs)]
    if steps[-1][1] != 45 or len(steps) != 6:
        problems.append('the play is %d steps in %d seconds, not 6 in 45' % (len(steps), steps[-1][1]))
    if '--check' in argv:
        if m.group(2) != want_block:
            problems.append('the play section is not what page 2 of the sample gives now: run python3 -I tools/make_play.py')
        if c.group(2) != want_css:
            problems.append('the play\'s timings in styles.css are not the captions\': run python3 -I tools/make_play.py')
        for p in problems:
            print('FAIL  ' + p)
        for i, ((a, b, text), (_a, _b, _t, filled)) in enumerate(zip(steps, CONTENT), 1):
            if text != filled and i not in OVERRIDE:
                print('make_play note: a caption filled from the site\'s PDF differs from the content lane\'s own: %r '
                      'against %r (the sample changed since 10:23?)' % (text, filled))
        print('make_play --check: 6 steps in 45 seconds; %d figures read from page 2 of the sample PDF (%s); captions: '
              '%s; %s' % (len(figs), ', '.join('%s %s' % (k, v) for k, v in figs.items()),
                          'the content lane\'s, word for word', 'all equal' if not problems else '%d problem(s)' % len(problems)))
        note = content_note()
        if note:
            print(note)
        return 1 if problems else 0
    if problems:
        for p in problems:
            print('FAIL  ' + p)
        return 1
    page = page[:m.start(2)] + want_block + page[m.end(2):]
    style = style[:c.start(2)] + want_css + style[c.end(2):]
    with open(PAGE, 'w', encoding='utf-8', newline='\n') as f:
        f.write(page)
    with open(CSS, 'w', encoding='utf-8', newline='\n') as f:
        f.write(style)
    print('make_play: wrote the play section of watch/index.html and its timings in styles.css (%d figures from page 2)'
          % len(figs))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
