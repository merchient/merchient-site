#!/usr/bin/env python3
"""/questions/: the hard questions an owner may ask, answered word for word as QA passed them (paste R5, stage 3).

    python3 -I tools/make_questions.py           reads the content lane's hard-questions file and QA's judged table
                                                 (read only), writes tools/questions.json (what the page says, with
                                                 QA's verdict on every sentence) and the page's block from it
    python3 -I tools/make_questions.py --check   changes nothing; reads only this folder. It fails if the page's block
                                                 is not what tools/questions.json gives, if it holds other than COUNT
                                                 questions, or if a sentence lacks a passing QA verdict. If the content
                                                 lane's file or QA's table has changed for these questions, it says so
                                                 in a note and does not fail.

The questions keep the content lane's order (by how often its panel of simulated readers raised each one). R6: each
question takes its written answer ("Write", for an email), word for word, if every sentence of it has QA's passing
verdict and an evidence review has not found that very text untrue (UNTRUE, by its sha256); else its spoken answer
("Say") on the same terms; else it waits, with its reason, and the next question comes in. So an answer the content lane
rewrites comes in as soon as QA passes it. A sentence passes when every row QA's judged table holds for it in that
file is 'true and shown', 'a promise we can keep' or 'not a claim'; a sentence QA has not judged there is looked up in
every other file, as QA's gate does (see Verdicts).
"""
import hashlib
import json
import os
import re
import sys
from datetime import datetime
from html import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOME = os.path.expanduser('~')
REL = 'merchient-content/copy/cleanup/2026-12-04/calls-after/hard-questions.md'  # as QA's table names it
SRC = os.path.join(HOME, 'code', REL)
QA = os.path.join(HOME, 'code', 'merchient-qa', 'state', 'cleanup', 'judged.tsv')
SNAP = os.path.join(ROOT, 'tools', 'questions.json')
PAGE = os.path.join(ROOT, 'questions', 'index.html')
BLOCK = re.compile(r'(<!-- questions -->)(.*?)(<!-- /questions -->)', re.S)
COUNT = 12
PASSING = {'true and shown', 'a promise we can keep', 'not a claim'}
UNTRUE = {  # sha256 of an answer's text -> why it is not used: R5's evidence reviews of the content lane's file at its
           # commit a512a32 (4 Dec 2026, 11:33). Each was rewritten in R6; the old text never comes back. R6's review
           # adds one that is true but does not answer its question.
    '44bef13c7668aecff63ed2007bcf0db85cf3bee216269a5ec1c1869c1ec0b2ad': 'question 10, spoken answer (R6 review): it does not answer its question: it gives no measure of how right the categories are, and no gap line (/proof/ has the figures)',
    'ad2aa0a1b8a0d9aa2b0084558c63a7c0b4d375735f8debaa7d2d8cc7847f9ac9': 'question 3, written answer: says \'What Anthropic keeps: we do not have that yet\'; section 8 of our agreement says what Anthropic keeps under each of its terms',
    '1a215202eef10caefdfdb59949dfb3f53f53f92dd6ae07a2df40cc67bb7fa920': 'question 5, written answer: says \'What Anthropic keeps, and how long: we do not have that yet\'; section 8 of our agreement says it under each of Anthropic\'s terms',
    '19a8dcf93574ce17258677398dffab62f441e408b17334cc588da08e5dc05190': 'question 5, spoken answer: says \'What Anthropic keeps: we do not have that yet\'; section 8 of our agreement says it under each of Anthropic\'s terms',
    '960a66af78e8a7092009b91d4a489aef2e9b47e4cc08ddb730edecb3da787a15': 'question 7, written answer: says machine time is 1 to 3 minutes for three months; /proof/ shows up to 3.7 minutes from papers to a checked result',
    '755ecff337834f4df74ae1bd5309cb8dc864d41b001e06a3b22a74ef49ee18cb': 'question 9, written answer: says our confidentiality agreement still has blanks; the agreement on /nda/ has none',
    '1f8b00033f5970d19631e2e16b533074ea50c2cf815ad1863d304c62a9cd489a': 'question 9, spoken answer: says our confidentiality agreement still has blanks; the agreement on /nda/ has none',
    'b6610d9f70798ef155f5d33f4bb03493ca4f727c67e66227d6f52849f13142bb': 'question 10, written answer: gives a three-month range (99.83 to 100 percent of lines) that /proof/\'s three-month sets (98.24 to 99.83 percent) no longer support, and a full-year figure (83.6 percent) /proof/ does not show',
    '1804b8418f64cf255650520aa5e3601ab55dd64163bebf11b42294d2e7e6aa6a': 'question 10, spoken answer: promises our categories next to the firm\'s, which needs the firm\'s own finished books',
    '8fe9e9765971012d3746a648943415eb27f80fb973c70022c21983b3dd08b7fb': 'question 12, written answer: promises \'the comparison page\', which is made only when the firm sends its own finished books, and no page of the site names it',
    '9eacdeb5c0ef421c610163bb6f5cfdcc0db30b164b3c200b7367ec1df429c714': 'question 13, written answer: says a practice result carried 5 to 14 questions; the practice lane\'s results carry 5 to 17',
    '3772474db93722d0882ccbc3af46cd25cde35f8308b06b3efc3d9fffa330251a': 'question 13, spoken answer: says a practice result had five to fourteen questions; the practice lane\'s results carry 5 to 17',
    '9039c10f7d9c8e80c09bd14a30f227a693147db84bc58f5e23ce4052e1ade6be': 'question 14, written answer: says \'What Anthropic keeps: we do not have that yet\'; section 8 of our agreement says it under each of Anthropic\'s terms',
    '13859b94ca18671841736e21e9a1824a7ce0c838a570c601c11826c030b3ea63': 'question 14, spoken answer: says \'What Anthropic keeps: we do not have that yet\'; section 8 of our agreement says it under each of Anthropic\'s terms',
    '2f2289b11f858fabf1f03d77ea0b03c5bd612be0d422ea8eec25d93012ef7050': 'question 17, written answer: says a fixed number of days in the agreement and what Anthropic keeps are not there yet; the agreement says 7 days (section 7) and what Anthropic keeps (section 8)',
    '5a8b16d1549ba1d6611afc954691aa252f78d73f366523dadec9c9213262af00': 'question 17, spoken answer: says a fixed number of days in the agreement and what Anthropic keeps are not there yet; the agreement says 7 days (section 7) and what Anthropic keeps (section 8)',
    'b27334ad860fadbd4f201b56084904204109363d319dc6824e5736454ac51cb8': 'question 18, written answer: ends \'on your own client, against your own books\', which holds only for a client whose catch-up the firm already finished',
}
SHORT = 3  # QA's scan reads only sentences of 3 words or more (its scan.py, sentences()): a shorter one, such as "No.",
           # states nothing by QA's rule and needs no verdict


def norm(s):
    return ' '.join(s.replace('’', "'").split())


def ok(sentence, vs):
    """QA passed it, or it is too short for QA's scan to read."""
    if len(re.findall(r'[A-Za-z]+', sentence)) < SHORT:
        return not vs or set(vs) <= PASSING
    return bool(vs) and set(vs) <= PASSING


def split(text):
    return [s for s in re.split(r'(?<=[.!?])\s+(?=[A-Z0-9"\'(])', text) if s]


def parse(text):
    """The file's questions in order: number, question, the panel's count, and the Say and Write answers."""
    qs, cur, mode = [], None, None
    for line in text.split('\n'):
        m = re.match(r'## (\d+)\. (.+)$', line)
        if m:
            cur, mode = {'n': int(m.group(1)), 'question': m.group(2).strip()}, None
            qs.append(cur)
            continue
        if cur is None:
            continue
        m = re.match(r'\*Raised by the panel: (\d+)', line)
        if m:
            cur['raised'] = int(m.group(1))
        m = re.match(r'\*\*(Say|Write)\*\* \(\d+ words\):', line)
        if m:
            mode = m.group(1)
            continue
        if mode and line.startswith('> '):
            cur[mode] = norm(cur.get(mode, '') + ' ' + line[2:])
        elif mode:
            mode = None
    return qs


def qa_id(s):
    """A sentence as QA's scan keys it (its scan.py, norm): case, quotes and punctuation aside."""
    s = s.lower().replace('\u2019', "'").replace('\u201c', '"').replace('\u201d', '"')
    s = re.sub(r"\{[^}]*\}|\{\{[^}]*\}\}", "{x}", s)
    return ' '.join(re.sub(r"[^a-z0-9$%{}' ]+", " ", s).split())


class Verdicts(dict):
    """QA's verdicts by sentence: its rows for the hard-questions file where it has judged the sentence there; else its
    rows for the same sentence in every other file (its gate looks a sentence up by its id across files, R6). Either way
    a sentence passes only if every one of those rows passes. (A verdict elsewhere can be about another offer: QA cut
    "I work from India." in the retired reply kit, not here.)"""

    def __init__(self):
        super().__init__()
        self.here = {}

    def get(self, sentence, default=None):
        k = qa_id(sentence)
        return self.here.get(k) or dict.get(self, k, default)


def verdicts():
    out = Verdicts()
    for row in open(QA, encoding='utf-8'):
        c = row.rstrip('\n').split('\t')
        if len(c) >= 6 and c[0] != 'id':
            out.setdefault(qa_id(c[5]), set()).add(c[4])
            if c[1] == REL:
                out.here.setdefault(qa_id(c[5]), set()).add(c[4])
    return out


def sha(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def usable(text, v):
    """(True, sentences with QA's verdicts) or (False, why not)."""
    if sha(text) in UNTRUE:
        return False, UNTRUE[sha(text)]
    sents = [[s, sorted(v.get(norm(s), []))] for s in split(text)]
    bad = [s for s, vs in sents if not ok(s, vs)]
    if bad:
        return False, 'not passed by QA yet: "%s"' % bad[0]
    return True, sents


def choose(qs, v):
    """The first COUNT questions, in the file's order, that have an answer QA passed and no review found untrue."""
    chosen, left = [], []
    for q in qs:
        if len(chosen) == COUNT:
            break
        why = {}
        for version in ('Write', 'Say'):
            good, got = usable(q.get(version, ''), v) if q.get(version) else (False, 'none in the file')
            if good:
                chosen.append({'n': q['n'], 'raised': q['raised'], 'question': q['question'], 'version': version,
                               'why': ('its written answer %s' % why['Write']) if version == 'Say' else None,
                               'answer': q[version], 'sentences': got})
                break
            why[version] = got
        else:
            left.append({'n': q['n'], 'question': q['question'],
                         'reason': 'written answer: %s; spoken answer: %s' % (why['Write'], why['Say'])})
    return chosen, left


def block(snap):
    out = ['']
    for q in snap['questions']:
        out.append('    <h2 id="q%d">%s</h2>' % (q['n'], escape(q['question'], quote=False)))
        out.append('    <p>%s</p>' % escape(q['answer'], quote=False))
    return '\n'.join(out) + '\n    '


def snapshot():
    text = open(SRC, encoding='utf-8').read()
    qs = parse(text)
    order = [q['raised'] for q in qs]
    if order != sorted(order, reverse=True):
        sys.exit('make_questions: the file is no longer in the panel\'s order; nothing written')
    chosen, left = choose(qs, verdicts())
    if len(chosen) != COUNT:
        sys.exit('make_questions: only %d questions have answers QA passed; nothing written' % len(chosen))
    return {
        'source': REL,
        'source_sha256': hashlib.sha256(text.encode('utf-8')).hexdigest(),
        'source_written': datetime.fromtimestamp(os.path.getmtime(SRC)).strftime('%d %b %Y %H:%M'),
        'qa_table': 'merchient-qa/state/cleanup/judged.tsv',
        'qa_read': datetime.now().strftime('%d %b %Y %H:%M'),
        'questions': chosen,
        'left_out': left,
    }


def source_notes(snap):
    notes = []
    if not os.path.exists(SRC):
        notes.append('the content lane\'s hard-questions file is not on this computer; the site\'s copy was checked alone')
    else:
        qs = {q['n']: q for q in parse(open(SRC, encoding='utf-8').read())}
        for q in snap['questions']:
            now = qs.get(q['n'], {})
            if now.get('question') != q['question'] or now.get(q['version']) != q['answer']:
                notes.append('question %d changed in the content lane\'s file' % q['n'])
        if os.path.exists(QA):
            now, _left = choose(parse(open(SRC, encoding='utf-8').read()), verdicts())
            if [(q['n'], q['version']) for q in now] != [(q['n'], q['version']) for q in snap['questions']]:
                notes.append('with QA\'s table as it is now, the page would take %s' % ', '.join(
                    '%d%s' % (q['n'], '*' if q['version'] == 'Say' else '') for q in now))
    if os.path.exists(QA):
        v = verdicts()
        for q in snap['questions']:
            bad = [s for s, _vs in q['sentences'] if not ok(s, sorted(v.get(norm(s), [])))]
            if bad:
                notes.append('QA\'s table no longer passes, in question %d: %s' % (q['n'], ' | '.join(bad)))
    if not notes:
        return None
    return ('make_questions note: %s. The page keeps what tools/questions.json holds, which the checks passed. To take '
            'the new one: python3 -I tools/make_questions.py, then python3 tools/check.py and the evidence review.'
            % '; '.join(notes))


def main(argv):
    if '--check' in argv:
        snap = json.load(open(SNAP, encoding='utf-8'))
        page = open(PAGE, encoding='utf-8').read()
        problems = []
        m = BLOCK.search(page)
        if not m or m.group(2) != block(snap):
            problems.append('the page\'s questions are not what tools/questions.json gives: run python3 -I tools/make_questions.py')
        if len(snap['questions']) != COUNT:
            problems.append('%d questions, not %d' % (len(snap['questions']), COUNT))
        for q in snap['questions']:
            if ' '.join(s for s, _v in q['sentences']) != q['answer']:
                problems.append('question %d: its sentences are not its answer' % q['n'])
            bad = [s for s, vs in q['sentences'] if not ok(s, vs)]
            if bad:
                problems.append('question %d: no passing QA verdict for: %s' % (q['n'], ' | '.join(bad)))
            if sha(q['answer']) in UNTRUE:
                problems.append('question %d: an answer a review found untrue: %s' % (q['n'], UNTRUE[sha(q['answer'])]))
        ns = sorted([q['n'] for q in snap['questions']] + [l['n'] for l in snap['left_out']])
        if ns != list(range(1, snap['questions'][-1]['n'] + 1)) or any(not l.get('reason') for l in snap['left_out']):
            problems.append('every question up to the last one used is on the page or waits with a reason')
        for p in problems:
            print('FAIL  ' + p)
        n = sum(len(q['sentences']) for q in snap['questions'])
        print('make_questions --check: %d questions (%s; * spoken), %d sentences, each word for word with a passing QA '
              'verdict; waiting: %s; %s' % (len(snap['questions']), ', '.join('%d%s' % (q['n'], '*' if q['version'] == 'Say' else '')
                                                                        for q in snap['questions']),
                                    n, ', '.join(str(l['n']) for l in snap['left_out']) or 'none',
                                    'all well' if not problems else '%d problem(s)' % len(problems)))
        note = source_notes(snap)
        if note:
            print(note)
        return 1 if problems else 0
    if not (os.path.exists(SRC) and os.path.exists(QA)):
        print('make_questions: the content lane\'s file or QA\'s table is not on this computer; nothing written')
        return 1
    snap = snapshot()
    page = open(PAGE, encoding='utf-8').read()
    m = BLOCK.search(page)
    if not m:
        sys.exit('make_questions: questions/index.html needs one <!-- questions --> ... <!-- /questions --> pair')
    with open(SNAP, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(snap, f, indent=1, ensure_ascii=False)
        f.write('\n')
    page = page[:m.start(2)] + block(snap) + page[m.end(2):]
    with open(PAGE, 'w', encoding='utf-8', newline='\n') as f:
        f.write(page)
    print('make_questions: %d questions (%s; * spoken) from %s, written %s; waiting %s'
          % (COUNT, ', '.join('%d%s' % (q['n'], '*' if q['version'] == 'Say' else '') for q in snap['questions']),
             REL, snap['source_written'],
             ', '.join(str(l['n']) for l in snap['left_out']) or 'none'))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
