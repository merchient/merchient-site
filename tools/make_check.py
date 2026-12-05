#!/usr/bin/env python3
"""/check/: the accounts lane's one page, "How to check our work, and where your files go", word for word (paste R7,
stage 3, 5 Dec 2026).

    python3 -I tools/make_check.py           copies the accounts lane's page (its text and its PDF, byte for byte) to
                                             check/merchient-how-to-check-our-work.{txt,pdf} and writes the page's
                                             article from that text
    python3 -I tools/make_check.py --check   changes nothing; reads only this folder. It fails if the page's article is
                                             not the site's text word for word, if it is not what the text gives, or if
                                             the PDF does not draw the same words. If the accounts lane's page differs
                                             from the site's copy, it says so in a note and does not fail.

The source is ~/code/merchient-accounts/out/cleanup/check/how-to-check-our-work.{txt,pdf} (read only).
"""
import os
import re
import shutil
import sys
from datetime import datetime
from html import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_nda  # noqa: E402  (blocks, items, text_words and the article's word reader)
import samples_check  # noqa: E402  (the site's PDF reader)

SRC = os.path.join(os.path.expanduser('~'), 'code', 'merchient-accounts', 'out', 'cleanup', 'check')
SRC_TXT = os.path.join(SRC, 'how-to-check-our-work.txt')
SRC_PDF = os.path.join(SRC, 'how-to-check-our-work.pdf')
TXT = os.path.join(ROOT, 'check', 'merchient-how-to-check-our-work.txt')
PDF = os.path.join(ROOT, 'check', 'merchient-how-to-check-our-work.pdf')
PAGE = os.path.join(ROOT, 'check', 'index.html')
BLOCK = re.compile(r'(<!-- check -->)(.*?)(<!-- /check -->)', re.S)


def article(text):
    out = ['    <article class="doc-page" aria-labelledby="check-title">']
    for b in make_nda.blocks(text):
        if len(b) == 2 and re.fullmatch(r'=+', b[1]):
            out.append('      <h1 id="check-title">%s</h1>' % escape(b[0], quote=False))
        elif len(b) == 2 and re.fullmatch(r'-+', b[1]):
            out.append('      <h2>%s</h2>' % escape(b[0], quote=False))
        elif b[0].startswith('  - '):
            out.append('      <ul>')
            out += ['        <li>%s</li>' % escape(i, quote=False) for i in make_nda.items(b, r'  - ')]
            out.append('      </ul>')
        else:
            out.append('      <p>%s</p>' % escape(' '.join(l.strip() for l in b), quote=False))
    out.append('    </article>')
    return '\n'.join(out)


def pdf_words(path=None):
    pages = samples_check.pdf_pages(path or PDF)
    common = set.intersection(*[set(p) for p in pages]) if len(pages) > 1 else set()  # running headers, if any
    return ' '.join(t for p in pages for t in p if t not in common).split(), len(pages)


def source_note():
    if not (os.path.exists(SRC_TXT) and os.path.exists(SRC_PDF)):
        return 'make_check note: the accounts lane\'s page is not on this computer; the site\'s copy was checked alone.'
    if open(SRC_TXT, 'rb').read() == open(TXT, 'rb').read() and open(SRC_PDF, 'rb').read() == open(PDF, 'rb').read():
        return None
    when = datetime.fromtimestamp(os.path.getmtime(SRC_TXT)).strftime('%d %b %Y %H:%M')
    return ('make_check note: the accounts lane changed its page (%s) and it differs from the site\'s copy. The site '
            'publishes its own copy, which the checks passed. To take the new one: python3 -I tools/make_check.py, then '
            'python3 tools/check.py and the evidence review.' % when)


HELD = ('the accounts lane corrects four lines an evidence review found untrue (R7: "one per payee"; "each one is a '
        'line we did not guess"; the copies leave out the intake folder and the answer cache; "You pick the day")')


def published():
    import subprocess
    out = subprocess.run(['git', 'ls-files', 'check/index.html'], cwd=ROOT, capture_output=True, text=True).stdout
    return bool(out.strip())


def main(argv):
    if '--check' in argv and not published():
        print('make_check --check: /check/ is held, not published, until %s; nothing to check in what a push publishes' % HELD)
        return 0
    if '--check' in argv:
        text = open(TXT, encoding='utf-8').read()
        page = open(PAGE, encoding='utf-8').read()
        problems = []
        words = make_nda.article_words(PAGE)
        if words != make_nda.text_words(text):
            problems.append('the page\'s article is not the site\'s text word for word')
        m = BLOCK.search(page)
        if not m or m.group(2).strip() != article(text).strip():
            problems.append('the page\'s article is not what the text gives: run python3 -I tools/make_check.py')
        pw, n = pdf_words()
        flat = ''.join(pw)
        missing = [w for w in make_nda.text_words(text) if w not in flat]
        if missing:
            problems.append('the PDF does not draw %d of the text\'s words, such as %r' % (len(missing), missing[:3]))
        for p in problems:
            print('FAIL  ' + p)
        print('make_check --check: the page is the site\'s text word for word (%d words); the PDF (%d page%s) draws them; %s'
              % (len(words), n, '' if n == 1 else 's', 'all well' if not problems else '%d problem(s)' % len(problems)))
        note = source_note()
        if note:
            print(note)
        return 1 if problems else 0
    if not (os.path.exists(SRC_TXT) and os.path.exists(SRC_PDF)):
        print('make_check: the accounts lane\'s page is not on this computer (%s); nothing written' % SRC)
        return 1
    shutil.copyfile(SRC_TXT, TXT)
    shutil.copyfile(SRC_PDF, PDF)
    text = open(TXT, encoding='utf-8').read()
    page = open(PAGE, encoding='utf-8').read()
    m = BLOCK.search(page)
    if not m:
        sys.exit('make_check: check/index.html needs one <!-- check --> ... <!-- /check --> pair')
    page = page[:m.start(2)] + '\n' + article(text) + '\n    ' + page[m.end(2):]
    with open(PAGE, 'w', encoding='utf-8', newline='\n') as f:
        f.write(page)
    print('make_check: copied the accounts lane\'s page (text and PDF) and wrote the article of check/index.html (%d words)'
          % len(make_nda.text_words(text)))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
