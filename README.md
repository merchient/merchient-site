# merchient.com

The website of Merchient, the trade name of Orbline LLC: catch-up and cleanup for accounting firms. Contact: akhil@merchient.com.

It is a static site: plain HTML pages and one stylesheet, with no forms, no cookies and no tracking. The only JavaScript is the blackout tool on `/blackout/`, which works inside the visitor's browser.

## Pages

- `index.html`: the home page: catch-up in 48 hours, the three-month test at no charge, the two kinds of firm, what a firm sends and gets back, how it checks us, what it costs, who we are
- `cleanup/`: the catch-up step by step, for the three-month test and for the full catch-up, with the sample's month-by-month table, and what we do not do
- `test-us/`: which client to choose, the two steps of the test, and a one-page guide to covering names
- `proof/`: how we check our own work: what we measure, and the latest figures from the practice lane's grade files (made-up businesses; the locked set run once), written by `python3 -I tools/make_proof.py` and never typed; `--check` recomputes every figure from the grade file it names
- `blackout/`: open a PDF or a scan, drag black boxes over names and numbers, save a copy, all inside the browser (`blackout/blackout.js`; PDFs through `blackout/blackout-pdf.js` and PDF.js 6.5.438 in `blackout/pdfjs/`, pinned by sha256 in `SOURCE.txt`, Apache License 2.0). Every page of the copy is a picture with the boxes painted in. The page's policy refuses fetch, upload and socket connections (`connect-src 'none'`)
- `your-data/`: who reads the files a firm sends, every place a copy sits, what deleting covers, what to do before sending
- `nda/`: the mutual confidentiality agreement, a draft to be read by a lawyer before use, as a page and a one-page PDF (`nda/merchient-confidentiality-agreement-draft.pdf`), built from the page by `python3 tools/make_nda_pdf.py` (it needs ReportLab)
- `consent/`: why a US tax preparer may need a client's written consent before tax return information goes outside the United States (section 7216), with sample wording; a draft to be read by a lawyer, not legal advice
- `privacy/`: the privacy page
- `terms/`: our terms in plain words (a draft until a lawyer's read); every sentence of it and of `your-data/` is traced to a file, or says "not yet", by `python3 -I tools/trust_check.py` (the trace is `tools/trust_trace.py`), which also compares their promises with the accounts lane's data sheet once it exists
- `samples/`: a two-page catch-up sample on two made-up businesses from our practice papers: the PDF (`samples/year-cleanup-sample.pdf`; page 1 the three-month test, page 2 a full catch-up) and the same text as a web page (`samples/year-cleanup/`), and an index page. The PDF is the practice lane's own, copied byte for byte by `python3 -I tools/make_sample.py`, which also writes the page's article from the PDF's words; `--check` reads only this folder (the page against the PDF, no person named) and only notes a newer sample in the practice lane, so a rebuild there never stops a push. `robots.txt` asks search engines not to crawl the folder, its pages are noindex, and the sitemap leaves it out
- `accounting/`, `how-it-works/`, `founding/`: old addresses; each sends the visitor on to `/cleanup/`
- `samples/month-end-close/`: an old address; it sends the visitor on to `/samples/year-cleanup/`
- `privacy.html`, `terms.html`, `data-deletion.html`: old addresses that outside dashboards may still hold; `terms.html` sends the visitor on to `/terms/`, the others to `/privacy/`
- `404.html`: shown for every address with no page
- `fonts/`: Archivo and Archivo Narrow, self-hosted, with their SIL Open Font License files

Every redirect page asks search engines not to index it.

## How it is built

The pages are written by hand. `python3 build.py` writes `sitemap.xml`, the footer links on every page that carries the footer, the price line (from Akhil's price config, `~/code/merchient-accounts/config/cleanup-prices.json`, read only; `PRICE_PER_MONTH_BEHIND` at the top of `build.py` only where that file is not on the computer; while it is empty, no number shows, and when it holds one the line adds that the three-month test is at no charge) and the weekly cap line (from `WEEKLY_CAP`; while it is empty, nothing shows). `python3 build.py --check` changes nothing and fails if any of them is out of date. `python3 -I tools/home_check.py` checks the home page, `python3 -I tools/live_check.py` checks the files that are published and every live page, `python3 -I tools/samples_check.py` checks that the sample's web page has its PDF's text word for word, `python3 tools/make_nda_pdf.py --check` checks that the agreement's PDF is up to date, `python3 tools/make_sample.py` writes the sample's PDF and web page from the practice lane's facts (with QA's changes: no person named, every file listed), and `python3 tools/blackout_check.py` proves the blackout tool in Chrome: after the page has loaded it makes no request while a PDF and a scan are opened, blacked out and saved, and no covered word can be found in the copies (it needs Pillow, ReportLab, pypdf, Node and Playwright). `python3 tools/check.py` does them all in order. Before every push, `python3 tools/prepush.py` does those checks, lists what the push changes on the live site, looks for any sentence QA lists under "Remove now", checks the history's addresses, and prints the push line.

## How it is published

GitHub Pages serves the `main` branch of this repository, from the root folder, at https://merchient.com, the custom domain set in `CNAME`. The `.nojekyll` file makes GitHub Pages serve the files as they are. Every push to `main` publishes the site.
