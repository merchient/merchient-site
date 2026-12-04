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

The questions keep the content lane's order (by how often its panel of simulated readers raised each one). Each answer is
the file's written answer ("Write", for an email), word for word. Where that answer is no longer true today, the spoken
answer ("Say") is used if it is, and if neither is, the question is left out and the next one comes in; SAY and LEFT_OUT
give each reason. A sentence passes when every row QA's judged table holds for it, in that file, is 'true and shown',
'a promise we can keep' or 'not a claim'.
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
SAY = {  # question -> why its written answer is not used (R5's evidence review, 4 Dec 2026, 23:20)
    3: "its written answer says 'What Anthropic keeps: we do not have that yet'; section 8 of our agreement (/nda/) now "
       "says what Anthropic keeps under each of its terms, so the spoken answer, which does not say it, is used",
    7: "its written answer says machine time is 1 to 3 minutes for three months; /proof/ shows up to 3.7 minutes from "
       "papers to a checked result, so the spoken answer, which gives no figure, is used",
    12: "its written answer promises 'the comparison page', which is made only when the firm sends its own finished "
        "books, and no page of the site names it; the spoken answer says the firm checks us against its own books",
    18: "its written answer ends 'on your own client, against your own books', which holds only for a client whose "
        "catch-up the firm already finished; the spoken answer says to choose that client to check us",
}
LEFT_OUT = {  # question -> why neither answer is used
    5: "both answers say what Anthropic keeps is not known yet ('What Anthropic keeps: we do not have that yet'; 'What "
       "Anthropic keeps, and how long: we do not have that yet'); section 8 of our agreement now says it under each of "
       "Anthropic's terms",
    9: "both answers say our confidentiality agreement still has blanks; the agreement on /nda/ (the accounts lane's, "
       "R4) has none",
    10: "its written answer gives a three-month range (99.83 to 100 percent of lines) that /proof/'s three-month sets "
        "(98.24 to 99.83 percent) no longer support, and a full-year figure (83.6 percent) /proof/ does not show; and its "
        "spoken answer promises our categories next to the firm's, which needs the firm's own finished books",
    13: "both answers say a practice result carried 5 to 14 questions; the practice lane's results carry 5 to 17",
    14: "both answers say 'What Anthropic keeps: we do not have that yet'; section 8 of our agreement now says it "
        "under each of Anthropic's terms",
    17: "both answers say a fixed number of days in the agreement and what Anthropic keeps are not there yet; the "
        "agreement now says 7 days (section 7) and what Anthropic keeps (section 8)",
}
# The content lane rewrites these, QA passes them, and they come in again: python3 -I tools/make_questions.py.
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


def verdicts():
    """QA's verdicts on the hard-questions file, by sentence."""
    out = {}
    for row in open(QA, encoding='utf-8'):
        c = row.rstrip('\n').split('\t')
        if len(c) >= 6 and c[1] == REL:
            out.setdefault(norm(c[5]), set()).add(c[4])
    return out


def choose(qs, v):
    """The first COUNT questions by the file's order, with the answer used and QA's verdicts on its sentences."""
    chosen, left = [], []
    for q in qs:
        if len(chosen) == COUNT:
            break
        if q['n'] in LEFT_OUT:
            left.append({'n': q['n'], 'question': q['question'], 'reason': LEFT_OUT[q['n']]})
            continue
        version = 'Say' if q['n'] in SAY else 'Write'
        answer = q[version]
        sents = [[s, sorted(v.get(norm(s), []))] for s in split(answer)]
        bad = [s for s, vs in sents if not ok(s, vs)]
        if bad:
            sys.exit('make_questions: question %d: no passing QA verdict for: %s' % (q['n'], ' | '.join(bad)))
        chosen.append({'n': q['n'], 'raised': q['raised'], 'question': q['question'], 'version': version,
                       'why': SAY.get(q['n']), 'answer': answer, 'sentences': sents})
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
        firsts = [n for n in sorted(qs) if n not in LEFT_OUT][:COUNT]
        if firsts != [q['n'] for q in snap['questions']]:
            notes.append('the content lane\'s first %d questions are now %s' % (COUNT, firsts))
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
            if (q['version'] == 'Say') != (q['n'] in SAY):
                problems.append('question %d: the %s answer is used, against SAY' % (q['n'], q['version']))
        if [l['n'] for l in snap['left_out']] != sorted(n for n in LEFT_OUT if n < snap['questions'][-1]['n']):
            problems.append('the questions left out are not LEFT_OUT\'s')
        for p in problems:
            print('FAIL  ' + p)
        n = sum(len(q['sentences']) for q in snap['questions'])
        print('make_questions --check: %d questions (%s), %d sentences, each word for word with a passing QA verdict; '
              'left out: %s; %s' % (len(snap['questions']), ', '.join('%d%s' % (q['n'], '*' if q['version'] == 'Say' else '')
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
    print('make_questions: %d questions (%s) from %s, written %s; left out %s'
          % (COUNT, ', '.join(str(q['n']) for q in snap['questions']), REL, snap['source_written'],
             ', '.join(str(l['n']) for l in snap['left_out']) or 'none'))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
