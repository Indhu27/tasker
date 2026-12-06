"""Offline unit tests for Reality Check's deterministic verification logic."""

from __future__ import annotations

import unittest
from datetime import date

from agent import ClaimBreakdown, VerdictReport, parse_claim_breakdown
from pipeline import _is_http_url, parse_date, verify_ledger


class ParseDateTests(unittest.TestCase):
    def test_accepts_supported_date_formats(self) -> None:
        cases = {
            "2024-02-29": date(2024, 2, 29),
            "2024-02-29T15:30:00Z": date(2024, 2, 29),
            "February 29, 2024": date(2024, 2, 29),
            "Feb 29, 2024": date(2024, 2, 29),
            "29 February 2024": date(2024, 2, 29),
            "2024/02/29": date(2024, 2, 29),
            "02/29/2024": date(2024, 2, 29),
            "2024": date(2024, 1, 1),
        }
        for raw, expected in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(parse_date(raw), expected)

    def test_rejects_missing_or_invalid_dates(self) -> None:
        for raw in (None, "", "not a date", "2023-02-29", 2024):
            with self.subTest(raw=raw):
                self.assertIsNone(parse_date(raw))


class UrlTests(unittest.TestCase):
    def test_accepts_only_absolute_http_urls(self) -> None:
        self.assertTrue(_is_http_url("https://example.org/article"))
        self.assertTrue(_is_http_url("http://localhost:8000/page"))
        for value in ("", None, "example.org", "ftp://example.org/file", "https:///missing-host"):
            with self.subTest(value=value):
                self.assertFalse(_is_http_url(value))


class VerifyLedgerTests(unittest.TestCase):
    def test_verified_source_requires_live_text_date_and_matching_quote(self) -> None:
        ledger = [{
            "page_url": "https://example.org/report",
            "publisher": "Example News",
            "published_date": "2024-01-02",
            "exact_wording": "The study found 12 results.",
        }]
        pages = {ledger[0]["page_url"]: {"text": "Headline\nThe study found   12 results.\nMore text"}}

        result = verify_ledger(ledger, [], pages, [])

        self.assertTrue(result["date_order_ok"])
        self.assertEqual(result["valid_count"], 1)
        check = result["checks"][0]
        self.assertTrue(check["quote_found"])
        self.assertTrue(check["link_live"])
        self.assertFalse(check["excluded_from_verdict"])

    def test_missing_quote_is_excluded(self) -> None:
        url = "https://example.org/report"
        result = verify_ledger(
            [{"page_url": url, "published_date": "2024-01-02", "exact_wording": "Exact quote"}],
            [],
            {url: {"text": "A paraphrase, not the quoted wording."}},
            [],
        )
        check = result["checks"][0]
        self.assertFalse(check["quote_found"])
        self.assertTrue(check["excluded_from_verdict"])
        self.assertEqual(result["valid_count"], 0)

    def test_failed_fetch_and_missing_date_are_excluded(self) -> None:
        url = "https://example.org/missing"
        result = verify_ledger(
            [{"page_url": url, "published_date": None, "exact_wording": ""}],
            [],
            {},
            [{"url": url, "error": "404 Not Found"}],
        )
        check = result["checks"][0]
        self.assertFalse(check["link_live"])
        self.assertFalse(check["date_verified"])
        self.assertTrue(check["excluded_from_verdict"])
        self.assertEqual(check["fetch_error"], "404 Not Found")
        self.assertEqual(result["valid_count"], 0)

    def test_non_http_source_is_not_fetched_or_used(self) -> None:
        result = verify_ledger(
            [{"page_url": "javascript:alert(1)", "published_date": "2024-01-01", "exact_wording": ""}],
            [],
            {"javascript:alert(1)": {"text": "malicious"}},
            [],
        )
        check = result["checks"][0]
        self.assertEqual(check["url"], "Invalid or missing HTTP link")
        self.assertFalse(check["link_live"])
        self.assertTrue(check["excluded_from_verdict"])

    def test_out_of_order_dates_exclude_all_dated_rows(self) -> None:
        first, second = "https://example.org/first", "https://example.org/second"
        ledger = [
            {"page_url": first, "published_date": "2024-02-01", "exact_wording": ""},
            {"page_url": second, "published_date": "2024-01-01", "exact_wording": ""},
        ]
        pages = {first: {"text": "First article"}, second: {"text": "Second article"}}

        result = verify_ledger(ledger, [], pages, [])

        self.assertFalse(result["date_order_ok"])
        self.assertEqual(result["valid_count"], 0)
        self.assertTrue(all(check["dates_in_order"] is False for check in result["checks"]))
        self.assertTrue(all(check["excluded_from_verdict"] for check in result["checks"]))

    def test_research_citation_not_in_ledger_is_checked_but_lacks_date(self) -> None:
        citation = "https://example.org/original"
        result = verify_ledger([], [citation], {citation: {"text": "Primary source text"}}, [])

        self.assertEqual(len(result["checks"]), 1)
        self.assertTrue(result["checks"][0]["link_live"])
        self.assertFalse(result["checks"][0]["date_verified"])
        self.assertTrue(result["checks"][0]["excluded_from_verdict"])

    def test_no_dated_rows_has_unknown_date_order(self) -> None:
        self.assertIsNone(verify_ledger([], [], {}, [])['date_order_ok'])


class AgentSchemaTests(unittest.TestCase):
    def test_claim_breakdown_accepts_empty_claim_result(self) -> None:
        self.assertEqual(ClaimBreakdown.model_validate({"statements": []}).statements, [])

    def test_claim_breakdown_accepts_markdown_bullet_from_gemini(self) -> None:
        raw = "- On March 11, 2020, the WHO declared COVID-19 a pandemic."
        parsed = parse_claim_breakdown(raw)
        self.assertEqual(parsed.statements, ["On March 11, 2020, the WHO declared COVID-19 a pandemic."])

    def test_claim_breakdown_accepts_fenced_json(self) -> None:
        raw = '```json\n{"statements": ["First claim.", "Second claim."]}\n```'
        self.assertEqual(parse_claim_breakdown(raw).statements, ["First claim.", "Second claim."])

    def test_claim_breakdown_rejects_unstructured_response(self) -> None:
        with self.assertRaisesRegex(ValueError, "neither a ClaimBreakdown JSON object"):
            parse_claim_breakdown("I think the claim might be about history.")

    def test_verdict_schema_accepts_allowed_label_and_flags(self) -> None:
        report = VerdictReport.model_validate({
            "overall_finding": "Some evidence was found.",
            "findings": [{
                "statement": "A factual statement.",
                "verdict": "Changed",
                "change_flags": ["changed"],
                "rationale": "The wording differs.",
                "source_urls": ["https://example.org/source"],
            }],
            "verification_gaps": [],
        })
        self.assertEqual(report.findings[0].verdict, "Changed")
        self.assertEqual(report.findings[0].change_flags, ["changed"])

    def test_verdict_schema_rejects_unknown_label(self) -> None:
        with self.assertRaises(ValueError):
            VerdictReport.model_validate({
                "overall_finding": "Unknown.",
                "findings": [{
                    "statement": "A claim.",
                    "verdict": "Probably true",
                    "change_flags": [],
                    "rationale": "Not an allowed label.",
                    "source_urls": [],
                }],
                "verification_gaps": [],
            })


if __name__ == "__main__":
    unittest.main()
