#!/usr/bin/env python3
"""Zero-dependency CLI starter for the EBI Biostudies Scraper Apify Actor.

Usage:
    export APIFY_TOKEN="apify_api_..."
    python3 python/fetch_biostudies.py --query "lung cancer" --max-results 10
    python3 python/fetch_biostudies.py --query cancer --max-results 3 --csv studies.csv
    python3 python/fetch_biostudies.py --dry-run
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import re
import sys
from typing import Any, Dict, List, Optional
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

ACTOR_ID = "benthepythondev~ebi-biostudies-scraper"
API_BASE = "https://api.apify.com/v2"
PRODUCT_URL = "https://apify.com/benthepythondev/ebi-biostudies-scraper"
TOKEN_URL = "https://console.apify.com/settings/integrations"
STUDIES_BASE = "https://www.ebi.ac.uk/biostudies/studies/"
DEFAULT_QUERY = "cancer"
DEFAULT_MAX_RESULTS = 10
MAX_RESULTS_LIMIT = 1000
START_EVENT_USD = 0.00005
RESULT_EVENT_USD = 0.0025
DEFAULT_MEMORY_MB = 512
MIN_MEMORY_MB = 512

CSV_COLUMNS = [
    "title", "type", "views", "accession", "files", "links", "author",
    "content", "ispublic", "release_date", "source", "scraped_at",
    "study_url", "release_year", "has_files", "has_links", "content_chars",
    "records_returned", "total_views", "oldest_release_year", "newest_release_year",
]


def _int_or_none(value: Any) -> Optional[int]:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        return int(value) if math.isfinite(value) else None
    if isinstance(value, str) and re.fullmatch(r"-?\d+", value.strip()):
        return int(value.strip())
    return None


def _release_year(value: Any) -> Optional[int]:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        value = str(int(value))
    if not isinstance(value, str):
        return None
    match = re.match(r"^(\d{4})", value.strip())
    return int(match.group(1)) if match else None


def _study_url(accession: Any) -> Optional[str]:
    if not isinstance(accession, str) or not accession.strip():
        return None
    return STUDIES_BASE + quote(accession.strip(), safe="")


def build_input(
    query: Optional[str] = DEFAULT_QUERY,
    max_results: int = DEFAULT_MAX_RESULTS,
) -> Dict[str, Any]:
    """Build the Actor input object, keeping only values the input schema accepts."""
    query_clean = str(DEFAULT_QUERY if query is None else query).strip()
    if not query_clean:
        raise ValueError("query must not be empty")
    try:
        max_int = int(max_results)
    except (TypeError, ValueError):
        max_int = DEFAULT_MAX_RESULTS
    return {
        "query": query_clean,
        "maxResults": max(1, min(MAX_RESULTS_LIMIT, max_int)),
    }


def estimate_cap(actor_input: Dict[str, Any], memory_mb: int = DEFAULT_MEMORY_MB) -> float:
    """Worst-case Free-plan charge: start events by memory plus one result per record."""
    results = max(0, int(actor_input.get("maxResults", 0) or 0))
    start_events = max(1, math.ceil(int(memory_mb) / 1024))
    return round(start_events * START_EVENT_USD + results * RESULT_EVENT_USD, 6)


def build_run_url(
    max_charge_usd: Optional[float] = None,
    timeout_secs: Optional[int] = None,
    memory_mb: Optional[int] = None,
    api_base: str = API_BASE,
) -> str:
    params: Dict[str, Any] = {}
    if max_charge_usd is not None:
        params["maxTotalChargeUsd"] = f"{float(max_charge_usd):.5f}"
    if timeout_secs is not None:
        params["timeout"] = int(timeout_secs)
    if memory_mb is not None:
        params["memory"] = int(memory_mb)
    query = f"?{urlencode(params)}" if params else ""
    return f"{api_base}/acts/{ACTOR_ID}/run-sync-get-dataset-items{query}"


def summary_stats(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    dict_rows = [row for row in (rows or []) if isinstance(row, dict)]
    views = [v for v in (_int_or_none(row.get("views")) for row in dict_rows) if v is not None]
    years = [y for y in (_release_year(row.get("release_date")) for row in dict_rows) if y is not None]
    return {
        "records_returned": len(dict_rows),
        "total_views": sum(views) if views else None,
        "oldest_release_year": min(years) if years else None,
        "newest_release_year": max(years) if years else None,
    }


def normalize_row(row: Dict[str, Any], stats: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Keep every Actor field and add study URL, year, count flags and run summary fields."""
    out = dict(row)
    files = _int_or_none(row.get("files"))
    links = _int_or_none(row.get("links"))
    out["study_url"] = _study_url(row.get("accession"))
    out["release_year"] = _release_year(row.get("release_date"))
    out["has_files"] = bool(files is not None and files > 0)
    out["has_links"] = bool(links is not None and links > 0)
    out["content_chars"] = len(row["content"]) if isinstance(row.get("content"), str) else None
    out.update(stats if stats is not None else summary_stats([row]))
    return out


def normalize_rows(rows: Optional[List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
    dict_rows = [row for row in (rows or []) if isinstance(row, dict)]
    stats = summary_stats(dict_rows)
    return [normalize_row(row, stats=stats) for row in dict_rows]


def flatten_row(row: Dict[str, Any]) -> Dict[str, Any]:
    flat = dict(row)
    out: Dict[str, Any] = {}
    for column in CSV_COLUMNS:
        value = flat.get(column)
        if isinstance(value, bool):
            value = "true" if value else "false"
        out[column] = value
    return out


def write_csv(rows: List[Dict[str, Any]], path: str) -> None:
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        for row in rows:
            writer.writerow(flatten_row(row))


def fetch(
    actor_input: Dict[str, Any],
    token: str,
    max_charge_usd: Optional[float] = None,
    timeout_secs: Optional[int] = None,
    memory_mb: Optional[int] = None,
) -> List[Dict[str, Any]]:
    url = build_run_url(max_charge_usd=max_charge_usd, timeout_secs=timeout_secs, memory_mb=memory_mb)
    body = json.dumps(actor_input).encode("utf-8")
    request = Request(
        url, data=body, method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "starter-ebi-biostudies-scraper/1.0",
        },
    )
    try:
        with urlopen(request, timeout=600) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:500]
        raise RuntimeError(f"Apify API returned HTTP {exc.code}: {detail}") from exc
    except URLError as exc:
        raise RuntimeError(f"Could not reach the Apify API: {exc.reason}") from exc
    if not isinstance(payload, list):
        raise RuntimeError(f"Unexpected response from the Apify API: {str(payload)[:500]}")
    return payload


def summarize(rows: List[Dict[str, Any]]) -> str:
    if not rows:
        return "0 BioStudies records returned"
    stats = summary_stats(rows)
    oldest = stats["oldest_release_year"]
    newest = stats["newest_release_year"]
    span = f"{oldest}-{newest}" if oldest is not None and newest is not None else "unknown"
    views = 0 if stats["total_views"] is None else stats["total_views"]
    files_count = sum(1 for row in rows if isinstance(row, dict) and row.get("has_files"))
    return (
        f"{len(rows)} BioStudies record(s): years {span}, "
        f"{views} total views, {files_count} with files"
    )


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Search EMBL-EBI BioStudies with the EBI Biostudies Scraper Apify Actor.",
        epilog=f"Actor page: {PRODUCT_URL}",
    )
    parser.add_argument("--query", default=DEFAULT_QUERY, help="BioStudies search query (default cancer)")
    parser.add_argument("--max-results", type=int, default=DEFAULT_MAX_RESULTS, help="Maximum records, 1-1000 (default 10)")
    parser.add_argument("--max-charge", type=float, default=None, help="Apify maxTotalChargeUsd cap; defaults to the computed worst case")
    parser.add_argument("--timeout", type=int, default=None, help="Apify run timeout in seconds")
    parser.add_argument("--memory", type=int, default=DEFAULT_MEMORY_MB, help="Apify run memory in MB (minimum 512, default 512)")
    parser.add_argument("--token", default=None, help="Apify token (default: APIFY_TOKEN environment variable)")
    parser.add_argument("--output", default=None, help="Write the full JSON rows to this file")
    parser.add_argument("--csv", dest="csv_path", default=None, help="Write a flat CSV to this file")
    parser.add_argument("--dry-run", action="store_true", help="Print the request without calling Apify")
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    if args.memory < MIN_MEMORY_MB:
        print(f"Input error: --memory must be at least {MIN_MEMORY_MB}", file=sys.stderr)
        return 2
    try:
        payload = build_input(query=args.query, max_results=args.max_results)
    except ValueError as exc:
        print(f"Input error: {exc}", file=sys.stderr)
        return 2
    computed_cap = estimate_cap(payload, args.memory)
    cap = args.max_charge if args.max_charge is not None else computed_cap
    if not math.isfinite(cap) or cap <= 0:
        print("Input error: --max-charge must be greater than 0", file=sys.stderr)
        return 2
    url = build_run_url(max_charge_usd=cap, timeout_secs=args.timeout, memory_mb=args.memory)
    if args.dry_run:
        print(json.dumps({
            "url": url, "input": payload,
            "max_total_charge_usd": cap, "estimated_max_charge_usd": computed_cap,
        }, indent=2))
        return 0
    token = args.token or os.environ.get("APIFY_TOKEN", "")
    if not token:
        print(f"Missing APIFY_TOKEN. Get a free token at {TOKEN_URL} and export APIFY_TOKEN.", file=sys.stderr)
        return 2
    try:
        rows = fetch(payload, token, max_charge_usd=cap, timeout_secs=args.timeout, memory_mb=args.memory)
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    normalized = normalize_rows(rows)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as handle:
            json.dump(normalized, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
    if args.csv_path:
        write_csv(normalized, args.csv_path)
    if args.output or args.csv_path:
        print(summarize(normalized), file=sys.stderr)
        if args.output:
            print(f"JSON: {args.output}", file=sys.stderr)
        if args.csv_path:
            print(f"CSV: {args.csv_path}", file=sys.stderr)
    else:
        print(json.dumps(normalized, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
