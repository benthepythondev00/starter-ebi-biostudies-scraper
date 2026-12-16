import csv
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

import fetch_biostudies  # noqa: E402

SAMPLE_OUTPUT = json.loads((ROOT / "examples" / "sample-output.json").read_text(encoding="utf-8"))
SAMPLE_INPUT = json.loads((ROOT / "examples" / "sample-input.json").read_text(encoding="utf-8"))
DERIVED_FIELDS = {
    "study_url", "release_year", "has_files", "has_links", "content_chars",
    "records_returned", "total_views", "oldest_release_year", "newest_release_year",
}
RAW_SAMPLE_ROWS = [
    {key: value for key, value in row.items() if key not in DERIVED_FIELDS}
    for row in SAMPLE_OUTPUT
]

PROHIBITED = (
    "stripe.com",
    "gumroad.com",
    "paddle.com",
    "lemonsqueezy.com",
    "paypal.com",
    "rapidapi.com",
    "api.market",
    "mcpize.com",
    "zyla",
    "apihub",
    "apilayer",
    "listingrail.com",
    "whop.com",
)


class EbiBiostudiesStarterTests(unittest.TestCase):
    def test_build_input_defaults_and_clamps(self) -> None:
        payload = fetch_biostudies.build_input()
        self.assertEqual(payload["query"], "cancer")
        self.assertEqual(payload["maxResults"], 10)

        payload = fetch_biostudies.build_input(query="  lung cancer  ", max_results=5000)
        self.assertEqual(payload["query"], "lung cancer")
        self.assertEqual(payload["maxResults"], 1000)

        payload = fetch_biostudies.build_input(query="cancer", max_results=0)
        self.assertEqual(payload["maxResults"], 1)

        payload = fetch_biostudies.build_input(query="cancer", max_results="not-a-number")
        self.assertEqual(payload["maxResults"], 10)

    def test_build_input_validates_query(self) -> None:
        with self.assertRaises(ValueError):
            fetch_biostudies.build_input(query="")
        with self.assertRaises(ValueError):
            fetch_biostudies.build_input(query="   ")

    def test_estimate_cap_and_run_url(self) -> None:
        payload = fetch_biostudies.build_input(max_results=10)
        self.assertAlmostEqual(fetch_biostudies.estimate_cap(payload), 0.02505, places=6)
        one = fetch_biostudies.build_input(max_results=3)
        self.assertAlmostEqual(fetch_biostudies.estimate_cap(one, memory_mb=512), 0.00755, places=6)
        self.assertAlmostEqual(fetch_biostudies.estimate_cap(one, memory_mb=2048), 0.0076, places=6)
        url = fetch_biostudies.build_run_url(max_charge_usd=0.00755, memory_mb=512)
        self.assertIn("/acts/benthepythondev~ebi-biostudies-scraper/run-sync-get-dataset-items?", url)
        self.assertIn("maxTotalChargeUsd=0.00755", url)
        self.assertIn("memory=512", url)

    def test_normalize_rows_adds_derived_fields_and_summary(self) -> None:
        rows = fetch_biostudies.normalize_rows(RAW_SAMPLE_ROWS)
        self.assertEqual(rows, SAMPLE_OUTPUT)
        first = rows[0]
        self.assertEqual(first["study_url"], "https://www.ebi.ac.uk/biostudies/studies/S-EPMC10139049")
        self.assertEqual(first["release_year"], 2023)
        self.assertFalse(first["has_files"])
        self.assertTrue(first["has_links"])
        self.assertEqual(first["content_chars"], len(first["content"]))
        self.assertEqual(first["records_returned"], 3)
        self.assertEqual(first["total_views"], 246)
        self.assertEqual(first["oldest_release_year"], 2018)
        self.assertEqual(first["newest_release_year"], 2025)
        self.assertTrue(rows[1]["has_files"])
        self.assertFalse(rows[2]["has_files"])

    def test_derived_fields_handle_missing_values(self) -> None:
        rows = fetch_biostudies.normalize_rows([{
            "accession": None, "views": None, "release_date": None,
            "files": None, "links": "2", "content": None,
        }])
        self.assertIsNone(rows[0]["study_url"])
        self.assertIsNone(rows[0]["release_year"])
        self.assertFalse(rows[0]["has_files"])
        self.assertTrue(rows[0]["has_links"])
        self.assertIsNone(rows[0]["content_chars"])
        self.assertEqual(rows[0]["records_returned"], 1)
        self.assertIsNone(rows[0]["total_views"])
        self.assertIsNone(rows[0]["oldest_release_year"])
        self.assertIsNone(rows[0]["newest_release_year"])
        self.assertEqual(fetch_biostudies.normalize_rows([]), [])
        self.assertEqual(fetch_biostudies.normalize_rows(None), [])

        rows = fetch_biostudies.normalize_rows([{"release_date": "not a date", "views": "42"}])
        self.assertIsNone(rows[0]["release_year"])
        self.assertEqual(rows[0]["total_views"], 42)

    def test_csv_output_keeps_all_columns_and_lowercase_booleans(self) -> None:
        rows = fetch_biostudies.normalize_rows(RAW_SAMPLE_ROWS)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "studies.csv"
            fetch_biostudies.write_csv(rows, str(path))
            with path.open(encoding="utf-8") as handle:
                reader = csv.DictReader(handle)
                self.assertEqual(reader.fieldnames, fetch_biostudies.CSV_COLUMNS)
                out = list(reader)
        self.assertEqual(len(out), 3)
        self.assertEqual(out[0]["accession"], "S-EPMC10139049")
        self.assertEqual(out[0]["study_url"], "https://www.ebi.ac.uk/biostudies/studies/S-EPMC10139049")
        self.assertEqual(out[0]["has_files"], "false")
        self.assertEqual(out[1]["has_files"], "true")
        self.assertEqual(out[0]["total_views"], "246")
        self.assertEqual(out[0]["records_returned"], "3")

    def test_python_cli_dry_run(self) -> None:
        result = subprocess.run(
            [sys.executable, "python/fetch_biostudies.py", "--query", "cancer", "--max-results", "3", "--dry-run"],
            cwd=ROOT, text=True, capture_output=True, check=True,
        )
        payload = json.loads(result.stdout)
        self.assertEqual(payload["input"], {"query": "cancer", "maxResults": 3})
        self.assertAlmostEqual(payload["max_total_charge_usd"], 0.00755, places=6)
        self.assertAlmostEqual(payload["estimated_max_charge_usd"], 0.00755, places=6)
        self.assertIn("memory=512", payload["url"])
        self.assertIn("maxTotalChargeUsd=0.00755", payload["url"])

    def test_node_cli_dry_run(self) -> None:
        result = subprocess.run(
            ["node", "node/fetch_biostudies.mjs", "--query", "cancer", "--max-results", "3", "--dry-run"],
            cwd=ROOT, text=True, capture_output=True, check=True,
        )
        payload = json.loads(result.stdout)
        self.assertEqual(payload["input"], {"query": "cancer", "maxResults": 3})
        self.assertAlmostEqual(payload["max_total_charge_usd"], 0.00755, places=6)
        self.assertAlmostEqual(payload["estimated_max_charge_usd"], 0.00755, places=6)
        self.assertIn("memory=512", payload["url"])

    def test_python_and_node_dry_run_agree(self) -> None:
        py = subprocess.run(
            [sys.executable, "python/fetch_biostudies.py", "--query", "lung cancer", "--max-results", "5", "--memory", "1024", "--dry-run"],
            cwd=ROOT, text=True, capture_output=True, check=True,
        )
        node = subprocess.run(
            ["node", "node/fetch_biostudies.mjs", "--query", "lung cancer", "--max-results", "5", "--memory", "1024", "--dry-run"],
            cwd=ROOT, text=True, capture_output=True, check=True,
        )
        self.assertEqual(json.loads(py.stdout), json.loads(node.stdout))

    def test_cli_error_exits(self) -> None:
        env = {k: v for k, v in os.environ.items() if k != "APIFY_TOKEN"}
        py = subprocess.run(
            [sys.executable, "python/fetch_biostudies.py", "--query", "   ", "--dry-run"],
            cwd=ROOT, text=True, capture_output=True, env=env,
        )
        self.assertEqual(py.returncode, 2)
        self.assertIn("Input error", py.stderr)

        py = subprocess.run(
            [sys.executable, "python/fetch_biostudies.py", "--memory", "256", "--dry-run"],
            cwd=ROOT, text=True, capture_output=True, env=env,
        )
        self.assertEqual(py.returncode, 2)

        py = subprocess.run(
            [sys.executable, "python/fetch_biostudies.py", "--query", "cancer", "--max-results", "1"],
            cwd=ROOT, text=True, capture_output=True, env=env,
        )
        self.assertEqual(py.returncode, 2)
        self.assertIn("Missing APIFY_TOKEN", py.stderr)

        node = subprocess.run(
            ["node", "node/fetch_biostudies.mjs", "--query", "   ", "--dry-run"],
            cwd=ROOT, text=True, capture_output=True, env=env,
        )
        self.assertEqual(node.returncode, 2)
        self.assertIn("Input error", node.stderr)

        node = subprocess.run(
            ["node", "node/fetch_biostudies.mjs", "--memory", "256", "--dry-run"],
            cwd=ROOT, text=True, capture_output=True, env=env,
        )
        self.assertEqual(node.returncode, 2)

        node = subprocess.run(
            ["node", "node/fetch_biostudies.mjs", "--query", "cancer", "--max-results", "1"],
            cwd=ROOT, text=True, capture_output=True, env=env,
        )
        self.assertEqual(node.returncode, 2)
        self.assertIn("Missing APIFY_TOKEN", node.stderr)

    def test_actor_snapshot_contract(self) -> None:
        snapshot = json.loads((ROOT / "schema" / "actor-snapshot.json").read_text(encoding="utf-8"))
        self.assertEqual(snapshot["actor"]["id"], "quUeqtage28y2UAgx")
        self.assertEqual(snapshot["actor"]["fullName"], "benthepythondev/ebi-biostudies-scraper")
        self.assertEqual(snapshot["actor"]["title"], "EBI Biostudies Scraper")
        self.assertEqual(snapshot["pricing"]["apify-actor-start"]["FREE"], 0.00005)
        self.assertEqual(snapshot["pricing"]["apify-default-dataset-item"]["FREE"], 0.0025)
        self.assertEqual(snapshot["sampleRun"]["runId"], "HQAfCB2nQODhacs15")
        self.assertEqual(snapshot["sampleRun"]["rowCount"], 3)
        self.assertEqual(snapshot["sampleRun"]["input"], SAMPLE_INPUT)
        self.assertEqual(
            fetch_biostudies.build_input(query=SAMPLE_INPUT["query"], max_results=SAMPLE_INPUT["maxResults"]),
            SAMPLE_INPUT,
        )

        input_schema = json.loads((ROOT / "schema" / "input-schema.json").read_text(encoding="utf-8"))
        self.assertEqual(set(input_schema["properties"]), {"query", "maxResults"})
        self.assertEqual(input_schema["properties"]["maxResults"]["minimum"], 1)
        self.assertEqual(input_schema["properties"]["maxResults"]["maximum"], 1000)
        dataset_schema = json.loads((ROOT / "schema" / "dataset-schema.json").read_text(encoding="utf-8"))
        schema_fields = set(dataset_schema["views"]["overview"]["transformation"]["fields"])
        for field in dataset_schema["views"]["overview"]["transformation"]["fields"]:
            self.assertIn(field, fetch_biostudies.CSV_COLUMNS)
        self.assertTrue(schema_fields.issubset(set(fetch_biostudies.CSV_COLUMNS)))

    def test_sample_output_contract(self) -> None:
        self.assertEqual(len(SAMPLE_OUTPUT), 3)
        for row in SAMPLE_OUTPUT:
            self.assertEqual(row["source"], "EMBL-EBI BioStudies")
            self.assertTrue(row["accession"])
            self.assertIsInstance(row["ispublic"], bool)
            self.assertTrue(row["study_url"].startswith("https://www.ebi.ac.uk/biostudies/studies/"))
            self.assertIsNotNone(row["release_year"])
            self.assertEqual(row["records_returned"], 3)
            self.assertEqual(row["total_views"], 246)
            self.assertEqual(row["oldest_release_year"], 2018)
            self.assertEqual(row["newest_release_year"], 2025)

    def test_bundle_links_and_prose_hygiene(self) -> None:
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("https://apify.com/benthepythondev/ebi-biostudies-scraper", readme)
        self.assertIn("python/fetch_biostudies.py", readme)
        self.assertIn("node/fetch_biostudies.mjs", readme)
        self.assertIn("total_views", readme)
        skill = (ROOT / "skills" / "ebi-biostudies-scraper-starter" / "SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(skill.startswith("---\nname: ebi-biostudies-scraper-starter\n"))
        for path in ROOT.rglob("*"):
            if not path.is_file() or ".git" in path.parts or "__pycache__" in path.parts or path.suffix == ".pyc":
                continue
            rel = path.relative_to(ROOT).as_posix()
            if rel == "tests/test_starter.py":
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            lowered = text.lower()
            for bad in PROHIBITED:
                self.assertNotIn(bad, lowered, f"prohibited link {bad} in {rel}")
            if "schema" not in path.parts:
                self.assertNotIn("\u2014", text, f"em dash in {rel}")
                self.assertNotIn("\u2013", text, f"en dash in {rel}")


if __name__ == "__main__":
    unittest.main()
