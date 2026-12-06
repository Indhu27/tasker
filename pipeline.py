"""TinyFish integrations and deterministic evidence checks for Reality Check."""

from __future__ import annotations

import json
import os
import re
import time
from datetime import date, datetime
from typing import Any, Callable
from urllib.parse import urlparse

import httpx
from langfuse import observe


TINYFISH_AGENT = "https://agent.tinyfish.ai"
TINYFISH_FETCH = "https://api.fetch.tinyfish.ai/"
Progress = Callable[[str], None]


def _is_http_url(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    parsed = urlparse(value)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def _headers() -> dict[str, str]:
    key = os.getenv("TINYFISH_API_KEY", "").strip()
    if not key:
        raise RuntimeError("TINYFISH_API_KEY is missing from .env")
    return {"X-API-Key": key, "Content-Type": "application/json"}


def _row_data(row: dict[str, Any]) -> dict[str, Any]:
    data = row.get("data", row)
    return data if isinstance(data, dict) else {}


@observe(name="tinyset_build_repeat_ledger")
def build_repeat_ledger(claim: str, target_rows: int, progress: Progress) -> dict[str, Any]:
    """Build a TinySet dataset with one row per page repeating the claim."""
    spec = {
        "name": "Reality Check repeat ledger",
        "description": f"One distinct public web page that repeats or reports this claim, one row per page: {claim}",
        "columns": [
            {"name": "page_url", "label": "Page URL", "type": "url", "is_primary_key": True,
             "retrieval_hint": "The canonical URL of the specific public page containing the wording."},
            {"name": "publisher", "label": "Publisher", "type": "string", "is_primary_key": False,
             "retrieval_hint": "The publisher or organization responsible for this page."},
            {"name": "published_date", "label": "Publication date", "type": "date", "is_primary_key": False,
             "retrieval_hint": "The page publication date, not the date of the event described."},
            {"name": "exact_wording", "label": "Exact wording", "type": "string", "is_primary_key": False,
             "retrieval_hint": f"Copy the exact sentence on this page that repeats or reports: {claim}. Do not paraphrase."},
        ],
    }
    with httpx.Client(timeout=httpx.Timeout(45, read=90)) as client:
        response = client.post(f"{TINYFISH_AGENT}/v1/datasets", headers=_headers(), json={"spec": spec, "target_rows": target_rows})
        response.raise_for_status()
        dataset = response.json()
        dataset_id = dataset.get("id")
        run_id = (dataset.get("run") or {}).get("id")
        if not dataset_id:
            raise RuntimeError(f"TinySet did not return a dataset ID: {dataset}")
        progress(f"TinySet started ledger {dataset_id}; waiting for up to {target_rows} page rows…")

        deadline = time.monotonic() + 20 * 60
        last_status = None
        while dataset.get("status") not in {"ready", "failed", "cancelled"}:
            if time.monotonic() >= deadline:
                return {"dataset_id": dataset_id, "status": dataset.get("status", "running"), "rows": [], "error": "TinySet is still running; resume or inspect this dataset ID in the TinyFish dashboard."}
            time.sleep(5)
            response = client.get(f"{TINYFISH_AGENT}/v1/datasets/{dataset_id}", headers=_headers())
            response.raise_for_status()
            dataset = response.json()
            status = dataset.get("status", "unknown")
            if status != last_status:
                progress(f"TinySet ledger status: {status} ({dataset.get('row_count', 0)} rows so far)")
                last_status = status

        if dataset.get("status") != "ready":
            return {"dataset_id": dataset_id, "status": dataset.get("status"), "rows": [], "error": (dataset.get("run") or {}).get("error", "TinySet did not complete.")}

        rows: list[dict[str, Any]] = []
        cursor = None
        while True:
            params = {"limit": 200}
            if cursor:
                params["after"] = cursor
            response = client.get(f"{TINYFISH_AGENT}/v1/datasets/{dataset_id}/rows", headers=_headers(), params=params)
            response.raise_for_status()
            page = response.json()
            rows.extend(_row_data(row) for row in page.get("rows", []))
            cursor = page.get("next_cursor")
            if not cursor or len(rows) >= target_rows:
                break
        return {"dataset_id": dataset_id, "status": "ready", "rows": rows[:target_rows], "error": None, "run_id": run_id}


@observe(name="tinyresearch_citation_trace")
def trace_to_source(claim: str, statements: list[str], ledger: list[dict[str, Any]], progress: Progress) -> dict[str, Any]:
    """Run TinyResearch Deep and return the cited report and source URLs."""
    ledger_brief = "\n".join(
        f"- {row.get('publisher') or 'Unknown publisher'} | {row.get('published_date') or 'date unknown'} | {row.get('page_url') or ''} | wording: {row.get('exact_wording') or 'not captured'}"
        for row in ledger
    ) or "No TinySet rows were collected."
    query = (
        "Trace each factual statement in this claim through pages that repeated it toward the earliest, most primary original source. "
        "Compare exact wording and dates, and return a cited brief. Do not infer an original source from search rank. "
        f"\nClaim: {claim}\nCheckable statements: {json.dumps(statements, ensure_ascii=False)}\n"
        f"TinySet repeated-page ledger (leads to inspect):\n{ledger_brief}"
    )
    progress("TinyResearch Deep is tracing citation paths and writing a cited brief…")
    report_parts: list[str] = []
    citations: list[str] = []
    events: list[str] = []
    with httpx.stream(
        "POST",
        f"{TINYFISH_AGENT}/v1/automation/run-research",
        headers=_headers(),
        json={"query": query, "mode": "deep", "stream": True},
        timeout=httpx.Timeout(900, connect=30, read=900),
    ) as response:
        response.raise_for_status()
        for line in response.iter_lines():
            if not line or not line.startswith("data:"):
                continue
            payload = line[5:].strip()
            try:
                event = json.loads(payload)
            except json.JSONDecodeError:
                continue
            name = event.get("event", "")
            if name:
                events.append(name)
            if name in {"plan_updated", "source_fetched"}:
                progress(f"TinyResearch: {name.replace('_', ' ')}")
            if name in {"report_chunk", "text_delta"} and isinstance(event.get("text"), str):
                report_parts.append(event["text"])
            if name == "final_result":
                if isinstance(event.get("result"), str):
                    report_parts = [event["result"]]
                citations.extend(event.get("citations", []) if isinstance(event.get("citations"), list) else [])
            if name == "error":
                raise RuntimeError(event.get("message") or event.get("error") or "TinyResearch reported an error.")
    report = "\n".join(part for part in report_parts if part).strip()
    if not report:
        raise RuntimeError("TinyResearch ended without a cited report. Inspect the Langfuse/TinyFish run details.")
    urls = list(dict.fromkeys(url for url in citations if _is_http_url(url)))
    return {"report": report, "citations": urls, "events": events}


@observe(name="tinyfetch_verify_source_pages")
def fetch_source_pages(urls: list[str], progress: Progress) -> tuple[dict[str, dict[str, Any]], list[dict[str, Any]]]:
    unique = list(dict.fromkeys(url for url in urls if _is_http_url(url)))
    pages: dict[str, dict[str, Any]] = {}
    errors: list[dict[str, Any]] = []
    with httpx.Client(timeout=httpx.Timeout(180, connect=30)) as client:
        for offset in range(0, len(unique), 10):
            chunk = unique[offset:offset + 10]
            progress(f"TinyFetch checking live links and quotes ({min(offset + len(chunk), len(unique))}/{len(unique)})…")
            response = client.post(TINYFISH_FETCH, headers=_headers(), json={"urls": chunk, "format": "markdown"})
            response.raise_for_status()
            result = response.json()
            for item in result.get("results", []):
                source_url = item.get("url") or item.get("final_url")
                if source_url:
                    pages[source_url] = item
                    if item.get("final_url"):
                        pages[item["final_url"]] = item
            errors.extend(result.get("errors", []))
    return pages, errors


def parse_date(value: Any) -> date | None:
    if not isinstance(value, str) or not value.strip():
        return None
    raw = value.strip()
    try:
        return datetime.fromisoformat(raw.replace("Z", "+00:00")).date()
    except ValueError:
        pass
    for fmt in ("%Y-%m-%d", "%B %d, %Y", "%b %d, %Y", "%d %B %Y", "%d %b %Y", "%Y/%m/%d", "%m/%d/%Y"):
        try:
            return datetime.strptime(raw, fmt).date()
        except ValueError:
            continue
    if re.fullmatch(r"\d{4}", raw):
        return date(int(raw), 1, 1)
    return None


def _normalized_words(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def verify_ledger(ledger: list[dict[str, Any]], citations: list[str], pages: dict[str, dict[str, Any]], fetch_errors: list[dict[str, Any]]) -> dict[str, Any]:
    """Deterministically verify quote presence, fetch reachability, and date ordering."""
    checks: list[dict[str, Any]] = []
    date_rows: list[tuple[date, int]] = []
    ledger_urls = {row.get("page_url") for row in ledger}
    combined = list(ledger)
    for citation in citations:
        if citation not in ledger_urls:
            combined.append({"page_url": citation, "publisher": "TinyResearch citation", "published_date": None, "exact_wording": ""})

    for index, row in enumerate(combined):
        url = row.get("page_url") or ""
        safe_url = url if _is_http_url(url) else ""
        page = pages.get(safe_url)
        text = page.get("text") or page.get("markdown") or page.get("content") or "" if page else ""
        expected = row.get("exact_wording") or ""
        quote_found = bool(expected) and _normalized_words(expected) in _normalized_words(text)
        live = page is not None and bool(text)
        published = parse_date(row.get("published_date"))
        if published:
            date_rows.append((published, index))
        checks.append({
            "publisher": row.get("publisher") or "Unknown publisher",
            "date": row.get("published_date") or "Date missing",
            "url": safe_url or "Invalid or missing HTTP link",
            "quote": expected,
            "quote_found": quote_found if expected else None,
            "link_live": live,
            "fetch_error": None if live else next((error.get("error") or error.get("message") or "Page fetch failed." for error in fetch_errors if error.get("url") == url or error.get("input_url") == url), "Page fetch failed or returned no text."),
            "date_verified": published is not None,
            "excluded_from_verdict": not live or published is None or (bool(expected) and not quote_found),
        })

    ordered_dates = [item[0] for item in date_rows]
    order = all(ordered_dates[i] <= ordered_dates[i + 1] for i in range(len(ordered_dates) - 1))
    for _, index in date_rows:
        checks[index]["dates_in_order"] = order
        if not order:
            checks[index]["excluded_from_verdict"] = True
    for check in checks:
        check.setdefault("dates_in_order", None)
    return {"checks": checks, "date_order_ok": order if date_rows else None, "valid_count": sum(not row["excluded_from_verdict"] for row in checks)}
