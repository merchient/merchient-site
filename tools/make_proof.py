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
sentence, with the cause taken from the grade file's list of wrong lines (the largest groups of one payee filed one way);
so does every other bar a row misses, and every job that stopped (its reason read from the run's run_result.json).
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
# (job, row) -> (the row's words, the set in the grade file, [(run folder, pack id prefixes)]). R3: the latest rounds.
# A practice row of the three-month test takes only the businesses sent statements alone (no books), as the test is
# sold; the ones left out are named in one sentence. A locked set is run once; each table shows its part, and one
# sentence after both tables gives every locked set graded whole, as its grade file grades it (R5).
# A pack goes to the table its months behind say (its report.json's months_behind): the three-month test takes the
# 3-month packs, the full catch-up the packs of 6 months or more, whatever the letter of their id (R3's review).
SOURCES = {
    ('three', 'practice'): ('Practice', 'practice', [('r2_practice_r3', ('H', 'T'))]),
    ('three', 'locked'): ('Locked set 1, run once', 'locked', [('k1_locked', ('T',))]),
    ('three', 'locked2'): ('Locked set 2, run once', 'locked', [('r2_locked', ('L',))]),
    ('three', 'locked3'): ('Locked set 3, run once', 'locked', [('r3_locked', ('L',))]),  # R5: the third locked set
    ('full', 'practice'): ('Practice', 'practice', [('r2_practice_r3', ('C', 'H'))]),
    ('full', 'locked'): ('Locked set 1, run once', 'locked', [('k1_locked', ('C',))]),
    ('full', 'locked2'): ('Locked set 2, run once', 'locked', [('r2_locked', ('L',))]),
    ('full', 'locked3'): ('Locked set 3, run once', 'locked', [('r3_locked', ('L',))]),
}
NAMES = {('three', 'practice'): 'The three-month practice set', ('three', 'locked'): 'Locked set 1 of the three-month test',
         ('three', 'locked2'): 'Locked set 2 of the three-month test', ('full', 'practice'): 'The full catch-up practice set',
         ('full', 'locked'): 'Locked set 1 of the full catch-up', ('full', 'locked2'): 'Locked set 2 of the full catch-up',
         ('three', 'locked3'): 'Locked set 3 of the three-month test', ('full', 'locked3'): 'Locked set 3 of the full catch-up'}
JOBS = {'three': 'The three-month test', 'full': 'The full catch-up'}
# R6, stage 3: the months after a catch-up (the practice lane's monthly-books job, round 5). Each made-up business had its
# catch-up, then four months, one at a time; a grade file's windows are the catch-up and months 1 to 4, in that order.
MONTHLY = (('practice', 'Practice', 'r5_practice_r2'), ('locked', 'Locked set, run once', 'r5_locked'))
WINDOWS = ('catch-up', 'month 1', 'month 2', 'month 3', 'month 4')
# R6 review: the monthly grader also counts, as planted problems, what monthly work meets (practice tools/grade_monthly.py)
R5_KINDS = (('r5_new_vendor_decided', 'a new payee the papers settle'), ('r5_new_vendor_asked', 'a new payee they do not'),
            ('r5_answer_held', 'a payee the firm has already answered'), ('r5_owner_purchase', "an owner's purchase"),
            ('r5_unusual_amount_asked', 'an unusual amount from a known payee'),
            ('r5_lookalike_asked', 'a payee that looks like a known one'),
            ('r5_loan_payment_changed', 'a loan payment that changed'),
            ('r5_overlap_not_booked_twice', 'a bank export that starts in the month before'),
            ('r5_missing_page_named', 'a page missing from a statement'))
MCOLUMNS = (
    ('businesses', 'Made-up businesses'),
    ('cat', 'Lines in the right category'),
    ('dollars', 'Dollars in the right category'),
    ('q', 'Questions in the result, for the firm'),
    ('asked', 'Lines the papers could not settle: asked, not guessed'),
    ('am', 'Account-months tied, or the difference named'),
    ('found', 'Planted problems found'),
    ('false', 'Right lines changed wrongly'),
    ('minutes', 'Minutes from papers to a checked result'),
)
COLUMNS = (  # (figure, column heading): R3, what a bookkeeper checks first leads (categories, questions), then the ties
    ('businesses', 'Made-up businesses'),
    ('cat', 'Lines in the right category'),
    ('dollars', 'Dollars in the right category'),
    ('asked', 'Questions asked instead of guesses'),
    ('am', 'Account-months tied, or the difference named'),
    ('found', 'Planted problems found'),
    ('false', 'Right lines changed wrongly'),
    ('minutes', 'Minutes from papers to a checked result'),
)


def grade(run):
    path = os.path.join(RESULTS, run, 'grade.json')
    with open(path, 'rb') as f:
        raw = f.read()
    return json.loads(raw), path, raw


def report(run, pack_id):
    path = os.path.join(RESULTS, run, pack_id, 'report.json')
    return json.load(open(path, encoding='utf-8')) if os.path.exists(path) else {}


def book_rows(run, pack_id):
    r = report(run, pack_id)
    return (r.get('before') or {}).get('book_rows', r.get('book_rows')) or 0


def months(run, pack_id):
    m = report(run, pack_id).get('months_behind')
    if m is None:
        sys.exit('make_proof: %s/%s/report.json gives no months_behind' % (run, pack_id))
    return m


def fits(job, run, pack_id):
    return months(run, pack_id) == 3 if job == 'three' else months(run, pack_id) >= 6


def all_packs(job, row):
    """[(run, pack, kept)]: kept is False for a practice pack of the three-month test that came with books."""
    _words, set_, runs = SOURCES[(job, row)]
    out = []
    for run, prefixes in runs:
        g, _p, _r = grade(run)
        for p in g['packs']:
            if p['id'].startswith(prefixes) and p['set'] == set_ and fits(job, run, p['id']):
                kept = not (job == 'three' and set_ == 'practice' and book_rows(run, p['id']))
                out.append((run, p, kept))
    return out


def packs(job, row):
    return [p for _run, p, kept in all_packs(job, row) if kept]


def left_out(job, row):
    """One sentence on the practice packs left out of a three-month row because they came with books, if any."""
    out = [p for _run, p, kept in all_packs(job, row) if not kept]
    if not out:
        return None
    tail = ''.join('; %s' % am_words(p, 'it') for p in out if p['am_ok'] < p['am_total'])
    return ('The practice row counts only the three-month businesses sent statements alone, as the test is sold: %d practice '
            'business%s that also came with books %s left out (%s)%s.' % (
                len(out), '' if len(out) == 1 else 'es', 'is' if len(out) == 1 else 'are',
                ', '.join(sorted(p['id'] for p in out)), tail))


def am_words(p_or_ps, who):
    """What a miss of account-months was: months we named where the answer key says they tie, or months neither tied
    nor named (from the grade file's am_bad list)."""
    ps = p_or_ps if isinstance(p_or_ps, list) else [p_or_ps]
    bad = [b for p in ps for b in p.get('am_bad', [])]
    named = sum(1 for b in bad if b.rstrip().endswith(': named'))
    other = sum(p['am_total'] - p['am_ok'] for p in ps) - named
    parts = []
    if named:
        parts.append('named %d account-month%s where the answer key says %s' % (
            named, '' if named == 1 else 's', 'it ties' if named == 1 else 'they tie'))
    if other:
        parts.append('left %d account-month%s neither tied nor named' % (other, '' if other == 1 else 's'))
    return '%s %s' % (who, ' and '.join(parts))


def pct(a, b):
    return '%.2f%%' % (100.0 * a / b) if b else '-'


def figures(job, set_):
    ps = packs(job, set_)
    s = lambda k: sum(p[k] for p in ps)  # noqa: E731
    mins = sorted(p['wall_minutes'] for p in ps if p.get('wall_minutes') is not None and p.get('status') == 'done')  # R5 review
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


def cause_of_categories(ps, wrong_total):
    """The two largest groups of one payee filed one way, from the grade file's list of wrong lines."""
    groups = Counter()
    for p in ps:
        for w in p['cat_wrong']:
            m = re.search(r"(?:^|\s)\d{4}-\d\d-\d\d (.+?): ours (.+?), right (.+)$", w)  # not a date in a file name
            if m:
                words_ = m.group(1).split()
                cut = next((i for i, w in enumerate(words_) if i and re.search(r'\d', w)), len(words_))
                words_ = words_[:cut]  # one payee, whatever invoice, payout or account number follows it
                while words_ and re.fullmatch(r'INV|CCD|PPD|#', words_[-1]):
                    words_.pop()
                groups[(p['kind'], ' '.join(words_), m.group(2), m.group(3).replace('/', ' or '))] += 1

    def how(ours, right):
        if ours == 'Ask the firm':
            return 'sent to the firm as questions where its answer key says %s' % right
        return 'filed as %s where its answer key says %s' % (ours, right)
    parts = ['%d %s %s %s of one made-up %s, %s' % (
        n, 'was a' if n == 1 else 'were', payee, 'line' if n == 1 else 'lines', KINDS.get(kind, kind.replace('_', ' ') + ' business'), how(ours, right))
        for (kind, payee, ours, right), n in groups.most_common(2)]
    return 'of its %d %s in the wrong category, %s' % (wrong_total, 'line' if wrong_total == 1 else 'lines',
                                                       ', and '.join(parts))


def cause_of_planted(ps):
    """What was missed, from the grade file's list of missed planted problems."""
    by_kind = {}  # each kind of miss, in the order first met: [(lines, the business)]
    for p in ps:
        for m in p['missed']:
            kind_ = m.split()[0]
            by_kind.setdefault(kind_, []).append((len(re.findall(r'(?:stmt|book):', m)),
                                                  KINDS.get(p['kind'], p['kind'].replace('_', ' ') + ' business'), p['id']))
    parts = []
    for kind_, hits in by_kind.items():
        what, lines = MISSED.get(kind_, kind_.replace('_', ' ')), sum(n for n, _b, _i in hits)
        on = ' on %d %s' % (lines, 'line' if lines == 1 else 'lines') if lines else ''
        biz = {}
        for _n, b, i in hits:
            biz.setdefault(i, b)
        where = ('of one made-up %s' % list(biz.values())[0] if len(biz) == 1 else
                 'across %d made-up businesses (%s)' % (len(biz), ', '.join(biz.values())))
        if len(hits) == 1:
            parts.append('%s%s %s' % (what, on, where))
        else:  # R5 review: say the cases, so that lines are not read as misses
            parts.append('%s, %d planted cases%s %s' % (what, len(hits), on, where))
    return 'it missed ' + (parts[0] if len(parts) == 1 else '; '.join(parts[:-1]) + '; and ' + parts[-1])


def a_an(word):
    return ('an ' if word[:1].lower() in 'aeiou' else 'a ') + word


def notes(job, row):
    """One sentence for each bar this row misses, with its cause, and one for each job that stopped."""
    ps = packs(job, row)
    s = lambda k: sum(p[k] for p in ps)  # noqa: E731
    name = NAMES[(job, row)]
    out = []
    by_count, by_dollars = threshold('by count'), threshold('by dollars')
    count_pct, dollar_pct = 100.0 * s('cat_right') / s('cat_total'), 100.0 * s('cat_right_dollars') / s('cat_total_dollars')
    lines_, dollars_ = pct(s('cat_right'), s('cat_total')), pct(s('cat_right_dollars'), s('cat_total_dollars'))
    cause = cause_of_categories(ps, s('cat_total') - s('cat_right')) if count_pct < by_count or dollar_pct < by_dollars else ''
    if count_pct < by_count and dollar_pct < by_dollars:
        out.append('%s missed our category bar (%s of lines against %g%%, %s of dollars against %g%%): %s.' % (
            name, lines_, by_count, dollars_, by_dollars, cause))
    elif dollar_pct < by_dollars:
        out.append('%s missed our category bar by dollars (%s of dollars against %g%%; by lines it met the bar, %s against '
                   '%g%%): %s.' % (name, dollars_, by_dollars, lines_, by_count, cause))
    elif count_pct < by_count:
        out.append('%s missed our category bar by lines (%s of lines against %g%%; by dollars it met the bar, %s against '
                   '%g%%): %s.' % (name, lines_, by_count, dollars_, by_dollars, cause))
    planted_bar = threshold('planted')
    if planted_bar is not None and 100.0 * s('found') / s('planted') < planted_bar:
        out.append('%s missed our bar for planted problems (%d of %d found, %s against %g%%): %s.' % (
            name, s('found'), s('planted'), pct(s('found'), s('planted')), planted_bar, cause_of_planted(ps)))
    if s('am_ok') < s('am_total'):
        out.append('%s.' % am_words([p for p in ps if p['am_ok'] < p['am_total']], name))
    if s('guessed'):
        out.append('%s guessed %d answers that should have been questions.' % (name, s('guessed')))
    false_bar = threshold('false fixes')
    if false_bar is not None and 100.0 * s('false_fixes') / s('lines') > false_bar:
        out.append('%s changed %d right lines wrongly, over our bar of %g%%.' % (name, s('false_fixes'), false_bar))
    for p in ps:
        if p.get('status') != 'done':
            reason = stop_reason(p)
            after = ' after %.1f minutes' % p['wall_minutes'] if p.get('wall_minutes') is not None else ''
            out.append('One of the %d made-up businesses in %s, %s, was graded, but its job stopped%s%s. As a firm\'s '
                       'job it would have stopped without a report.' % (
                           len(ps), name[0].lower() + name[1:], a_an(KINDS.get(p['kind'], p['kind'].replace('_', ' '))),
                           after, reason))
    return out


def windows(run):
    """[[each business's window], ...] for the catch-up and months 1 to 4, from the grade file's per-client rows; each
    must add up to the grade file's own total for that window (summary.places), or this stops."""
    g = grade(run)[0]
    out = [[] for _w in WINDOWS]
    for _client, ws in sorted(g['clients'].items()):
        catch = [w for w in ws if w['window'] == 'catchup']
        months = sorted(w for w in [w['window'] for w in ws] if w != 'catchup')
        order = catch + [next(w for w in ws if w['window'] == m) for m in months]
        if len(order) != len(WINDOWS):
            sys.exit('make_proof: %s %s has %d windows, not %d' % (run, _client, len(order), len(WINDOWS)))
        for i, w in enumerate(order):
            out[i].append(w)
    for i, place in enumerate(g['summary']['places']):
        ws = out[i]
        for k_mine, k_file in (('cat_right', 'cat_right'), ('cat_total', 'cat_total'), ('found', 'found'),
                               ('planted', 'planted'), ('questions', 'questions'), ('ledger_lines', 'ledger_lines'),
                               ('am_ok', 'am_ok'), ('asked', 'asked'), ('guessed', 'guessed'), ('false_fixes', 'false_fixes')):
            if sum(w[k_mine] for w in ws) != place[k_file]:
                sys.exit('make_proof: %s %s: the businesses\' %s do not add up to the grade file\'s total' % (
                    run, place['place'], k_file))
    return out


def mfigures(run, i):
    ws = windows(run)[i]
    s = lambda k: sum(w[k] for w in ws)  # noqa: E731
    mins = sorted(w['wall_minutes'] for w in ws if w.get('wall_minutes') is not None and w.get('status') == 'done')
    return {
        'businesses': '%d' % len(ws),
        'cat': '%s (%d of %d)' % (pct(s('cat_right'), s('cat_total')), s('cat_right'), s('cat_total')),
        'dollars': pct(s('cat_right_dollars'), s('cat_total_dollars')),
        'q': '%d (%.2f per 100 lines)' % (s('questions'), 100.0 * s('questions') / s('ledger_lines')),
        'asked': '%d of %d asked; %d guessed' % (s('asked'), s('must_ask'), s('guessed')),
        'am': '%d of %d' % (s('am_ok'), s('am_total')),
        'found': '%d of %d' % (s('found'), s('planted')),
        'false': '%d of %d lines' % (s('false_fixes'), s('lines')),
        'minutes': ('%.1f to %.1f' % (mins[0], mins[-1]) if mins[0] != mins[-1] else '%.1f' % mins[0]) if mins else '-',
    }


def mnotes(name, run):
    """The questions month by month, each bar a window misses with its cause, and the set graded whole."""
    g = grade(run)[0]
    ws = windows(run)
    q = [sum(w['questions'] for w in ws[i]) for i in range(1, len(WINDOWS))]
    per = ['%.2f' % (100.0 * sum(w['questions'] for w in ws[i]) / sum(w['ledger_lines'] for w in ws[i]))
           for i in range(1, len(WINDOWS))]
    fewer = sum(1 for c in g['summary']['per_client_m1_m3'].values() if c[1] < c[0]) if isinstance(
        g['summary'].get('per_client_m1_m3'), dict) else None
    out = ['In the %s, the questions in the result, months 1 to 4, were %s and %s (%s and %s per 100 lines)%s.' % (
        'practice set' if name.startswith('Practice') else 'locked set',
        ', '.join(str(n) for n in q[:-1]), q[-1], ', '.join(per[:-1]), per[-1],
        '; month 3 asked fewer than month 1 in %d of the %d made-up businesses' % (fewer, len(ws[0]))
        if fewer is not None else '')]
    by_count, by_dollars, planted_bar = threshold('by count'), threshold('by dollars'), threshold('planted')
    for i, place in enumerate(g['summary']['places']):
        p = ws[i]
        s = lambda k: sum(w[k] for w in p)  # noqa: E731
        label = '%s of the %s' % (WINDOWS[i][0].upper() + WINDOWS[i][1:], name.split(',')[0].lower() + ' set'
                                  if name.startswith('Practice') else name.split(',')[0].lower())
        if 100.0 * s('cat_right') / s('cat_total') < by_count or 100.0 * s('cat_right_dollars') / s('cat_total_dollars') < by_dollars:
            out.append('%s missed our category bar (%s of lines, %s of dollars): %s.' % (
                label, pct(s('cat_right'), s('cat_total')), pct(s('cat_right_dollars'), s('cat_total_dollars')),
                cause_of_categories(p, s('cat_total') - s('cat_right'))))
        if planted_bar is not None and 100.0 * s('found') / s('planted') < planted_bar:
            where = [w for w in p if w['missed']]
            if len(where) == 1:  # one business's month: say it once
                w = where[0]
                kinds = [MISSED.get(m.split()[0], m.split()[0].replace('_', ' ')) for m in w['missed']]
                page = 'r5_missing_page_named' in w.get('found_by_type', {})
                cause = 'it missed %s, both in that month of one made-up %s%s' % (
                    ' and '.join(kinds), KINDS.get(w['kind'], w['kind'].replace('_', ' ')),
                    ', whose statement that month had a page missing (the missing page was named and asked for)'
                    if page else '') if len(kinds) == 2 else 'it missed %s, in that month of one made-up %s' % (
                    ', '.join(kinds), KINDS.get(w['kind'], w['kind'].replace('_', ' ')))
            else:
                cause = cause_of_planted(p)
            out.append('%s missed our bar for planted problems (%d of %d found, %s against %g%%): %s.' % (
                label, s('found'), s('planted'), pct(s('found'), s('planted')), planted_bar, cause))
    held = [WINDOWS[i] for i, place in enumerate(g['summary']['places']) if all(ok for _b, ok in place['bar'])]
    missed = ['%s (%s)' % (WINDOWS[i], '; '.join(b for b, ok in place['bar'] if not ok))
              for i, place in enumerate(g['summary']['places']) if not all(ok for _b, ok in place['bar'])]
    if run.endswith('locked'):
        if missed:
            out.append('Graded whole, as its grade file grades it, the locked set did not hold every bar in every month: '
                       '%s missed %d of our %d bars (%s); the %s held all %d.' % (
                           ' and '.join(m.split(' (')[0] for m in missed),
                           sum(1 for place in g['summary']['places'] for _b, ok in place['bar'] if not ok),
                           len(g['summary']['places'][0]['bar']),
                           '; '.join(m.split(' (')[1].rstrip(')') for m in missed),
                           ', '.join(held[:-1]) + ' and ' + held[-1] if len(held) > 1 else held[0],
                           len(g['summary']['places'][0]['bar'])))
        else:
            out.append('Graded whole, as its grade file grades it, the locked set held every bar in every month.')
    return out


def table_misses(job, row):
    """The bars this row misses: its category bar, its bar for planted problems."""
    ps = packs(job, row)
    s = lambda k: sum(p[k] for p in ps)  # noqa: E731
    out = []
    if (100.0 * s('cat_right') / s('cat_total') < threshold('by count')
            or 100.0 * s('cat_right_dollars') / s('cat_total_dollars') < threshold('by dollars')):
        out.append('the category bar')
    planted_bar = threshold('planted')
    if planted_bar is not None and 100.0 * s('found') / s('planted') < planted_bar:
        out.append('the bar for planted problems')
    return out


def whole_sets():
    """R5 review: each locked set graded whole, as its grade file grades it (both tables together), and any job of it
    that first stopped on a question and started again once the exam gave the firm's answer."""
    parts, stops = [], []
    for row in [r for j, r in SOURCES if j == 'three' and SOURCES[('three', r)][1] == 'locked']:
        words, _set, sets = SOURCES[('three', row)]
        if len(sets) != 1:
            continue
        run = sets[0][0]
        sm = grade(run)[0]['summary']
        name = words.split(',')[0].lower()
        failed = [b for b, ok in sm['bar'] if not ok]
        if not failed:
            part = '%s (%d made-up businesses) met all %d, with %d of %d planted problems found (%s)' % (
                name, sm['packs'], len(sm['bar']), sm['found'], sm['planted'], pct(sm['found'], sm['planted']))
            alone = ['its %s part alone missed %s' % ({'three': 'three-month', 'full': 'full catch-up'}[j], ' and '.join(table_misses(j, row)))
                     for j in ('three', 'full') if (j, row) in SOURCES and table_misses(j, row)]
            if alone:
                part += ', though ' + '; '.join(alone)
        else:
            part = '%s (%d made-up businesses) missed %d of our %d bars (%s)' % (
                name, sm['packs'], len(failed), len(sm['bar']), '; '.join(failed))
        parts.append(part)
        first = []
        for p in grade(run)[0]['packs']:
            path = os.path.join(RESULTS, run, p['id'], 'first_stop.json')
            if os.path.exists(path):
                first.append((p, json.load(open(path, encoding='utf-8')).get('stopped_reason') or ''))
        if first:
            kinds = [a_an(KINDS.get(p['kind'], p['kind'].replace('_', ' '))) for p, _r in first]
            why = ('about an account in the papers that is not in the firm\'s chart' if all(
                r.startswith("an account in the papers is not in the firm's chart") for _p, r in first) else 'on a question')
            stops.append('In %s, %d %s (%s) first stopped before any work began and asked the firm one question, %s; '
                         'the exam gave the firm\'s answer and %s started again, as a firm\'s would: %s figures and '
                         'minutes are from that second start.' % (
                             name, len(first), 'job' if len(first) == 1 else 'jobs', ' and '.join(kinds), why,
                             'it' if len(first) == 1 else 'each', 'its' if len(first) == 1 else 'their'))
    out = []
    if parts:
        out.append('Graded whole, as each grade file grades it (the three-month test and the full catch-up together): '
                   + '; '.join(parts) + '.')
    return out + stops


def stop_reason(p):
    for run in sorted({run for _w, set_, runs in SOURCES.values() for run, _px in runs if set_ == p['set']}):
        path = os.path.join(RESULTS, run, p['id'], 'run_result.json')
        if os.path.exists(path):
            r = json.load(open(path, encoding='utf-8')).get('stopped_reason') or ''
            if 'reaches outside the folder' in r:
                return ': its checker reached outside its own folder, which voids the run'
            return ': %s' % r.split(':')[0].strip() if r else ''  # the reason's first clause; the detail is in the file
    return ''


MISSED = {'personal_spending': 'personal spending', 'personal_as_expense': 'a personal purchase booked as business expense',
          'vendor_1099': 'a 1099 vendor', 'vendor_refund': 'a vendor refund in the wrong category', 'chargeback': 'a chargeback',
          'check_no_payee': 'a check with no payee', 'deposits_net_of_fees': 'deposits booked net of fees',
          'payroll_net': 'payroll booked net'}


KINDS = {'medical': 'medical practice', 'dental': 'dental practice', 'property_manager': 'property manager',
         'agency': 'marketing agency', 'retail': 'shop', 'landscaper': 'landscaper', 'restaurant': 'restaurant',
         'salon': 'salon', 'auto_repair': 'auto repair shop', 'vet_clinic': 'veterinary clinic', 'contractor': 'contractor',
         'online_shop': 'online shop', 'law': 'law office', 'trucker': 'trucking business'}


def block(built):
    L = ['']
    L.append('    <div class="made-up">')
    L.append('      <p><strong>Every figure here comes from made-up businesses, built by our own generator.</strong> They are '
             'our practice papers, each with an answer key we wrote. A locked set is run once: its keys stay sealed from '
             'the job until the run is graded (in the months after the catch-up, the job is given only the firm\'s answer '
             'to each question it asked, taken from the key), and nothing in that run is changed or rerun afterwards. Not '
             'measured yet: a real firm\'s papers.</p>')
    L.append('      <p>Locked set 1 ran on the job as it stood on the morning of 4 December 2026. The practice rows of the '
             'three-month test and the full catch-up, and locked set 2, ran on the job as the practice lane changed it '
             'later that day, and locked set 3 that evening, on the job as it had changed again. The months after the '
             'catch-up ran overnight on 4 to 5 December, on the job as the practice lane changed it once more; the '
             'three-month and full catch-up tables do not measure that change.</p>')  # R6 review: r5_* graded 00:02 and 00:14
    L.append('    </div>')
    L.append('    <h2>What we measure</h2>')
    L.append('    <ul>')
    L.append('      <li><strong>Categories:</strong> each line in the right category, counted by lines and by dollars.</li>')
    L.append('      <li><strong>Questions instead of guesses:</strong> lines nobody could settle from the papers, asked or guessed.</li>')
    L.append('      <li><strong>Every account, every month:</strong> it ties to the bank statement to the cent, or the difference is named with its cause.</li>')
    L.append('      <li><strong>Planted problems:</strong> the mistakes the generator hid in the papers, such as duplicates, transfers booked as income or payroll booked net, found or missed.</li>')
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
        rows = [r for j, r in SOURCES if j == job]
        for row in rows:
            f = figures(job, row)
            cells = ''.join('<td data-label="%s" data-figure="%s.%s.%s">%s</td>' % (h, job, row, k, escape(f[k]))
                            for k, h in COLUMNS)
            L.append('          <tr><td data-label="Set">%s</td>%s</tr>' % (SOURCES[(job, row)][0], cells))
        L.append('        </tbody>')
        L.append('      </table>')
        L.append('    </div>')
        for row in rows:
            for sentence in ([left_out(job, row)] if left_out(job, row) else []) + notes(job, row):
                L.append('    <p class="proof-miss">%s</p>' % escape(sentence))
    for sentence in whole_sets():
        L.append('    <p class="proof-miss">%s</p>' % escape(sentence))
    present = set()
    for _k, _n, run in MONTHLY:
        for place in grade(run)[0]['summary']['places']:
            present |= set(place['by_type'])
    kinds = [words for k, words in R5_KINDS if k in present]
    unknown = sorted(k for k in present if k.startswith('r5_') and k not in dict(R5_KINDS))
    if unknown:
        sys.exit('make_proof: the monthly grade files count planted kinds this page has no words for: %s' % unknown)
    L.append('    <h2>The months after the catch-up</h2>')
    L.append('    <p>The same client, month by month: each account opens where the last month closed, and the firm\'s '
             'answers to earlier questions become rules for the months after, so a month should ask the firm less. On this '
             'site we offer the three-month test and the catch-up; these figures measure the monthly job on practice papers '
             'only. Each made-up business had its catch-up, then four months, one at a time; the answers a firm would give '
             'came from the answer keys. The locked set ran once, on the job as the second practice round left it.</p>')
    L.append('    <p>In these two tables, planted problems also count what monthly work meets: %s.</p>' % (
        ', '.join(kinds[:-1]) + ' and ' + kinds[-1]))
    for key, name, run in MONTHLY:
        L.append('    <h3>%s</h3>' % name)
        L.append('    <div class="rb-wrap">')
        L.append('      <table class="rb proof">')
        L.append('        <thead><tr><th scope="col">Window</th>%s</tr></thead>' % ''.join(
            '<th scope="col">%s</th>' % h for _k, h in MCOLUMNS))
        L.append('        <tbody>')
        for i, w in enumerate(WINDOWS):
            f = mfigures(run, i)
            cells = ''.join('<td data-label="%s" data-figure="month.%s.%d.%s">%s</td>' % (h, key, i, k, escape(f[k]))
                            for k, h in MCOLUMNS)
            L.append('          <tr><td data-label="Window">%s</td>%s</tr>' % (w[0].upper() + w[1:], cells))
        L.append('        </tbody>')
        L.append('      </table>')
        L.append('    </div>')
        for sentence in mnotes(name, run):
            L.append('    <p class="proof-miss">%s</p>' % escape(sentence))
    L.append('    <p>The answer keys were corrected after practice runs, each time before any locked run, and only ever gained '
             'a fair alternative or a named month; no answer was removed. A lab that serves patients may be cost of goods '
             'sold, waste collection may be utilities, a salon\'s card sales may go to either of two revenue accounts, and '
             'a month with no printed balance is named. 1099 vendors count only over the 2026 line.</p>')
    L.append('    <h2>What has not been measured yet</h2>')
    L.append('    <p>A real firm\'s papers. Every figure on this page comes from businesses our generator made up, with '
             'answer keys we wrote. Real statements may hold layouts, scans and mistakes these do not.</p>')
    L.append('    <h2>Where these figures come from</h2>')
    files = sorted({run for _w, _s, sets in SOURCES.values() for run, _p in sets} | {run for _k, _n, run in MONTHLY})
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
        for key, _name, run in MONTHLY:
            for i in range(len(WINDOWS)):
                want = mfigures(run, i)
                for k, _h in MCOLUMNS:
                    cell = 'month.%s.%d.%s' % (key, i, k)
                    if p.cells.get(cell) != want[k]:
                        problems.append('%s: the page says %r, the grade file gives %r' % (cell, p.cells.get(cell), want[k]))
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
        built, len({run for _w, _s, sets in SOURCES.values() for run, _p in sets})))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
