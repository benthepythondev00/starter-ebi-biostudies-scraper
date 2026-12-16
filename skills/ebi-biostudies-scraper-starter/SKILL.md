---
name: ebi-biostudies-scraper-starter
description: Search EMBL-EBI BioStudies with the EBI Biostudies Scraper Apify Actor. Returns one structured row per record with accession, type, title, authors, release date, views, file and link counts, cleaned content snippet and study URL, plus starter summary fields. Use for life-science study discovery, literature triage, CSV exports and research dashboards. No EMBL-EBI key needed, only a free Apify token.
---

# EBI Biostudies Scraper Starter

## What this skill does

This skill runs the public [EBI Biostudies Scraper Apify Actor](https://apify.com/benthepythondev/ebi-biostudies-scraper) and returns one structured row per EMBL-EBI BioStudies hit. Each row carries the accession, record type, title, authors, release date, views, file count, link count, a cleaned content snippet, the public flag, source and scrape timestamp, plus a canonical `study_url` and starter fields (`release_year`, `has_files`, `has_links`, `content_chars`, `records_returned`, `total_views`, `oldest_release_year`, `newest_release_year`). No EMBL-EBI key, login or browser is needed; only a free Apify token.

Use it when a task asks for EMBL-EBI BioStudies records, life-science study metadata, a study accession lookup, or a CSV of BioStudies search results. Do not use it for full-text article retrieval, PubMed citation metrics, or consequential research decisions without verifying the linked BioStudies page.

## Setup

1. Get an Apify API token from [Apify Console](https://console.apify.com/settings/integrations) and export it as `APIFY_TOKEN`.
2. Preview the request and cost without spending:

```bash
python3 python/fetch_biostudies.py --query "cancer" --max-results 3 --dry-run
```

3. Run the bundled starter:

```bash
python3 python/fetch_biostudies.py --query "cancer" --max-results 10 --csv studies.csv
```

4. Or call the Actor directly:

```bash
curl -sS -X POST "https://api.apify.com/v2/acts/benthepythondev~ebi-biostudies-scraper/run-sync-get-dataset-items?maxTotalChargeUsd=0.00755&memory=512" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"query":"cancer","maxResults":3}'
```

## Inputs

| Field | Type | Notes |
| --- | --- | --- |
| `query` | string | BioStudies search expression, field query or accession (default `cancer`) |
| `maxResults` | integer | 1 to 1000 records (default 10 in the starter, 3 in the Actor) |

## Output fields

| Field | Meaning |
| --- | --- |
| `title`, `type`, `author` | Study title, record type and author string |
| `accession` | BioStudies accession such as `S-EPMC10139049` |
| `views`, `files`, `links` | Source view count and linked file and link counts |
| `content` | Cleaned BioStudies search snippet, not the full abstract or full text |
| `ispublic`, `release_date`, `source`, `scraped_at` | Public flag, release date, source label and UTC scrape timestamp |
| `study_url` | Canonical BioStudies study page URL |
| `release_year` | Four-digit year from `release_date` |
| `has_files`, `has_links` | True when the matching count is greater than zero |
| `content_chars` | Character length of `content` |
| `records_returned`, `total_views`, `oldest_release_year`, `newest_release_year` | Run summary fields repeated on every row |

The `content` snippet is about 290 to 300 characters in the sample rows. Follow `study_url` or the BioStudies study API for the full record. The Actor saves at most `maxResults` rows from one search response and does not paginate.

## Cost rule

The Free Apify plan charges $0.0025 per result ($2.50 per 1,000 results) plus a $0.00005 Actor Start event at 512 MB memory. Higher plans pay less, down to $0.002 per result on Gold. Pass `maxTotalChargeUsd` (the starter computes the worst case from `maxResults` and memory), inspect the request with `--dry-run` before spending, and use `memory=512` so the start event is charged once.

## Files

- `python/fetch_biostudies.py` and `node/fetch_biostudies.mjs`: zero-dependency CLIs with `--dry-run`, `--output` and `--csv`
- `examples/sample-input.json` and `examples/sample-output.json`: real input and output from Actor run `HQAfCB2nQODhacs15`
- `docs/starter-research.md`: live pricing, competitor notes and EMBL-EBI terms
- `llms.txt`: compact repository map
