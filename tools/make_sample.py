#!/usr/bin/env python3
"""The site's catch-up sample: samples/year-cleanup-sample.pdf and the article of samples/year-cleanup/index.html
(paste R2, 4 Dec 2026; changed the same evening, when the practice lane rebuilt its sample with QA's changes).

    python3 -I tools/make_sample.py            copies the practice lane's sample PDF, unchanged, to
                                               samples/year-cleanup-sample.pdf, and writes the page's article from
                                               that PDF's own words (every word and number is the PDF's)
    python3 -I tools/make_sample.py --check    changes nothing; reads only this folder. It fails if the page's article
                                               is not what the site's PDF gives, or if a person is named. If the
                                               practice lane's sample differs from the site's copy, it says so in a
                                               note and does not fail: a rebuild there never stops a push.

The PDF is the practice lane's (~/code/merchient-practice/delivery/samples/year-cleanup-sample.pdf), byte for byte.
To take a newer one: run this script, then python3 tools/check.py, then the evidence review, then commit.
Standard library only (ASCII85 and Flate, then the strings drawn by Tj; the reader is tools/samples_check.py's).
"""
import os
import re
import shutil
import sys
import zlib
import base64
from datetime import datetime
from html import escape

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import samples_check  # noqa: E402  (the site's own PDF reader)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = os.path.join(os.path.expanduser('~'), 'code', 'merchient-practice', 'delivery', 'samples',
                      'year-cleanup-sample.pdf')
PDF = os.path.join(ROOT, 'samples', 'year-cleanup-sample.pdf')
PAGE = os.path.join(ROOT, 'samples', 'year-cleanup', 'index.html')
OWNER = re.compile(r"\b[A-Z][a-z]+'s (personal spending|owner draw|draw)")  # K12: the sample names no person
MONTHS = ('Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec')
BLOCK = re.compile(rb'BT (.*?) ET', re.S)
FONT = re.compile(rb'/(F\d+) ([\d.]+) Tf')
STRING = re.compile(rb'\(((?:\\.|[^\\)])*)\)\s*Tj')
FONTS = re.compile(rb'/(F\d+) \d+ 0 R')


def streams(raw):
    out = []
    for m in samples_check.STREAM.finditer(raw):
        data = raw[m.end():m.end() + int(m.group(1))].strip()
        if data.startswith(b'<~'):
            data = data[2:]
        if data.endswith(b'~>'):
            data = data[:-2]
        out.append(zlib.decompress(base64.a85decode(data)))
    return out


def font_names(raw):
    """{'F1': 'Helvetica', ...} from the PDF's font objects."""
    names = {}
    for m in re.finditer(rb'/BaseFont /([\w-]+) .*?/Name /(F\d+)', raw):
        names[m.group(2).decode()] = m.group(1).decode()
    return names


def blocks(path):
    """Per page, the text blocks in drawing order: (role, text). A role comes from the block's font: the page head
    (bold, 14), a heading (bold, 10), the note (oblique), a paragraph, a list item (ReportLab's bullet), or a table
    cell (a block that sets no font of its own)."""
    raw = open(path, 'rb').read()
    names = font_names(raw)
    pages = []
    for content in streams(raw):
        page = []
        for b in BLOCK.findall(content):
            parts = [samples_check.unescape(s) for s in STRING.findall(b)]
            if not parts:
                continue
            text = ' '.join(' '.join(parts).split())
            f = FONT.search(b)
            if not f:
                tm = re.search(rb'1 0 0 1 ([\d.-]+) ([\d.-]+) Tm', b)
                page.append(('cell', text, float(tm.group(2)) if tm else None, float(tm.group(1)) if tm else 0.0))  # y: its row; x: its column
                continue
            else:
                face, size = names.get(f.group(1).decode(), ''), float(f.group(2))
                if face.endswith('Bold'):
                    role = 'head' if size >= 12 else 'h3'
                elif face.endswith('Oblique') or face.endswith('Italic'):
                    role = 'note'
                elif text.startswith('\x7f'):
                    role, text = 'li', text[1:].strip()
                else:
                    role = 'p'
            page.append((role, text))
        pages.append(page)
    return pages


def table(cells):
    """[(text, y, x)] -> rows: the cells drawn at one height are one row, and the first row is the header. A cell goes
    under the header it is drawn at or right of (numbers are drawn right-aligned); a column a row leaves empty is ''."""
    rows = []
    for text, y, x in cells:
        if rows and rows[-1][0] == y:
            rows[-1][1].append((x, text))
        else:
            rows.append((y, [(x, text)]))
    head = [x for x, _t in rows[0][1]]
    out = [[t for _x, t in rows[0][1]]]
    for _y, row in rows[1:]:
        line = [''] * len(head)
        for x, t in row:
            col = max([i for i, hx in enumerate(head) if hx - 8 <= x] or [0])
            if line[col]:
                raise SystemExit('make_sample: two cells of a row fall under one header (%r): %r' % (out[0][col], row))
            line[col] = t
        out.append(line)
    rows = out
    return rows


def article(pages):
    out = ['    <article class="sample-doc" aria-labelledby="doc-title">']
    for n, page in enumerate(pages):
        if n:
            out.append('      <hr class="doc-break">')
        i = 0
        while i < len(page):
            role, text = page[i][0], page[i][1]
            if role == 'cell':
                cells = []
                while i < len(page) and page[i][0] == 'cell':
                    cells.append((page[i][1], page[i][2], page[i][3]))
                    i += 1
                rows = table(cells)
                head = rows[0]
                out.append('      <div class="rb-wrap">')
                out.append('        <table class="rb ties">')
                out.append('          <thead><tr>%s</tr></thead>' % ''.join(
                    '<th scope="col">%s</th>' % escape(h, quote=False) for h in head))
                out.append('          <tbody>')
                for r in rows[1:]:
                    out.append('            <tr>%s</tr>' % ''.join(
                        '<td data-label="%s">%s</td>' % (escape(h), escape(c, quote=False)) for h, c in zip(head, r)))
                out.append('          </tbody>')
                out.append('        </table>')
                out.append('      </div>')
                continue
            if role == 'li':
                out.append('      <ul>')
                while i < len(page) and page[i][0] == 'li':
                    out.append('        <li>%s</li>' % escape(page[i][1], quote=False))
                    i += 1
                out.append('      </ul>')
                continue
            if role == 'head':
                out.append('      <h2%s>%s</h2>' % (' id="doc-title"' if n == 0 else '', escape(text, quote=False)))
            elif role == 'h3':
                out.append('      <h3>%s</h3>' % escape(text, quote=False))
            elif role == 'note':
                out.append('      <p class="doc-note">%s</p>' % escape(text, quote=False))
            else:
                out.append('      <p>%s</p>' % escape(text, quote=False))
            i += 1
    out.append('    </article>')
    return '\n'.join(out)


def with_article(page_html, art):
    a = page_html.index('    <article class="sample-doc"')
    b = page_html.index('</article>') + len('</article>')
    return page_html[:a] + art + page_html[b:]


def named(pages):
    return [b[1] for page in pages for b in page if OWNER.search(b[1])]


def source_note():
    """None if the practice lane's sample is the site's copy; else one line saying how it differs."""
    if not os.path.exists(SOURCE):
        return 'make_sample note: the practice lane\'s sample is not on this computer; the site\'s copy was checked alone.'
    if open(SOURCE, 'rb').read() == open(PDF, 'rb').read():
        return None
    when = datetime.fromtimestamp(os.path.getmtime(SOURCE)).strftime('%d %b %Y %H:%M')
    return ('make_sample note: the practice lane rebuilt its sample (%s) and it differs from the site\'s copy. '
            'The site publishes its own copy, which the checks passed. To take the new one: python3 -I '
            'tools/make_sample.py, then python3 tools/check.py and the evidence review.' % when)


def main(argv):
    if '--check' in argv:
        pages = blocks(PDF)
        current = open(PAGE, encoding='utf-8').read()
        same = current == with_article(current, article(pages))
        people = named(pages)
        print('make_sample --check: the page\'s article %s the site\'s PDF (%d pages, %d blocks); %s.' % (
            'matches' if same else 'does NOT match', len(pages), sum(len(p) for p in pages),
            'no person named' if not people else 'A PERSON IS NAMED: %r' % people))
        note = source_note()
        if note:
            print(note)
        return 0 if same and not people else 1
    if not os.path.exists(SOURCE):
        print('make_sample: the practice lane\'s sample is not on this computer (%s); nothing written' % SOURCE)
        return 1
    pages = blocks(SOURCE)
    people = named(pages)
    if people:
        raise SystemExit('make_sample: the practice lane\'s sample names a person, not copied: %r' % people)
    art = article(pages)
    shutil.copyfile(SOURCE, PDF)
    current = open(PAGE, encoding='utf-8').read()
    with open(PAGE, 'w', encoding='utf-8', newline='\n') as f:
        f.write(with_article(current, art))
    print('make_sample: copied %s (%d bytes) to %s and wrote the article of %s from its words' % (
        SOURCE.replace(os.path.expanduser('~'), '~'), os.path.getsize(PDF), os.path.relpath(PDF, ROOT),
        os.path.relpath(PAGE, ROOT)))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
