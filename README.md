# www.andre4ceschi.com

Personal website of Andrea Ceschi. Content lives in Notion (private space "Andrea, spazio privato" > "Sito andre4ceschi.com", page 42939ba1644b81a68924c41718c3bf03); this repository only holds an export of that content and the code that turns it into a static site published on GitHub Pages.

## How it works

1. `content/site.json` is the export of the Notion page: one entry per subpage (Home, Research, Projects, Publications, Talks, Teaching, CV, Contact, Privacy), each with the English text (main subpages) and the Italian text (subpages of "Italiano"), plus the databases "Link in bio di Andrea" (`links`, page `/link/`), "Pubblicazioni in evidenza" (`publications`), "Progetti del sito" (`projects`) and "Interventi e news del sito" (`items`: Talk rows on /talks/, rows with In home on the home page; `date` for an exact date, `year` when only the year is known).
2. `build.py` (no dependencies) renders `content/site.json` into `_site/`.
3. `.github/workflows/deploy.yml` builds and deploys on every push to `main`, and once a day so links with an expiry date disappear on time.

## Daily sync (done by Claude, scheduled task "PhD: Sito personale, controllo e aggiornamento")

1. Read the Notion page and its subpages and databases with the Notion connector.
2. Rewrite `content/site.json` (skip the callout at the top and the "Note" section of the main page; database rows: see the field names already used in `content/site.json`; Italian columns go in the `_it` fields).
3. Run `python3 build.py` locally; if it fails, do not push and report.
4. If `content/site.json` changed, commit "Sync from Notion YYYY-MM-DD" and push.
5. Check that every page of https://www.andre4ceschi.com answers and matches Notion; report problems.

## Local preview

    python3 build.py && python3 -m http.server -d _site 8000

The portrait is `assets/photo.jpg` (home page and /link/); without it the pages show no photo.

Fonts: Montserrat and Lato, self-hosted (SIL Open Font License, see `assets/fonts`). Accent colour: Avio #5D8AA8.
