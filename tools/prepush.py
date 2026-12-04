#!/usr/bin/env python3
"""Before every push: one command, a two-minute read (paste R2, 4 Dec 2026).

    cd ~/code/merchient-site && python3 tools/prepush.py

It does four things and prints them in plain words, the push line last:
  1. every check of the site (tools/check.py): it stops here if one fails;
  2. what this push changes on the live site: the pages it adds, removes and changes, compared with GitHub's main
     as this computer last saw it (origin/main; nothing is fetched);
  3. any sentence QA's verdict lists under "Remove now" that is still in the site a push would publish
     (~/code/merchient-emailkit/out/K12-verdict.md, its quoted phrases, and the old offer's markers it names); if one is
     found, it says where and exits 1;
  4. the history check (only the no-reply address), then the exact push line.

    python3 tools/prepush.py --scan DIR     only step 3, on the .html files of a folder (exit 1 if a sentence is found)
    python3 tools/prepush.py --selftest     step 3 on a made-up page that holds a "remove now" sentence (must find it)
                                            and on the site a push would publish (must find none)
It never pushes.
"""
import io
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERDICT = os.path.join(os.path.expanduser('~'), 'code', 'merchient-emailkit', 'out', 'K12-verdict.md')
PUSH = 'git -C %s push origin main' % ROOT
NOREPLY = '342354543+merchient@users.noreply.github.com'
# The old offer, as QA's "Remove now" list describes it (month-end close, the founding offer, $1,500 a month, 24 hours),
# and the old data sentence: always looked for, even if the verdict file is not on this computer.
OLD_OFFER = ('not shared', 'month-end close', 'founding offer', '$1,500', '24 hours', 'by 10 December',
             "I'm not selling today", 'a third of')


def git(*args, check=True):
    return subprocess.run(['git', '-C', ROOT] + list(args), capture_output=True, text=True, check=check).stdout


def remove_now_phrases():
    """The quoted phrases of the verdict's "Remove now" section, plus OLD_OFFER."""
    phrases = list(OLD_OFFER)
    source = 'built in (the verdict file is not on this computer)'
    if os.path.exists(VERDICT):
        text = open(VERDICT, encoding='utf-8').read()
        m = re.search(r'^## Remove now.*?$(.*?)^## ', text, re.S | re.M)
        if m:
            source = VERDICT.replace(os.path.expanduser('~'), '~')
            for q in re.findall(r"(?:(?<=\s)|(?<=\())'(.+?)'(?=[\s.,:;)])", m.group(1)):
                if q not in phrases:
                    phrases.append(q)
    return phrases, source


class Visible(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.text, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style'):
            self.skip += 1
        for k, v in attrs:
            if k in ('content', 'alt', 'title', 'aria-label') and v:
                self.text.append(' ' + v + ' ')

    def handle_endtag(self, tag):
        if tag in ('script', 'style') and self.skip:
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip:
            self.text.append(data)


def scan(folder, phrases):
    """[(page, phrase, the sentence around it)] for every phrase found in the visible text of folder's .html files."""
    hits = []
    for dirpath, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if not d.startswith('.')]
        for f in sorted(files):
            if not f.endswith('.html'):
                continue
            path = os.path.join(dirpath, f)
            p = Visible()
            p.feed(open(path, encoding='utf-8', errors='replace').read())
            text = ' '.join(''.join(p.text).split())
            for ph in phrases:
                for m in re.finditer(re.escape(ph), text, re.I):
                    hits.append((os.path.relpath(path, folder), ph, text[max(0, m.start() - 60):m.end() + 60]))
    return hits


def published_tree():
    d = tempfile.mkdtemp(prefix='prepush-')
    tar = subprocess.run(['git', '-C', ROOT, 'archive', 'HEAD'], capture_output=True, check=True).stdout
    tarfile.open(fileobj=io.BytesIO(tar)).extractall(d)
    return d


def address(path):
    if path == '404.html':
        return 'the page for missing addresses'
    if path == 'index.html':
        return '/'
    if path.endswith('/index.html'):
        return '/' + path[:-len('index.html')]
    return '/' + path


def redirect_target(path):
    try:
        html = git('show', 'HEAD:' + path)
    except subprocess.CalledProcessError:
        return None
    m = re.search(r'http-equiv="refresh" content="0; url=([^"]+)"', html)
    return m.group(1) if m else None


def changes():
    base = git('rev-parse', '--short', 'origin/main').strip()
    rows = [l.split('\t') for l in git('diff', '--name-status', '-M', 'origin/main', 'HEAD').splitlines() if l]
    added, removed, changed, other = [], [], [], []
    for row in rows:
        st, path = row[0][0], row[-1]
        if st == 'R':
            removed.append(row[1])
            st = 'A'
        if not path.endswith('.html'):
            other.append((st, path))
            continue
        if st == 'A':
            added.append(path)
        elif st == 'D':
            removed.append(path)
        else:
            changed.append(path)
    return base, added, [r for r in removed if r.endswith('.html')], changed, other


def selftest():
    phrases, source = remove_now_phrases()
    d = tempfile.mkdtemp(prefix='prepush-fixture-')
    try:
        with open(os.path.join(d, 'index.html'), 'w', encoding='utf-8') as f:
            f.write('<!doctype html><html><body><main><p>Your files are used for that job only. They are not shared.</p>'
                    '<p>Then $1,500 a month, fixed for 12 months.</p></main></body></html>')
        fixture = scan(d, phrases)
    finally:
        shutil.rmtree(d, ignore_errors=True)
    site = published_tree()
    try:
        built = scan(site, phrases)
    finally:
        shutil.rmtree(site, ignore_errors=True)
    ok1, ok2 = len(fixture) >= 2, not built
    print('%s  a made-up page with "They are not shared." and "$1,500 a month": %d sentence(s) found' % (
        'ok  ' if ok1 else 'FAIL', len(fixture)))
    print('%s  the site a push would publish: %d sentence(s) found%s' % (
        'ok  ' if ok2 else 'FAIL', len(built), '' if ok2 else ': ' + '; '.join('%s: %s' % (p, ph) for p, ph, _s in built)))
    print('(%d phrases looked for; from %s)' % (len(phrases), source))
    return 0 if ok1 and ok2 else 1


def main(argv):
    if '--selftest' in argv:
        return selftest()
    phrases, source = remove_now_phrases()
    if '--scan' in argv:
        hits = scan(argv[argv.index('--scan') + 1], phrases)
        for page, ph, around in hits:
            print('FOUND  %s: "%s" in: ...%s...' % (page, ph, around))
        print('%d "remove now" sentence(s) found (%d phrases, from %s)' % (len(hits), len(phrases), source))
        return 1 if hits else 0

    print('1. Every check of the site (tools/check.py) ...', flush=True)
    r = subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'check.py')], cwd=ROOT, capture_output=True, text=True)
    summary = r.stdout[r.stdout.rfind('== summary'):].splitlines()[1:]
    failed = [l for l in summary if not l.startswith('ok')]
    print('   %d of %d checks pass.' % (len(summary) - len(failed), len(summary)))
    for l in r.stdout.splitlines():  # a check's note (a newer sample, a changed source, no data sheet yet); never a stop
        m = re.match(r'(\w+) note: (.*)', l)
        if m:
            print('   Note (%s): %s' % (m.group(1), m.group(2)))
    if r.returncode != 0 or failed:
        for l in failed:
            print('   ' + l)
        print('STOP: a check fails. Run python3 tools/check.py to see why. Do not push.')
        return 1

    base, added, removed, changed, other = changes()
    print('\n2. What this push changes on merchient.com (compared with origin/main %s, as this computer last saw it;'
          ' nothing was fetched):' % base)
    if added:
        print('   New pages: ' + ', '.join(address(p) for p in added))
    if removed:
        print('   Pages taken away (they will show the "no page at this address" page): '
              + ', '.join(address(p) for p in removed))
    redirects = [p for p in changed if redirect_target(p)]
    if redirects:
        print('   Now sending visitors on: ' + ', '.join('%s -> %s' % (address(p), redirect_target(p)) for p in redirects))
    plain = [p for p in changed if p not in redirects]
    if plain:
        print('   Changed pages: ' + ', '.join(address(p) for p in plain))
    if other:
        print('   Other files: %d added, %d removed, %d changed (PDFs, images, styles, scripts, tools)' % (
            sum(1 for s, _p in other if s == 'A'), sum(1 for s, _p in other if s == 'D'),
            sum(1 for s, _p in other if s not in 'AD')))
    if not (added or removed or changed or other):
        print('   Nothing: HEAD is what origin/main already has.')

    print('\n3. Sentences QA lists under "Remove now", in the site a push would publish:')
    site = published_tree()
    try:
        hits = scan(site, phrases)
    finally:
        shutil.rmtree(site, ignore_errors=True)
    for page, ph, around in hits:
        print('   FOUND  /%s: "%s" in: ...%s...' % (page, ph, around))
    print('   %s (%d phrases looked for, from %s).' % ('None found' if not hits else '%d found' % len(hits),
                                                     len(phrases), source))
    if hits:
        print('STOP: take these sentences out first. Do not push.')
        return 1

    emails = set(git('log', '--format=%ae%n%ce', 'origin/main..HEAD').split())
    bodies = git('log', '--format=%B', 'origin/main..HEAD')
    count = len(git('rev-list', 'origin/main..HEAD').split())
    clean = emails <= {NOREPLY} and '@' not in bodies
    print('\n4. History: %d commit(s) to push; %s.' % (count, 'only the no-reply address, and no email in any message'
                                                      if clean else 'ANOTHER ADDRESS OR AN EMAIL IN A MESSAGE: do not push'))
    if not clean:
        return 1
    print('\nAll clear. To publish, type:\n\n    %s\n' % PUSH)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
