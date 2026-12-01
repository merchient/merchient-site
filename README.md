# merchient.com

The website of Merchient, the trade name of Orbline LLC, for insurance agencies and accounting firms. Contact: akhil@merchient.com.

It is a static site: plain HTML pages and one stylesheet, with no JavaScript, no forms, no cookies and no tracking.

## Pages

- `index.html`: the home page: who we serve now, with links to the two pages below
- `insurance/`: renewal policy checks for insurance agencies, with page one of the sample shown as an image that links to the sample
- `accounting/`: month-end close for accounting firms, with page one of the sample shown the same way
- `how-it-works/`: the steps from what a firm sends to the result its own people approve, and what we do not do
- `your-data/`: what happens to the files a firm sends
- `founding/`: the founding offer, as the two pages above word it
- `privacy/`: the privacy page
- `404.html`: shown for every address with no page
- `privacy.html`, `terms.html`, `data-deletion.html`: old addresses that outside dashboards may still hold; each sends the visitor on to `/privacy/` and asks search engines not to index it
- `samples/`: the two sample PDFs and an image of page one of each; an index page; and each sample as a web page with the same content as its PDF (`samples/renewal-policy-check/`, `samples/month-end-close/`), marked as a made-up account. `robots.txt` asks search engines not to crawl the folder, its pages are noindex, and the sitemap leaves it out
- `fonts/`: Archivo and Archivo Narrow, self-hosted, with their SIL Open Font License files

## How it is built

The pages are written by hand. `python3 build.py` writes `sitemap.xml`, which lists the home page, `/insurance/`, `/accounting/`, `/how-it-works/`, `/your-data/`, `/founding/` and `/privacy/`; `python3 build.py --check` changes nothing and fails if it is out of date. `python3 -I tools/home_check.py` checks the home page, `python3 -I tools/live_check.py` checks the files that are published and every live page, `python3 -I tools/samples_check.py` checks that each sample's web page has its PDF's text word for word, and `tools/nofree.py` and `tools/noforbidden.py` check the words.

## How it is published

GitHub Pages serves the `main` branch of this repository, from the root folder, at https://merchient.com, the custom domain set in `CNAME`. The `.nojekyll` file makes GitHub Pages serve the files as they are. Every push to `main` publishes the site.
