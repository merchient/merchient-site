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

The captions are the content lane's file when it exists (CAPTIONS_FILE, its R7 stage 4, word for word; a note says when
it has appeared or changed), until then the offer kit's table (~/code/merchient-emailkit/out/offer-kit-2026-12-05.md,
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
CAPTIONS_FILE = os.path.join(os.path.expanduser('~'), 'code', 'merchient-content', 'copy', 'cleanup', '*', 'r7',
                             '*caption*')
# Each figure: a pattern on page 2's text (spaces collapsed) whose group is the number, and how it is written.
FIGURES = {
    'months': (r'The full catch-up: (\d+) months behind', 'plain'),
    'files': (r'What the firm sent: (\d+) files', 'plain'),
    'lines': (r'Before: (\d+) bank and card lines', 'comma'),
    'notin': (r"(\d+) of them not in the client's books at all", 'comma'),
    'tie': (r'(\d+) account-months tie', 'plain'),
    'named': (r'(\d+) show the difference and why', 'plain'),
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


def content_captions():
    """The content lane's six captions, when its file exists: [(from, to, caption)] or None."""
    found = sorted(glob.glob(CAPTIONS_FILE))
    return found[-1] if found else None


def captions():
    figs = figures()
    return [(a, b, text.format(**figs)) for a, b, text in KIT], figs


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
        print('make_play --check: 6 steps in 45 seconds; %d figures read from page 2 of the sample PDF (%s); captions: '
              '%s; %s' % (len(figs), ', '.join('%s %s' % (k, v) for k, v in figs.items()),
                          'the offer kit\'s table, section 6', 'all equal' if not problems else '%d problem(s)' % len(problems)))
        found = content_captions()
        if found:
            print('make_play note: the content lane\'s captions are in (%s); take them into CAPTIONS (word for word), then '
                  'python3 -I tools/make_play.py and the evidence review.' % found.replace(os.path.expanduser('~'), '~'))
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
