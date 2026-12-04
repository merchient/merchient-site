#!/usr/bin/env python3
"""The proof of the blackout tool on /blackout/ (paste K4, AUDIT changes, 4 Dec 2026).

    python3 tools/blackout_check.py            test what a push publishes (git archive HEAD)
    python3 tools/blackout_check.py --index    test what is staged (git write-tree)

Needs Pillow, ReportLab and pypdf (run it without -I, so the user site is read), Node and Playwright with the installed
Google Chrome (tools/blackout_check.js says where it finds Playwright), and macOS's sips for one check. Exits 0 only
when every check holds; prints one line per check.

It writes a made-up bank statement with two secrets on it (a person's name and an account number, both invented) as a
PNG, a JPG and a PDF, plus a two-page PDF and, as a control, the PDF with a black box drawn OVER the secrets (the wrong
way to black out). Chrome opens /blackout/ from the published files, and for each test file the tool is used as a firm
would: open the file, drag a box over each secret, save the copy. Then:
  1. no request after the page has loaded, for any file (page and worker requests counted), and no console error;
     while loading, the page asks only for the site's own files;
  2. images: inside each secret's box every pixel of the saved copy is pure black, the original had ink there, and
     outside the boxes the saved copy equals the original (exactly for the PNG, within decoding for the JPG);
  3. PDF: a text search of the original finds both secrets, and so does a search of the control (a box drawn over the
     words leaves them in the file); the saved copy has the same number of pages, no text at all, neither secret
     anywhere in its bytes, no font, title, author or document information, and is black inside the boxes (sips);
  4. the two-page PDF comes back as two pages, of the same size, with no text.
"""
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAME = 'JANE Q SAMPLE'
ACCOUNT = '4417 1234 5678 9113'
LINES = [
    ('FIRST TESTBANK, N.A.', None), ('Statement for ' + NAME, NAME), ('Account number ' + ACCOUNT, ACCOUNT),
    ('Period: 1 to 30 November 2026', None),
    ('03 Nov  ACH DEBIT SEACOAST DENTAL LAB INV 20871      -1,180.00', None),
    ('14 Nov  DEPOSIT BRANCH 0412                           4,200.00', None),
    ('30 Nov  Ending balance                               69,140.34', None),
]
fails, n = [], [0]


def check(name, ok, detail=''):
    n[0] += 1
    print(('ok    ' if ok else 'FAIL  ') + name + ('' if ok or not detail else '  ' + str(detail)))
    if not ok:
        fails.append(name)


def make_files(out):
    from PIL import Image, ImageDraw, ImageFont
    from reportlab import rl_config
    rl_config.invariant = 1
    from reportlab.pdfbase.pdfmetrics import stringWidth
    from reportlab.pdfgen import canvas

    font_path = '/System/Library/Fonts/Supplemental/Arial.ttf'
    font = ImageFont.truetype(font_path, 26) if os.path.exists(font_path) else ImageFont.load_default()
    img = Image.new('RGB', (1100, 460), 'white')
    d = ImageDraw.Draw(img)
    img_boxes, y = [], 40
    for text, secret in LINES:
        d.text((50, y), text, fill='black', font=font)
        if secret:
            x0 = 50 + d.textlength(text[:text.index(secret)], font=font)
            top, bottom = font.getbbox(secret)[1], font.getbbox(secret)[3]
            img_boxes.append([round(x0), round(y + top), round(d.textlength(secret, font=font)), round(bottom - top)])
        y += 56
    img.save(os.path.join(out, 'statement.png'))
    img.save(os.path.join(out, 'statement.jpg'), quality=92)

    W, H = 612, 792
    pdf_boxes = []

    def page(c, naive, record):
        c.setTitle('Statement for ' + NAME)
        c.setAuthor(NAME)
        y = 740
        for text, secret in LINES:
            c.setFont('Helvetica', 11)
            c.drawString(54, y, text)
            if secret:
                x0 = 54 + stringWidth(text[:text.index(secret)], 'Helvetica', 11)
                w = stringWidth(secret, 'Helvetica', 11)
                if record:
                    pdf_boxes.append([x0, H - y - 9, w, 12])
                if naive:
                    c.setFillColorRGB(0, 0, 0)
                    c.rect(x0 - 1, y - 3, w + 2, 13, stroke=0, fill=1)
                    c.setFillColorRGB(0, 0, 0)
            y -= 22
        c.showPage()

    for name, naive, pages in (('statement.pdf', False, 1), ('naive-box.pdf', True, 1), ('two-pages.pdf', False, 2)):
        c = canvas.Canvas(os.path.join(out, name), pagesize=(W, H), pageCompression=0)
        for i in range(pages):
            page(c, naive, record=(name == 'statement.pdf'))
        c.save()
    boxes = {'secrets': [NAME, ACCOUNT], 'statement.png': img_boxes, 'statement.jpg': img_boxes,
             'statement.pdf': {'page_points': [W, H], 'boxes': pdf_boxes},
             'two-pages.pdf': {'page_points': [W, H], 'boxes': pdf_boxes}}
    with open(os.path.join(out, 'boxes.json'), 'w') as f:
        json.dump(boxes, f)
    return boxes


def black_inside(img, boxes, tol=0):
    worst = 0
    for x, y, w, h in boxes:
        for yy in range(int(y), int(y + h)):
            for xx in range(int(x), int(x + w)):
                worst = max(worst, max(img.getpixel((xx, yy))[:3]))
    return worst <= tol, worst


def main(argv):
    from PIL import Image
    from pypdf import PdfReader

    work = tempfile.mkdtemp(prefix='blackout-check-')
    try:
        site, fix, out = (os.path.join(work, d) for d in ('site', 'files', 'saved'))
        for d in (site, fix, out):
            os.makedirs(d)
        tree = (subprocess.run(['git', '-C', ROOT, 'write-tree'], capture_output=True, text=True, check=True).stdout.strip()
                if '--index' in argv else 'HEAD')
        tar = subprocess.run(['git', '-C', ROOT, 'archive', tree], capture_output=True, check=True).stdout
        tarfile.open(fileobj=io.BytesIO(tar)).extractall(site)
        boxes = make_files(fix)
        print('testing git archive %s: %s' % ('of the index' if tree != 'HEAD' else 'HEAD', ', '.join(
            k for k in boxes if k != 'secrets')))
        r = subprocess.run(['node', os.path.join(ROOT, 'tools', 'blackout_check.js'), site, fix, out],
                           capture_output=True, text=True)
        if r.returncode != 0:
            check('the browser run finished', False, (r.stderr or r.stdout)[-600:])
            return 1
        report = json.loads(r.stdout.strip().splitlines()[-1])
        print('browser: ' + report['browser'])
        files = {f['file']: f for f in report['files']}

        # 1. requests
        for name, f in files.items():
            own = all(not u.split(' ', 1)[1].startswith('http') for u in f['requests_while_loading'])
            check('%s: %d requests while loading, all the site\'s own files; %d after loading; %d console errors'
                  % (name, len(f['requests_while_loading']), len(f['requests_after_load']), len(f['console_errors'])),
                  own and not f['requests_after_load'] and not f['console_errors'],
                  f['requests_after_load'] + f['console_errors'])

        # 2. images
        for name in ('statement.png', 'statement.jpg'):
            orig = Image.open(os.path.join(fix, name)).convert('RGB')
            saved = files[name]['saved']
            out_img = Image.open(saved)
            check('%s: the copy is a PNG of the same size' % name, out_img.format == 'PNG' and out_img.size == orig.size)
            out_img = out_img.convert('RGB')
            b = boxes[name]
            ink = min(min(orig.getpixel((xx, yy))[:3]) for x, y, w, h in b for yy in range(y, y + h) for xx in range(x, x + w))
            ok, worst = black_inside(out_img, b)
            check('%s: the original has ink under the boxes (darkest %d); in the copy every pixel there is black '
                  '(brightest channel %d)' % (name, ink, worst), ink < 80 and ok)
            grow, tol, changed, total = 7, 0 if name.endswith('.png') else 40, 0, 0
            for yy in range(orig.size[1]):
                for xx in range(orig.size[0]):
                    if any(x - grow <= xx < x + w + grow and y - grow <= yy < y + h + grow for x, y, w, h in b):
                        continue
                    total += 1
                    p, q = orig.getpixel((xx, yy)), out_img.getpixel((xx, yy))
                    changed += max(abs(p[i] - q[i]) for i in range(3)) > tol
            check('%s: outside the boxes the copy equals the original (%d of %d pixels differ by more than %d)'
                  % (name, changed, total, tol), changed == 0)

        # 3. the PDF
        def text(path):
            return ' '.join(p.extract_text() or '' for p in PdfReader(path).pages)

        secrets = boxes['secrets']
        check('control: a text search of the original PDF finds both secrets',
              all(s in text(os.path.join(fix, 'statement.pdf')) for s in secrets))
        check('control: a PDF with a black box drawn over the words still gives both secrets to a text search',
              all(s in text(os.path.join(fix, 'naive-box.pdf')) for s in secrets))
        saved = files['statement.pdf']['saved']
        raw = open(saved, 'rb').read()
        reader = PdfReader(saved)
        check('statement.pdf: the copy has 1 page and no text at all',
              len(reader.pages) == 1 and text(saved).strip() == '')
        check('statement.pdf: neither secret is anywhere in the copy\'s bytes, in any case',
              not any(s.lower().encode() in raw.lower() for s in secrets))
        check('statement.pdf: the copy has no font, title, author or document information (the original has a title '
              'and an author)', b'/Font' not in raw and b'/Title' not in raw and b'/Author' not in raw
              and b'/Info' not in raw and not (reader.metadata and any(reader.metadata.values())))
        if shutil.which('sips'):
            png = os.path.join(work, 'page.png')
            subprocess.run(['sips', '-s', 'format', 'png', saved, '--out', png], capture_output=True, check=True)
            img = Image.open(png).convert('RGB')
            W, H = boxes['statement.pdf']['page_points']
            sx, sy = img.size[0] / W, img.size[1] / H
            inner = [[int(x * sx) + 2, int(y * sy) + 2, int(w * sx) - 4, int(h * sy) - 4]
                     for x, y, w, h in boxes['statement.pdf']['boxes']]
            ok, worst = black_inside(img, inner, tol=30)
            check('statement.pdf: the copy, drawn by sips, is black inside the boxes (brightest channel %d)' % worst, ok)
        else:
            print('note  statement.pdf: sips is not on this computer, so the copy was not drawn and looked at')

        # 4. two pages
        saved = files['two-pages.pdf']['saved']
        reader = PdfReader(saved)
        sizes = {tuple(round(float(v)) for v in p.mediabox) for p in reader.pages}
        check('two-pages.pdf: the copy has 2 pages of 612 by 792 points and no text',
              len(reader.pages) == 2 and sizes == {(0, 0, 612, 792)} and text(saved).strip() == '')
    finally:
        shutil.rmtree(work, ignore_errors=True)
    print('%d of %d checks passed' % (n[0] - len(fails), n[0]))
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
