#!/usr/bin/env python3
"""/watch/ ("Watch one job, step by step"): the three-month test on the made-up business of our sample, written from
that run's own files (paste R3b, 4 Dec 2026).

    python3 -I tools/make_job_walk.py            writes the block between <!-- walk --> and <!-- /walk --> on watch/index.html
    python3 -I tools/make_job_walk.py --check    changes nothing; recomputes every figure from the run's files and fails
                                                 on any difference; checks that the run is the sample's (its headline
                                                 figures and every question are in samples/year-cleanup-sample.pdf);
                                                 fails if the owner's name is anywhere on the page

The run is page 1 of the sample: ~/code/merchient-practice/delivery/results/r3_cause_confirm/H02 (read only; R4): the files
that arrived (report.json), the ledger (ledger.csv), the ties (reconciliation.json, in cents), the questions
(questions.json), the adjusting entries, the 1099 list, the checker's result and the minutes. Nothing is typed but
words: the ten example lines are named by their line ids (LINES), and every field of them is read from the ledger.
If the run's folder is not on this computer, --check says so and passes: the page is a copy of what it read.
"""
import csv
import json
import os
import re
import sys
from html import escape
from html.parser import HTMLParser

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import samples_check  # noqa: E402  (the site's PDF reader)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUN = os.path.join(os.path.expanduser('~'), 'code', 'merchient-practice', 'delivery', 'results', 'r3_cause_confirm', 'H02')
PAGE = os.path.join(ROOT, 'watch', 'index.html')
SAMPLE_PDF = os.path.join(ROOT, 'samples', 'year-cleanup-sample.pdf')
BLOCK = re.compile(r'(<!-- walk -->)(.*?)(<!-- /walk -->)', re.S)
# Ten lines that show the kinds of evidence the job uses: the client's note, a vendor's trade, check images, a transfer
# paired on both sides, the payroll service the note names, a tax authority's name on the line. None names a person.
LINES = ('L00001', 'L00002', 'L00003', 'L00004', 'L00008', 'L00012', 'L00034', 'L00110', 'L00195', 'L00211')
MONTHS = ('Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec')
KINDS = {'statement': 'a bank or card statement', 'statement (2 accounts in one file)': 'a bank statement, two accounts in one file',
         'statement (first pages; the rest in Card_February_part_2.pdf)': 'a card statement, first pages',
         'statement (later pages of a statement in two files)': 'a card statement, later pages',
         'processor statement': "the card processor's monthly statement", 'chart of accounts': "the firm's chart of accounts",
         'client note': 'a short note', 'payroll register': 'the payroll register'}
ENTRIES = {'processor_fees': "card sales grossed up by the processor's fees",
           'sales_tax_reclass': 'sales tax moved out of sales, to sales tax payable',
           'payroll_gross_up': "payroll grossed up to gross wages: the employees' own taxes withheld, moved from payroll taxes to wages"}


def money(cents_or_dollars, cents=False):
    v = cents_or_dollars / 100.0 if cents else float(cents_or_dollars)
    return ('-' if v < 0 else '') + '{:,.2f}'.format(abs(v))


def month_name(m):
    return MONTHS[int(m[5:7]) - 1] + ' ' + m[:4]


def load():
    j = lambda n: json.load(open(os.path.join(RUN, n), encoding='utf-8'))  # noqa: E731
    d = {'report': j('report.json'), 'recon': j('reconciliation.json'), 'questions': j('questions.json'),
         'run_result': j('run_result.json'), 'rules': j('rules.json'),
         'ledger': list(csv.DictReader(open(os.path.join(RUN, 'ledger.csv'), encoding='utf-8'))),
         'entries': list(csv.DictReader(open(os.path.join(RUN, 'adjusting_entries.csv'), encoding='utf-8'))),
         'v1099': list(csv.DictReader(open(os.path.join(RUN, 'vendors_1099.csv'), encoding='utf-8'))),
         'result': open(os.path.join(RUN, 'RESULT.txt'), encoding='utf-8').read()}
    return d


def fig(key, value):
    return '<span data-figure="%s">%s</span>' % (key, escape(str(value)))


def block(d):
    rep, ledger, recon = d['report'], d['ledger'], d['recon']
    accounts = rep['accounts']
    months = sorted({r['month'] for r in recon})
    asked = [x for x in ledger if x['category'] == 'Ask the firm']
    ties = sum(1 for r in recon if r['status'] == 'ties')
    by_id = {x['line_id']: x for x in ledger}
    L = ['']
    L.append('    <ol class="walk-steps">')
    for n, (anchor, title) in enumerate(STEPS, 1):
        L.append('      <li><a href="#%s">%s</a></li>' % (anchor, title))
    L.append('    </ol>')

    # 1. The papers that arrived
    L.append('    <h2 id="papers">Step 1 of 6: the papers that arrived</h2>')
    L.append('    <p>%s files, for %s accounts, %s months behind. No books.</p>' % (
        fig('files', rep['files_received']), fig('accounts', len(accounts)), fig('months', rep['months_behind'])))
    L.append("    <p>The test needs only the bank and card statements and your chart of accounts. This client also had the card "
             "processor's monthly statements, the payroll register and a short note: the processor's statements turn net "
             "deposits into gross sales and fees; the payroll register turns net pay into gross wages.</p>")
    L.append('    <div class="rb-wrap">')
    L.append('      <table class="rb walk">')
    L.append('        <thead><tr><th scope="col">File, as our intake saved it</th><th scope="col">What it is</th></tr></thead>')
    L.append('        <tbody>')
    covers = {}
    for r in recon:
        covers.setdefault(r['file'], set()).add(r['account'])
    duplicate = any('DUPLICATE' in str(v) for acc in (rep.get('coverage') or {}).values() for v in acc.values())
    for name, kind in sorted(rep['files'].items(), key=lambda kv: kv[0].lower()):
        what = KINDS.get(kind, kind)
        if name in covers:
            what += ': ' + ', '.join(sorted(covers[name]))
        elif kind == 'statement' and duplicate:
            what = 'a second copy of a statement, counted once'
        L.append('          <tr><td data-label="File"><code>%s</code></td><td data-label="What it is">%s</td></tr>' % (
            escape(name), escape(what)))
    L.append('        </tbody>')
    L.append('      </table>')
    L.append('    </div>')

    # 2. The grid
    L.append('    <h2 id="grid">Step 2 of 6: the grid, account by month</h2>')
    L.append('    <p>Each square is one account for one month: the lines its statement holds. Every line becomes one line of '
             'the ledger: %s lines in all.</p>' % fig('lines', len(ledger)))
    L.append('    <div class="rb-wrap">')
    L.append('      <table class="rb ties">')
    L.append('        <thead><tr><th scope="col">Account</th>%s</tr></thead>' % ''.join(
        '<th scope="col">%s</th>' % month_name(m) for m in months))
    L.append('        <tbody>')
    for a in accounts:
        cells = ''
        for m in months:
            r = next(r for r in recon if r['account'] == a and r['month'] == m)
            cells += '<td data-label="%s">%s lines</td>' % (month_name(m), fig('grid.%s.%s' % (a, m), r['ledger_lines']))
        L.append('          <tr><td data-label="Account">%s</td>%s</tr>' % (escape(a), cells))
    L.append('        </tbody>')
    L.append('      </table>')
    L.append('    </div>')

    # 3. Ten lines
    L.append('    <h2 id="lines">Step 3 of 6: ten lines, each with its category and why</h2>')
    L.append('    <p>Ten of the %s lines, chosen to show the kinds of evidence the job uses: the client\'s note, a vendor\'s '
             'trade, check images, a transfer paired on both sides, the payroll service the note names, and a tax '
             'authority\'s name on the line. For every line, the ledger keeps the reason and the statement line it came '
             'from.</p>' % fig('lines2', len(ledger)))
    L.append('    <div class="rb-wrap">')
    L.append('      <table class="rb walk">')
    L.append('        <thead><tr><th scope="col">Date</th><th scope="col">The statement says</th><th scope="col">Amount</th>'
             '<th scope="col">Category</th><th scope="col">Why</th><th scope="col">From</th></tr></thead>')
    L.append('        <tbody>')
    for lid in LINES:
        x = by_id[lid]
        why = re.sub(r'^rule g\d+:\s*', '', x['reason'])
        L.append('          <tr><td data-label="Date">%s</td><td data-label="The statement says">%s<br><small>%s</small></td>'
                 '<td data-label="Amount">%s</td><td data-label="Category">%s</td><td data-label="Why">%s</td>'
                 '<td data-label="From"><code>%s</code>, line %s</td></tr>' % (
                     escape(x['date']), escape(x['description']), escape(x['account']),
                     fig('line.%s.amount' % lid, money(x['amount'])), escape(x['category']), escape(why),
                     escape(x['source_file']), escape(x['source_row'])))
    L.append('        </tbody>')
    L.append('      </table>')
    L.append('    </div>')

    # 4. Questions
    L.append('    <h2 id="questions">Step 4 of 6: questions instead of guesses</h2>')
    asked_ids = {x['line_id'] for x in asked}
    open_q = [i for i, q in enumerate(d['questions'], 1) if set(q['lines']) <= asked_ids]
    confirm = [(i, q) for i, q in enumerate(d['questions'], 1) if not set(q['lines']) & asked_ids]
    said = ''.join(' Question %d asks you to confirm %s lines the job booked to %s.' % (
        i, fig('q.%d.confirm' % i, len(q['lines'])), escape(by_id[q['lines'][0]]['category'])) for i, q in confirm)
    L.append('    <p>Where the papers could not settle a line, the job asked instead of guessing: %s lines wait in "Ask the '
             'firm" for your answer (question%s %s).%s The largest dollars first:</p>' % (
                 fig('asked', len(asked)), '' if len(open_q) == 1 else 's',
                 ', '.join(str(i) for i in open_q[:-1]) + (' and ' if len(open_q) > 1 else '') + str(open_q[-1]), said))
    L.append('    <ol>')
    for i, q in enumerate(d['questions'], 1):
        L.append('      <li>%s <small>(%s %s, %s)</small></li>' % (
            escape(q['question']), fig('q.%d.lines' % i, len(q['lines'])), 'line' if len(q['lines']) == 1 else 'lines',
            fig('q.%d.dollars' % i, money(q['dollars'], cents=True))))
    L.append('    </ol>')

    # 5. The ties
    L.append('    <h2 id="ties">Step 5 of 6: the ties to the bank</h2>')
    L.append('    <p>For each account and month: the opening balance, plus deposits, less withdrawals, against the '
             "statement's own closing balance. %s of %s account-months tie to the cent.</p>" % (
                 fig('ties', ties), fig('am', len(recon))))
    L.append('    <div class="rb-wrap">')
    L.append('      <table class="rb walk">')
    L.append('        <thead><tr><th scope="col">Account and month</th><th scope="col">Opening</th><th scope="col">Deposits</th>'
             '<th scope="col">Withdrawals</th><th scope="col">Our closing</th><th scope="col">Statement closing</th>'
             '<th scope="col">Difference</th></tr></thead>')
    L.append('        <tbody>')
    for a in accounts:
        for m in months:
            r = next(r for r in recon if r['account'] == a and r['month'] == m)
            ours = r['opening'] + r['deposits'] - r['withdrawals']
            k = 'tie.%s.%s' % (a, m)
            L.append('          <tr><td data-label="Account and month">%s, %s</td><td data-label="Opening">%s</td>'
                     '<td data-label="Deposits">%s</td><td data-label="Withdrawals">%s</td><td data-label="Our closing">%s</td>'
                     '<td data-label="Statement closing">%s</td><td data-label="Difference">%s</td></tr>' % (
                         escape(a), month_name(m), fig(k + '.open', money(r['opening'], True)),
                         fig(k + '.in', money(r['deposits'], True)), fig(k + '.out', money(r['withdrawals'], True)),
                         fig(k + '.ours', money(ours, True)), fig(k + '.stmt', money(r['statement_closing'], True)),
                         fig(k + '.diff', money(ours - r['statement_closing'], True))))
    L.append('        </tbody>')
    L.append('      </table>')
    L.append('    </div>')

    # 6. What comes back
    rr = d['run_result']
    L.append('    <h2 id="back">Step 6 of 6: what comes back</h2>')
    L.append('    <ul>')
    L.append('      <li>The ledger: %s lines, one per statement line, each with its category, the reason and the statement '
             'line it came from.</li>' % fig('lines3', len(ledger)))
    L.append('      <li>The questions: %s, the largest dollars first.</li>' % fig('qn', len(d['questions'])))
    L.append('      <li>The ties: %s account-months, each against its statement.</li>' % fig('am2', len(recon)))
    kinds = []
    for e in d['entries']:
        if e['type'] not in kinds:
            kinds.append(e['type'])
    L.append('      <li>%s adjusting entries: %s.</li>' % (fig('entries', len(d['entries'])), '; '.join(
        '%s (%s)' % (escape(ENTRIES.get(k, k.replace('_', ' '))), fig('entries.%s' % k, sum(1 for e in d['entries'] if e['type'] == k)))
        for k in kinds)))
    L.append('      <li>A trial balance, and a list of %s vendors who may need a 1099.</li>' % fig('v1099', len(d['v1099'])))
    L.append('    </ul>')
    checked = 'checked by a fresh checker: pass' in d['result']
    L.append('    <p>%s minutes from papers to a checked result%s. Akhil reads every result before it goes back.</p>' % (
        fig('minutes', '%.1f' % rr['wall_minutes']), ': a second, independent checker passed it' if checked else ''))
    L.append('    ')
    return '\n'.join(L)


STEPS = (('papers', 'The papers that arrived'), ('grid', 'The grid, account by month'),
         ('lines', 'Ten lines, each with its category and why'), ('questions', 'Questions instead of guesses'),
         ('ties', 'The ties to the bank'), ('back', 'What comes back'))


class Figures(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.figs, self.key, self.buf = {}, None, []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get('data-figure'):
            self.key, self.buf = a['data-figure'], []

    def handle_endtag(self, tag):
        if self.key and tag == 'span':
            self.figs[self.key] = ''.join(self.buf)
            self.key = None

    def handle_data(self, data):
        if self.key:
            self.buf.append(data)


def figures(html):
    p = Figures()
    p.feed(html)
    return p.figs


def owner_words(d):
    owner = d['rules'].get('owner') or ''
    return [w for w in re.findall(r'[A-Za-z]{3,}', owner)]


def held_counts(d):
    """(lines held in Ask the firm, questions that hold any of them, questions that only confirm what the job booked)."""
    held = {x['line_id'] for x in d['ledger'] if x['category'] == 'Ask the firm'}
    holding = sum(1 for q in d['questions'] if set(q['lines']) & held)
    return len(held), holding, len(d['questions']) - holding


def main(argv):
    page = open(PAGE, encoding='utf-8').read()
    m = BLOCK.search(page)
    if not m:
        sys.exit('make_job_walk: watch/index.html needs one <!-- walk --> ... <!-- /walk --> pair')
    if not os.path.isdir(RUN):
        print('make_job_walk note: the run is not on this computer (%s); the page stands as written' % RUN)
        return 0 if '--check' in argv else 1
    d = load()
    want = block(d)
    problems = []
    words = owner_words(d)
    if '--check' in argv:
        got, exp = figures(m.group(2)), figures(want)
        for k in sorted(set(got) | set(exp)):
            if got.get(k) != exp.get(k):
                problems.append('%s: the page says %r, the run\'s files give %r' % (k, got.get(k), exp.get(k)))
        if m.group(2) != want and not problems:
            problems.append('the block is not what the run\'s files give now (words): run python3 -I tools/make_job_walk.py')
    else:
        page = page[:m.start(2)] + want + page[m.end(2):]
    text = page.lower()
    for w in words:
        if re.search(r'\b%s\b' % re.escape(w.lower()), text):
            problems.append('the page holds the owner\'s name (%s)' % w)
    pdf = ' '.join(samples_check.pdf_text_plain(SAMPLE_PDF)[0])
    sample = [('%d files' % d['report']['files_received']), ('%d lines in a clean ledger' % len(d['ledger'])),
              ('%d account-months tie' % sum(1 for r in d['recon'] if r['status'] == 'ties')),
              # R7: the corrected sample counts only the questions that hold lines, and names the ones that confirm
              ('%d held for %d questions' % held_counts(d)[:2]),
              ('%d more question%s you to confirm what we did' % (held_counts(d)[2], ' asks' if held_counts(d)[2] == 1 else 's ask')),
              ('%.1f minutes from papers' % d['run_result']['wall_minutes'])] + [q['question'] for q in d['questions']]
    for s in sample:
        if ' '.join(s.split()) not in pdf:
            problems.append('not in the site\'s sample PDF, so this run is not the sample\'s: %r' % s)
    for p in problems:
        print('FAIL  ' + p)
    if '--check' in argv:
        print('make_job_walk --check: %d figures read from the page and recomputed from %s; %s' % (
            len(figures(m.group(2))), RUN.replace(os.path.expanduser('~'), '~'),
            'all equal, the run is the sample\'s, no name' if not problems else '%d problem(s)' % len(problems)))
        return 1 if problems else 0
    if problems:
        return 1
    with open(PAGE, 'w', encoding='utf-8', newline='\n') as f:
        f.write(page)
    print('make_job_walk: wrote the walk of watch/index.html from %s (%d figures)' % (
        RUN.replace(os.path.expanduser('~'), '~'), len(figures(want))))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
