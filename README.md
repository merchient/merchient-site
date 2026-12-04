# merchient.com

The website of Merchient, the trade name of Orbline LLC: year-end cleanup for accounting firms. Contact: akhil@merchient.com.

It is a static site: plain HTML pages and one stylesheet, with no forms, no cookies and no tracking.

## Pages

- `index.html`: the home page: the test offer, what a firm sends and gets back, how it checks us, what it costs, who we are
- `cleanup/`: the cleanup step by step, for the test and for paid work, with the reconciliation table of the one-month example, and what we do not do
- `your-data/`: who reads the files a firm sends, and how to have them deleted
- `privacy/`: the privacy page
- `samples/`: the sample PDFs and an image of page one of each; an index page; and each sample as a web page with the same content as its PDF, marked as a made-up account. `robots.txt` asks search engines not to crawl the folder, its pages are noindex, and the sitemap leaves it out. The index lists the accounting sample only: `samples/year-cleanup/`, which until the full-year sample is ready shows the one-month example (`samples/month-end-close.pdf`)
- `insurance/`, `founding/` and the renewal sample: kept at their addresses, out of the navigation and the sitemap
- `accounting/`, `how-it-works/`: old addresses; each sends the visitor on to `/cleanup/`
- `samples/month-end-close/`: an old address; it sends the visitor on to `/samples/year-cleanup/`
- `privacy.html`, `terms.html`, `data-deletion.html`: old addresses that outside dashboards may still hold; each sends the visitor on to `/privacy/`
- `404.html`: shown for every address with no page
- `fonts/`: Archivo and Archivo Narrow, self-hosted, with their SIL Open Font License files

Every redirect page asks search engines not to index it.

## How it is built

The pages are written by hand. `python3 build.py` writes `sitemap.xml`, the footer links on every page that carries the footer, and the price line (from `PRICE_PER_MONTH_OF_BOOKS` at the top of `build.py`; while it is empty, no price shows). `python3 build.py --check` changes nothing and fails if any of them is out of date. `python3 -I tools/home_check.py` checks the home page, `python3 -I tools/live_check.py` checks the files that are published and every live page, and `python3 -I tools/samples_check.py` checks that each sample's web page has its PDF's text word for word.

## How it is published

GitHub Pages serves the `main` branch of this repository, from the root folder, at https://merchient.com, the custom domain set in `CNAME`. The `.nojekyll` file makes GitHub Pages serve the files as they are. Every push to `main` publishes the site.
