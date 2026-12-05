#!/usr/bin/env python3
"""The check for the samples' web pages (paste site-d1203). Run: python3 -I tools/samples_check.py

Each sample is a PDF in samples/ (the download) and a web page built from the same content:
  samples/renewal-policy-check.pdf  ->  samples/renewal-policy-check/index.html
  samples/year-cleanup-sample.pdf   ->  samples/year-cleanup/index.html (K4b: the practice lane's catch-up sample;
                                       samples/month-end-close/ sends visitors there)
The PDFs come from ReportLab: their page text is in compressed content streams. This script reads them with the
standard library only (ASCII85 and Flate, then the strings drawn by Tj), so it needs no PDF package.

Exits 0 only when every check holds; prints one line per check. For each sample:
  1. The page's <article class="sample-doc"> holds the PDF's text word for word, in the PDF's order: both pages, with
     the footer drawn on each page left out (runs of underscores, the sign-off blanks, count as one word).
  2. Its <p class="doc-foot"> is the PDF's footer line, word for word.
  3. Every figure (each run of digits, with its $, sign, %, commas and decimals) is the same on both, the same number
     of times. Check 1 already implies it; this line says it in numbers.
  4. Outside the article, the page says the account is made up and that it is not advice, links to its PDF and to the
     samples index, and has no figure of its own (so no number on the page comes from anywhere but the PDF).
  5. The page is noindex, and has no script, form, iframe or outside address.
And for samples/index.html: it links the pages and PDFs in INDEX_LINKS and none in INDEX_NOT (paste K4 took the renewal
sample out of the navigation), says the accounts are made up, and is noindex.

  python3 -I tools/samples_check.py           the checks
  python3 -I tools/samples_check.py --dump    print each PDF's words, the order the web page must follow
"""
import base64
import os
import re
import sys
import zlib
from collections import Counter
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAMPLES = (  # K4b: the practice lane's catch-up sample (page 1 the three-month test, page 2 a full catch-up), copied
           # unchanged from ~/code/merchient-practice/delivery/samples/year-cleanup-sample.pdf; read 'plain' (every
           # string in drawing order, the bullet character dropped, no footer line)
           ('samples/year-cleanup-sample.pdf', 'samples/year-cleanup/index.html', 'It is not advice.', 'plain'),
           # R8: three more, one page each, by kind of business (tools/make_kind_samples.py)
           ('samples/building-contractor-sample.pdf', 'samples/building-contractor/index.html', 'It is not advice.', 'plain'),
           ('samples/online-seller-sample.pdf', 'samples/online-seller/index.html', 'It is not advice.', 'plain'),
           ('samples/dental-office-sample.pdf', 'samples/dental-office/index.html', 'It is not advice.', 'plain'),)
INDEX = 'samples/index.html'
INDEX_LINKS = ('year-cleanup/', 'year-cleanup-sample.pdf', 'building-contractor/', 'online-seller/', 'dental-office/')  # R8
INDEX_NOT = ('renewal-policy-check', 'month-end-close')
FIGURE = re.compile(r'[-+]?\$?\d[\d,]*(?:\.\d+)?%?')
STREAM = re.compile(rb'/Filter \[ /ASCII85Decode /FlateDecode \] /Length (\d+)\s*>>\s*stream\r?\n')
STRING = re.compile(rb'\(((?:\\.|[^\\)])*)\)\s*Tj')
ESCAPES = {b'n': b'\n', b'r': b'\r', b't': b'\t', b'b': b'\b', b'f': b'\f', b'(': b'(', b')': b')', b'\\': b'\\'}


def unescape(s):
    out, i = bytearray(), 0
    while i < len(s):
        c = s[i:i + 1]
        if c != b'\\':
            out += c
            i += 1
            continue
        m = re.match(rb'[0-7]{1,3}', s[i + 1:i + 4])
        if m:
            out.append(int(m.group(0), 8) & 0xFF)
            i += 1 + len(m.group(0))
        else:
            out += ESCAPES.get(s[i + 1:i + 2], s[i + 1:i + 2])
            i += 2
    return out.decode('cp1252')


def pdf_pages(path):
    """The strings drawn on each page, in drawing order (one content stream per page)."""
    raw = open(path, 'rb').read()
    pages = []
    for m in STREAM.finditer(raw):
        data = raw[m.end():m.end() + int(m.group(1))].strip()
        if data.startswith(b'<~'):
            data = data[2:]
        if data.endswith(b'~>'):
            data = data[:-2]
        text = zlib.decompress(base64.a85decode(data))
        pages.append([unescape(s) for s in STRING.findall(text)])
    return pages


def pdf_text_plain(path):
    """(words of all pages in drawing order, None, page count): for PDFs with no footer line (the practice lane's
    sample). The bullet character ReportLab draws before a list item (\\x7f in its encoding) is not a word."""
    pages = pdf_pages(path)
    return words(' '.join(t.replace('\x7f', ' ') for page in pages for t in page)), None, len(pages)


def words(text):
    return re.sub(r'_{2,}', '__', ' '.join(text.split())).split()


def pdf_text(path):
    """(body words of all pages, the footer line, page count). Each page draws its footer first, then 'Page N'."""
    pages = pdf_pages(path)
    footers = {p[0] for p in pages if p}
    numbers = [p[1] if len(p) > 1 else '' for p in pages]
    if len(footers) != 1 or numbers != ['Page %d' % i for i in range(1, len(pages) + 1)]:
        raise SystemExit('%s: the footer and page number are not the first two strings of every page (%r, %r)'
                         % (path, footers, numbers))
    body = []
    for p in pages:
        body += words(' '.join(p[2:]))
    return body, footers.pop(), len(pages)


class Page(HTMLParser):
    """Text inside article.sample-doc (less .page-mark and .doc-foot), the doc-foot text, the text outside the
    article within main, links, metas, and tags seen."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.doc, self.foot, self.outside = [], [], []
        self.links, self.metas, self.tags = [], [], set()
        self.stack = []  # (tag, role) role: doc, foot, mark, main, skip, or None

    INLINE = {'a', 'strong', 'b', 'em', 'i', 'span', 'small', 'abbr', 'code'}

    def role(self):
        for _t, r in reversed(self.stack):
            if r:
                return r
        return None

    def gap(self, tag):
        """A block or a table cell starts or ends: the text on either side is two words, as a browser shows it."""
        if tag not in self.INLINE:
            self.handle_data(' ')

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.tags.add(tag)
        self.gap(tag)
        cls = (a.get('class') or '').split()
        for k in ('href', 'src'):
            if a.get(k):
                self.links.append(a[k])
        if tag == 'meta':
            self.metas.append(a)
        if tag in ('meta', 'link', 'br', 'img', 'hr', 'input'):
            return
        r = None
        if tag == 'article' and 'sample-doc' in cls:
            r = 'doc'
        elif 'doc-foot' in cls:
            r = 'foot'
        elif 'page-mark' in cls:
            r = 'mark'
        elif tag == 'main':
            r = 'main'
        elif tag in ('script', 'style', 'title', 'head'):
            r = 'skip'
        self.stack.append((tag, r))

    def handle_endtag(self, tag):
        self.gap(tag)
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                break

    def handle_data(self, data):
        r = self.role()
        if r == 'doc':
            self.doc.append(data)
        elif r == 'foot':
            self.foot.append(data)
        elif r == 'main':
            self.outside.append(data)


def read_page(rel):
    p = Page()
    with open(os.path.join(ROOT, rel), encoding='utf-8') as f:
        raw = f.read()
    p.feed(raw)
    return raw, p


def first_difference(a, b):
    for i, (x, y) in enumerate(zip(a, b)):
        if x != y:
            return 'word %d: the PDF has %r, the page has %r (PDF: ...%s...; page: ...%s...)' % (
                i + 1, x, y, ' '.join(a[max(0, i - 6):i + 6]), ' '.join(b[max(0, i - 6):i + 6]))
    return 'the PDF has %d words, the page %d; the extra: %r' % (
        len(a), len(b), ' '.join((a if len(a) > len(b) else b)[min(len(a), len(b)):][:12]))


def meta_robots(p):
    return [(m.get('content') or '').lower() for m in p.metas if (m.get('name') or '').lower() == 'robots']


def main(argv):
    if '--dump' in argv:
        for pdf, _page, _n, mode in SAMPLES:
            body, foot, n = (pdf_text_plain if mode == 'plain' else pdf_text)(os.path.join(ROOT, pdf))
            print('#### %s: %d pages, %d words; footer: %s' % (pdf, n, len(body), foot))
            for i, p in enumerate(pdf_pages(os.path.join(ROOT, pdf)), 1):
                print('-- page %d' % i)
                for s in (p if mode == 'plain' else p[2:]):
                    print('   ' + s)
        return 0

    results = []

    def check(name, problems):
        results.append((name, problems))

    for pdf, rel, advice, mode in SAMPLES:
        body, foot, n = (pdf_text_plain if mode == 'plain' else pdf_text)(os.path.join(ROOT, pdf))
        raw, page = read_page(rel)
        doc = words(''.join(page.doc))
        check('%s: the article is %s word for word (%d words, %d pages)' % (rel, pdf, len(body), n),
              [] if doc == body else [first_difference(body, doc)])
        got = ' '.join(''.join(page.foot).split())
        if foot is None:
            check('%s: no doc-foot, as the PDF has no footer line' % rel, [] if not got else ['doc-foot reads %r' % got])
        else:
            check('%s: the doc-foot is the PDF footer: "%s"' % (rel, foot),
                  [] if got == foot else ['doc-foot reads %r' % got])
        a, b = Counter(FIGURE.findall(' '.join(body))), Counter(FIGURE.findall(' '.join(doc)))
        check('%s: the same %d figures (%d distinct) as the PDF, each the same number of times'
              % (rel, sum(a.values()), len(a)),
              [] if a == b else ['only in the PDF: %r' % dict(a - b), 'only on the page: %r' % dict(b - a)])
        outside = ' '.join(''.join(page.outside).split())
        problems = []
        if 'made-up account' not in outside.lower() and 'made up' not in outside.lower():
            problems.append('no line outside the article says the account is made up')
        if advice not in outside:
            problems.append('no %r outside the article' % advice)
        if FIGURE.search(outside):
            problems.append('a figure outside the article: %r' % FIGURE.findall(outside))
        pdf_name = os.path.basename(pdf)
        if '../' + pdf_name not in page.links:
            problems.append('no link to ../' + pdf_name)
        if '../' not in page.links:
            problems.append('no link to the samples index (../)')
        check('%s: outside the article it says made up and "%s", links its PDF and the index, and has no figure'
              % (rel, advice), problems)
        problems = []
        if meta_robots(page) != ['noindex']:
            problems.append('robots meta is %r' % meta_robots(page))
        for t in ('script', 'form', 'iframe'):
            if t in page.tags:
                problems.append('<%s> found' % t)
        for u in re.findall(r'https?://[^\s"\'<>]+', raw):
            if not u.startswith('https://merchient.com/'):
                problems.append('outside address ' + u)
        check('%s: noindex; no script, form, iframe or outside address' % rel, problems)

    raw, page = read_page(INDEX)
    text = ' '.join(''.join(page.outside).split())
    problems = []
    for want in INDEX_LINKS:
        if want not in page.links:
            problems.append('no link to ' + want)
    for gone in INDEX_NOT:  # paste K4: the renewal sample is out of the navigation
        if any(gone in link for link in page.links):
            problems.append('links ' + gone)
    if 'made-up' not in text and 'made up' not in text:
        problems.append('does not say the accounts are made up')
    if meta_robots(page) != ['noindex']:
        problems.append('robots meta is %r' % meta_robots(page))
    for t in ('script', 'form', 'iframe'):
        if t in page.tags:
            problems.append('<%s> found' % t)
    check('%s: links %s and not %s; says made up, noindex, no script, form or iframe'
          % (INDEX, ', '.join(INDEX_LINKS), ', '.join(INDEX_NOT)), problems)

    bad = 0
    for name, problems in results:
        print(('ok    ' if not problems else 'FAIL  ') + name)
        for p in problems:
            print('        - ' + p)
        bad += bool(problems)
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
