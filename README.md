# Reality Check

Reality Check implements the six steps in the supplied problem statement: Gemini/Google ADK splits a claim, TinySet builds a repeated-page ledger, TinyResearch traces citations, plain Python verifies evidence, Gemini assigns a qualified verdict, and Streamlit displays a timeline. Langfuse records model and research-stage spans.

## Requirements

- Python 3.11 or newer.
- A Google AI Studio API key.
- A personal TinyFish API key with TinySet and TinyResearch access.
- A Langfuse project and its public/secret keys.

## Setup on Windows PowerShell

1. Create a virtual environment:
   ```powershell
   python -m venv .venv
   ```
2. Install dependencies:
   ```powershell
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```
3. Copy and edit the private environment file:
   ```powershell
   Copy-Item .env.example .env
   notepad .env
   ```
   Fill in `GOOGLE_API_KEY`, `TINYFISH_API_KEY`, `LANGFUSE_PUBLIC_KEY`, and `LANGFUSE_SECRET_KEY`. Set `LANGFUSE_BASE_URL` to your Langfuse region or self-hosted URL. The default Gemini model is `gemini-3.5-flash-lite` using the ADK Interactions API; `GOOGLE_MODEL` is optional. Do not commit or share `.env`.
4. Start the app:
   ```powershell
   .\.venv\Scripts\python.exe -m streamlit run app.py
   ```
5. Open the local URL Streamlit prints, usually `http://localhost:8501`.

Restart Streamlit after changing `.env`.

## Pipeline

1. **Split:** an ADK/Gemini agent creates independently checkable statements.
2. **Ledger:** TinySet searches repeated public pages and builds rows for page URL, publisher, publication date, and exact wording. The app requests no more than 20 rows.
3. **Trace:** TinyResearch Deep receives the claim, statements, and ledger and returns a cited report.
4. **Verify:** Python fetches ledger and report citation URLs through TinyFetch. It checks exact wording after whitespace normalization, fetch success, and ledger date order. Failed pages or mismatched quotes remain flagged and are excluded from verdict evidence.
5. **Verdict:** a second ADK/Gemini agent assigns `Matches`, `Rounded`, `Changed`, `Misquoted`, `No original source found`, or `Insufficient evidence` from the report and checks.
6. **Show:** Streamlit presents each stage, the ledger, cited report, verification flags, verdict, and Langfuse dashboard link.

## Cost and observability

The UI displays an estimated maximum and asks for confirmation before the billable TinyFish steps. TinySet is priced by returned row (currently $0.10/row); TinyResearch Deep is currently $2 per completed run. Gemini and Langfuse may have separate charges. Confirm your account's current pricing before running.

Langfuse receives ADK model/tool traces and spans for TinySet, TinyResearch, and TinyFetch. It may contain the claim, prompts, and retrieved evidence; use a project you control and check its retention/access settings.

## Offline tests

Run the standard-library unit tests from the project root:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

These cover deterministic date, URL, quote, fetch, and chronology checks; ADK schemas; and splitter parsing for JSON, fenced JSON, and Markdown bullet responses. No live services are called by this test suite.

## Record a non-billable UI walkthrough

With the app running locally, install the optional recording dependencies and Playwright's ffmpeg helper once:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-video.txt
.\.venv\Scripts\python.exe -m playwright install ffmpeg
.\.venv\Scripts\python.exe record_demo.py
```

This writes an 85-second, 1440×900 H.264 walkthrough to `recordings/RealityCheck-Demo.mp4`. It scrolls the local interface, animates focus and progress across all six stages, and includes on-screen captions explaining each step. The example claim is explicitly marked demo-only: the recording does not submit it, call paid research APIs, or show a live research verdict.

## Limitations

TinySet may return fewer rows than requested. A failed fetch, a quote that does not match, or a missing date is shown as a gap; it cannot support the verdict. A search that does not find an original source does not prove the claim false. Review the linked source pages before presenting a result.
