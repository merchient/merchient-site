#!/usr/bin/env python3
"""Builds nda/merchient-confidentiality-agreement-draft.pdf from the agreement on nda/index.html (paste K4, 4 Dec 2026).

    python3 tools/make_nda_pdf.py           writes the PDF (needs ReportLab, so run it without -I)
    python3 tools/make_nda_pdf.py --check   changes nothing; fails if the PDF is not the bytes this script writes

The page's <article class="doc-page"> is the one source: its blocks (the draft heading, the title, the paragraphs with
their bold lead-ins, and the two signature columns) are laid out on one US Letter page in Helvetica. The PDF is
written uncompressed and invariant (no date, a fixed id), so the same page gives the same bytes every time.

pdf_words(path) and article_words(path) need only the standard library; tools/live_check.py uses them to check that
the PDF and the page say the same words, in the same order, on one page.
"""
import os
import re
import sys
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, 'nda', 'index.html')
PDF = os.path.join(ROOT, 'nda', 'merchient-confidentiality-agreement-draft.pdf')


class Article(HTMLParser):
    """The blocks of <article class="doc-page">: (kind, [(text, bold), ...]); kind is draft, title, p, left or right."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.blocks, self.depth, self.cur, self.bold, self.cols, self.kind = [], 0, None, 0, 0, None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = (a.get('class') or '').split()
        if tag == 'article' and 'doc-page' in cls:
            self.depth = 1
            return
        if not self.depth:
            return
        self.depth += 1
        if tag == 'div' and 'sig-grid' not in cls:
            self.cols += 1
        if tag in ('p', 'h2'):
            kind = 'title' if tag == 'h2' else 'draft' if 'draft-head' in cls else ('left', 'right')[self.cols - 1] \
                if self.cols else 'p'
            self.cur = (kind, [])
        if tag == 'strong':
            self.bold += 1

    def handle_endtag(self, tag):
        if not self.depth:
            return
        self.depth -= 1
        if tag in ('p', 'h2') and self.cur:
            self.blocks.append(self.cur)
            self.cur = None
        if tag == 'strong':
            self.bold -= 1

    def handle_data(self, data):
        if self.depth and self.cur is not None:
            self.cur[1].append((data, self.bold > 0))


def article_blocks(path=PAGE):
    p = Article()
    with open(path, encoding='utf-8') as f:
        p.feed(f.read())
    return p.blocks


def words(text):
    return re.sub(r'_{2,}', '__', ' '.join(text.split())).split()


def article_words(path=PAGE):
    return words(' '.join(''.join(t for t, _b in runs) for _k, runs in article_blocks(path)))


def pdf_words(path=PDF):
    """(words drawn on the PDF's pages, in drawing order, number of pages). Uncompressed ReportLab output only."""
    raw = open(path, 'rb').read()
    pages = len(re.findall(rb'/Type /Page\b(?!s)', raw))
    out = []
    for m in re.finditer(rb'stream\r?\n(.*?)\r?\nendstream', raw, re.S):
        body = m.group(1)
        if b'BT' not in body:
            continue
        line = []
        for tok in re.finditer(rb'\(((?:\\.|[^\\)])*)\)\s*Tj|(?<![A-Za-z*])(T\*|Td|TD|Tm|ET)(?![A-Za-z*])', body):
            if tok.group(1) is not None:
                s = re.sub(rb'\\([0-7]{1,3})', lambda o: bytes([int(o.group(1), 8)]), tok.group(1))
                s = re.sub(rb'\\(.)', rb'\1', s)
                line.append(s.decode('cp1252'))
            else:
                out.append(''.join(line))
                line = []
        out.append(''.join(line))
    return words(' '.join(out)), pages


def build():
    from reportlab import rl_config
    rl_config.invariant = 1
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    def markup(runs):
        out = ''
        for text, bold in runs:
            t = re.sub(r'\s+', ' ', text).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
            out += '<b>%s</b>' % t if bold else t
        return re.sub(' +', ' ', out).strip()

    body = ParagraphStyle('body', fontName='Helvetica', fontSize=9.6, leading=12.4, spaceAfter=5)
    draft = ParagraphStyle('draft', parent=body, fontName='Helvetica-Bold', fontSize=10.5, leading=13, borderWidth=1.2,
                           borderColor='#000000', borderPadding=5, spaceAfter=10)
    title = ParagraphStyle('title', parent=body, fontName='Helvetica-Bold', fontSize=15.5, leading=19, spaceAfter=8)
    sig = ParagraphStyle('sig', parent=body, spaceAfter=0, leading=17)
    story, left, right = [], [], []
    for kind, runs in article_blocks():
        if kind == 'left':
            left.append(Paragraph(markup(runs), sig))
        elif kind == 'right':
            right.append(Paragraph(markup(runs), sig))
        else:
            story.append(Paragraph(markup(runs), {'draft': draft, 'title': title, 'p': body}[kind]))
    story.append(Spacer(1, 8))
    t = Table([[left, right]], colWidths=[3.55 * inch, 3.55 * inch])
    t.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'), ('LEFTPADDING', (0, 0), (-1, -1), 0),
                           ('LINEABOVE', (0, 0), (-1, 0), 0.8, '#000000'), ('TOPPADDING', (0, 0), (-1, -1), 6)]))
    story.append(t)
    import io
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=letter, leftMargin=0.65 * inch, rightMargin=0.65 * inch,
                            topMargin=0.6 * inch, bottomMargin=0.6 * inch, pageCompression=0,
                            title='Mutual confidentiality agreement (draft)', author='Orbline LLC (Merchient)',
                            subject='Draft: to be read by a lawyer before use', creator='tools/make_nda_pdf.py')
    doc.build(story)
    return buf.getvalue()


def main(argv):
    want = build()
    if '--check' in argv:
        try:
            same = open(PDF, 'rb').read() == want
        except FileNotFoundError:
            same = False
        print('make_nda_pdf --check: %s' % ('up to date' if same else 'OUT OF DATE: run python3 tools/make_nda_pdf.py'))
        return 0 if same else 1
    with open(PDF, 'wb') as f:
        f.write(want)
    got, pages = pdf_words()
    print('make_nda_pdf: wrote %s (%d bytes, %d page(s), %d words; the page has %d words)'
          % (os.path.relpath(PDF, ROOT), len(want), pages, len(got), len(article_words())))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
