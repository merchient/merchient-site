"""The trace of every sentence on /your-data/ and /terms/: what tools/trust_check.py checks (paste R3, 4 Dec 2026).

Each row: (the sentence, its kind, [(source file, quote)], FACTS).
  kind 'source': the quotes must be in their files; 'not yet': the sentence says what we do not have, with "yet";
  'frame': it claims nothing (a lede, a link's words).
  FACTS: for a promise about the files, the words the accounts lane's data sheet must hold (any one of each group).
  None: not a promise about the files, or outside the data sheet's scope (each such promise is listed in R3's report).
A source is evidence that the sentence is true (a lane's code or config, QA's checks, the research lane's reading of
Anthropic's pages, the accounts lane's agreement and data sheet, QA's verdict), or Akhil's own decision in a paste.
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
ACC = os.path.join(CODE, 'merchient-accounts', 'out', 'cleanup')
DS = os.path.join(ACC, 'data-sheet', 'cleanup-data-sheet.txt')
DSS = os.path.join(ACC, 'data-sheet', 'data-sheet-sources.md')
AGR = os.path.join(ACC, 'agreement', 'cleanup-confidentiality-agreement.txt')
AGRC = os.path.join(CODE, 'merchient-accounts', 'config', 'cleanup-agreement.json')
RUNNER = os.path.join(CODE, 'merchient-practice', 'tools', 'agent_runner.py')
PLACES = os.path.join(CODE, 'merchient-desk', 'config', 'places.json')
DESK = os.path.join(CODE, 'merchient-desk', 'desk', 'samplejobs', 'cli.py')
DEPLOY = os.path.join(CODE, 'merchient-app', 'docs', 'DEPLOY.md')
HOME = os.path.join(ROOT, 'index.html')
NDA = os.path.join(ROOT, 'nda', 'index.html')
PRIVACY = os.path.join(ROOT, 'privacy', 'index.html')
FOOTER = 'Merchient is the trade name of Orbline LLC, 30 N Gould St, Ste R, Sheridan, WY 82801, USA.'

READ_BY = [(AUDIT, "read by our software, which runs on Anthropic's Claude AI service, and by Akhil")]
AGREEMENT_FIRST = [(K4, 'confidentiality agreement first'), (K12V, 'We sign an NDA first')]
CONSENT = [(os.path.join(ROOT, 'consent', 'index.html'), 'written consent'), (DS, "may need the client's written consent")]
NO_BANK = [(R3, 'we never connect to a bank; we work from statements the firm sends')]
WYOMING = [(HOME, FOOTER), (R3A, 'Orbline LLC is a Wyoming company')]
NO_CLIENT = [(K12V, 'Nothing goes to your client: holds while no lane writes to a client')]
DRAFT = [(AGRC, '"lawyer_read_on": null')]

TRACE = {
    'your-data/index.html': [
        ('Where the files you send us sit, who reads them, what Anthropic keeps, how your files are deleted, what we do '
         'if something goes wrong, and what we do not have yet.', 'frame', None, None),
        ("Your files are read by our software, which runs on Anthropic's Claude AI service, and by Akhil.",
         'source', READ_BY + [(DS, "our software, which runs on Anthropic's Claude AI service, and Akhil Varma")],
         [('Anthropic',), ('Akhil',)]),
        ('No one else reads them.', 'source', [(DS, 'No one else.')], [('No one else',)]),
        ('Akhil Varma, our founder, works from India.', 'source',
         [(K12V, 'Akhil works from India: true'), (DS, 'by Akhil Varma in India')], [('India',)]),
        ('Merchient is the trade name of Orbline LLC, registered in Wyoming, USA.', 'source', WYOMING, None),
        ('So the files you send are read outside the United States.', 'source',
         [(K12V, 'Akhil works from India: true'), (DS, 'the files are read outside the United States')],
         [('outside the United States',)]),
        ('When you email them: in the mailbox you wrote to, and in the inbox of Instantly, the service our emails to '
         'firms are sent through, where replies and their attachments also arrive.', 'source',
         [(PLACES, 'the mailbox the firm emailed'), (PLACES, "Instantly's inbox (Unibox): the same email and attachments")],
         [('mailbox',), ('Instantly',)]),
        ('Once our handover link opens, and you use it: on its server (api.merchient.com, a Google Cloud machine).',
         'source', [(K12V, 'Handover files would sit on api.merchient.com, a Google Cloud machine'), (DEPLOY, 'Google Cloud')],
         [('api.merchient.com',), ('Not open yet',)]),
        ("While we work on them: on Akhil's computer, where our software reads them, and with Anthropic's Claude AI "
         'service, which our software sends them to for reading.', 'source',
         [(AUDIT, "read by our software, which runs on Anthropic's Claude AI service"), (PLACES, "the job's agents read")],
         [('one computer',), ('Anthropic',)]),
        ('The work is done on one computer, a Mac.', 'source', [(DS, 'on one computer, a Mac')], [('one computer, a Mac',)]),
        ('Its disk is encrypted (FileVault), and the job files sit outside iCloud Drive.', 'source',
         [(K12V, 'One computer, disk encrypted (FileVault on), job files outside iCloud Drive.'), (HQ, 'outside iCloud Drive')],
         [('FileVault',), ('outside iCloud Drive',)]),
        ('It has no Time Machine backup, so no backup copy exists to delete.', 'source',
         [(HQ, 'No Time Machine backup is configured.')], [('no Time Machine backup',)]),
        ("The job keeps no Claude session record on the computer, and moves anything else Claude leaves there into the "
         "job's folder, so deleting the job deletes it.", 'source',
         [(RUNNER, '--no-session-persistence'), (RUNNER, 'so that deleting the run folder deletes them'),
          (DSS, 'the job keeps no session transcript')], [('no session transcript',), ("job's folder",)]),
        ("This is from Anthropic's published terms, as read on 4 December 2026.", 'source',
         [(RES, 'Read 4 Dec 2026, 18:45 to 18:48 IST'), (AGR, "Anthropic's published terms, as we read them on 4 December 2026")],
         [('4 December 2026',)]),
        ('It is not legal advice.', 'source', [(RES, 'This is a reading of public pages, not legal advice.')], None),
        ("Today our software uses a Claude login on Akhil's computer, a personal-plan account, not an API key.", 'source',
         [(RES, "using this Mac's existing Claude login: no API key")], [('personal-plan',)]),
        ("Which terms your work runs under is not decided yet: that account's, or Anthropic's commercial terms.",
         'not yet', [(DS, 'not yet decided; the firm has it in writing before it sends any file'),
                     (AGR, 'This is the one point of this agreement still open')], None),
        ('Before you send any file, we tell you in writing which one, and that model training is turned off.', 'source',
         [(AGR, 'Before the Firm sends any file, we tell it in writing which one, and that model training is'),
          (DS, 'The firm has it in writing before it sends any file')], [('before it sends any file',)]),
        ('Send nothing until you have that in writing.', 'source',
         [(DS, 'the firm has it in writing before it sends any file')], None),
        ('On a personal-plan account with model training off, Anthropic does not train its models on what we send unless '
         'its safety systems flag a session.', 'source',
         [(AGR, 'Anthropic does not train its models on what we send'), (RES, 'Even if you opt out, we will use Materials for model training when')],
         [('no training on what we send unless its safety systems flag a session',)]),
        ('It keeps what we send for 30 days, up to 2 years if a session is flagged, and longer only for the law, a '
         'dispute or misuse.', 'source',
         [(AGR, 'keeps it 30 days (up to 2 years if a session is flagged'), (AGR, 'longer only for the law, a dispute or misuse'),
          (RES, 'as required by law, to resolve disputes, or as necessary to combat violations')],
         [('30 days',), ('2 years if flagged',)]),
        ('There is no data processing agreement.', 'source', [(RES, 'has no data processing agreement and no zero retention')],
         [('no data processing agreement',)]),
        ('Under its commercial terms, Anthropic may not train its models on what we send, handles it as our processor '
         'under a data processing addendum, and deletes it within 30 days, up to 2 years if a session is flagged.',
         'source', [(AGR, 'Anthropic may not train its models on what we send, handles it as our'),
                    (AGR, 'deletes it within 30 days (up to 2 years if a session is')],
         [('data processing addendum',), ('deleted within 30 days',)]),
        ('To ask us to delete your files, write to akhil@merchient.com and say which files or which job.', 'source',
         [(K4, 'how to ask for deletion'), (DS, 'akhil@merchient.com')], [('akhil@merchient.com',)]),
        ('We delete your files within 7 days of your written request, and in any case 30 days after the result goes '
         'back.', 'source',
         [(AGR, 'information within 7 days'), (AGR, "In any case we delete the Firm's files no later than 30 days"),
          (AGRC, '"deletion_days_after_request": 7')],
         [('within 7 days of a written request',), ('30 days after the result goes',)]),
        ('This is in the confidentiality agreement we send firms, a draft until a lawyer has read it.', 'source',
         [(AGR, 'returns or deletes the sender')] + DRAFT, None),
        ("Deleting covers the copies on our checklist: in the mailbox you wrote to, in Instantly's inbox, on the handover "
         "link's server and on Akhil's computer.", 'source',
         [(PLACES, '"key": "mailbox"'), (PLACES, '"key": "instantly"'), (PLACES, '"key": "handover"')],
         [('mailbox',), ('Instantly',), ('upload link',), ('computer',)]),
        ('Akhil deletes each one by hand, and we confirm each place to you in writing.', 'source',
         [(PLACES, 'records that a person deleted the files there'), (AGR, 'and confirms each place in writing')],
         [('Akhil deletes',), ('confirmed to the firm in writing',)]),
        ('Nothing deletes on its own.', 'source', [(TEN, 'Nothing deletes on its own')], [('Nothing deletes on its own',)]),
        ("Not on the checklist yet: the answers from the AI service that our software saves on Akhil's computer.",
         'not yet', [(HQ, 'is not on the checklist'), (DS, 'on the deletion checklist: not yet')], None),
        ("The rules we learn about your client's payees, kept for the next job, stay unless you ask for those to go too.",
         'source', [(DESK, 'for the next job) stay in'), (DESK, 'If the firm asked for everything to go')], None),
        ('If your files were seen or taken by someone who should not have them, we tell you in writing within 72 hours '
         'of learning it, with what we know then.', 'source',
         [(AGR, 'The receiver tells the sender in writing within 72 hours of learning'), (AGRC, '"breach_notice_hours": 72')],
         [('72 hours',)]),
        ('This is in the same draft agreement.', 'source', [(AGR, 'seen or taken by someone who should not have it')] + DRAFT,
         None),
        ('We have no insurance yet: no E&O cover and no cyber cover.', 'not yet',
         [(R3, 'insurance (none yet, said plainly)'), (DS, 'no professional liability (E&O) or cyber cover yet')], None),
        ('We do not have a SOC 2 report yet either.', 'not yet', [(K12V, 'No SOC 2 or E&O yet: true')], None),
        ('A written security plan: not yet.', 'not yet', [(DS, 'A written security plan: not yet.')], None),
        ('Two-factor sign-in on the mailbox, Instantly and the upload machine: not yet confirmed in writing.', 'not yet',
         [(DS, 'not yet confirmed in writing')], None),
        ('One person reads every result.', 'source', [(DS, 'one person reads every result')], [('one person reads every result',)]),
        ('If Akhil is ill or away, new jobs pause, and we tell you the day we can start.', 'source',
         [(R3, 'who covers if Akhil is away (new jobs pause; no backup person yet)'),
          (DS, 'new jobs pause and the firm is told the day we can start')], [('new jobs pause',), ('the day we can start',)]),
        ('A second person who can reach the files: not yet.', 'not yet',
         [(R3, 'no backup person yet'), (DS, 'A second person who can reach the files: not yet.')], None),
        ('We sign a confidentiality agreement with your firm first.', 'source', AGREEMENT_FIRST, None),
        ('Read our draft agreement.', 'frame', None, None),
        ("If a file holds a tax client's information, US rules may require that client's written consent before it goes "
         'to someone outside the United States.', 'source', CONSENT, [('written consent',)]),
        ('Client consent.', 'frame', None, None),
        ('Covering names is one precaution, not the whole answer.', 'source',
         [(R3, '"Names covered" is described as what it is, one precaution, never as the privacy answer')], None),
        ('How to cover names.', 'frame', None, None),
        ('We never connect to a bank.', 'source', NO_BANK, None),
        ('We work from the statements you send.', 'source', NO_BANK, None),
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
         [(AUDIT, 'Akhil reads every result himself'), (K12V, 'So we take a limited number of jobs each week')],
         [('reads every result',)]),
        ('The test is at no charge.', 'source', [(R3, 'at no charge'), (K12V, 'The test is at no charge.')], None),
        ('After the test you pay us nothing, and you are under no obligation to send us more work.', 'source',
         [(R3, 'no obligation after it'), (NDA, 'does not oblige either of us to do business')], None),
        ('The full catch-up is the paid work that follows the test, priced per month behind.', 'source',
         [(AUDIT, 'is the paid work that follows'), (AUDIT, 'The unit is **per month behind**')], None),
        ('Your reviewer approves every result.', 'source',
         [(K12V, "The firm's reviewer approves: holds while results go only to the firm")], None),
        ('Nothing goes to your client from us.', 'source', NO_CLIENT, None),
        ('We sign a confidentiality agreement with your firm first.', 'source', AGREEMENT_FIRST, None),
        ('Read our draft agreement.', 'frame', None, None),
        ("If a file holds a tax client's information, US rules may require that client's written consent before it goes "
         'to someone outside the United States.', 'source', CONSENT, [('written consent',)]),
        ('Client consent.', 'frame', None, None),
        ('We never connect to a bank.', 'source', NO_BANK, None),
        ('We work from the statements you send.', 'source', NO_BANK, None),
        ("Our software sends your files to Anthropic's Claude AI service, which keeps them on its own terms.", 'source',
         [(AUDIT, "read by our software, which runs on Anthropic's Claude AI service"), (DS, "Anthropic's published terms")],
         [('Anthropic',)]),
        ('When you ask, we delete the copies on our checklist.', 'source',
         [(PLACES, 'prints them as a checklist'), (DS, 'within 7 days of a written request')],
         [('within 7 days of a written request',)]),
        ('Your data names those places, what Anthropic keeps, and what is not on the checklist yet.', 'frame', None, None),
    ],
}
