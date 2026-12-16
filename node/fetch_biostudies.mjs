#!/usr/bin/env node
// Zero-dependency Node.js 18+ CLI starter for the EBI Biostudies Scraper Apify Actor.
//
// Usage:
//   export APIFY_TOKEN="apify_api_..."
//   node node/fetch_biostudies.mjs --query "lung cancer" --max-results 10
//   node node/fetch_biostudies.mjs --query cancer --max-results 3 --csv studies.csv
//   node node/fetch_biostudies.mjs --dry-run

import { writeFile } from "node:fs/promises";

const ACTOR_ID = "benthepythondev~ebi-biostudies-scraper";
const API_BASE = "https://api.apify.com/v2";
const PRODUCT_URL = "https://apify.com/benthepythondev/ebi-biostudies-scraper";
const TOKEN_URL = "https://console.apify.com/settings/integrations";
const STUDIES_BASE = "https://www.ebi.ac.uk/biostudies/studies/";
const DEFAULT_QUERY = "cancer";
const DEFAULT_MAX_RESULTS = 10;
const MAX_RESULTS_LIMIT = 1000;
const START_EVENT_USD = 0.00005;
const RESULT_EVENT_USD = 0.0025;
const DEFAULT_MEMORY_MB = 512;
const MIN_MEMORY_MB = 512;

export const CSV_COLUMNS = [
  "title", "type", "views", "accession", "files", "links", "author",
  "content", "ispublic", "release_date", "source", "scraped_at",
  "study_url", "release_year", "has_files", "has_links", "content_chars",
  "records_returned", "total_views", "oldest_release_year", "newest_release_year",
];

function intOrNull(value) {
  if (value === null || value === undefined || typeof value === "boolean") return null;
  if (typeof value === "number") return Number.isFinite(value) ? Math.trunc(value) : null;
  if (typeof value === "string" && /^-?\d+$/.test(value.trim())) return Number(value.trim());
  return null;
}

function releaseYear(value) {
  if (value === null || value === undefined || typeof value === "boolean") return null;
  const text = String(value).trim();
  const match = /^(\d{4})/.exec(text);
  return match ? Number(match[1]) : null;
}

function studyUrl(accession) {
  if (typeof accession !== "string" || accession.trim() === "") return null;
  return `${STUDIES_BASE}${encodeURIComponent(accession.trim())}`;
}

export function buildInput({
  query = DEFAULT_QUERY,
  maxResults = DEFAULT_MAX_RESULTS,
} = {}) {
  const queryClean = String(query ?? DEFAULT_QUERY).trim();
  if (!queryClean) throw new Error("query must not be empty");
  let maxInt = Math.trunc(Number(maxResults));
  if (!Number.isFinite(maxInt)) maxInt = DEFAULT_MAX_RESULTS;
  return {
    query: queryClean,
    maxResults: Math.max(1, Math.min(MAX_RESULTS_LIMIT, maxInt)),
  };
}

export function estimateCap(actorInput, memoryMb = DEFAULT_MEMORY_MB) {
  const results = Math.max(0, Math.trunc(Number(actorInput?.maxResults ?? 0) || 0));
  const startEvents = Math.max(1, Math.ceil(Number(memoryMb) / 1024));
  return Math.round((startEvents * START_EVENT_USD + results * RESULT_EVENT_USD) * 1e6) / 1e6;
}

export function buildRunUrl({ maxChargeUsd = null, timeoutSecs = null, memoryMb = null } = {}) {
  const params = new URLSearchParams();
  if (maxChargeUsd !== null && maxChargeUsd !== undefined) {
    params.set("maxTotalChargeUsd", Number(maxChargeUsd).toFixed(5));
  }
  if (timeoutSecs !== null && timeoutSecs !== undefined) {
    params.set("timeout", String(Math.trunc(timeoutSecs)));
  }
  if (memoryMb !== null && memoryMb !== undefined) {
    params.set("memory", String(Math.trunc(memoryMb)));
  }
  const query = params.toString();
  return `${API_BASE}/acts/${ACTOR_ID}/run-sync-get-dataset-items${query ? `?${query}` : ""}`;
}

export function summaryStats(rows = []) {
  const dictRows = (Array.isArray(rows) ? rows : []).filter(
    (row) => row && typeof row === "object" && !Array.isArray(row),
  );
  const views = [];
  const years = [];
  for (const row of dictRows) {
    const view = intOrNull(row.views);
    if (view !== null) views.push(view);
    const year = releaseYear(row.release_date);
    if (year !== null) years.push(year);
  }
  return {
    records_returned: dictRows.length,
    total_views: views.length ? views.reduce((a, b) => a + b, 0) : null,
    oldest_release_year: years.length ? Math.min(...years) : null,
    newest_release_year: years.length ? Math.max(...years) : null,
  };
}

export function normalizeRow(row, stats = null) {
  const files = intOrNull(row?.files);
  const links = intOrNull(row?.links);
  const out = {
    ...row,
    study_url: studyUrl(row?.accession),
    release_year: releaseYear(row?.release_date),
    has_files: files !== null && files > 0,
    has_links: links !== null && links > 0,
    content_chars: typeof row?.content === "string" ? row.content.length : null,
    ...(stats ?? summaryStats([row])),
  };
  return out;
}

export function normalizeRows(rows = []) {
  const dictRows = (Array.isArray(rows) ? rows : []).filter(
    (row) => row && typeof row === "object" && !Array.isArray(row),
  );
  const stats = summaryStats(dictRows);
  return dictRows.map((row) => normalizeRow(row, stats));
}

export function flattenRow(row) {
  const flat = {};
  for (const column of CSV_COLUMNS) {
    const value = row?.[column];
    if (typeof value === "boolean") flat[column] = value ? "true" : "false";
    else flat[column] = value ?? null;
  }
  return flat;
}

function csvCell(value) {
  if (value === null || value === undefined) return "";
  const text = String(value);
  return /[",\n\r]/.test(text) ? `"${text.replaceAll('"', '""')}"` : text;
}

export function toCsv(rows) {
  const lines = [CSV_COLUMNS.join(",")];
  for (const row of rows) {
    const flat = flattenRow(row);
    lines.push(CSV_COLUMNS.map((column) => csvCell(flat[column])).join(","));
  }
  return `${lines.join("\n")}\n`;
}

export async function fetchRows(actorInput, token, { maxChargeUsd = null, timeoutSecs = null, memoryMb = null } = {}) {
  const url = buildRunUrl({ maxChargeUsd, timeoutSecs, memoryMb });
  const response = await fetch(url, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
      "Content-Type": "application/json",
      "User-Agent": "starter-ebi-biostudies-scraper/1.0",
    },
    body: JSON.stringify(actorInput),
  });
  if (!response.ok) {
    const detail = (await response.text()).slice(0, 500);
    throw new Error(`Apify API returned HTTP ${response.status}: ${detail}`);
  }
  const payload = await response.json();
  if (!Array.isArray(payload)) throw new Error(`Unexpected response from the Apify API: ${JSON.stringify(payload).slice(0, 500)}`);
  return payload;
}

function summarize(rows) {
  if (rows.length === 0) return "0 BioStudies records returned";
  const stats = summaryStats(rows);
  const span = stats.oldest_release_year !== null && stats.newest_release_year !== null
    ? `${stats.oldest_release_year}-${stats.newest_release_year}` : "unknown";
  const views = stats.total_views === null ? 0 : stats.total_views;
  const filesCount = rows.filter((row) => row?.has_files).length;
  return `${rows.length} BioStudies record(s): years ${span}, ${views} total views, ${filesCount} with files`;
}

function parseArgs(argv) {
  const args = {
    query: DEFAULT_QUERY, maxResults: DEFAULT_MAX_RESULTS,
    maxCharge: null, timeout: null, memory: DEFAULT_MEMORY_MB, token: null,
    output: null, csv: null, dryRun: false,
  };
  for (let i = 0; i < argv.length; i += 1) {
    const flag = argv[i];
    const next = () => {
      if (i + 1 >= argv.length) throw new Error(`Missing value for ${flag}`);
      i += 1;
      return argv[i];
    };
    switch (flag) {
      case "--query": args.query = next(); break;
      case "--max-results": args.maxResults = Number(next()); break;
      case "--max-charge": args.maxCharge = Number(next()); break;
      case "--timeout": args.timeout = Number(next()); break;
      case "--memory": args.memory = Number(next()); break;
      case "--token": args.token = next(); break;
      case "--output": args.output = next(); break;
      case "--csv": args.csv = next(); break;
      case "--dry-run": args.dryRun = true; break;
      case "--help":
      case "-h": args.help = true; break;
      default: throw new Error(`Unknown option: ${flag}`);
    }
  }
  return args;
}

const HELP = `Search EMBL-EBI BioStudies with the EBI Biostudies Scraper Apify Actor.

Options:
  --query <text>            BioStudies search query (default cancer)
  --max-results <n>         Maximum records, 1-1000 (default 10)
  --max-charge <usd>        Apify maxTotalChargeUsd cap; defaults to the computed worst case
  --timeout <secs>          Apify run timeout
  --memory <mb>             Apify memory in MB (minimum 512, default 512)
  --token <token>           Apify token (default APIFY_TOKEN environment variable)
  --output <file>           Write full JSON rows to a file
  --csv <file>              Write a flat CSV to a file
  --dry-run                 Print the request without calling Apify

Actor page: ${PRODUCT_URL}
`;

export async function main(argv = process.argv.slice(2)) {
  let args;
  try {
    args = parseArgs(argv);
  } catch (error) {
    console.error(`Input error: ${error.message}`);
    return 2;
  }
  if (args.help) {
    console.log(HELP);
    return 0;
  }
  if (!Number.isFinite(args.memory) || args.memory < MIN_MEMORY_MB) {
    console.error(`Input error: --memory must be at least ${MIN_MEMORY_MB}`);
    return 2;
  }
  let payload;
  try {
    payload = buildInput({ query: args.query, maxResults: args.maxResults });
  } catch (error) {
    console.error(`Input error: ${error.message}`);
    return 2;
  }
  const computedCap = estimateCap(payload, args.memory);
  const cap = args.maxCharge !== null ? args.maxCharge : computedCap;
  if (!Number.isFinite(cap) || cap <= 0) {
    console.error("Input error: --max-charge must be greater than 0");
    return 2;
  }
  const url = buildRunUrl({ maxChargeUsd: cap, timeoutSecs: args.timeout, memoryMb: args.memory });
  if (args.dryRun) {
    console.log(JSON.stringify({
      url, input: payload,
      max_total_charge_usd: cap, estimated_max_charge_usd: computedCap,
    }, null, 2));
    return 0;
  }
  const token = args.token ?? process.env.APIFY_TOKEN ?? "";
  if (!token) {
    console.error(`Missing APIFY_TOKEN. Get a free token at ${TOKEN_URL} and export APIFY_TOKEN.`);
    return 2;
  }
  let rows;
  try {
    rows = await fetchRows(payload, token, {
      maxChargeUsd: cap, timeoutSecs: args.timeout, memoryMb: args.memory,
    });
  } catch (error) {
    console.error(error.message);
    return 1;
  }
  const normalized = normalizeRows(rows);
  if (args.output) {
    await writeFile(args.output, `${JSON.stringify(normalized, null, 2)}\n`, "utf8");
  }
  if (args.csv) {
    await writeFile(args.csv, toCsv(normalized), "utf8");
  }
  if (args.output || args.csv) {
    console.error(summarize(normalized));
    if (args.output) console.error(`JSON: ${args.output}`);
    if (args.csv) console.error(`CSV: ${args.csv}`);
  } else {
    console.log(JSON.stringify(normalized, null, 2));
  }
  return 0;
}

if (import.meta.url === `file://${process.argv[1]}`) {
  main().then((code) => process.exit(code));
}
