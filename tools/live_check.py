#!/usr/bin/env python3
"""The check for the live site (paste K4 and the AUDIT changes, 4 Dec 2026). Run: python3 -I tools/live_check.py

Paste K4 made the site one message, and the AUDIT changes put it in the firms' words: catch-up and cleanup for
accounting firms, tested on three months of one client. The pages that carry the footer are listed in build.py
(FOOTED), with the footer's links (NAV) and the sitemap (SITEMAP). Nothing of the old offer is served or linked (OLD);
old addresses are redirect pages (REDIRECTS).
Exits 0 only when every check holds; prints one line per check.
  1. The published files (git ls-files: what a push to main publishes) are exactly LIVE_FILES, no more and no fewer.
  2. Every footed page's footer is the one line with the address and build.py's links, in order, each reaching its page.
  3. No footed page or redirect page contains a retired word (the old offers) or a register word (an exclamation mark,
     cheap, discount, guarantee, certified, trusted by).
  4. Every href and src on a footed or kept page reaches a published file (or is mailto:akhil@merchient.com); the 404
     page's start at the site root, because GitHub Pages shows it at any depth. No form or iframe anywhere; a script
     only on the pages in SCRIPTED, and only from a published file of the site.
  5. Out of the navigation: no footed page links to a kept page, and the sitemap lists no kept, redirect or sample page.
  6. The 404 page says "There is no page at this address.", links to the home page, /cleanup/ and akhil@merchient.com,
     and is noindex.
  7. The privacy page says what it should, and nothing else.
  8. Each redirect page is noindex, a meta refresh to its target, one plain link to it, and no other text.
  9. /cleanup/'s table is the sample's page-1 table: its cells, in order, are a run of words in
     samples/year-cleanup-sample.pdf (read by tools/samples_check.py's plain reader), so every cell comes from the PDF.
 10. The drafts for a lawyer: /nda/ and nda/merchient-confidentiality-agreement-draft.pdf say the same words in the same
     order (tools/make_nda_pdf.py's reader), the PDF is one page, and both start "Draft: to be read by a lawyer before
     use"; /consent/ starts with that line and "This is not legal advice." Links out of the site only to the official
     sources listed in EXTERNAL.
"""
import os
import posixpath
import re
import subprocess
import sys
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, 'tools')]
import build  # noqa: E402  (the lists of pages, the footer links)
import samples_check  # noqa: E402  (the PDF reader)

SITE = 'https://merchient.com'
LIVE_FILES = {
    '.gitignore', '.nojekyll', 'CNAME', 'README.md', 'build.py', 'robots.txt', 'sitemap.xml', 'styles.css',
    'favicon.ico', 'favicon.svg', 'apple-touch-icon.png',
    'fonts/Archivo-OFL.txt', 'fonts/Archivo-Narrow-OFL.txt',
    'fonts/archivo-latin-wght-normal.woff2', 'fonts/archivo-narrow-latin-700-normal.woff2',
    'tools/home_check.py', 'tools/live_check.py', 'tools/samples_check.py',
    'index.html', '404.html', 'privacy/index.html', 'terms/index.html', 'privacy.html', 'terms.html', 'data-deletion.html',
    'samples/index.html', 'samples/year-cleanup-sample.pdf', 'samples/month-end-close/index.html',
    'accounting/index.html', 'how-it-works/index.html', 'your-data/index.html', 'founding/index.html',
    # AUDIT changes: /insurance/, the renewal sample (page, PDF, image) and the month-end page image are no longer
    # published; /founding/ is a redirect page
    # paste K4
    'cleanup/index.html', 'samples/year-cleanup/index.html',
    'test-us/index.html', 'your-data/index.html', 'consent/index.html', 'nda/index.html',
    'nda/merchient-confidentiality-agreement-draft.pdf', 'nda/merchient-confidentiality-agreement-draft.txt', 'tools/make_nda.py',
    'blackout/index.html', 'blackout/blackout.js', 'blackout/blackout-pdf.js',
    'blackout/pdfjs/pdf.min.mjs', 'blackout/pdfjs/pdf.worker.min.mjs', 'blackout/pdfjs/LICENSE', 'blackout/pdfjs/SOURCE.txt',
    # AUDIT changes: the blackout proof as a script, and every check in one command
    'tools/blackout_check.py', 'tools/blackout_check.js', 'tools/check.py',
    'tools/make_sample.py',  # R2: the site's sample, from the practice lane's facts
    'proof/index.html', 'tools/make_proof.py',  # R2: /proof/, its figures read from the practice lane's grade files
    'tools/prepush.py',  # R2: the one command before every push
    'tools/trust_check.py',  # R3: every sentence of the trust pages traced
    'tools/trust_trace.py',  # R3: the trace itself
    'watch/index.html', 'tools/make_job_walk.py',  # R3b: watch one job, step by step
    'tax-firms/index.html', 'bookkeeping-firms/index.html', 'tools/kinds_check.py',  # R5: a page for each kind of firm
    'questions/index.html', 'tools/make_questions.py', 'tools/questions.json',  # R5: the hard questions
    'security/index.html', 'tools/make_security.py', 'tools/security.json',  # R5: the written security plan (not the plan itself yet)
    'tools/phone_check.py',  # R5: fit for a phone, no tracking
    'tools/qa_check.py',  # R6: QA's lines
    'tools/upload_check.py',  # R6: the day the upload page opens
    'tools/link_check.py',  # R6: every link answers
    'watch/play.js', 'tools/make_play.py',  # R7: /watch/ plays itself
    'check/index.html', 'check/merchient-how-to-check-our-work.txt', 'check/merchient-how-to-check-our-work.pdf',
    'tools/make_check.py',  # R7: how to check our work (published in R8)
    'samples/building-contractor/index.html', 'samples/building-contractor-sample.pdf', 'samples/online-seller/index.html',
    'samples/online-seller-sample.pdf', 'samples/dental-office/index.html', 'samples/dental-office-sample.pdf',
    'tools/make_kind_samples.py',  # R8: three more samples
}
KEPT = ()  # AUDIT changes: nothing of the old offer is served or linked
OTHER = ()  # stage 2: samples/month-end-close/ became a redirect to the illustration page
OLD = ('insurance/', 'founding/', 'renewal-policy-check', 'month-end-close')  # never linked from a footed page
REDIRECTS = {'privacy.html': '/privacy/', 'terms.html': '/terms/', 'data-deletion.html': '/privacy/',
             'accounting/index.html': '/cleanup/', 'how-it-works/index.html': '/cleanup/',
             'samples/month-end-close/index.html': '/samples/year-cleanup/', 'founding/index.html': '/cleanup/'}
REDIRECT_TEXT = {'/privacy/': 'Privacy', '/terms/': 'Terms', '/cleanup/': 'Catch-up and cleanup', '/samples/year-cleanup/': 'Catch-up sample'}
EXTERNAL = {'consent/index.html': (  # the official sources /consent/ rests on; nothing is loaded from them
    'https://www.law.cornell.edu/uscode/text/26/7216',
    'https://www.ecfr.gov/current/title-26/chapter-I/subchapter-F/part-301',
    'https://www.irs.gov/irb/2013-03_IRB',
    'https://www.irs.gov/tax-professionals/section-7216-information-center')}
if build.UPLOAD == 'open':  # R6: the upload page, once Akhil opens it (build.py UPLOAD); a link, nothing loaded from it
    EXTERNAL['test-us/index.html'] = ('https://files.merchient.com/w',)
DRAFT = 'Draft: to be read by a lawyer before use'
SCRIPTED = {'blackout/index.html': ('blackout/blackout.js', 'blackout/blackout-pdf.js'),
            'watch/index.html': ('watch/play.js',)}  # R7: the play mode's own file
PINNED = {  # PDF.js 6.5.438 from the npm registry, unchanged (blackout/pdfjs/SOURCE.txt)
    'blackout/pdfjs/pdf.min.mjs': '3a88402882cfa3e7e72c2c9b5149f52f0f88baf1c5b62aa11a41abdbc2072440',
    'blackout/pdfjs/pdf.worker.min.mjs': '1e64c8240e54735ec5913b37acd5134747799cb8c6bb3777c70adbc01232d2aa',
    'blackout/pdfjs/LICENSE': '0d542e0c8804e39aa7f37eb00da5a762149dc682d7829451287e11b938e94594'}  # page -> the site files its scripts may load (stage 4 adds the blackout tool)
ADDRESS = 'Merchient is the trade name of Orbline LLC, 30 N Gould St, Ste R, Sheridan, WY 82801, USA.'
RETIRED = ('Vera', 'rejected ad', 'Half', '$450', '$1,500', '$2,500', '$6,000', 'hello@merchient.com',
           'founding offer', 'insurance agenc', 'renewal', 'retainer', 'month-end close', 'Month-end close',
           # AUDIT changes and K12: the firms' words, the three-month test, no old offer, no comparison of prices
           'year-end', 'Year-end', 'year of messy', 'year of undone', 'per month of books', 'finished last year',
           'as they reached you', '24 hours', 'no risk', 'not selling', 'a third of', 'Founding', '2-page example')
REGISTER = ((re.compile(r'!'), 'an exclamation mark'), (re.compile(r'\bcheap', re.I), '"cheap"'),
            (re.compile(r'\bdiscount', re.I), '"discount"'), (re.compile(r'\bguarantee', re.I), '"guarantee"'),
            (re.compile(r'\bcertified\b', re.I), '"certified"'), (re.compile(r'\btrusted by\b', re.I), '"trusted by"'))
NOT_FOUND = ['Page not found', 'There is no page at this address.', 'The home page',
             'Catch-up and cleanup for accounting firms', 'Or write to akhil@merchient.com.']
NOT_FOUND_LINKS = ['/', '/cleanup/', 'mailto:akhil@merchient.com']
PRIVACY = ['Privacy', 'This site sets no cookies. It has no forms and no trackers.',
           'If you email us, we use your address to answer you.',
           "Documents sent to us for a job are read by our software, which runs on Anthropic's Claude AI service, and "
           'by Akhil. They are never sold, and deleted when you ask.',
           build.TERMS[build.terms_case()],  # R4: the one sentence on Anthropic's terms
           # AUDIT changes: every place a copy sits, and that deleting covers them all
           'Copies of documents you email also sit in our mailbox and in the inbox of Instantly, the service our emails '
           'are sent through; once our handover link opens, documents sent through it sit on its server. Deleting covers '
           'every one of them. Your data',
           'Contact: akhil@merchient.com']


def collapse(s):
    return ' '.join(s.split())


def served(rel):
    """The address a page is served at; None for the 404 page (shown at any address)."""
    if rel == '404.html':
        return None
    return '/' + rel[:-len('index.html')] if rel.endswith('index.html') else '/' + rel


class Page(HTMLParser):
    """Links (tag, attribute, value), metas, scripts, the text of main and footer and body, and table cells in main."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links, self.metas, self.scripts = [], [], []
        self.main, self.footer, self.footer_links, self.body, self.cells = [], [], [], [], []
        self.part, self.skip, self.in_body, self.cell = None, 0, False, None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        for k in ('href', 'src'):
            if k in a:
                self.links.append((tag, k, a[k]))
                if self.part == 'footer':
                    self.footer_links.append(a[k])
        if tag == 'meta':
            self.metas.append(a)
        if tag == 'script':
            self.scripts.append(a)
        if tag == 'body':
            self.in_body = True
        if tag in ('main', 'footer'):
            self.part = tag
        if tag in ('td', 'th') and self.part == 'main':
            self.cell = []
        if tag in ('script', 'style', 'title'):
            self.skip += 1

    def handle_endtag(self, tag):
        if tag in ('main', 'footer'):
            self.part = None
        if tag == 'body':
            self.in_body = False
        if tag in ('td', 'th') and self.cell is not None:
            self.cells.append(collapse(''.join(self.cell)))
            self.cell = None
        if tag in ('script', 'style', 'title') and self.skip:
            self.skip -= 1

    def handle_data(self, data):
        if self.skip:
            return
        if self.in_body:
            self.body.append(data)
        if self.cell is not None:
            self.cell.append(data)
        if self.part == 'main':
            self.main.append(data)
        elif self.part == 'footer':
            self.footer.append(data)


def read(rel):
    with open(os.path.join(ROOT, rel), encoding='utf-8') as f:
        raw = f.read()
    page = Page()
    page.feed(raw)
    return raw, page


def target(page_url, value):
    """The published file a link reaches, or None when it leaves the site."""
    u = urlsplit(urljoin(SITE + page_url, value))
    if u.scheme != 'https' or u.netloc != 'merchient.com':
        return None
    path = posixpath.normpath(u.path) + ('/' if u.path.endswith('/') and u.path != '/' else '')
    path = path.lstrip('/')
    return path + 'index.html' if path == '' or path.endswith('/') else path


def main():
    results = []

    def check(name, problems):
        results.append((name, problems))

    # 1. the published files
    r = subprocess.run(['git', '-C', ROOT, 'ls-files'], capture_output=True, text=True)
    tracked = set(r.stdout.splitlines())
    problems = ['published but not in the live set: ' + p for p in sorted(tracked - LIVE_FILES)]
    problems += ['in the live set but not published: ' + p for p in sorted(LIVE_FILES - tracked)]
    if r.returncode != 0 or not tracked:
        problems.append('git ls-files read nothing')
    check('files: git ls-files is exactly the %d live files' % len(LIVE_FILES), problems)

    footed = {rel: read(rel) for rel in build.FOOTED}
    kept = {rel: read(rel) for rel in KEPT + OTHER}

    # 2. the footer
    want_text = collapse(ADDRESS + ' ' + ' '.join(label for _t, label in build.NAV))
    want_links = [t + 'index.html' for t, _l in build.NAV]
    problems = []
    for rel, (raw, page) in footed.items():
        text = collapse(''.join(page.footer))
        if text != want_text:
            problems.append('%s: footer reads %r' % (rel, text))
        links = [target(served(rel) or '/', v) for v in page.footer_links]
        if links != want_links:
            problems.append('%s: footer links %r' % (rel, page.footer_links))
    check('footer: all %d footed pages have the address line and the links %s'
          % (len(footed), ', '.join(label for _t, label in build.NAV)), problems)

    # 3. retired words and the register
    problems = []
    redirect_raw = {}
    for rel in REDIRECTS:
        with open(os.path.join(ROOT, rel), encoding='utf-8') as f:
            redirect_raw[rel] = f.read()
    for rel, raw in [(rel, raw) for rel, (raw, _p) in footed.items()] + list(redirect_raw.items()):
        for word in RETIRED:
            if word in raw:
                problems.append('%s contains %r' % (rel, word))
    for rel, (raw, page) in footed.items():
        text = collapse(' '.join(page.body))
        for rx, label in REGISTER:
            for m in rx.finditer(text):
                problems.append('%s: %s: ...%s...' % (rel, label, text[max(0, m.start() - 40):m.end() + 20]))
    check('words: no footed or redirect page has a retired word (%d) or a register word (%d)'
          % (len(RETIRED), len(REGISTER)), problems)

    # 4. every link reaches a published file; scripts only where listed
    problems, n = [], 0
    for rel, (raw, page) in list(footed.items()) + list(kept.items()):
        for tag, k, v in page.links:
            n += 1
            if v.startswith('mailto:'):
                if v.split('?')[0] != 'mailto:akhil@merchient.com':
                    problems.append('%s: <%s %s="%s"> (another address)' % (rel, tag, k, v))
                continue
            if served(rel) is None and not v.startswith('/'):
                problems.append('%s: <%s %s="%s"> (the 404 page needs links from the site root)' % (rel, tag, k, v))
                continue
            if v in EXTERNAL.get(rel, ()):
                continue
            t = target(served(rel) or '/', v)
            if t not in tracked:
                problems.append('%s: <%s %s="%s"> reaches %s, which is not published' % (rel, tag, k, v, t or 'outside the site'))
        low = raw.lower()
        for t in ('<form', '<iframe'):
            if t in low:
                problems.append('%s: %s found' % (rel, t))
        allowed = SCRIPTED.get(rel, ())
        for s in page.scripts:
            src = target(served(rel) or '/', s.get('src') or '')
            if not s.get('src') or src not in allowed:
                problems.append('%s: a script that is not one of its listed files: %r' % (rel, s))
        if not allowed and '<script' in low:
            problems.append('%s: <script found' % rel)
    check('links: all %d hrefs and srcs on the footed and kept pages reach a published file or akhil@; no form or iframe; '
          'scripts only on %s' % (n, ', '.join(SCRIPTED) or 'no page'), problems)

    # 5. out of the navigation
    problems = []
    for rel, (raw, page) in footed.items():
        for tag, k, v in page.links:
            t = target(served(rel) or '/', v) if served(rel) else target('/', v)
            if t in KEPT or any(o in v for o in OLD):
                problems.append('%s links %s (%s), which is out of the navigation' % (rel, v, t))
    with open(os.path.join(ROOT, 'sitemap.xml'), encoding='utf-8') as f:
        locs = re.findall(r'<loc>([^<]*)</loc>', f.read())
    for loc in locs:
        t = target('/', loc[len(SITE):] or '/')
        if t in KEPT or t in REDIRECTS or (t or '').startswith('samples/'):
            problems.append('the sitemap lists %s' % loc)
    check('navigation: no footed page links the old offer (%s); the sitemap lists no redirect and no sample'
          % ', '.join(KEPT + OLD), problems)

    # 6. the 404 page
    raw, page = footed['404.html']
    problems = []
    text = collapse(''.join(page.main))
    if text != collapse(' '.join(NOT_FOUND)):
        problems.append('main text reads %r' % text)
    main_links = [v for _t, k, v in page.links if k == 'href' and v in NOT_FOUND_LINKS]
    for want in NOT_FOUND_LINKS:
        if want not in main_links:
            problems.append('no link to ' + want)
    robots = [(m.get('content') or '').lower() for m in page.metas if (m.get('name') or '').lower() == 'robots']
    if robots != ['noindex']:
        problems.append('robots meta is %r, not noindex' % robots)
    check('404: "There is no page at this address.", links to /, /cleanup/, akhil@merchient.com; noindex', problems)

    # 7. the privacy page
    raw, page = footed['privacy/index.html']
    text = collapse(''.join(page.main))
    check('privacy: no cookies, forms or trackers; email to answer you; who reads job documents; contact; nothing else',
          [] if text == collapse(' '.join(PRIVACY)) else ['main text reads %r' % text])

    # 8. the redirect pages
    problems = []
    for rel, to in REDIRECTS.items():
        raw = redirect_raw[rel]
        page = Page()
        page.feed(raw)
        robots = [(m.get('content') or '').lower() for m in page.metas if (m.get('name') or '').lower() == 'robots']
        refresh = [(m.get('content') or '').replace(' ', '') for m in page.metas
                   if (m.get('http-equiv') or '').lower() == 'refresh']
        hrefs = [v for t, k, v in page.links if k == 'href' and t == 'a']
        if robots != ['noindex']:
            problems.append('%s: robots meta is %r' % (rel, robots))
        if refresh != ['0;url=' + to]:
            problems.append('%s: refresh is %r' % (rel, refresh))
        if hrefs != [to]:
            problems.append('%s: links %r' % (rel, hrefs))
        if collapse(''.join(page.body)) != REDIRECT_TEXT[to]:
            problems.append('%s: body text reads %r' % (rel, collapse(''.join(page.body))))
        for t in ('<script', '<form', '<iframe', '<img', '<link rel="stylesheet"'):
            if t in raw.lower():
                problems.append('%s: %s found' % (rel, t))
    check('redirects: %s each noindex, a refresh and one link to its target, no other text'
          % ', '.join('%s -> %s' % (k, v) for k, v in REDIRECTS.items()), problems)

    # 9. /cleanup/'s table comes from the one-month example's PDF
    raw, page = footed['cleanup/index.html']
    body, _foot, _n = samples_check.pdf_text_plain(os.path.join(ROOT, 'samples/year-cleanup-sample.pdf'))
    run = ' '.join(page.cells).split()
    pdf = ' '.join(body)
    problems = []
    if not run:
        problems.append('no table cells found on /cleanup/')
    elif ' %s ' % ' '.join(run) not in ' %s ' % pdf:
        problems.append('the table cells are not a run of words in the PDF: %r' % ' '.join(run))
    figures = samples_check.FIGURE.findall(' '.join(run))
    check('cleanup: the table (%d cells, %d figures) is a run of words in samples/year-cleanup-sample.pdf'
          % (len(page.cells), len(figures)), problems)

    # 10. the drafts for a lawyer: the agreement's page and PDF say the same words on one page; both drafts say so
    import make_nda  # R4: the accounts lane's agreement, word for word (its text and PDF copied byte for byte)
    problems = []
    page_words = make_nda.article_words()
    text_words = make_nda.text_words(open(make_nda.TXT, encoding='utf-8').read())
    pdf_words, pages = make_nda.pdf_words()
    if page_words != text_words:
        problems.append('the page (%d words) and the agreement text (%d words) differ' % (len(page_words), len(text_words)))
    if DRAFT not in ' '.join(page_words[:20]) or DRAFT not in ' '.join(pdf_words[:60]):
        problems.append('the agreement (page or PDF) does not open with %r' % DRAFT)
    raw, page = footed['nda/index.html']
    for f in ('merchient-confidentiality-agreement-draft.pdf', 'merchient-confidentiality-agreement-draft.txt'):
        if f not in [v for _t, _k, v in page.links]:
            problems.append('/nda/ does not link %s' % f)
    raw, page = footed['consent/index.html']
    text = collapse(''.join(page.main))
    if not text.startswith(DRAFT + '. This is not legal advice.'):
        problems.append('/consent/ does not start with %r' % (DRAFT + '. This is not legal advice.'))
    check('drafts: /nda/ is the agreement text word for word (%d words; its PDF %d pages), headed %r; /consent/ headed so and "not legal advice"'
          % (len(page_words), pages, DRAFT), problems)

    # 11. the blackout tool: its policy forbids connections; the pinned PDF.js files are the bytes recorded
    import hashlib
    problems = []
    raw, page = footed['blackout/index.html']
    csp = [m.get('content', '') for m in page.metas if (m.get('http-equiv') or '').lower() == 'content-security-policy']
    if len(csp) != 1 or "connect-src 'none'" not in csp[0] or "default-src 'none'" not in csp[0]:
        problems.append('the blackout page\'s policy is %r' % csp)
    for rel, want in PINNED.items():
        with open(os.path.join(ROOT, rel), 'rb') as f:
            got = hashlib.sha256(f.read()).hexdigest()
        if got != want:
            problems.append('%s sha256 %s, not %s' % (rel, got, want))
    with open(os.path.join(ROOT, 'blackout/blackout-pdf.js'), encoding='utf-8') as f:
        js = f.read()
    for word in ('fetch(', 'XMLHttpRequest', 'WebSocket', 'sendBeacon', 'standardFontDataUrl', 'cMapUrl', 'wasmUrl', 'iccUrl'):
        if word in js or word in open(os.path.join(ROOT, 'blackout/blackout.js'), encoding='utf-8').read():
            problems.append('the tool\'s own code names %s' % word)
    check('blackout: the page allows no connection (connect-src \'none\'); PDF.js files are the %d pinned sha256s; the tool\'s '
          'own code fetches nothing and gives PDF.js no address to fetch from' % len(PINNED), problems)

    bad = 0
    for name, problems in results:
        print(('ok    ' if not problems else 'FAIL  ') + name)
        for p in problems:
            print('        - ' + p)
        bad += bool(problems)
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
