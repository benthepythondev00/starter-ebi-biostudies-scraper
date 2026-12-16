# Starter research: EBI Biostudies Scraper (2026-12-16)

Job `job_e7f47d9a41e94fcb` built this starter for the Apify Actor `benthepythondev/ebi-biostudies-scraper` (actor id `quUeqtage28y2UAgx`). Everything below was measured on 2026-12-16 from the live Apify API, Apify Store search, the official EMBL-EBI BioStudies pages and one real Actor run.

## Market and source

- Demand comes from bioinformatics developers, research data managers, librarians and life-science product teams who need EMBL-EBI BioStudies records as structured rows for catalogues, dashboards, literature triage and AI pipelines.
- EMBL-EBI BioStudies hosts data outputs of life-science studies with links to related data and metadata that does not fit elsewhere. Source: https://www.ebi.ac.uk/biostudies/about
- The public search API at https://www.ebi.ac.uk/biostudies/api/v1/search answered HTTP 200 on 2026-12-16 for `query=cancer&pageSize=3` with `totalHits` 18470 and 3 hits, each with `accession`, `type`, `title`, `author`, `links`, `files`, `release_date`, `views`, `isPublic` and `content`. An accession query for `S-EPMC10139049` returned that one study, and the study page https://www.ebi.ac.uk/biostudies/studies/S-EPMC10139049 answered HTTP 200.
- `totalHits` is an estimate and changes with `pageSize` (18470 at `pageSize=3`, 196291 at `pageSize=100`, 498888 at `pageSize=1000`), so the Actor does not expose it.
- Store search for `biostudies` returned only our own Actor on 2026-12-16. There is no direct BioStudies competitor on Apify Store; adjacent PubMed and Europe PMC actors form the category.
- Rights: the EMBL-EBI Terms of Use (last revised 14 October 2026) state that EMBL-EBI expects attribution for use of its Data Resources and Tools, impose no additional restriction on contributed data beyond the data owner's terms unless specified, and allow additional resource-specific terms to prevail. Source: https://www.ebi.ac.uk/about/terms-of-use/

## Our Actor before this change

- Live Apify API on 2026-12-16: title `EBI Biostudies Scraper`, categories Developer tools, Business, Automation, 2 total users, 1 user in the last 30 days, 125 total runs, 29 SUCCEEDED and 0 failed runs in the last 30 days, 0 reviews, default run options `memoryMbytes: 512`, `timeoutSecs: 300`. The Store page shows "from $2.00 / 1,000 results".
- Pricing is pay-per-event. Live API values on 2026-12-16: `apify-default-dataset-item` `$0.0025` on Free, `$0.00225` Bronze, `$0.002125` Silver, `$0.002` Gold; `apify-actor-start` `$0.00005` on Free, `$0.000045` Bronze, `$0.0000425` Silver, `$0.00004` Gold, charged per GB of memory with a minimum of one event. The Actor package `actor_pricing.json` also defines Platinum (`$0.001875` per result) and Diamond (`$0.00175` per result) tiers.
- Input schema: optional `query` string (default `cancer`) and `maxResults` integer 1 to 1000 (default 3). Default input is `{"query":"cancer","maxResults":3}`.
- Source behavior verified from `ebi-biostudies-scraper/apify-actor/src/main.py`: one GET to the BioStudies search API with `query` and `pageSize` set to the requested result count, up to four attempts on transient errors, exact field mapping into `title`, `type`, `views`, `accession`, `files`, `links`, `author`, `content`, `ispublic`, `release_date`, `source` and `scraped_at`. HTML in `content` is stripped to text. A zero-row response raises an error instead of saving an empty dataset. There is no pagination, so one run covers one search response up to `maxResults`.
- Real run for sample rows: run `HQAfCB2nQODhacs15`, dataset `t4iwuyviRn9wULg4N`, build `1.0.1`, SUCCEEDED on 2026-12-16 with `{"query":"cancer","maxResults":3}`, capped at `$0.00755`, 3 rows. The three rows are committed in `examples/sample-output.json` with the starter's derived fields.
- No `starter-ebi-biostudies-scraper` bundle or public GitHub repository existed before this job; `gh api repos/benthepythondev00/starter-ebi-biostudies-scraper` returned 404.

## Competitors on Apify Store (live API, 2026-12-16)

| Actor | Price on Free plan | Users | Runs | Rating | Recent run reliability |
| --- | --- | --- | --- | --- | --- |
| [easyapi/pubmed-search-scraper](https://apify.com/easyapi/pubmed-search-scraper) | `$0.09` start + `$0.00299` per result | 117 total, 6 in 30 days | 6222 | 5.0 from 1 review | 19 succeeded, 6 failed, 1 timed out of 26 in 30 days |
| [scrapestorm/pubmed-articles-scraper---pay-per-results](https://apify.com/scrapestorm/pubmed-articles-scraper---pay-per-results) | `$0.00999` per result | 122 total, 3 in 30 days | 1833 | 5.0 from 3 reviews | 2 succeeded of 2 in 30 days |
| [parseforge/europepmc-scraper](https://apify.com/parseforge/europepmc-scraper) | `$0.0368` per result item | 6 total, 1 in 30 days | 235 | no reviews | 2 succeeded of 2 in 30 days |
| [hipersoft/europepmc-scraper](https://apify.com/hipersoft/europepmc-scraper) | `$0.00005` start + `$0.0005` per API request + `$0.001` per article scraped | 6 total, 0 in 30 days | 374 | no reviews | 2 succeeded of 2 in 30 days |
| [ryanclinton/pubmed-research-search](https://apify.com/ryanclinton/pubmed-research-search) | `$0.00005` start + `$0.002` per paper fetched | 40 total, 5 in 30 days | 700 | no reviews | 25 succeeded of 25 in 30 days |
| [benthepythondev/ebi-biostudies-scraper](https://apify.com/benthepythondev/ebi-biostudies-scraper) | `$0.00005` start + `$0.0025` per result | 2 total, 1 in 30 days | 125 | no reviews | 29 succeeded of 29 in 30 days |

What the category shows: adjacent biomedical literature actors have modest usage (40 to 122 total users at the top, 0 to 6 in 30 days), and most have no written reviews. Our Actor is priced below easyapi and parseforge per result and above scrapestorm and labrat011. The starter earns its place through a clear first-run path, an exact cost cap, a canonical study URL and run summary fields that the simple wrappers do not ship.

## Customer voice

No written reviews are public on our Actor or the direct biomedical literature competitors, so direct review text is thin. Platform-level Apify reviews show what buyers value and where they complain. On the [Reachkit Apify review page](https://reachkit.ai/directory/tools/apify) (checked 2026-12-16), a Trustpilot reviewer in October 2026 said: "Ready-made actors, clear usage tracking, and an easy API got our pipeline running in days." Another said: "actor quality varies a bit since many are community-built, so it's worth checking reviews before picking one." The page also reports that Trustpilot reviewers mention unexpected costs, hidden plan limits and pricing that felt confusing.

These points shaped the starter: an exact worst-case cost estimate before any run, a dry-run request preview, a documented cost formula, JSON and CSV export, and plain output fields documented in one table.

## Our difference

The Actor returns BioStudies search hits with accession, title, type, authors, release date, views, file and link counts, a cleaned snippet and the public flag. The starter adds the missing first-run experience and traceability: `study_url` (canonical BioStudies page), `release_year`, `has_files`, `has_links`, `content_chars`, plus run summary fields `records_returned`, `total_views`, `oldest_release_year` and `newest_release_year`. It ships zero-dependency Python and Node.js clients with shared flags, `--dry-run`, exact Free-plan `maxTotalChargeUsd`, JSON and CSV output, real sample rows, `SKILL.md` for coding agents and an `llms.txt` map. No competitor code, branding or assets are copied.

## Economics

- Build and publish cost: code and docs in this repository plus a free public GitHub repository; no paid placement and no new listing spend.
- Cost to run: Free plan `$0.0025` per result plus one `$0.00005` start event at 512 MB. A 3-result run caps at `$0.00755`; 10 results cap at `$0.02505`; 100 results cap at `$0.25005`; 1000 results cap at `$2.50005`.
- One real 3-result run was made for sample rows (`HQAfCB2nQODhacs15`), capped at `$0.00755`.
- Payback: no cash cost to recover. Success is measured by Actor runs and users after 7 days (baseline 1 user at start) and by repo discovery.
- Kill or iterate rule: if the starter produces no measurable Actor run or user lift after 30 days, revise the README and SKILL query examples rather than adding paid placement.

## Distribution and launch

- Public GitHub repository `benthepythondev00/starter-ebi-biostudies-scraper` with topics, description and homepage pointing to the Apify Actor page.
- README and `llms.txt` open with a self-contained answer block: what the Actor returns, the official source, the price and runnable commands, so search engines and coding assistants can quote it.
- `skills/ebi-biostudies-scraper-starter/SKILL.md` makes the repository eligible for agent skill directories such as skills.sh, and `llms.txt` gives coding agents a compact map.
- Attribution links go only to apify.com and official EMBL-EBI pages. No external checkout, rival marketplace or retired host is used.
- Measure from day 1: repo page and raw files return HTTP 200, then GitHub views and clones, Apify Actor runs and users after 7 days, and AI citations for BioStudies-to-CSV queries. Next experiment: add one more query example set (accession lookup and field search) if discoverability stays flat.

## Learn

- Niche scientific data sources on Apify Store have few direct competitors, so discovery depends on GitHub, agent skills and the Apify Store listing working together. A starter should lead with cost transparency, a runnable default, real sample rows and a derived canonical URL rather than only restating the Actor description.
- A durable lesson will be proposed to engine memory after the repo is live and verified.

## Verification and limits

- Offline tests cover input validation, derived fields on real and malformed rows, exact cost caps, Python and Node dry runs, CLI error exits, snapshot contract, sample row contracts, prose hygiene and prohibited-link scans.
- `publish.py` checks the live Actor identity and prices against `schema/actor-snapshot.json`, probes the Actor page, markdown twin, builder profile and BioStudies search API, pushes the bundle to GitHub, verifies raw files and records the asset in `ecosystem_dist`.
- Limits: the `content` field is a BioStudies search snippet of about 300 characters, not full text; the Actor does not paginate; `totalHits` is not exposed; one real 3-row run was used for samples; direct review data is absent; GitHub discovery is passive and outcomes are not guaranteed.

## Sources

- https://apify.com/benthepythondev/ebi-biostudies-scraper
- https://apify.com/benthepythondev/ebi-biostudies-scraper.md
- https://api.apify.com/v2/acts/quUeqtage28y2UAgx
- https://www.ebi.ac.uk/biostudies/
- https://www.ebi.ac.uk/biostudies/about
- https://www.ebi.ac.uk/biostudies/api/v1/search?query=cancer&pageSize=3
- https://www.ebi.ac.uk/biostudies/studies/S-EPMC10139049
- https://www.ebi.ac.uk/about/terms-of-use/
- https://reachkit.ai/directory/tools/apify
- https://apify.com/easyapi/pubmed-search-scraper
- https://apify.com/scrapestorm/pubmed-articles-scraper---pay-per-results
- https://apify.com/parseforge/europepmc-scraper
- https://apify.com/hipersoft/europepmc-scraper
- https://apify.com/ryanclinton/pubmed-research-search
