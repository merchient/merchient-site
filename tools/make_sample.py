#!/usr/bin/env python3
"""The site's catch-up sample: samples/year-cleanup-sample.pdf and the article of samples/year-cleanup/index.html
(paste R2, 4 Dec 2026).

    python3 tools/make_sample.py            writes the PDF and the page's article (needs ReportLab: run it without -I)
    python3 tools/make_sample.py --check    changes nothing; fails if either is not what this script writes

Every number comes from the practice lane's own files, read only: its sample's facts
(~/code/merchient-practice/delivery/samples/year-cleanup-sample.json) and, for the list of files each job was sent,
the run's report.json that those facts name. Nothing is typed here but words.

The practice lane's sample is followed word for word except where QA's verdict of 4 Dec (K12, Akhil's decision) asked
for a change, and only there:
  - no person is named: "<first name>'s personal spending" in a question becomes "the owner's personal spending";
  - every file the job was sent is listed (the payroll register, the card-processor payout report, a loan statement),
    and page 1 no longer says "from the bank and card statements alone";
When the practice lane rebuilds its sample with these changes, publish its PDF word for word instead.
"""
import io
import json
import os
import re
import sys
from collections import Counter
from html import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRACTICE = os.path.join(os.path.expanduser('~'), 'code', 'merchient-practice')
FACTS = os.path.join(PRACTICE, 'delivery', 'samples', 'year-cleanup-sample.json')
PDF = os.path.join(ROOT, 'samples', 'year-cleanup-sample.pdf')
PAGE = os.path.join(ROOT, 'samples', 'year-cleanup', 'index.html')
OWNER = re.compile(r"\b[A-Z][a-z]+'s (personal spending)")  # K12: the sample names no person: "<Name>'s personal spending"
MON = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November',
       'December']
FIXED = {  # the practice lane's own words for each kind of fix (tools/make_cleanup_sample.py, NAMES)
    'books_uncategorized': 'uncategorized lines categorized', 'books_duplicate': 'duplicate entries in the books removed',
    'transfer_as_income': 'transfers that were booked as income', 'transfer_as_expense': 'transfers that were booked as expense',
    'card_payment_double': 'card payments counted as expense twice', 'owner_draw_as_expense': 'owner draws booked as expense',
    'personal_as_expense': 'personal purchases booked as business expense', 'refund_as_income': 'vendor refunds booked as income',
    'chargeback': 'chargebacks booked as fees', 'sales_tax_remit_as_expense': 'sales tax payments booked as expense',
    'reclass': 'other categories corrected', 'opening_balance_wrong': 'wrong opening balance in the books',
    'uncleared_check': 'December checks not yet cleared (kept as outstanding)',
    'deposits_net_of_fees': 'card sales deposited net of fees (grossed up)',
    'sales_tax_in_income': 'sales tax inside sales (moved to sales tax payable)',
    'payroll_net': 'payroll booked net (grossed up to wages)', 'loan_unsplit': 'loan payments split into principal and interest',
    'missing_month': 'statement months missing (asked for)', 'wrong_file': "another client's statement in the papers (set aside)",
    'client_balance_typo': "a balance in the client's note that the bank contradicts",
    'check_no_payee': 'checks with no payee on the statement'}
OTHER_FILES = (('loan statement', 'a loan statement'), ('payroll register', 'a payroll register'),
               ('payout report', 'a card-processor payout report'))


def unname(s):
    return OWNER.sub(r"the owner's \1", s)


def file_kinds(F):
    report = json.load(open(os.path.join(PRACTICE, F['sources']['report']), encoding='utf-8'))
    kinds = Counter(v for k, v in report['files'].items() if k != 'intake.json')
    if sum(kinds.values()) != F['files_received']:
        raise SystemExit('make_sample: %s lists %d files, the facts say %d' % (F['sources']['report'],
                                                                              sum(kinds.values()), F['files_received']))
    return kinds


def words(F, test):
    am, gr = F['account_months'], F['grade']
    months = am['total'] // max(1, len(F['accounts']))
    kinds = file_kinds(F)
    if test:
        head = 'Page 1. The three-month test: %d months behind, with no books' % months
    else:
        head = 'Page 2. The full catch-up: %d months behind, %s' % (
            months, "with the client's own messy books" if F['book_rows'] else 'with no books')
    statements = kinds['statement'] + kinds['statement (export)']
    parts = ['%d monthly statements for %d accounts (%s)%s' % (
        statements, len(F['accounts']), ', '.join(F['accounts']),
        ', %d of them as exports' % kinds['statement (export)'] if kinds['statement (export)'] else '')]
    parts += [words_ for kind, words_ in OTHER_FILES if kinds[kind]]
    parts.append("the firm's chart of accounts and a short note")
    known = {'statement', 'statement (export)', 'chart of accounts', 'client note', 'client books'} | {k for k, _w in OTHER_FILES}
    if set(kinds) - known:
        raise SystemExit('make_sample: a kind of file with no words yet: %s' % sorted(set(kinds) - known))
    sent = 'What the firm sent: %d files: %s, %s%s.' % (
        F['files_received'], ', '.join(parts[:-1]), parts[-1],
        "; and the client's own books: %d rows kept through %s, %d of them uncategorized" % (
            F['book_rows'], F['books_through'][:7], F['book_rows_uncategorized']) if F['book_rows'] else '; no books at all')
    ba = ('Before: %d bank and card lines%s. After: %d lines in a clean ledger, one per statement line. Every month ties to '
          'the bank statement to the cent, or we show the difference and why: %d account-months tie, %d show the difference '
          "and why. %d lines wait for the firm's answer instead of a guess." % (
              F['statement_lines'], (", %d of them not in the client's books at all" % F['lines_not_in_books'])
              if F['book_rows'] else ', no books', F['ledger_lines'], am['tie'], am['named'], F['asked_lines']))
    fixed = ['%s: %d' % (FIXED[k], v) for k, v in sorted(F['fixed'].items(), key=lambda kv: -kv[1]) if k in FIXED]
    fixed.append('1099 vendors listed: %d' % F['vendors_1099'])
    questions = [unname(q) for q in F['questions']]
    score = ('Checked against the answer key of this made-up business: %d of %d lines categorized right; %d of %d planted '
             'problems found; %d right lines changed wrongly; %d of %d account-months right; %d guesses where the answer was '
             'to ask.' % (gr['cat_right'], gr['cat_total'], gr['found'], gr['planted'], gr['false_fixes'], gr['am_ok'],
                          gr['am_total'], gr['guessed']))
    time_ = ('Time: %.1f minutes of machine work, %.1f more for a second, independent check; %s minutes from papers to a '
             'checked result. Akhil reads every result before it goes back. Our promise is 48 hours (the clock stops while '
             'we wait on the firm).' % (F['worker_minutes'], F['checker_minutes'], F['wall_minutes']))
    month_keys = sorted({r['month'] for r in F['recon']})
    table = [['Account'] + [MON[int(m[5:]) - 1][:3] for m in month_keys]]
    for a in F['accounts']:
        table.append([a] + [next((r['status'] for r in F['recon'] if r['account'] == a and r['month'] == m), '-')
                            for m in month_keys])
    return {'head': head, 'note': 'A made-up business from our practice papers. The names, people and numbers are invented.',
            'sent': sent, 'ba': ba, 'table': table, 'fixed': fixed, 'questions': questions, 'score': score, 'time': time_}


def sections():
    facts = json.load(open(FACTS, encoding='utf-8'))
    return [words(facts['three_month_test'], True), words(facts['full_catch_up'], False)]


def pdf_bytes(secs):
    from reportlab import rl_config
    rl_config.invariant = 1
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    def st(n, **k):
        return ParagraphStyle(n, **dict(dict(fontName='Helvetica', fontSize=9, leading=12,
                                             textColor=colors.HexColor('#1b2430')), **k))
    P, H1 = st('p'), st('h', fontName='Helvetica-Bold', fontSize=14, leading=18)
    H2, S = st('h2', fontName='Helvetica-Bold', fontSize=10, leading=13, spaceBefore=6, spaceAfter=2), st('s', fontSize=7.4, leading=9.2)

    def esc(s):
        return str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    story = []
    for n, w in enumerate(secs):
        rows = w['table']
        t = Table(rows, colWidths=[1.9 * inch] + [min(0.9, 5.3 / (len(rows[0]) - 1)) * inch] * (len(rows[0]) - 1))
        t.setStyle(TableStyle([('FONT', (0, 0), (-1, -1), 'Helvetica', 7.2),
                               ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1b2430')),
                               ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                               ('GRID', (0, 0), (-1, -1), 0.3, colors.HexColor('#c9d0d9'))]))
        story += [Paragraph(esc(w['head']), H1), Paragraph('<i>%s</i>' % esc(w['note']), S), Spacer(1, 3),
                  Paragraph(esc(w['sent']), P), Paragraph(esc(w['ba']), P),
                  Paragraph('Each month against the bank statement', H2), t, Paragraph('What we fixed', H2)]
        story += [Paragraph('&bull; ' + esc(f), S) for f in w['fixed']]
        story += [Paragraph('What we would ask the firm', H2)]
        story += [Paragraph('%d. %s' % (i, esc(q)), S) for i, q in enumerate(w['questions'][:8], 1)]
        if len(w['questions']) > 8:
            story.append(Paragraph('... and %d more questions.' % (len(w['questions']) - 8), S))
        story += [Paragraph('How good, and how long', H2), Paragraph(esc(w['score']), S), Paragraph(esc(w['time']), S)]
        if n == 0:
            story.append(PageBreak())
    buf = io.BytesIO()
    SimpleDocTemplate(buf, pagesize=letter, leftMargin=0.6 * inch, rightMargin=0.6 * inch, topMargin=0.5 * inch,
                      bottomMargin=0.5 * inch, title='Catch-up sample: a two-page sample on two made-up businesses',
                      author='Merchient', invariant=1).build(story)
    return buf.getvalue()


def article(secs):
    out = ['    <article class="sample-doc" aria-labelledby="doc-title">']
    for n, w in enumerate(secs):
        if n:
            out.append('      <hr class="doc-break">')
        out.append('      <h2%s>%s</h2>' % (' id="doc-title"' if n == 0 else '', escape(w['head'], quote=False)))
        out.append('      <p class="doc-note">%s</p>' % escape(w['note'], quote=False))
        out.append('      <p>%s</p>' % escape(w['sent'], quote=False))
        out.append('      <p>%s</p>' % escape(w['ba'], quote=False))
        out.append('      <h3>Each month against the bank statement</h3>')
        head, rows = w['table'][0], w['table'][1:]
        out.append('      <div class="rb-wrap">')
        out.append('        <table class="rb ties">')
        out.append('          <thead><tr>%s</tr></thead>' % ''.join('<th scope="col">%s</th>' % h for h in head))
        out.append('          <tbody>')
        for r in rows:
            out.append('            <tr>%s</tr>' % ''.join('<td data-label="%s">%s</td>' % (h, escape(c, quote=False))
                                                        for h, c in zip(head, r)))
        out.append('          </tbody>')
        out.append('        </table>')
        out.append('      </div>')
        out.append('      <h3>What we fixed</h3>')
        out.append('      <ul>')
        out += ['        <li>%s</li>' % escape(f, quote=False) for f in w['fixed']]
        out.append('      </ul>')
        out.append('      <h3>What we would ask the firm</h3>')
        out += ['      <p>%d. %s</p>' % (i, escape(q, quote=False)) for i, q in enumerate(w['questions'][:8], 1)]
        if len(w['questions']) > 8:
            out.append('      <p>... and %d more questions.</p>' % (len(w['questions']) - 8))
        out.append('      <h3>How good, and how long</h3>')
        out.append('      <p>%s</p>' % escape(w['score'], quote=False))
        out.append('      <p>%s</p>' % escape(w['time'], quote=False))
    out.append('    </article>')
    return '\n'.join(out)


def page_text(secs):
    with open(PAGE, encoding='utf-8') as f:
        page = f.read()
    a = page.index('    <article class="sample-doc"')
    b = page.index('</article>') + len('</article>')
    return page[:a] + article(secs) + page[b:]


def main(argv):
    if not os.path.exists(FACTS):
        print('make_sample: skipped: the practice lane\'s facts are not on this computer (%s)' % FACTS)
        return 0 if '--check' in argv else 1
    secs = sections()
    for w in secs:
        for s in [w['sent']] + w['questions']:
            if OWNER.search(s):
                raise SystemExit('make_sample: a person is still named: %r' % s)
    want_pdf, want_page = pdf_bytes(secs), page_text(secs)
    if '--check' in argv:
        same_pdf = os.path.exists(PDF) and open(PDF, 'rb').read() == want_pdf
        same_page = open(PAGE, encoding='utf-8').read() == want_page
        print('make_sample --check: %s' % ('up to date' if same_pdf and same_page else 'OUT OF DATE (%s)' % ', '.join(
            n for n, ok in (('the PDF', same_pdf), ('the page', same_page)) if not ok)))
        return 0 if same_pdf and same_page else 1
    with open(PDF, 'wb') as f:
        f.write(want_pdf)
    with open(PAGE, 'w', encoding='utf-8', newline='\n') as f:
        f.write(want_page)
    print('make_sample: wrote %s (%d bytes) and the article of %s, from %s' % (
        os.path.relpath(PDF, ROOT), len(want_pdf), os.path.relpath(PAGE, ROOT), FACTS.replace(os.path.expanduser('~'), '~')))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
