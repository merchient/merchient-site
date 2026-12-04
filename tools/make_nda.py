#!/usr/bin/env python3
"""/nda/: the accounts lane's confidentiality agreement, word for word (paste R4, 4 Dec 2026).

    python3 -I tools/make_nda.py            copies the accounts lane's agreement (its text and its PDF, byte for byte) to
                                            nda/merchient-confidentiality-agreement-draft.{txt,pdf} and writes the
                                            page's article from that text
    python3 -I tools/make_nda.py --check    changes nothing; reads only this folder. It fails if the page's article is
                                            not the site's text word for word, if either does not start with the draft
                                            line, or if a blank (____) is left. If the accounts lane's agreement
                                            differs from the site's copy, it says so in a note and does not fail.

The source is ~/code/merchient-accounts/out/cleanup/agreement/cleanup-confidentiality-agreement.{txt,pdf} (read only).
It replaces tools/make_nda_pdf.py, which built the site's own older draft.
"""
import os
import re
import shutil
import sys
from datetime import datetime
from html import escape
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(os.path.expanduser('~'), 'code', 'merchient-accounts', 'out', 'cleanup', 'agreement')
SRC_TXT = os.path.join(SRC, 'cleanup-confidentiality-agreement.txt')
SRC_PDF = os.path.join(SRC, 'cleanup-confidentiality-agreement.pdf')
TXT = os.path.join(ROOT, 'nda', 'merchient-confidentiality-agreement-draft.txt')
PDF = os.path.join(ROOT, 'nda', 'merchient-confidentiality-agreement-draft.pdf')
PAGE = os.path.join(ROOT, 'nda', 'index.html')
DRAFT = 'Draft: to be read by a lawyer before use.'
BLOCK = re.compile(r'(<!-- nda -->)(.*?)(<!-- /nda -->)', re.S)


def blocks(text):
    out, cur = [], []
    for line in text.splitlines():
        if line.strip():
            cur.append(line.rstrip())
        elif cur:
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


def items(lines, marker):
    """The items of an indented list ('  - ' or '  1. '), each with its continuation lines joined."""
    found = []
    for line in lines:
        m = re.match(marker, line)
        if m:
            found.append(line[m.end():].strip() if marker.endswith('- ') else line.strip())
        else:
            found[-1] += ' ' + line.strip()
    return found


def article(text):
    out = ['    <article class="doc-page" aria-labelledby="nda-title">']
    sig = []
    for b in blocks(text):
        if len(b) == 2 and re.fullmatch(r'=+', b[1]):
            out.append('      <h2 id="nda-title">%s</h2>' % escape(b[0], quote=False))
        elif len(b) == 2 and re.fullmatch(r'-+', b[1]):
            out.append('      <h3>%s</h3>' % escape(b[0], quote=False))
        elif b == [DRAFT]:
            out.append('      <p class="draft-head">%s</p>' % escape(DRAFT, quote=False))
        elif b[0].startswith('  - '):
            out.append('      <ul>')
            out += ['        <li>%s</li>' % escape(i, quote=False) for i in items(b, r'  - ')]
            out.append('      </ul>')
        elif re.match(r'  \d+\. ', b[0]):
            out += ['      <p>%s</p>' % escape(i, quote=False) for i in items(b, r'  \d+\. ')]
        elif b[0].startswith('For ') and len(b) > 1 and all(l.startswith('  ') for l in b[1:]):
            sig.append('        <div>\n          <p><strong>%s</strong></p>\n%s\n        </div>' % (
                escape(b[0], quote=False), '\n'.join('          <p>%s</p>' % escape(l.strip(), quote=False) for l in b[1:])))
        else:
            out.append('      <p>%s</p>' % escape(' '.join(l.strip() for l in b), quote=False))
    if sig:
        out.append('      <div class="sig-grid">')
        out += sig
        out.append('      </div>')
    out.append('    </article>')
    return '\n'.join(out)


def text_words(text):
    """The words of the agreement's text, less its underlines and list dashes."""
    return [w for w in text.split() if not re.fullmatch(r'[=-]{3,}|-', w)]


class Words(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.inside, self.buf = 0, []

    def handle_starttag(self, tag, attrs):
        if tag == 'article':
            self.inside += 1
        if self.inside:
            self.buf.append(' ')

    def handle_endtag(self, tag):
        if self.inside:
            self.buf.append(' ')
        if tag == 'article':
            self.inside -= 1

    def handle_data(self, data):
        if self.inside:
            self.buf.append(data)


def article_words(path=None):
    p = Words()
    p.feed(open(path or PAGE, encoding='utf-8').read())
    return ''.join(p.buf).split()


def pdf_words(path=None):
    """(the words the PDF draws, its page count), via the site's own reader."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import samples_check
    pages = samples_check.pdf_pages(path or PDF)
    return ' '.join(t for p in pages for t in p).split(), len(pages)


def source_note():
    if not (os.path.exists(SRC_TXT) and os.path.exists(SRC_PDF)):
        return 'make_nda note: the accounts lane\'s agreement is not on this computer; the site\'s copy was checked alone.'
    same = open(SRC_TXT, 'rb').read() == open(TXT, 'rb').read() and open(SRC_PDF, 'rb').read() == open(PDF, 'rb').read()
    if same:
        return None
    when = datetime.fromtimestamp(os.path.getmtime(SRC_TXT)).strftime('%d %b %Y %H:%M')
    return ('make_nda note: the accounts lane changed its agreement (%s) and it differs from the site\'s copy. The site '
            'publishes its own copy, which the checks passed. To take the new one: python3 -I tools/make_nda.py, then '
            'python3 tools/check.py and the evidence review.' % when)


def main(argv):
    if '--check' in argv:
        text = open(TXT, encoding='utf-8').read()
        page = open(PAGE, encoding='utf-8').read()
        problems = []
        if article_words() != text_words(text):
            problems.append('the page\'s article is not the site\'s text word for word')
        m = BLOCK.search(page)
        if not m or m.group(2).strip() != article(text).strip():
            problems.append('the page\'s article is not what the text gives: run python3 -I tools/make_nda.py')
        if not text.split('\n\n')[1].strip() == DRAFT and DRAFT not in text[:400]:
            problems.append('the text does not open with the draft line')
        if '____' in page or '____' in text:
            problems.append('a blank (____) is left')
        pw, n = pdf_words()
        if DRAFT not in ' '.join(pw[:60]):  # the PDF draws its footer first, then the title and the draft line
            problems.append('the PDF does not open with the draft line')
        for p in problems:
            print('FAIL  ' + p)
        print('make_nda --check: the page is the site\'s text word for word (%d words); the PDF has %d pages; %s' % (
            len(article_words()), n, 'all well' if not problems else '%d problem(s)' % len(problems)))
        note = source_note()
        if note:
            print(note)
        return 1 if problems else 0
    if not (os.path.exists(SRC_TXT) and os.path.exists(SRC_PDF)):
        print('make_nda: the accounts lane\'s agreement is not on this computer (%s); nothing written' % SRC)
        return 1
    text = open(SRC_TXT, encoding='utf-8').read()
    if '____' in text:
        sys.exit('make_nda: the accounts lane\'s agreement still has a blank; not copied')
    shutil.copyfile(SRC_TXT, TXT)
    shutil.copyfile(SRC_PDF, PDF)
    page = open(PAGE, encoding='utf-8').read()
    m = BLOCK.search(page)
    if not m:
        sys.exit('make_nda: nda/index.html needs one <!-- nda --> ... <!-- /nda --> pair')
    page = page[:m.start(2)] + '\n' + article(text) + '\n    ' + page[m.end(2):]
    with open(PAGE, 'w', encoding='utf-8', newline='\n') as f:
        f.write(page)
    print('make_nda: copied the accounts lane\'s agreement (text and PDF) and wrote the article of nda/index.html (%d words)'
          % len(text_words(text)))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
