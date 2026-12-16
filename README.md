# EBI Biostudies Scraper Starter: Python and Node.js CLI for EMBL-EBI BioStudies Records

Run the [EBI Biostudies Scraper Apify Actor](https://apify.com/benthepythondev/ebi-biostudies-scraper) from a terminal with zero third-party dependencies. Search EMBL-EBI BioStudies and get one structured row per record: accession, type, title, authors, release date, views, file and link counts, a cleaned content snippet and a direct study URL. Python 3.9+ and Node.js 18+ clients share the same flags.

The Actor reads the public [EMBL-EBI BioStudies search API](https://www.ebi.ac.uk/biostudies/api/v1/search?query=cancer&pageSize=3), so no EMBL-EBI login or API key is needed. This starter validates the Actor input, computes a worst-case spending cap before the run, sends `maxTotalChargeUsd` and `memory=512`, supports `--dry-run`, and writes JSON or CSV output. You only need a free Apify API token.

## Quick start

1. Create a free Apify account and copy an API token from [Apify Console - API and Integrations](https://console.apify.com/settings/integrations). The Free plan includes $5 of monthly platform usage.
2. Export the token in your shell:

```bash
export APIFY_TOKEN="apify_api_..."
```

3. Preview the request and cost without spending anything:

```bash
python3 python/fetch_biostudies.py --query "cancer" --max-results 3 --dry-run
```

4. Fetch three cancer studies with Python:

```bash
python3 python/fetch_biostudies.py --query "cancer" --max-results 3
```

5. Or run the same query with Node.js 18+:

```bash
node node/fetch_biostudies.mjs --query "cancer" --max-results 3
```

Both commands print a JSON array of BioStudies rows. Add `--csv studies.csv` for a spreadsheet file, or `--output studies.json` to save the rows.

### curl equivalent

```bash
curl -sS -X POST "https://api.apify.com/v2/acts/benthepythondev~ebi-biostudies-scraper/run-sync-get-dataset-items?maxTotalChargeUsd=0.00755&memory=512" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"query":"cancer","maxResults":3}'
```

## What is included

| File | Purpose |
| --- | --- |
| `python/fetch_biostudies.py` | Zero-dependency Python CLI for `run-sync-get-dataset-items`, with JSON and CSV output and derived fields |
| `node/fetch_biostudies.mjs` | Zero-dependency Node.js 18+ ESM CLI with the same flags |
| `examples/sample-input.json` | Ready input for the default cancer search with 3 records |
| `examples/sample-output.json` | Three real rows from Actor run `HQAfCB2nQODhacs15` (dataset `t4iwuyviRn9wULg4N`) on December 16, 2026 |
| `tests/test_starter.py` | Offline tests for input mapping, derived fields, cost caps, CSV output and both CLIs in dry-run mode |
| `docs/starter-research.md` | Live pricing, competitor table, customer voice and verification notes |
| `schema/input-schema.json` | Input schema copied from the Actor package |
| `schema/dataset-schema.json` | Dataset overview schema copied from the Actor package |
| `schema/output-schema.json` | Output schema copied from the Actor package |
| `schema/actor-snapshot.json` | Live Actor identity, stats, per-plan event pricing and sample run snapshot |
| `skills/ebi-biostudies-scraper-starter/SKILL.md` | Agent Skill for coding assistants |
| `llms.txt` | Short machine-readable map for coding agents |

## CLI options

| Option | Python | Node.js | Description |
| --- | --- | --- | --- |
| Query | `--query "lung cancer"` | `--query "lung cancer"` | BioStudies search query, field syntax, boolean terms or an accession (default: `cancer`) |
| Max results | `--max-results 100` | `--max-results 100` | Maximum records per run, 1 to 1000 (default: 10 in the starter, 3 in the Actor) |
| Spending cap | `--max-charge 0.05` | `--max-charge 0.05` | Sent as Apify `maxTotalChargeUsd`. Default: computed worst case |
| Timeout | `--timeout 120` | `--timeout 120` | Apify run timeout in seconds |
| Memory | `--memory 512` | `--memory 512` | Apify run memory in MB (minimum 512, default 512) |
| JSON file | `--output studies.json` | `--output studies.json` | Write full rows to a file |
| CSV file | `--csv studies.csv` | `--csv studies.csv` | Write the flat BioStudies table |
| Dry run | `--dry-run` | `--dry-run` | Print the exact request, input and charge cap without calling Apify |

Examples:

```bash
# Search for a phrase and save the flat CSV
python3 python/fetch_biostudies.py --query "lung cancer screening" --max-results 25 --csv lung-cancer.csv

# Look up one accession returned by a previous search
node node/fetch_biostudies.mjs --query S-EPMC10139049 --max-results 1 --output study.json

# Check the request and cap without spending anything
python3 python/fetch_biostudies.py --query "cancer" --max-results 3 --dry-run
```

## Output and derived fields

Every row keeps the Actor fields: `title`, `type`, `views`, `accession`, `files`, `links`, `author`, `content`, `ispublic`, `release_date`, `source` and `scraped_at`.

The starter adds fields that make each record easier to triage and load into a warehouse:

| Field | Meaning |
| --- | --- |
| `study_url` | Canonical BioStudies study page `https://www.ebi.ac.uk/biostudies/studies/<accession>`, or `null` when accession is missing |
| `release_year` | Four-digit year parsed from `release_date`, or `null` |
| `has_files` | True when the record's `files` count is greater than zero |
| `has_links` | True when the record's `links` count is greater than zero |
| `content_chars` | Length of the cleaned `content` snippet in characters, or `null` |
| `records_returned` | Number of rows in the run |
| `total_views` | Sum of numeric `views` across the returned rows, or `null` when no row has a view count |
| `oldest_release_year` | Earliest parsed `release_year` in the run, or `null` |
| `newest_release_year` | Latest parsed `release_year` in the run, or `null` |

The CSV column order is: `title, type, views, accession, files, links, author, content, ispublic, release_date, source, scraped_at, study_url, release_year, has_files, has_links, content_chars, records_returned, total_views, oldest_release_year, newest_release_year`. Booleans are written as `true` and `false` in CSV. The CSV has one row per BioStudies hit.

## Real output

These rows came from Actor run `HQAfCB2nQODhacs15` on December 16, 2026 with dataset `t4iwuyviRn9wULg4N`, for query `cancer` with `maxResults` 3. The starter adds `study_url`, `release_year`, `has_files`, `has_links`, `content_chars` and the run summary. The first row:

```json
{
  "title": "Involvement in Tumorigenesis and Clinical Significance of CXCL1 in Reproductive Cancers: Breast Cancer, Cervical Cancer, Endometrial Cancer, Ovarian Cancer and Prostate Cancer.",
  "type": "study",
  "views": 42,
  "accession": "S-EPMC10139049",
  "files": 0,
  "links": 7,
  "author": "Korbecki J Bosiacki M Barczak K Lagocka R Brodowska A Chlubek D Baranowska-Bosiacka I",
  "content": "S-EPMC10139049 PMC10139049 Involvement in Tumorigenesis and Clinical Significance of CXCL1 in Reproductive Cancers: Breast Cancer, Cervical Cancer, Endometrial Cancer, Ovarian Cancer and Prostate Cancer. C-X-C motif chemokine ligand 1 (CXCL1) is a member of the CXC chemokine subfamily and a ligand",
  "ispublic": true,
  "release_date": "2023-01-01",
  "source": "EMBL-EBI BioStudies",
  "scraped_at": "2026-12-16T21:59:31.289347+00:00",
  "study_url": "https://www.ebi.ac.uk/biostudies/studies/S-EPMC10139049",
  "release_year": 2023,
  "has_files": false,
  "has_links": true,
  "content_chars": 298,
  "records_returned": 3,
  "total_views": 246,
  "oldest_release_year": 2018,
  "newest_release_year": 2025
}
```

The full three-row output is in `examples/sample-output.json`.

## Pricing and cost cap

On the Apify Free plan this Actor charges $0.0025 per result ($2.50 per 1,000 results) plus a $0.00005 Actor Start event at 512 MB memory. Higher plans pay less per result, down to $0.002 on Gold ($2.00 per 1,000 results). The Store page shows "from $2.00 / 1,000 results" based on the Gold rate.

The worst-case cap formula is `ceil(memory_mb / 1024) * 0.00005 + maxResults * 0.0025`, with at least one start event:

| maxResults at 512 MB | Worst-case Free-plan cap |
| --- | --- |
| 3 | $0.00755 |
| 10 | $0.02505 |
| 100 | $0.25005 |
| 1000 | $2.50005 |

The starter computes this cap and sends it as `maxTotalChargeUsd`, so a run cannot exceed it. It also sends `memory=512` by default so the start event is charged once. A larger `--memory` value increases the start event count in the estimate.

## Data source, license and responsible use

Data comes from EMBL-EBI BioStudies at [ebi.ac.uk/biostudies](https://www.ebi.ac.uk/biostudies/) through the public BioStudies API. The [EMBL-EBI Terms of Use](https://www.ebi.ac.uk/about/terms-of-use/) expect attribution for use of its Data Resources and Tools and defer to the data owner's terms where data was contributed by others. This starter is MIT-licensed and is an independent client for the public Apify Actor above, not an official EMBL-EBI product. Keep the `study_url`, `accession` and `source` fields on exported rows so downstream users can trace each value back to BioStudies. Author names and other fields can contain personal data; collect only what you need and follow the Actor README data-use notice.

The `content` field is the BioStudies search snippet cleaned of HTML by the Actor (about 290 to 300 characters in the sample rows), not the full abstract or full text. Follow `study_url` or the BioStudies study API for the complete record. BioStudies `totalHits` is an estimate that can change with page size; the Actor saves at most `maxResults` rows from one search response and does not paginate.

## FAQ

### Do I need an EMBL-EBI API key or login?

No. The BioStudies search API used by the Actor is public and needs no key or login. You only need a free Apify API token to run the Actor through its API.

### What does the Actor return?

One row per BioStudies hit with `title`, `type`, `views`, `accession`, `files`, `links`, `author`, `content`, `ispublic`, `release_date`, `source` and `scraped_at`. The starter adds `study_url`, `release_year`, `has_files`, `has_links`, `content_chars`, `records_returned`, `total_views`, `oldest_release_year` and `newest_release_year`.

### How much does a run cost?

On the Free plan, $0.0025 per result plus a $0.00005 start event at 512 MB memory. Three results cost at most $0.00755 and ten cost at most $0.02505. Pass `--dry-run` first to see the exact cap.

### Can I export to CSV or Excel?

Yes. Pass `--csv studies.csv` for a flat CSV, or open the run dataset in Apify Console and download JSON, CSV or Excel.

### Why did my run return fewer rows than requested?

BioStudies may match fewer records than `maxResults`, or the query may be narrow. The Actor saves up to `maxResults` rows from one search response and does not paginate, so request a larger `--max-results` up to 1000 if you need more hits.

### Why did my run fail with no matching records?

The Actor raises an error when BioStudies returns zero usable rows instead of saving an empty dataset. Broaden the query, check spelling, or try the accession directly.

### How are duplicates handled?

Each row carries the stable BioStudies `accession` and a canonical `study_url`, so downstream systems can upsert on `accession` instead of appending duplicates.

### Is this an official EMBL-EBI product?

No. It is an independent Apify Actor and starter that read a public BioStudies interface. For consequential research or compliance decisions, verify against the linked BioStudies study page.

### How do I get support?

Open an issue on this repository or on the Actor page with the run ID, a redacted input example and the field you expected. Do not post API tokens or private credentials.

## Related Apify Actors

- [Europe PMC Papers Scraper](https://apify.com/benthepythondev/europepmc-papers-scraper)
- [DataCite DOI Scraper](https://apify.com/benthepythondev/datacite-doi-scraper)

If the Actor produced a useful dataset, leave a short review on the [Actor page](https://apify.com/benthepythondev/ebi-biostudies-scraper). Reviews help prioritize maintenance and show other users which workflows work in production.
