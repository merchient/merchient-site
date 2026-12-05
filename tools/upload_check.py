#!/usr/bin/env python3
"""The day the upload page opens: two versions under one setting, and the other one on no page (paste R6, stage 4).

    python3 -I tools/upload_check.py

build.py's UPLOAD is 'email' today (files come by email) and 'open' on the day Akhil opens files.merchient.com; it
fills each upload slot of /your-data/ and /test-us/ with that case's text (UPLOAD_TEXT). This check fails (exit 1) if:
  1. a published page or PDF (git ls-files) holds a sentence that only the other version has: the switched-off text
     has leaked into the built site;
  2. a page's slots do not hold the current version's text (build.py --check says the same);
  3. built in memory with the other setting, a page does not switch: a slot keeps the current text, or a sentence only
     the current version has survives;
  4. built with the 'open' setting, a sentence of /your-data/ has no row in the trace (tools/trust_trace.py), so the
     day it flips, trust_check would stop the push;
  5. the 'open' version links outside the site anywhere but https://files.merchient.com/w;
  6. the setting is 'open' while the site still says otherwise elsewhere: /security/ (the accounts lane's plan, word for
     word) does not name files.merchient.com or still says the upload link is not open, or the app's contact address
     (its config/app.json, read only) is not akhil@merchient.com (the app names hello@, a retired address on this site).
It also prints, as a plain line, what the accounts lane's data sheet must name before the setting can go to 'open'
(trust_check compares the open version's promises with it on that day).
"""
import os
import re
import subprocess
import sys
import tempfile
from html import unescape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, 'tools')]
import build  # noqa: E402
import trust_check  # noqa: E402
import trust_trace  # noqa: E402

OPEN_LINKS = {'https://files.merchient.com/w'}
APP_CONFIG = os.path.join(os.path.expanduser('~'), 'code', 'merchient-app', 'config', 'app.json')
STALE_ON_OPEN = ('it is not open yet', 'Today files arrive by email')  # /security/ words that end the day it opens


def open_day():
    """What else must hold before the setting goes to 'open' (and does not yet, today)."""
    out = []
    sec = text_of(open(os.path.join(ROOT, 'security', 'index.html'), encoding='utf-8').read())
    chk_path = os.path.join(ROOT, 'check', 'index.html')
    chk = text_of(open(chk_path, encoding='utf-8').read()) if os.path.exists(chk_path) else ''
    if 'once it opens' in chk:
        out.append('/check/ no longer says the upload link opens later (the accounts lane rewords its page; then python3 '
                   '-I tools/make_check.py)')
    if 'files.merchient.com' not in sec or any(w in sec for w in STALE_ON_OPEN):
        out.append('/security/ names files.merchient.com and no longer says the upload link is not open (the accounts '
                   'lane rewords its plan; then python3 -I tools/make_security.py)')
    try:
        import json
        conf = json.load(open(APP_CONFIG, encoding='utf-8'))
        contacts = sorted({v.get(k) for v in conf.values() if isinstance(v, dict) for k in ('contact', 'reply_to')
                           if v.get(k)})
    except (OSError, ValueError):
        contacts = ['(not readable)']
    if contacts != ['akhil@merchient.com']:
        out.append('the app\'s contact address is akhil@merchient.com (it is %s)' % ', '.join(contacts))
    return out


def text_of(html):
    html = re.sub(r'<!--.*?-->', ' ', html, flags=re.S)
    return ' '.join(unescape(re.sub(r'<[^>]+>', ' ', html)).replace('’', "'").split())


def sentences(html):
    return [s for s in re.split(r'(?<=[.!?])\s+(?=[A-Z0-9"])', text_of(html)) if len(s.split()) >= 3]


def only(case):
    """The sentences only `case`'s version has, page by page and across all pages."""
    other = 'open' if case == 'email' else 'email'
    mine = {s for v in build.UPLOAD_TEXT.values() for s in sentences(v[case])}
    theirs = {s for v in build.UPLOAD_TEXT.values() for s in sentences(v[other])}
    return mine - theirs


def main():
    case = build.upload_case()
    other = 'open' if case == 'email' else 'email'
    problems = []
    # 1. the switched-off version on no published page or PDF
    leaked = only(other)
    files = [f for f in subprocess.run(['git', 'ls-files'], cwd=ROOT, capture_output=True, text=True).stdout.split()
             if f.endswith(('.html', '.pdf', '.xml', '.txt'))]
    for rel in files:
        path = os.path.join(ROOT, rel)
        if rel.endswith('.pdf'):
            import samples_check
            body = ' '.join(' '.join(t for p in samples_check.pdf_pages(path) for t in p).split())
        else:
            body = text_of(open(path, encoding='utf-8', errors='replace').read())
        problems += ['%s holds a sentence of the switched-off (%s) version: "%s"' % (rel, other, s) for s in leaked if s in body]
    # 2. and 3. each page holds the current text, and switches when built with the other setting
    for rel in build.UPLOADED:
        page = open(os.path.join(ROOT, rel), encoding='utf-8').read()
        for m in build.UPLOAD_RE.finditer(page):
            if m.group(3) != build.UPLOAD_TEXT[(rel, m.group(2))][case]:
                problems.append('%s: the %s slot does not hold the %s text: run python3 build.py' % (rel, m.group(2), case))
        flipped = build.upload_blocks(rel, page, other)
        for m in build.UPLOAD_RE.finditer(flipped):
            if m.group(3) != build.UPLOAD_TEXT[(rel, m.group(2))][other]:
                problems.append('%s: built for %s, the %s slot does not switch' % (rel, other, m.group(2)))
        kept = [s for s in only(case) if s in text_of(flipped)]
        problems += ['%s: built for %s, it still says "%s"' % (rel, other, s) for s in kept]
        # 5. the open version's links
        if other == 'open' or case == 'open':
            opened = build.upload_blocks(rel, page, 'open')
            outside = {h for h in re.findall(r'href="(https?://[^"]+)"', opened)} - OPEN_LINKS
            outside -= {h for h in re.findall(r'href="(https?://[^"]+)"', page)}  # links the page has either way
            problems += ['%s: the open version links outside the site: %s' % (rel, h) for h in sorted(outside)]
    # 4. the open /your-data/ is traced, row for row
    rel = 'your-data/index.html'
    page = open(os.path.join(ROOT, rel), encoding='utf-8').read()
    opened = build.upload_blocks(rel, page, 'open')
    rows = [r for r in trust_trace.TRACE[rel] if r not in [x for v in trust_trace.UPLOAD_ROWS.values() for x in v]]
    rows += [x for v in trust_trace.UPLOAD_ROWS_ALL['open'].values() for x in v]
    listed = {r[0] for r in rows}
    with tempfile.NamedTemporaryFile('w', suffix='.html', delete=False, encoding='utf-8') as f:
        f.write(opened)
    try:
        have = trust_check.sentences(f.name)
    finally:
        os.unlink(f.name)
    problems += ['%s, built for open: a sentence with no row in the trace: "%s"' % (rel, s) for s in have
                 if s not in listed and not any(b.fullmatch(s) for b in trust_check.BUILT)]
    facts = sorted({g[0] for v in trust_trace.UPLOAD_ROWS_ALL['open'].values() for r in v for g in (r[3] or [])})
    sheet = trust_check.data_sheet()
    body = trust_check.norm(open(sheet, encoding='utf-8', errors='replace').read()) if sheet else ''
    lacking = [f for f in facts if trust_check.norm(f) not in body]
    later = open_day()
    if case == 'open':
        problems += ['the upload page is set to open, but not yet: ' + x for x in later]
    for p in problems:
        print('FAIL  ' + p)
    print('upload_check: the setting is %s (%s); %d sentences only the %s version has, on none of %d published files; '
          'both pages switch both ways; the open /your-data/ is traced (%d sentences); %s' % (
              case, 'files come by email' if case == 'email' else 'files.merchient.com is open', len(leaked), other,
              len(files), len(have), 'all well' if not problems else '%d problem(s)' % len(problems)))
    if case == 'email':
        print('upload_check: before the setting goes to open: the accounts lane\'s data sheet names %s; %s; and the '
              'machine\'s snapshots are checked (the app lane\'s HANDOVER-OPEN.md, step 1)' % (
                  ', '.join(lacking) if lacking else '(done)', '; '.join(later) if later else '(the rest holds)'))
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
