"""The trace of every sentence on /your-data/ and /terms/: what tools/trust_check.py checks (paste R3, 4 Dec 2026).

Each row: (the sentence, its kind, [(source file, quote)], FACTS).
  kind 'source': the quotes must be in their files; 'not yet': the sentence says what we do not have, with "yet";
  'frame': it claims nothing (a lede, a link's words).
  FACTS: for a promise, the words the accounts lane's data sheet must hold (any one of each group), or None.
A source is evidence that the sentence is true (a lane's code or config, QA's checks, the research lane's reading of
Anthropic's pages, QA's verdict), or Akhil's own decision in a paste; a rule or a request is not evidence (R3's review).
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CODE = os.path.join(os.path.expanduser('~'), 'code')
P = os.path.join(CODE, 'merchient-emailkit', 'out', 'pastes', '2026-12-04')
AUDIT = os.path.join(P, 'AUDIT-changes.md')
K4 = os.path.join(P, 'K4-site-cleanup.md')
R3 = os.path.join(P, 'R3-site.md')
R3A = os.path.join(P, 'R3-accounts.md')
K12V = os.path.join(CODE, 'merchient-emailkit', 'out', 'K12-verdict.md')
TEN = os.path.join(CODE, 'merchient-qa', 'state', 'cleanup', 'r2-ten-changes.md')
HQ = os.path.join(CODE, 'merchient-qa', 'state', 'cleanup', 'hard-questions.md')
RES = os.path.join(CODE, 'merchient-research', 'out', '2026-12-05-r3', '01-anthropic-terms.md')
PLACES = os.path.join(CODE, 'merchient-desk', 'config', 'places.json')
DESK = os.path.join(CODE, 'merchient-desk', 'desk', 'samplejobs', 'cli.py')
DEPLOY = os.path.join(CODE, 'merchient-app', 'docs', 'DEPLOY.md')
HOME = os.path.join(ROOT, 'index.html')
NDA = os.path.join(ROOT, 'nda', 'index.html')
PRIVACY = os.path.join(ROOT, 'privacy', 'index.html')
FOOTER = 'Merchient is the trade name of Orbline LLC, 30 N Gould St, Ste R, Sheridan, WY 82801, USA.'

READ_BY = [(AUDIT, "read by our software, which runs on Anthropic's Claude AI service, and by Akhil")]
NEVER_SOLD = [(K4, 'never sold')]
AGREEMENT_FIRST = [(K4, 'confidentiality agreement first'), (K12V, 'We sign an NDA first')]
CONSENT = [(os.path.join(ROOT, 'consent', 'index.html'), 'written consent')]
NO_BANK = [(R3, 'we never connect to a bank; we work from statements the firm sends')]
WYOMING = [(HOME, FOOTER), (R3A, 'Orbline LLC is a Wyoming company')]
NO_CLIENT = [(K12V, 'Nothing goes to your client: holds while no lane writes to a client')]
CHECKLIST = [(PLACES, 'prints them as a checklist'), (PLACES, 'records that a person deleted the files there')]

TRACE = {
    'your-data/index.html': [
        ('Where the files you send us sit, who reads them, what Anthropic keeps, how your files are deleted, and what we '
         'do not have yet.', 'frame', None, None),
        ("Your files are read by our software, which runs on Anthropic's Claude AI service, and by Akhil.",
         'source', READ_BY, [('Anthropic', 'Claude'), ('Akhil',)]),
        ('We never sell them.', 'source', NEVER_SOLD, [('never sold', 'never sell', 'not sold', 'not sell')]),
        ('Akhil Varma, our founder, works from India.', 'source',
         [(K4, 'where Akhil works from (India)'), (K12V, 'Akhil works from India: true')], [('India',)]),
        ('Merchient is the trade name of Orbline LLC, registered in Wyoming, USA.', 'source', WYOMING, None),
        ('So the files you send are read outside the United States.', 'source',
         [(K12V, 'Akhil works from India: true')], [('India', 'outside the United States', 'outside the US')]),
        ('When you email them: in the mailbox you wrote to, and in the inbox of Instantly, the service our emails to '
         'firms are sent through, where replies and their attachments also arrive.', 'source',
         [(PLACES, 'the mailbox the firm emailed'), (PLACES, "Instantly's inbox (Unibox): the same email and attachments")],
         [('mailbox', 'inbox'), ('Instantly',)]),
        ('Once our handover link opens, and you use it: on its server (api.merchient.com, a Google Cloud machine).',
         'source', [(K12V, 'Handover files would sit on api.merchient.com, a Google Cloud machine'), (DEPLOY, 'Google Cloud')],
         [('handover', 'upload link'), ('Google Cloud', 'api.merchient.com')]),
        ("While we work on them: on Akhil's computer, where our software reads them, and with Anthropic's Claude AI "
         'service, which our software sends them to for reading.', 'source',
         [(AUDIT, "read by our software, which runs on Anthropic's Claude AI service"), (PLACES, "the job's agents read")],
         [('computer', 'Mac', 'laptop'), ('Anthropic',)]),
        ("Akhil's computer has no Time Machine backup, and the job files sit outside iCloud Drive.", 'source',
         [(HQ, 'No Time Machine backup is configured.'), (HQ, 'outside iCloud Drive')], [('Time Machine', 'backup',)]),
        ("This is from Anthropic's public pages, as read on 4 December 2026.", 'source',
         [(RES, 'Read 4 Dec 2026, 18:45 to 18:48 IST')], None),
        ('It is not legal advice.', 'source', [(RES, 'This is a reading of public pages, not legal advice.')], None),
        ("Our software reaches Anthropic's Claude service through a Claude login on Akhil's computer, not an API key, so "
         "Anthropic's consumer terms apply.", 'source',
         [(RES, "using this Mac's existing Claude login: no API key"), (RES, 'the consumer terms')],
         [('consumer',), ('login', 'no API key')]),
        ("Under those terms, when the account's setting for model improvement is off, Anthropic keeps what is sent for 30 "
         'days and does not train on it.', 'source',
         [(RES, "Users who don't allow data use for model improvement: 30-day retention period"),
          (RES, 'Anthropic does not train on the sessions')], [('30 days', '30-day')]),
        ("A session that Anthropic's safety systems flag is kept for up to 2 years and may be used for training even then.",
         'source', [(RES, 'We retain inputs and outputs for up to 2 years'),
                    (RES, 'Even if you opt out, we will use Materials for model training when')], [('2 years', 'flag')]),
        ('When the setting is on, what is sent may be used for training and kept for up to 5 years.', 'source',
         [(RES, 'Users who allow data use for model improvement: 5-year retention period')], [('5 years', '5-year')]),
        ('Akhil has not confirmed in writing yet which way the setting is, so we cannot tell you yet whether Anthropic may '
         'train on your files.', 'not yet', [(PLACES, "until Akhil confirms it from the account's terms and settings")],
         None),
        ('On this kind of account there is no data processing agreement with Anthropic.', 'source',
         [(RES, 'has no data processing agreement and no zero retention')], [('data processing',)]),
        ('Claude Code, the software our jobs use, also keeps a plain-text record of each session on Akhil\'s computer for '
         '30 days.', 'source', [(RES, 'Claude Code itself keeps every session transcript')], [('transcript', 'session record')]),
        ('Your files are deleted when you ask.', 'source', [(K4, 'deleted when you ask')], [('delet',)]),
        ('To ask, write to akhil@merchient.com and say which files or which job.', 'source',
         [(K4, 'how to ask for deletion')], [('akhil@merchient.com',)]),
        ("Deleting covers the copies on our checklist: in the mailbox you wrote to, in Instantly's inbox, on the handover "
         "link's server and on Akhil's computer.", 'source',
         [(PLACES, '"key": "mailbox"'), (PLACES, '"key": "instantly"'), (PLACES, '"key": "handover"')],
         [('mailbox', 'inbox'), ('Instantly',), ('handover', 'upload link'), ('computer', 'Mac', 'laptop')]),
        ('A person deletes each one by hand, from that checklist.', 'source', CHECKLIST,
         [('checklist', 'by hand', 'a person')]),
        ('Nothing deletes on its own.', 'source', [(TEN, 'Nothing deletes on its own')], None),
        ("Not on the checklist yet: the answers from the AI service that our software saves on Akhil's computer, and "
         "Claude Code's session records there.", 'not yet',
         [(HQ, 'is not on the checklist'), (RES, 'Claude Code itself keeps every session transcript')], None),
        ('Anthropic keeps its copy on its own terms, above.', 'source', [(RES, 'the consumer terms')], None),
        ("The rules we learn about your client's payees, kept for the next job, stay unless you ask for those to go too.",
         'source', [(DESK, 'for the next job) stay in'), (DESK, 'If the firm asked for everything to go')], None),
        ('When every place on the checklist is confirmed, Akhil sends you one line: the date your files were deleted from '
         'our computer, and the places we deleted them from.', 'source',
         [(PLACES, 'The line for the firm comes only when every place is confirmed, and names the places that held them'),
          (DESK, 'Your files were deleted on %s from every place we kept them')], [('confirm',)]),
        ('Until Akhil confirms what Anthropic keeps, that line says nothing about Anthropic.', 'source',
         [(PLACES, "until then the firm's line says nothing about it")], None),
        ('The most days we take is not in writing yet: our confidentiality agreement does not set it yet.', 'not yet',
         [(TEN, 'the deletion days')], None),
        ('If your files were seen or taken by someone who should not have them, how soon we tell you is not in writing '
         'yet: our confidentiality agreement has no such clause yet.', 'not yet', [(TEN, 'It has no breach clause')], None),
        ('We have no insurance yet: no E&O cover and no cyber cover.', 'not yet',
         [(R3, 'insurance (none yet, said plainly)')], None),
        ('We do not have a SOC 2 report yet either.', 'not yet', [(K12V, 'No SOC 2 or E&O yet: true')], None),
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
        ('Nothing goes to your client from us.', 'source', NO_CLIENT, None),
        ('This site sets no cookies.', 'source', [(PRIVACY, 'no cookies')], None),
        ('It has no forms and no trackers.', 'source', [(PRIVACY, 'no forms')], None),
        ('See Privacy.', 'frame', None, None),
    ],
    'terms/index.html': [
        ('Draft: to be read by a lawyer before use.', 'source', [(R3, 'with the draft banner until a lawyer')], None),
        ('This is not legal advice.', 'frame', None, None),
        ('How we work with your firm, in plain words.', 'frame', None, None),
        ('Merchient is the trade name of Orbline LLC, registered in Wyoming, USA.', 'source', WYOMING, None),
        ('Three months of one client, from the bank and card statements and your chart of accounts, names covered.',
         'source', [(AUDIT, 'Three months of one client, from the bank and card statements alone plus the firm')], None),
        ('The result comes back within 48 hours of your files and the signed agreement reaching us.', 'source',
         [(AUDIT, 'The result comes back within 48 hours'), (K12V, 'Within 48 hours')], None),
        ('The clock stops while we wait on you.', 'source', [(AUDIT, 'the clock stops while we wait on the firm')], None),
        ('Akhil Varma, our founder, reads every result himself, so we take a limited number of jobs each week.', 'source',
         [(AUDIT, 'Akhil reads every result himself'), (K12V, 'So we take a limited number of jobs each week')], None),
        ('The test is at no charge.', 'source', [(R3, 'at no charge'), (K12V, 'The test is at no charge.')], None),
        ('After the test you pay us nothing, and you are under no obligation to send us more work.', 'source',
         [(R3, 'no obligation after it'), (NDA, 'does not oblige either of us to do business')], None),
        ('The full catch-up is the paid work that follows the test, priced per month behind.', 'source',
         [(AUDIT, 'is the paid work that follows'), (AUDIT, 'The unit is **per month behind**')], None),
        ('Your reviewer approves every result.', 'source',
         [(K12V, "The firm's reviewer approves: holds while results go only to the firm")], None),
        ('Nothing goes to your client from us.', 'source', NO_CLIENT, None),
        ('We sign a confidentiality agreement with your firm first.', 'source', AGREEMENT_FIRST,
         [('confidentiality agreement', 'confidentiality')]),
        ('Read our draft agreement.', 'frame', None, None),
        ("If a file holds a tax client's information, US rules may require that client's written consent before it goes "
         'to someone outside the United States.', 'source', CONSENT, None),
        ('Client consent.', 'frame', None, None),
        ('We never connect to a bank.', 'source', NO_BANK, [('bank',)]),
        ('We work from the statements you send.', 'source', NO_BANK, [('statement',)]),
        ('We never sell your files.', 'source', NEVER_SOLD, [('never sold', 'never sell', 'not sold', 'not sell')]),
        ("Our software sends them to Anthropic's Claude AI service, which keeps them on its own terms.", 'source',
         [(AUDIT, "read by our software, which runs on Anthropic's Claude AI service"), (RES, 'the consumer terms')],
         [('Anthropic',)]),
        ('When you ask, we delete the copies on our checklist.', 'source', CHECKLIST, [('checklist', 'by hand')]),
        ('Your data names those places, what Anthropic keeps, and what is not on the checklist yet.', 'frame', None, None),
    ],
}
