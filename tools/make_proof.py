#!/usr/bin/env python3
"""/proof/ ("How we check our own work"): its figures, read from the practice lane's own grade files (paste R2, 4 Dec 2026).

    python3 -I tools/make_proof.py            writes the block between <!-- proof --> and <!-- /proof --> on proof/index.html
    python3 -I tools/make_proof.py --check    changes nothing; for every figure on the page, reads the grade file it names
                                              and recomputes it, and fails on any difference (or if the block is stale)
    ... --check --page FILE                   the same on a copy of the page (to show that a changed figure fails)

Nothing on the page is typed: every figure is a sum over the packs of one set in one grade file
(~/code/merchient-practice/delivery/results/<run>/grade.json, read only). SOURCES says which packs of which run feed
which row; when the practice lane grades a newer run, point SOURCES at it and run this again. The bar (the thresholds) is
read from the grade files' own "bar" lines. If the locked full catch-up misses a category bar, the page says so in one
sentence, with the cause taken from the grade file's list of wrong lines (the largest groups of one payee filed one way).
The page carries its build date and the files it read, each with its sha256 and when it was written.
"""
import hashlib
import json
import os
import re
import sys
import time
from collections import Counter
from html import escape
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRACTICE = os.path.join(os.path.expanduser('~'), 'code', 'merchient-practice')
RESULTS = os.path.join(PRACTICE, 'delivery', 'results')
PAGE = os.path.join(ROOT, 'proof', 'index.html')
BLOCK = re.compile(r'(<!-- proof -->)(.*?)(<!-- /proof -->)', re.S)
# (job, set) -> [(run folder, pack id prefix)]: the latest graded runs on 4 Dec 2026
SOURCES = {
    ('three', 'practice'): [('k1_three_month', 'T'), ('k1_practice_r2', 'T')],
    ('three', 'locked'): [('k1_locked', 'T')],
    ('full', 'practice'): [('k1_practice_r2', 'C')],
    ('full', 'locked'): [('k1_locked', 'C')],
}
JOBS = {'three': 'The three-month test', 'full': 'The full catch-up'}
COLUMNS = (  # (figure, column heading)
    ('businesses', 'Made-up businesses'),
    ('am', 'Account-months tied, or the difference named'),
    ('cat', 'Lines in the right category'),
    ('dollars', 'Dollars in the right category'),
    ('found', 'Planted problems found'),
    ('asked', 'Questions asked instead of guesses'),
    ('false', 'Right lines changed wrongly'),
    ('minutes', 'Minutes from papers to a checked result'),
)


def grade(run):
    path = os.path.join(RESULTS, run, 'grade.json')
    with open(path, 'rb') as f:
        raw = f.read()
    return json.loads(raw), path, raw


def packs(job, set_):
    out = []
    for run, prefix in SOURCES[(job, set_)]:
        g, _p, _r = grade(run)
        out += [p for p in g['packs'] if p['id'].startswith(prefix) and p['set'] == set_]
    return out


def pct(a, b):
    return '%.2f%%' % (100.0 * a / b) if b else '-'


def figures(job, set_):
    ps = packs(job, set_)
    s = lambda k: sum(p[k] for p in ps)  # noqa: E731
    mins = sorted(p['wall_minutes'] for p in ps if p.get('wall_minutes') is not None)
    return {
        'businesses': '%d' % len(ps),
        'am': '%d of %d' % (s('am_ok'), s('am_total')),
        'cat': '%s (%d of %d)' % (pct(s('cat_right'), s('cat_total')), s('cat_right'), s('cat_total')),
        'dollars': pct(s('cat_right_dollars'), s('cat_total_dollars')),
        'found': '%d of %d' % (s('found'), s('planted')),
        'asked': '%d of %d asked; %d guessed' % (s('asked'), s('must_ask'), s('guessed')),
        'false': '%d of %d lines' % (s('false_fixes'), s('lines')),
        'minutes': ('%.1f to %.1f' % (mins[0], mins[-1]) if mins[0] != mins[-1] else '%.1f' % mins[0]) if mins else '-',
    }


def bars():
    """The thresholds, as the grade files word them, e.g. 'categories >= 98% by count'."""
    g, _p, _r = grade('k1_locked')
    return [label for label, _ok in g['summary']['bar']]


def threshold(label_part):
    for label in bars():
        if label_part in label:
            m = re.search(r'([\d.]+)%', label)
            return float(m.group(1)) if m else None
    return None


def miss_sentence():
    """One sentence when the locked full catch-up misses a category bar, with its cause from the wrong lines."""
    ps = packs('full', 'locked')
    right, total = sum(p['cat_right'] for p in ps), sum(p['cat_total'] for p in ps)
    rd, td = sum(p['cat_right_dollars'] for p in ps), sum(p['cat_total_dollars'] for p in ps)
    by_count, by_dollars = threshold('by count'), threshold('by dollars')
    if by_count is None or (100.0 * right / total >= by_count and 100.0 * rd / td >= by_dollars):
        return None
    groups = Counter()
    for p in ps:
        for w in p['cat_wrong']:
            m = re.search(r"\d{4}-\d\d-\d\d (.+?): ours (.+?), right (.+)$", w)
            if m:
                words_ = m.group(1).split()
                while words_ and re.fullmatch(r'INV|#?\d+', words_[-1]):
                    words_.pop()  # one payee, whatever invoice or payout number follows it
                groups[(p['kind'], ' '.join(words_), m.group(2), m.group(3).replace('/', ' or '))] += 1
    top = groups.most_common(2)
    causes = ['%d were %s lines of one made-up %s, filed as %s where its answer key says %s' % (
        n, payee, KINDS.get(kind, kind.replace('_', ' ') + ' business'), ours, right)
        for (kind, payee, ours, right), n in top]
    return ('The locked full catch-up missed our category bar (%s of lines against %g%%, %s of dollars against %g%%): '
            'of its %d lines in the wrong category, %s.' % (pct(right, total), by_count, pct(rd, td), by_dollars,
                                                            total - right, ', and '.join(causes)))


KINDS = {'medical': 'medical practice', 'dental': 'dental practice', 'property_manager': 'property manager',
         'agency': 'marketing agency', 'retail': 'shop', 'landscaper': 'landscaper', 'restaurant': 'restaurant',
         'salon': 'salon'}


def block(built):
    L = ['']
    L.append('    <div class="made-up">')
    L.append('      <p><strong>Every figure here comes from made-up businesses, built by our own generator.</strong> They are '
             'our practice papers, each with an answer key we wrote. A locked set is run once: its keys stay sealed until '
             'the run is graded, and the job is not changed after it. Not measured yet: a real firm\'s papers.</p>')
    L.append('    </div>')
    L.append('    <h2>What we measure</h2>')
    L.append('    <ul>')
    L.append('      <li><strong>Every account, every month:</strong> it ties to the bank statement to the cent, or the difference is named with its cause.</li>')
    L.append('      <li><strong>Categories:</strong> each line in the right category, counted by lines and by dollars.</li>')
    L.append('      <li><strong>Planted problems:</strong> the mistakes the generator hid in the papers, such as duplicates, transfers booked as income or payroll booked net, found or missed.</li>')
    L.append('      <li><strong>Questions instead of guesses:</strong> lines nobody could settle from the papers, asked or guessed.</li>')
    L.append('      <li><strong>Also:</strong> right lines we changed wrongly, and minutes from the papers to a checked result.</li>')
    L.append('    </ul>')
    L.append('    <p>Our bar, as the grader states it: %s.</p>' % '; '.join(escape(b) for b in bars()))
    for job in ('three', 'full'):
        L.append('    <h2>%s</h2>' % JOBS[job])
        L.append('    <div class="rb-wrap">')
        L.append('      <table class="rb proof">')
        L.append('        <thead><tr><th scope="col">Set</th>%s</tr></thead>' % ''.join(
            '<th scope="col">%s</th>' % h for _k, h in COLUMNS))
        L.append('        <tbody>')
        for set_ in ('practice', 'locked'):
            f = figures(job, set_)
            label = 'Practice' if set_ == 'practice' else 'Locked, run once'
            cells = ''.join('<td data-label="%s" data-figure="%s.%s.%s">%s</td>' % (h, job, set_, k, escape(f[k]))
                            for k, h in COLUMNS)
            L.append('          <tr><td data-label="Set">%s</td>%s</tr>' % (label, cells))
        L.append('        </tbody>')
        L.append('      </table>')
        L.append('    </div>')
        if job == 'full':
            s = miss_sentence()
            if s:
                L.append('    <p class="proof-miss">%s</p>' % escape(s))
    L.append('    <h2>What has not been measured yet</h2>')
    L.append('    <p>A real firm\'s papers. Every figure on this page comes from businesses our generator made up, with '
             'answer keys we wrote. Real statements may hold layouts, scans and mistakes these do not.</p>')
    L.append('    <h2>Where these figures come from</h2>')
    files = sorted({run for v in SOURCES.values() for run, _p in v})
    items = []
    for run in files:
        _g, path, raw = grade(run)
        when = time.strftime('%d %b %Y %H:%M', time.localtime(os.path.getmtime(path)))
        items.append('      <li><code>delivery/results/%s/grade.json</code>, written %s IST, sha256 %s</li>' % (
            run, when, hashlib.sha256(raw).hexdigest()[:16]))
    L.append('    <p class="proof-built">Built on %s IST by <code>tools/make_proof.py</code>, from the practice lane\'s own grade files, read as they were:</p>' % built)
    L.append('    <ul class="proof-files">')
    L += items
    L.append('    </ul>')
    L.append('    ')
    return '\n'.join(L)


class Cells(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.cells, self.key, self.buf = {}, None, []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'td' and a.get('data-figure'):
            self.key, self.buf = a['data-figure'], []

    def handle_endtag(self, tag):
        if tag == 'td' and self.key:
            self.cells[self.key] = ''.join(self.buf)
            self.key = None

    def handle_data(self, data):
        if self.key:
            self.buf.append(data)


def main(argv):
    global PAGE
    if '--page' in argv:  # a copy of the page to check instead (the tests use it)
        PAGE = argv[argv.index('--page') + 1]
    if not os.path.isdir(RESULTS):
        print('make_proof: skipped: the practice lane\'s results are not on this computer (%s)' % RESULTS)
        return 0 if '--check' in argv else 1
    with open(PAGE, encoding='utf-8') as f:
        page = f.read()
    m = BLOCK.search(page)
    if not m:
        sys.exit('make_proof: proof/index.html needs one <!-- proof --> ... <!-- /proof --> pair')
    if '--check' in argv:
        p = Cells()
        p.feed(page)
        problems = []
        for job, set_ in SOURCES:
            want = figures(job, set_)
            for k, _h in COLUMNS:
                key = '%s.%s.%s' % (job, set_, k)
                got = p.cells.get(key)
                if got != want[k]:
                    problems.append('%s: the page says %r, the grade files give %r' % (key, got, want[k]))
        built = re.search(r'Built on (.+?) IST by', m.group(2))
        if not built or BLOCK.sub(lambda x: x.group(1) + block(built.group(1)) + x.group(3), page) != page:
            problems.append('the page\'s block is not what the grade files give now: run python3 -I tools/make_proof.py')
        for pr in problems:
            print('FAIL  ' + pr)
        print('make_proof --check: %d figures read from the page and recomputed from the grade files; %s' % (
            len(p.cells), 'all equal' if not problems else '%d problem(s)' % len(problems)))
        return 1 if problems else 0
    built = time.strftime('%d %b %Y %H:%M')
    page = BLOCK.sub(lambda x: x.group(1) + block(built) + x.group(3), page)
    with open(PAGE, 'w', encoding='utf-8', newline='\n') as f:
        f.write(page)
    print('make_proof: wrote the figures of proof/index.html (built %s) from %d grade files' % (
        built, len({run for v in SOURCES.values() for run, _p in v})))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
