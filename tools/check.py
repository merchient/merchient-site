#!/usr/bin/env python3
"""Every check of the site, in one command (paste K4, AUDIT changes, 4 Dec 2026).

    python3 tools/check.py            the checks on the files and on what a push publishes (git archive HEAD)
    python3 tools/check.py --index    the blackout proof tests what is staged instead of HEAD

Runs, in order, and exits 1 if any fails:
  python3 build.py --check                  sitemap, footers, price and cap lines up to date
  python3 -I tools/home_check.py            the home page, word for word
  python3 -I tools/live_check.py            the published files and every live page
  python3 -I tools/samples_check.py         the sample's web page against its PDF
  python3 -I tools/make_nda.py --check      /nda/ is the accounts lane's agreement text word for word (a newer one there is a note)
  python3 -I tools/make_sample.py --check   the sample page's article is what its PDF says, and no person is named;
                                            reads only this folder (a newer sample in the practice lane is a note)
  python3 -I tools/make_kind_samples.py --check  the three one-page samples: each its PDF word for word, every figure the
                                            run's own (R8)
  python3 -I tools/make_proof.py --check    every figure on /proof/ recomputed from the grade file it names (the same)
  python3 -I tools/trust_check.py           every sentence of /your-data/ and /terms/ traced to a file or "not yet";
                                            their promises against the accounts lane's data sheet once it exists
  python3 -I tools/make_job_walk.py --check every figure on /watch/ recomputed from the sample's run; the run is the sample's
  python3 -I tools/make_play.py --check     /watch/'s 45-second play: every figure from page 2 of the sample PDF (R7)
  python3 -I tools/make_check.py --check    /check/ is the accounts lane's one page word for word (a newer one there is a note)
  python3 -I tools/kinds_check.py           /tax-firms/ and /bookkeeping-firms/: every sentence is in that kind's emails or
                                            already on the site (R5)
  python3 -I tools/make_questions.py --check /questions/: twelve answers word for word with QA's passing verdict on each
                                            sentence; reads only this folder (a change in the content lane's file is a note)
  python3 -I tools/make_security.py --check /security/: every sentence is the accounts lane's security plan, word for word,
                                            every "not yet" of the plan is on it, no "to confirm" line is (a newer plan is a note)
  python3 -I tools/phone_check.py           every page fits a phone (viewport, zoom, tables that stack, nothing behind a
                                            second tap) and nothing tracks (R5)
  python3 -I tools/qa_check.py              no sentence QA judged untrue, or cut or change, is on a published page (R6)
  python3 -I tools/upload_check.py           /your-data/ and /test-us/ under build.py's UPLOAD setting: the switched-off
                                            version is on no published page, and both switch (R6)
  python3 -I tools/link_check.py            every link on every published page reaches its page and its #part (R6)
  python3 tools/blackout_check.py           the proof that /blackout/ keeps files local and removes what it covers
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable


def main(argv):
    steps = [
        [PY, 'build.py', '--check'],
        [PY, '-I', 'tools/home_check.py'],
        [PY, '-I', 'tools/live_check.py'],
        [PY, '-I', 'tools/samples_check.py'],
        [PY, '-I', 'tools/make_nda.py', '--check'],
        [PY, '-I', 'tools/make_sample.py', '--check'],
        [PY, '-I', 'tools/make_kind_samples.py', '--check'],
        [PY, '-I', 'tools/make_proof.py', '--check'],
        [PY, '-I', 'tools/trust_check.py'],
        [PY, '-I', 'tools/make_job_walk.py', '--check'],
        [PY, '-I', 'tools/make_play.py', '--check'],
        [PY, '-I', 'tools/make_check.py', '--check'],
        [PY, '-I', 'tools/kinds_check.py'],
        [PY, '-I', 'tools/make_questions.py', '--check'],
        [PY, '-I', 'tools/make_security.py', '--check'],
        [PY, '-I', 'tools/phone_check.py'],
        [PY, '-I', 'tools/qa_check.py'],
        [PY, '-I', 'tools/upload_check.py'],
        [PY, '-I', 'tools/link_check.py'],
        [PY, 'tools/blackout_check.py'] + (['--index'] if '--index' in argv else []),
    ]
    results = []
    for cmd in steps:
        print('== ' + ' '.join(['python3'] + cmd[1:]), flush=True)
        r = subprocess.run(cmd, cwd=ROOT)
        results.append((' '.join(cmd[1:]), r.returncode))
    print('== summary')
    for name, code in results:
        print(('ok    ' if code == 0 else 'FAIL  ') + name)
    return 1 if any(code for _n, code in results) else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
