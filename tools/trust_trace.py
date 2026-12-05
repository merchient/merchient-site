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
R5 = os.path.join(P, 'R5-site.md')
K12V = os.path.join(CODE, 'merchient-emailkit', 'out', 'K12-verdict.md')
TEN = os.path.join(CODE, 'merchient-qa', 'state', 'cleanup', 'r2-ten-changes.md')
HQ = os.path.join(CODE, 'merchient-qa', 'state', 'cleanup', 'hard-questions.md')
RES = os.path.join(CODE, 'merchient-research', 'out', '2026-12-05-r3', '01-anthropic-terms.md')
ACC = os.path.join(CODE, 'merchient-accounts', 'out', 'cleanup')
DS = os.path.join(ACC, 'data-sheet', 'cleanup-data-sheet.txt')
SEC = os.path.join(ACC, 'security', 'security-plan.md')  # R5: the accounts lane's written security plan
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

# R4: the one sentence on Anthropic's terms, as build.py writes it from the accounts lane's setting.
import sys  # noqa: E402
sys.path.insert(0, ROOT)
import build  # noqa: E402
CASE = build.terms_case()
TERMS_ROW = (build.TERMS[CASE], 'source',
             [(AGRC, '"anthropic_terms": "%s"' % CASE)] + (
                 [(DS, 'not yet decided; the firm has it in writing before it sends any file')] if CASE == 'open' else
                 [(AGR, "Anthropic's published terms, as we read them on 4 December 2026")]),
             {'open': [('not yet decided',)], 'personal': [('30 days',)], 'commercial': [('data processing addendum',)]}[CASE])

# R6, stage 4: the rows build.py's upload setting switches (UPLOAD_TEXT), for today (email) and the day the upload
# page opens. The open rows promise what the data sheet must then hold (files.merchient.com, the authenticator step), so
# trust_check fails a flip to 'open' until the accounts lane's data sheet says it.
OPEN_DOC = os.path.join(CODE, 'merchient-app', 'docs', 'HANDOVER-OPEN.md')
APP_R5 = os.path.join(CODE, 'merchient-emailkit', 'out', 'R5-app-report.md')
SIGNIN = os.path.join(CODE, 'merchient-app', 'app', 'handover', 'workspace', 'signin.py')
UPLOAD_ROWS_ALL = {
    'email': {
        'where': [('Once our handover link opens, and you use it: on its server (api.merchient.com, a Google Cloud machine).',
                   'source', [(K12V, 'Handover files would sit on api.merchient.com, a Google Cloud machine'),
                              (DEPLOY, 'Google Cloud')],
                   [('api.merchient.com',), ('Not open yet',)])],
        'delete': [("Deleting covers the copies on our checklist: in the mailbox you wrote to, in Instantly's inbox, on the "
                    "handover link's server and on Akhil's computer.", 'source',
                    [(PLACES, '"key": "mailbox"'), (PLACES, '"key": "instantly"'), (PLACES, '"key": "handover"')],
                    [('mailbox',), ('Instantly',), ('upload link',), ('computer',)])],
        'twofactor': [('Two-factor sign-in on the mailbox, Instantly and the upload machine: not yet confirmed in writing.',
                       'not yet', [(DS, 'not yet confirmed in writing')], None)],
    },
    'open': {
        'where': [("When you send them through your firm's page on our upload site: on its server, files.merchient.com, "
                   "a Google Cloud machine in Iowa, USA, where each job's files are sealed with a key of their own.",
                   'source',
                   [(OPEN_DOC, 'files.merchient.com'), (OPEN_DOC, '(Iowa, USA)'), (OPEN_DOC, 'AES-256-GCM, a key per job')],
                   [('files.merchient.com',)]),
                  ("You sign in to your firm's page in two steps: a code sent to your email address, then a code from an "
                   'authenticator app.', 'source',
                   [(APP_R5, 'Step 1, an emailed code'), (APP_R5, 'Step 2, an authenticator app')],
                   [('authenticator',)]),
                  ("For now Akhil sends each sign-in code by hand from our mailbox, in an email with your first name and "
                   "your firm's name; each code works for 60 minutes.", 'source',
                   [(OPEN_DOC, 'each sign-in code is a draft you send from your own mailbox'), (SIGNIN, 'Merchient workspace'),
                    (APP_R5, 'Works once, for 60 minutes')], None)],
        'delete': [("Deleting covers the copies on our checklist: in the mailbox you wrote to, in Instantly's inbox, on "
                    "our upload page's server (files.merchient.com) and on Akhil's computer.", 'source',
                    [(PLACES, '"key": "mailbox"'), (PLACES, '"key": "instantly"'), (PLACES, '"key": "handover"'),
                     (OPEN_DOC, 'files.merchient.com')],
                    [('mailbox',), ('Instantly',), ('files.merchient.com',), ('computer',)]),
                   ("On your firm's page, its owner can also delete a job's files on that server at once; the copies "
                    "elsewhere are deleted as above.", 'source',
                    [(APP_R5, "the owner's alone"), (APP_R5, 'It names the copies outside')], None)],
        'twofactor': [("A second sign-in step on our own accounts (the mailbox, Instantly and the Google Cloud account behind "
                       "the upload site): not yet confirmed in writing.", 'not yet',
                       [(SEC, 'A second sign-in step on our Google Cloud account: not yet confirmed in writing.')], None)],
    },
}
UPLOAD_ROWS = UPLOAD_ROWS_ALL[build.UPLOAD]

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
        *UPLOAD_ROWS['where'],
        ("While we work on them: on Akhil's computer, where our software reads them, and with Anthropic's Claude AI "
         'service, which our software sends them to for reading.', 'source',
         [(AUDIT, "read by our software, which runs on Anthropic's Claude AI service"), (DS, 'on one computer, a Mac')],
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
        TERMS_ROW,
        ('Section 8 of our confidentiality agreement says what Anthropic keeps under each of its terms, from its published '
         'terms as read on 4 December 2026.', 'source',
         [(AGR, "Anthropic's published terms, as we read them on 4 December 2026"), (NDA, '8. What Anthropic keeps')], None),
        ('To ask us to delete your files, write to akhil@merchient.com and say which files or which job.', 'source',
         [(K4, 'how to ask for deletion'), (DS, 'akhil@merchient.com')], [('akhil@merchient.com',)]),
        ('We delete your files within 7 days of your written request, and in any case 30 days after the result goes '
         'back.', 'source',
         [(AGR, 'information within 7 days'), (AGR, "In any case we delete the Firm's files no later than 30 days"),
          (AGRC, '"deletion_days_after_request": 7')],
         [('within 7 days of a written request',), ('30 days after the result goes',)]),
        ('This is in the confidentiality agreement we send firms, a draft until a lawyer has read it.', 'source',
         [(AGR, 'returns or deletes the sender')] + DRAFT, None),
        *UPLOAD_ROWS['delete'],
        ('Akhil deletes each one by hand, and we confirm each place to you in writing.', 'source',
         [(PLACES, 'records that a person deleted the files there'), (AGR, 'and confirms each place in writing')],
         [('Akhil deletes',), ('confirmed to the firm in writing',)]),
        ('Nothing deletes on its own.', 'source', [(TEN, 'Nothing deletes on its own')], [('Nothing deletes on its own',)]),
        ("Anthropic's copy is deleted on Anthropic's terms, not by us.", 'source',
         [(SEC, "Anthropic's copy is deleted on Anthropic's terms"), (AGR, "Where we cannot delete a copy ourselves (Anthropic's)")],
         None),  # R5: the plan's section 6 and the agreement's section 7
        ("The answers from the AI service that our software saves on Akhil's computer are on the checklist too, and the "
         "delete note on a drill job names them and shows them deleted.", 'source',
         [(DS, 'it is on the deletion checklist, and the delete note on a drill job names it and shows it deleted'),
          (PLACES, 'model_cache')], None),  # R8: the data sheet of 11:08 (R5: "not yet")
        ("When we delete a job, the rules we learned about your client's payees go with it, unless you ask us in writing "
         "to keep them for the client's next job.", 'source',
         [(DESK, 'the firm did not ask in writing to keep them'), (DESK, 'kept only because the firm asked in writing')],
         None),  # R6: the desk's rule since its R6 (they went with the job unless kept in writing)
        ('If your files were seen or taken by someone who should not have them, we tell you in writing within 72 hours '
         'of learning it, with what we know then.', 'source',
         [(AGR, 'The receiver tells the sender in writing within 72 hours of learning'), (AGRC, '"breach_notice_hours": 72')],
         [('72 hours',)]),
        ('This is in the same draft agreement.', 'source', [(AGR, 'seen or taken by someone who should not have it')] + DRAFT,
         None),
        ('We have no insurance yet: no E&O cover and no cyber cover.', 'not yet',
         [(R3, 'insurance (none yet, said plainly)'), (DS, 'no professional liability (E&O) or cyber cover yet')], None),
        ('We do not have a SOC 2 report yet either.', 'not yet', [(K12V, 'No SOC 2 or E&O yet: true')], None),
        ('Our written security plan, of 4 December 2026, is on our Security page.', 'source',
         [(DS, 'A written security plan: ours, of 4 December 2026'), (SEC, '# Our written security plan'),
          (R5, "From the accounts lane's written security plan when it exists")], None),  # R5
        *UPLOAD_ROWS['twofactor'],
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
        TERMS_ROW,
        ("Our software sends your files to Anthropic's Claude AI service, which keeps them on its own terms.", 'source',
         [(AUDIT, "read by our software, which runs on Anthropic's Claude AI service"), (DS, "Anthropic's published terms")],
         [('Anthropic',)]),
        ('When you ask, we delete the copies on our checklist.', 'source',
         [(PLACES, 'prints them as a checklist'), (DS, 'within 7 days of a written request')],
         [('within 7 days of a written request',)]),
        ('Your data names those places, and section 8 of our confidentiality agreement says what Anthropic keeps.', 'source',
         [(NDA, '8. What Anthropic keeps')], None),  # R5's review
    ],
}
