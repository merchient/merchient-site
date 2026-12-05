#!/usr/bin/env python3
"""Builds what is generated on merchient.com: sitemap.xml, the footer links on every live page, and the price line.

Run it from this folder after adding or removing a page, or after setting the price:

    python3 build.py            writes sitemap.xml, the footers and the price lines
    python3 build.py --check    changes nothing, and fails if any of them is out of date or a listed page is missing

The pages are hand-written. Paste K4 (4 Dec 2026) made the site one message: catch-up and cleanup for accounting firms (AUDIT changes: the
firms' words, the three-month test).
  SITEMAP  the pages search engines are told about. /samples/ never goes in (robots.txt asks search engines not to
           crawl it, and its pages are noindex). /insurance/, /founding/ and the redirect pages are left out.
  FOOTED   the live pages that carry the footer; build.py writes the same links (NAV) into each of them, relative to
           the page (the 404 page's start at the site root, because GitHub Pages shows it at any depth).
  The price and the weekly cap come from Akhil's one price config (R3, 4 Dec 2026):
           ~/code/merchient-accounts/config/cleanup-prices.json, "per_client_month" (dollars per month behind) and
           "weekly_cap", which he sets with  bin/accounts price set ...  (read only here). While the price is empty,
           the pages show no number: the lines between <!-- price --> and <!-- /price --> stay empty (AUDIT changes:
           no number until the price config holds one). When it holds one, they say "The price: $N per month behind.
           The three-month test is at no charge." While the cap is empty, the <!-- cap --> lines stay empty.
  PRICE_PER_MONTH_BEHIND, WEEKLY_CAP
           used only where that file is not on this computer. Where both are set and differ, build.py stops.
  --check  fails if a page is out of date, except that a price or cap the config holds and the pages do not show yet
           is a note ("build note: ..."): leaving a number out is never wrong, showing an old one is.

Paste S3 (30 Nov 2026) retired the old products' pages and everything this script used to build for them. They are
all in git at the tag pre-retire-2026-11-30, with the build that made them.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
SITE = 'https://merchient.com/'

PRICE_PER_MONTH_BEHIND = ''  # Akhil's to set, in dollars per month behind ('120' or '1,200'); empty shows no number
WEEKLY_CAP = ''  # Akhil's to set, a whole number of jobs a week ('5'); empty shows nothing
PRICE_CONFIG = os.path.join(os.path.expanduser('~'), 'code', 'merchient-accounts', 'config', 'cleanup-prices.json')

SITEMAP = ('', 'cleanup/', 'tax-firms/', 'bookkeeping-firms/', 'test-us/', 'watch/', 'proof/', 'questions/', 'blackout/', 'your-data/', 'security/', 'nda/', 'consent/', 'privacy/', 'terms/')
NAV = (('cleanup/', 'Catch-up and cleanup'), ('test-us/', 'Test us'), ('proof/', 'How we check our work'), ('questions/', 'Hard questions'), ('blackout/', 'Black out names'), ('your-data/', 'Your data'), ('security/', 'Security'),
       ('nda/', 'Confidentiality agreement'), ('consent/', 'Client consent'), ('samples/', 'Sample'), ('privacy/', 'Privacy'), ('terms/', 'Terms'))
FOOTED = ('index.html', 'cleanup/index.html', 'test-us/index.html', 'proof/index.html', 'blackout/index.html', 'your-data/index.html',
          'nda/index.html',
          'consent/index.html', 'samples/index.html',
          'samples/year-cleanup/index.html', 'privacy/index.html', 'terms/index.html', 'watch/index.html', '404.html',
          'tax-firms/index.html', 'bookkeeping-firms/index.html',  # R5, stage 2: a page for each kind of firm
          'questions/index.html',  # R5, stage 3: the hard questions
          'security/index.html',  # R5, stage 1: the written security plan
          'samples/building-contractor/index.html', 'samples/online-seller/index.html',
          'samples/dental-office/index.html')  # R8, stage 2: three more samples
# R7, stage 3: /check/ (the accounts lane's one page) is held, not published, until the accounts lane corrects four lines
# (reports/2026-12-05-R7.md); then add 'check/' to SITEMAP and 'check/index.html' to FOOTED, and its links back.
KINDS = ('tax-firms/index.html', 'bookkeeping-firms/index.html')  # R5, stage 2
PRICED = ('index.html', 'cleanup/index.html', 'terms/index.html') + KINDS
CAPPED = ('index.html', 'cleanup/index.html', 'test-us/index.html', 'terms/index.html') + KINDS
# R4, stage 2: which of Anthropic's terms a firm's files run under, said once and the same on every page that speaks of
# them, from the accounts lane's setting (config/cleanup-agreement.json "anthropic_terms": open, personal or commercial;
# read only). The facts per case are the research lane's reading of Anthropic's pages of 4 Dec 2026, in the words of the
# accounts lane's agreement, section 8. "Used only for your job" is said only in the case that makes it true.
TERMS_CONFIG = os.path.join(os.path.expanduser('~'), 'code', 'merchient-accounts', 'config', 'cleanup-agreement.json')
TERMED = ('index.html', 'cleanup/index.html', 'privacy/index.html', 'your-data/index.html', 'terms/index.html') + KINDS
TERMS = {
    'open': "Which of Anthropic's terms your files run under, its personal-plan terms with model training off or its "
            "commercial terms, is not decided yet, and we tell you in writing which one before you send any file.",
    'personal': "Your files run under Anthropic's personal-plan terms with model training off: as read on 4 December 2026, "
                "Anthropic does not train its models on what we send unless its safety systems flag a session, keeps it "
                "30 days (up to 2 years if a session is flagged, and longer only for the law, a dispute or misuse), and "
                "signs no data processing agreement.",
    'commercial': "Your files run under Anthropic's commercial terms: as read on 4 December 2026, Anthropic may not train "
                  "its models on what we send, handles it as our processor under a data processing addendum, and deletes "
                  "it within 30 days (up to 2 years if a session is flagged, and longer only for the law, a dispute or "
                  "misuse), so your files are used only for your job.",
}
TERMS_RE = re.compile(r'(<!-- terms -->)(.*?)(<!-- /terms -->)', re.S)
# R6, stage 4: the day the upload page opens. 'email' today: files come by email. 'open' on the day Akhil opens
# files.merchient.com (the app lane's docs/HANDOVER-OPEN.md, option A): /your-data/ and /test-us/ then name it and its
# two-step sign-in. Each <!-- upload:<slot> --> ... <!-- /upload:<slot> --> pair holds UPLOAD_TEXT[(page, slot)][UPLOAD];
# tools/upload_check.py proves the other version is on no published page.
UPLOAD = 'email'
UPLOADED = ('your-data/index.html', 'test-us/index.html')
UPLOAD_RE = re.compile(r'(<!-- upload:([a-z]+) -->)(.*?)(<!-- /upload:\2 -->)', re.S)
UPLOAD_TEXT = {
    ('your-data/index.html', 'where'): {
        'email': '<li><strong>Once our handover link opens, and you use it:</strong> on its server (api.merchient.com, '
                 'a Google Cloud machine).</li>',
        'open': '<li><strong>When you send them through your firm\'s page on our upload site:</strong> on its server, '
                'files.merchient.com, a Google Cloud machine in Iowa, USA, where each job\'s files are sealed with a key of '
                'their own. You sign in to your firm\'s page in two steps: a code sent to your email address, then a code '
                'from an authenticator app. For now Akhil sends each sign-in code by hand from our mailbox, in an email '
                'with your first name and your firm\'s name; each code works for 60 minutes.</li>',
    },
    ('your-data/index.html', 'delete'): {
        'email': '<p>Deleting covers the copies on our checklist: in the mailbox you wrote to, in Instantly\'s inbox, on '
                 'the handover link\'s server and on Akhil\'s computer. Akhil deletes each one by hand, and we confirm '
                 'each place to you in writing. Nothing deletes on its own. Anthropic\'s copy is deleted on Anthropic\'s '
                 'terms, not by us.</p>',
        'open': '<p>Deleting covers the copies on our checklist: in the mailbox you wrote to, in Instantly\'s inbox, on '
                'our upload page\'s server (files.merchient.com) and on Akhil\'s computer. Akhil deletes each one by '
                'hand, and we confirm each place to you in writing. Nothing deletes on its own. Anthropic\'s copy is '
                'deleted on Anthropic\'s terms, not by us. On your firm\'s page, its owner can also delete a job\'s '
                'files on that server at once; the copies elsewhere are deleted as above.</p>',
    },
    ('your-data/index.html', 'twofactor'): {
        'email': '<p>Two-factor sign-in on the mailbox, Instantly and the upload machine: not yet confirmed in writing.</p>',
        'open': '<p>A second sign-in step on our own accounts (the mailbox, Instantly and the Google Cloud account behind '
                'the upload site): not yet confirmed in writing.</p>',
    },
    ('test-us/index.html', 'start'): {
        'email': '<p>To start, write to <a href="mailto:akhil@merchient.com">akhil@merchient.com</a>.</p>',
        'open': '<p>To start, write to <a href="mailto:akhil@merchient.com">akhil@merchient.com</a>. Once we have set '
                'up your firm\'s page, you can send the files there instead of by email: at '
                '<a href="https://files.merchient.com/w">files.merchient.com/w</a> you sign in in two steps, a code sent '
                'to your email address and then a code from an authenticator app on your phone. For now Akhil sends each '
                'code by hand, so one can take a while outside his working hours; each works for 60 minutes. Files sent '
                'there do not pass through our mailbox or Instantly.</p>',
    },
}

NAV_RE = re.compile(r'<nav class="footer-links" aria-label="Site">.*?</nav>', re.S)
# R8, stage 3: the one next step, the same on every footed page (the 404 page aside), between <main> and the footer:
# see the sample, then reply to the email, in two sentences QA has passed. NEXT_EXTRA takes the content lane's
# "no login, no dashboard, nothing to set up" sentence once QA has passed it (empty until then).
NEXT_RE = re.compile(r'(<!-- next -->)(.*?)(<!-- /next -->)', re.S)
NEXT_EXTRA = ''
PRICE_RE = re.compile(r'(<!-- price -->)(.*?)(<!-- /price -->)', re.S)
CAP_RE = re.compile(r'(<!-- cap -->)(.*?)(<!-- /cap -->)', re.S)


def sitemap():
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + ''.join('  <url><loc>%s</loc></url>\n' % (SITE + p) for p in SITEMAP) + '</urlset>\n')


def footer_nav(rel):
    """The footer's links for the page at rel, each relative to it (the 404 page's from the site root)."""
    folder = '' if rel in ('index.html', '404.html') else rel[:-len('index.html')]
    links = []
    for target, label in NAV:
        if target == folder:
            links.append('<a href="./" aria-current="page">%s</a>' % label)
        elif rel == '404.html':
            links.append('<a href="/%s">%s</a>' % (target, label))
        else:
            links.append('<a href="%s%s">%s</a>' % ('../' * folder.count('/'), target, label))
    return '<nav class="footer-links" aria-label="Site">%s</nav>' % ' '.join(links)


def next_step(rel):
    """The next step for the page at rel, its links relative to it."""
    folder = '' if rel == 'index.html' else rel[:-len('index.html')]
    up = '../' * folder.count('/')
    extra = (' ' + NEXT_EXTRA) if NEXT_EXTRA else ''
    return ('\n<section class="next-step" aria-labelledby="next-step">\n  <div class="wrap narrow">\n'
            '    <h2 id="next-step">The next step</h2>\n'
            '    <p>You can see what comes back before you send anything: <a href="%ssamples/year-cleanup/">a two-page '
            'sample on two made-up businesses</a>. Reply to the email you received, or write to '
            '<a href="mailto:akhil@merchient.com">akhil@merchient.com</a>.%s</p>\n  </div>\n</section>\n' % (up, extra))


def dollars(v):
    """'150.00' or 150 -> '150'; '1200.5' -> '1,200.50'."""
    n = float(str(v).replace(',', ''))
    return '{:,.0f}'.format(n) if n == int(n) else '{:,.2f}'.format(n)


def config():
    """(price, cap) as the pages should show them: from Akhil's price config, else from the constants above."""
    local = (PRICE_PER_MONTH_BEHIND.strip(), WEEKLY_CAP.strip())
    if not os.path.exists(PRICE_CONFIG):
        return local
    c = json.load(open(PRICE_CONFIG, encoding='utf-8'))
    p = dollars(c['per_client_month']) if c.get('per_client_month') not in (None, '') else ''
    cap = str(c['weekly_cap']) if c.get('weekly_cap') not in (None, '') else ''
    for name, mine, theirs in (('PRICE_PER_MONTH_BEHIND', local[0], p), ('WEEKLY_CAP', local[1], cap)):
        if mine and mine.replace(',', '') != theirs.replace(',', ''):
            sys.exit('build.py: %s is %r here but %r in %s: empty it here, the config is the one place' % (
                name, mine, theirs, PRICE_CONFIG))
    return p, cap


PRICE, CAP = None, None


def price_lines():
    p = PRICE
    if not p:
        return ''
    if not re.fullmatch(r'\d{1,3}(?:,\d{3})*(?:\.\d\d)?', p):
        sys.exit('build.py: the price per month behind must be a dollar amount such as 120 or 1,200, not %r' % p)
    return ('\n    <p class="price-line">The price: $%s per month behind. The three-month test is at no charge.</p>\n    '
            % p)


def terms_case():
    """open, personal or commercial: the accounts lane's setting; open where its file is not on this computer."""
    if not os.path.exists(TERMS_CONFIG):
        return 'open'
    case = json.load(open(TERMS_CONFIG, encoding='utf-8')).get('anthropic_terms') or 'open'
    if case not in TERMS:
        sys.exit('build.py: anthropic_terms is %r in %s, not open, personal or commercial' % (case, TERMS_CONFIG))
    return case


def terms_lines():
    return '<p class="terms-line">%s</p>' % TERMS[terms_case()]


def cap_lines():
    c = CAP
    if not c:
        return ''
    if not re.fullmatch(r'[1-9]\d{0,2}', c):
        sys.exit('build.py: the weekly cap must be a whole number of jobs such as 5, not %r' % c)
    return ('\n    <p class="cap-line">We take up to %s %s a week, tests included, so that Akhil reads every result '
            'himself.</p>\n    ' % (c, 'job' if c == '1' else 'jobs'))


def upload_case():
    if UPLOAD not in ('email', 'open'):
        sys.exit('build.py: UPLOAD is %r, not email or open' % UPLOAD)
    return UPLOAD


def upload_blocks(rel, text, case=None):
    """The page with each upload slot holding its text for the case (UPLOAD unless given)."""
    case = case or upload_case()
    slots = [m.group(2) for m in UPLOAD_RE.finditer(text)]
    want = sorted(slot for page, slot in UPLOAD_TEXT if page == rel)
    if sorted(slots) != want:
        sys.exit('build.py: %s needs the upload slots %s, found %s' % (rel, want, sorted(slots)))
    return UPLOAD_RE.sub(lambda m: m.group(1) + UPLOAD_TEXT[(rel, m.group(2))][case] + m.group(4), text)


def built(rel, text):
    """The page as build.py writes it."""
    if rel in FOOTED:
        found = NAV_RE.findall(text)
        if len(found) != 1:
            sys.exit('build.py: %s needs exactly one <nav class="footer-links" aria-label="Site">, found %d'
                     % (rel, len(found)))
        text = NAV_RE.sub(lambda m: footer_nav(rel), text)
    if rel in PRICED:
        if len(PRICE_RE.findall(text)) != 1:
            sys.exit('build.py: %s needs exactly one <!-- price --> ... <!-- /price --> pair' % rel)
        text = PRICE_RE.sub(lambda m: m.group(1) + price_lines() + m.group(3), text)
    if rel in TERMED:
        if len(TERMS_RE.findall(text)) != 1:
            sys.exit('build.py: %s needs exactly one <!-- terms --> ... <!-- /terms --> pair' % rel)
        text = TERMS_RE.sub(lambda m: m.group(1) + terms_lines() + m.group(3), text)
    if rel in CAPPED:
        if not CAP_RE.findall(text):
            sys.exit('build.py: %s needs at least one <!-- cap --> ... <!-- /cap --> pair' % rel)
        text = CAP_RE.sub(lambda m: m.group(1) + cap_lines() + m.group(3), text)
    if rel in UPLOADED:
        text = upload_blocks(rel, text)
    if rel in FOOTED and rel != '404.html':
        if len(NEXT_RE.findall(text)) != 1:
            sys.exit('build.py: %s needs exactly one <!-- next --> ... <!-- /next --> pair' % rel)
        text = NEXT_RE.sub(lambda m: m.group(1) + next_step(rel) + m.group(3), text)
    return text


def main():
    global PRICE, CAP
    PRICE, CAP = config()
    args = sys.argv[1:]
    if args not in ([], ['--check']):
        sys.exit('usage: python3 build.py [--check]')
    missing = [p or '/' for p in SITEMAP if not os.path.isfile(os.path.join(ROOT, p, 'index.html'))]
    missing += [rel for rel in set(FOOTED) | set(PRICED) | set(CAPPED) | set(TERMED) | set(UPLOADED)
                if not os.path.isfile(os.path.join(ROOT, rel))]
    missing += [t for t, _l in NAV if not os.path.isfile(os.path.join(ROOT, t, 'index.html'))]
    if missing:
        sys.exit('build.py: a listed page does not exist: ' + ', '.join(sorted(set(missing))))
    wants = {'sitemap.xml': sitemap()}
    for rel in sorted(set(FOOTED) | set(PRICED) | set(CAPPED) | set(TERMED) | set(UPLOADED)):
        with open(os.path.join(ROOT, rel), encoding='utf-8') as f:
            wants[rel] = built(rel, f.read())
    stale = []
    for rel, want in wants.items():
        try:
            with open(os.path.join(ROOT, rel), encoding='utf-8') as f:
                same = f.read() == want
        except FileNotFoundError:
            same = False
        if not same:
            stale.append(rel)
    if args == ['--check']:
        notes = []
        if stale and (PRICE or CAP):  # a number the config holds that the pages do not show yet: a note, not a stop
            PRICE, CAP = '', ''
            bare = {rel: built(rel, open(os.path.join(ROOT, rel), encoding='utf-8').read()) for rel in stale
                    if rel != 'sitemap.xml'}
            behind = [rel for rel in stale if rel in bare and open(os.path.join(ROOT, rel), encoding='utf-8').read() == bare[rel]]
            stale = [rel for rel in stale if rel not in behind]
            if behind:
                notes.append('build note: the price config holds a price or a weekly cap that %s do not show yet; '
                             'run python3 build.py to show it' % ', '.join(behind))
            PRICE, CAP = config()
        for n in notes:
            print(n)
        if stale:
            print('build.py --check: out of date: ' + ', '.join(stale))
            sys.exit(1)
        print('build.py --check: up to date (sitemap.xml lists %d pages; %d footers; price %s; weekly cap %s; upload '
              'page %s)' % (len(SITEMAP), len(FOOTED), 'not set, so no number shows' if not PRICE else '$' + PRICE,
                            'not set' if not CAP else CAP,
                            'not open: files come by email' if upload_case() == 'email' else 'open (files.merchient.com)'))
        return
    for rel in stale:
        with open(os.path.join(ROOT, rel), 'w', encoding='utf-8', newline='\n') as f:
            f.write(wants[rel])
    print('build.py: sitemap.xml lists %d pages; %d footers; %d file(s) written' % (len(SITEMAP), len(FOOTED), len(stale)))


if __name__ == '__main__':
    main()
