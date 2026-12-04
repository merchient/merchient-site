#!/usr/bin/env python3
"""Every sentence of the trust pages, traced (paste R3, 4 Dec 2026).

    python3 -I tools/trust_check.py

/your-data/ and /terms/ may say only what a file says, or "not yet". For each page, TRACE lists every sentence of its
<main> (headings aside) with its kind:
  - 'source': one or more (file, quote) pairs; the quote must be in that file (spaces and case aside);
  - 'not yet': the sentence says what we do not have, and must contain "yet";
  - 'frame': it claims nothing (a lede, a link's words).
A promise also lists FACTS: the words the accounts lane's data sheet must hold for the page to say it (any one of each
group). Exam 1 of R3: no page promises what the data sheet does not.

It fails (exit 1) on a sentence of a page that TRACE does not list, a sentence TRACE lists that the page no longer
holds, a 'not yet' sentence without "yet", and, once the data sheet exists, a promise whose facts it does not hold.
A quote that is no longer in its file (another lane changed it) or a missing data sheet is a note: it never stops a
push, and prepush.py prints it.
"""
import glob
import os
import re
import sys
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CODE = os.path.join(os.path.expanduser('~'), 'code')
P = os.path.join(CODE, 'merchient-emailkit', 'out', 'pastes', '2026-12-04')
AUDIT = os.path.join(P, 'AUDIT-changes.md')
K4 = os.path.join(P, 'K4-site-cleanup.md')
R3 = os.path.join(P, 'R3-site.md')
R3A = os.path.join(P, 'R3-accounts.md')
GATE = os.path.join(CODE, 'merchient-emailkit', 'out', 'K12-gate.md')
TEN = os.path.join(CODE, 'merchient-qa', 'state', 'cleanup', 'r2-ten-changes.md')
PLACES = os.path.join(CODE, 'merchient-desk', 'config', 'places.json')
DESK = os.path.join(CODE, 'merchient-desk', 'desk', 'samplejobs', 'cli.py')
DEPLOY = os.path.join(CODE, 'merchient-app', 'docs', 'DEPLOY.md')
HOME = os.path.join(ROOT, 'index.html')
FOOTER = 'Merchient is the trade name of Orbline LLC, 30 N Gould St, Ste R, Sheridan, WY 82801, USA.'
DATA_SHEET_GLOB = os.path.join(CODE, 'merchient-accounts', '**', '*data*sheet*')

READ_BY = [(AUDIT, "read by our software, which runs on Anthropic's Claude AI service, and by Akhil")]
OUR_USE = [(K4, 'used only for your job, never sold, and deleted when you ask')]
AGREEMENT_FIRST = [(K4, 'confidentiality agreement first')]
CONSENT = [(os.path.join(ROOT, 'consent', 'index.html'), 'written consent')]
NO_BANK = [(R3, 'we never connect to a bank; we work from statements the firm sends')]

TRACE = {
    'your-data/index.html': [
        ('Where the files you send us sit, who reads them, how every copy is deleted, and what we do not have yet.',
         'frame', None, None),
        ("Your files are read by our software, which runs on Anthropic's Claude AI service, and by Akhil.",
         'source', READ_BY, [('Anthropic', 'Claude'), ('Akhil',)]),
        ('We use them only for your job and never sell them.', 'source', OUR_USE,
         [('only for', 'only to'), ('never sold', 'never sell', 'not sold', 'not sell')]),
        ('Akhil Varma, our founder, works from India.', 'source', [(K4, 'where Akhil works from (India)')], [('India',)]),
        ('Merchient is the trade name of Orbline LLC, registered in Wyoming, USA.', 'source',
         [(HOME, FOOTER), (R3A, 'Orbline LLC is a Wyoming company')], None),
        ('So the files you send are read outside the United States.', 'source',
         [(K4, 'where Akhil works from (India)')], [('India', 'outside the United States', 'outside the US')]),
        ('When you email them: in our mailbox (akhil@merchient.com), and in the inbox of Instantly, the service our emails '
         'to firms are sent through, where replies and their attachments also arrive.', 'source',
         [(AUDIT, "copies also sit in the mailbox and in Instantly's inbox"), (PLACES, "Instantly's inbox (Unibox)")],
         [('mailbox', 'inbox'), ('Instantly',)]),
        ('Once our handover link opens, and you use it: on its server (api.merchient.com, a Google Cloud machine).',
         'source', [(AUDIT, 'when it uses the handover link, on that host'), (DEPLOY, 'Google Cloud')],
         [('handover', 'upload link'), ('Google Cloud', 'api.merchient.com')]),
        ("While we work on them: on Akhil's computer, where our software reads them, and with Anthropic's Claude AI "
         'service, which our software sends them to for reading.', 'source',
         [(AUDIT, "read by our software, which runs on Anthropic's Claude AI service"),
          (PLACES, 'the job\'s agents read')], [('computer', 'Mac', 'laptop'), ('Anthropic',)]),
        ("Akhil's computer has no Time Machine backup, so no backup copy of your files sits there.", 'source',
         [(TEN, 'This Mac has no Time Machine backup')], [('backup',)]),
        ("What Anthropic keeps of your files, and whether it trains its models on them, is set by Anthropic's terms and "
         "our account's settings.", 'source',
         [(PLACES, "until Akhil confirms it from the account's terms and settings")], [('Anthropic',)]),
        ('We do not have that in writing yet, so we cannot tell you yet.', 'not yet',
         [(R3, 'we do not have that yet')], None),
        ('Your files are deleted when you ask.', 'source', OUR_USE, [('delet',)]),
        ('To ask, write to akhil@merchient.com and say which files or which job.', 'source',
         [(K4, 'how to ask for deletion')], [('akhil@merchient.com',)]),
        ("Deleting covers every copy we hold: in our mailbox, in Instantly's inbox, on the handover link's server and on "
         "Akhil's computer.", 'source',
         [(AUDIT, '"Deleted when you ask" must name and reach every one of those places'),
          (PLACES, '"key": "mailbox"'), (PLACES, '"key": "instantly"'), (PLACES, '"key": "handover"')],
         [('mailbox', 'inbox'), ('Instantly',), ('handover', 'upload link'), ('computer', 'Mac', 'laptop')]),
        ('A person deletes each one by hand, from a checklist of those places.', 'source',
         [(PLACES, 'prints them as a checklist'), (PLACES, 'records that a person deleted the files there')],
         [('checklist', 'by hand', 'a person')]),
        ('Nothing deletes on its own.', 'source', [(TEN, 'Nothing deletes on its own')], None),
        ('When every place on the checklist is confirmed, we email you one line: the date, and every place your files '
         'were kept.', 'source',
         [(PLACES, 'The line for the firm comes only when every place is confirmed, and names the places that held them'),
          (DESK, 'Your files were deleted on %s from every place we kept them')],
         [('confirm',), ('every place', 'each place', 'where')]),
        ('The most days we take is not in writing yet: our confidentiality agreement does not set it yet.', 'not yet',
         [(TEN, 'the deletion days')], None),
        ('If your files were seen or taken by someone who should not have them, how soon we tell you is not in writing '
         'yet: our confidentiality agreement has no such clause yet.', 'not yet', [(TEN, 'It has no breach clause')], None),
        ('We have no insurance yet: no E&O cover and no cyber cover.', 'not yet',
         [(R3, 'insurance (none yet, said plainly)')], None),
        ('We do not have a SOC 2 report yet either.', 'not yet',
         [(TEN, 'The site says there is no SOC 2 report or E&O cover')], None),
        ('If Akhil is away, new jobs pause until he is back.', 'source',
         [(R3, 'who covers if Akhil is away (new jobs pause; no backup person yet)')], [('pause',)]),
        ('There is no backup person yet.', 'not yet', [(R3, 'no backup person yet')], None),
        ('We sign a confidentiality agreement with your firm first.', 'source', AGREEMENT_FIRST,
         [('confidentiality agreement', 'confidentiality')]),
        ('Read our draft agreement.', 'frame', None, None),
        ("If a file holds a tax client's information, US rules may require that client's written consent before it goes "
         'to someone outside the United States.', 'source', CONSENT, None),
        ('Client consent.', 'frame', None, None),
        ('Covering names is one precaution, not the whole answer.', 'source',
         [(R3, '"Names covered" is described as what it is, one precaution, never as the privacy answer')], None),
        ('How to cover names.', 'frame', None, None),
        ('We never connect to a bank.', 'source', NO_BANK, [('bank',)]),
        ('We work from the statements you send.', 'source', NO_BANK, [('statement',)]),
        ('Nothing goes to your client from us.', 'source', [(HOME, 'Your reviewer approves every result')], None),
        ('This site sets no cookies.', 'source', [(os.path.join(ROOT, 'privacy', 'index.html'), 'no cookies')], None),
        ('It has no forms and no trackers.', 'source', [(os.path.join(ROOT, 'privacy', 'index.html'), 'no forms')], None),
        ('See Privacy.', 'frame', None, None),
    ],
    'terms/index.html': [
        ('Draft: to be read by a lawyer before use.', 'source', [(R3, 'with the draft banner until a lawyer')], None),
        ('This is not legal advice.', 'frame', None, None),
        ('How we work with your firm, in plain words.', 'frame', None, None),
        ('Merchient is the trade name of Orbline LLC, registered in Wyoming, USA.', 'source',
         [(HOME, FOOTER), (R3A, 'Orbline LLC is a Wyoming company')], None),
        ('Akhil Varma, our founder, reads every result himself.', 'source', [(AUDIT, 'Akhil reads every result himself')],
         None),
        ('Three months of one client, from the bank and card statements and your chart of accounts, names covered.',
         'source', [(AUDIT, 'Three months of one client, from the bank and card statements alone plus the firm')], None),
        ('The result comes back within 48 hours.', 'source', [(AUDIT, 'The result comes back within 48 hours')], None),
        ('The clock stops while we wait on you.', 'source', [(AUDIT, 'the clock stops while we wait on the firm')], None),
        ('The test is at no charge.', 'source', [(R3, 'at no charge')], None),
        ('After the test you owe us nothing, and you are under no obligation to send us more work.', 'source',
         [(R3, 'no obligation after it')], None),
        ('The full catch-up is the paid work that follows the test, priced per month behind.', 'source',
         [(AUDIT, 'is the paid work that follows'), (AUDIT, 'The unit is **per month behind**')], None),
        ('The price comes in writing with the test result.', 'source', [(GATE, "say 'in writing with the test result'")],
         None),
        ('Your reviewer approves every result.', 'source', [(HOME, 'Your reviewer approves every result')], None),
        ('Nothing goes to your client from us.', 'source', [(HOME, 'Your reviewer approves every result')], None),
        ('We sign a confidentiality agreement with your firm first.', 'source', AGREEMENT_FIRST,
         [('confidentiality agreement', 'confidentiality')]),
        ('Read our draft agreement.', 'frame', None, None),
        ("If a file holds a tax client's information, US rules may require that client's written consent before it goes "
         'to someone outside the United States.', 'source', CONSENT, None),
        ('Client consent.', 'frame', None, None),
        ('We never connect to a bank.', 'source', NO_BANK, [('bank',)]),
        ('We work from the statements you send.', 'source', NO_BANK, [('statement',)]),
        ('We use your files only for your job and never sell them.', 'source', OUR_USE,
         [('only for', 'only to'), ('never sold', 'never sell', 'not sold', 'not sell')]),
        ('They are deleted when you ask, from every place a copy sits.', 'source',
         [(AUDIT, '"Deleted when you ask" must name and reach every one of those places')], [('delet',)]),
        ('Your data says where those places are and who reads the files.', 'frame', None, None),
    ],
}
# Lines build.py writes from its config: allowed as they come (the price only when PRICE_PER_MONTH_BEHIND holds one).
BUILT = (re.compile(r'The price: \$[\d,]+ per month behind\.'), re.compile(r'The three-month test is at no charge\.'))


class Main(HTMLParser):
    """The sentences of <main>, headings aside; <strong> lead-ins ("When you email them:") stay in their sentence."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.depth, self.head, self.blocks, self.cur = 0, 0, [], []

    def handle_starttag(self, tag, attrs):
        if tag == 'main':
            self.depth += 1
        if self.depth and tag in ('h1', 'h2', 'h3'):
            self.head += 1
        if self.depth and tag in ('p', 'li'):
            self.flush()

    def handle_endtag(self, tag):
        if self.depth and tag in ('h1', 'h2', 'h3'):
            self.head -= 1
        if self.depth and tag in ('p', 'li', 'ul', 'main'):
            self.flush()
        if tag == 'main':
            self.depth -= 1

    def handle_data(self, data):
        if self.depth and not self.head:
            self.cur.append(data)

    def flush(self):
        text = ' '.join(''.join(self.cur).split())
        if text:
            self.blocks.append(text)
        self.cur = []


def sentences(path):
    m = Main()
    m.feed(open(path, encoding='utf-8').read())
    out = []
    for block in m.blocks:
        out += [s for s in re.split(r'(?<=[.!?])\s+(?=[A-Z0-9])', block) if s]
    return out


def norm(s):
    return ' '.join(s.replace('’', "'").split()).lower()


def data_sheet():
    found = [f for f in glob.glob(DATA_SHEET_GLOB, recursive=True)
             if os.path.isfile(f) and os.path.splitext(f)[1].lower() in ('.md', '.txt', '.html') and '/.git/' not in f]
    return max(found, key=os.path.getmtime) if found else None


def main(argv):
    fails, notes, promises, traced = [], [], [], 0
    texts = {}
    for page, rows in TRACE.items():
        have = sentences(os.path.join(ROOT, page))
        listed = {r[0] for r in rows}
        for s in have:
            if s not in listed and not any(b.fullmatch(s) for b in BUILT):
                fails.append('%s: a sentence with no trace: %r' % (page, s))
        for sentence, kind, sources, facts in rows:
            if sentence not in have:
                fails.append('%s: TRACE lists a sentence the page no longer holds: %r' % (page, sentence))
                continue
            traced += 1
            if kind == 'not yet' and 'yet' not in sentence:
                fails.append('%s: a "not yet" sentence without "yet": %r' % (page, sentence))
            for path, quote in (sources or []):
                if not os.path.exists(path):
                    notes.append('%s: the source of %r is not on this computer (%s)' % (page, sentence[:50], path))
                    continue
                if path not in texts:
                    texts[path] = norm(open(path, encoding='utf-8', errors='replace').read())
                if norm(quote) not in texts[path]:
                    notes.append('%s: %r no longer holds the quote %r (for %r)' % (
                        page, path.replace(os.path.expanduser('~'), '~'), quote, sentence[:50]))
            if facts:
                promises.append((page, sentence, facts))
    sheet = data_sheet()
    compared = 0
    if sheet:
        body = norm(open(sheet, encoding='utf-8', errors='replace').read())
        for page, sentence, facts in promises:
            missing = [g for g in facts if not any(norm(f) in body for f in g)]
            compared += 1
            if missing:
                fails.append('%s promises what the data sheet (%s) does not hold: %r lacks %s' % (
                    page, sheet.replace(os.path.expanduser('~'), '~'), sentence,
                    ' and '.join('/'.join(g) for g in missing)))
    else:
        notes.append('the accounts lane\'s data sheet does not exist yet (%s): %d promise sentences not compared' % (
            DATA_SHEET_GLOB.replace(os.path.expanduser('~'), '~'), len(promises)))
    for f in fails:
        print('FAIL  ' + f)
    for n in notes:
        print('trust_check note: ' + n)
    print('trust_check: %d sentences traced on %d pages; %d promises%s; %d failure(s), %d note(s)' % (
        traced, len(TRACE), len(promises),
        ' compared with the data sheet' if sheet else ' (no data sheet yet)', len(fails), len(notes)))
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
