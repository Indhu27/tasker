# Reality Check — Project Log

## Goal
Build the demo described in the reference slides: take a claim through splitting, source collection, tracing, verification, a qualified verdict, and an inspectable evidence trail.

## Work log

### 2026-12-06 — Workspace review and first prototype
- Inspected the workspace. It initially contained only the three JPEG reference slides and no project code or setup guide.
- Read the slides. They describe the six-stage Reality Check flow and TinyFish key setup.
- Created an initial self-contained browser prototype and this project log.

### 2026-12-06 — Node backend prototype
- Added a Node server that read `TINYFISH_API_KEY` from `.env` and called TinyFish Search and Fetch; connected the browser prototype to it.
- Looked up TinyFish's published REST examples. The implementation was not run against live keys.

### 2026-12-06 — Google ADK and Streamlit migration
- User requested a Google ADK agent and Streamlit frontend.
- Reviewed TinyFish's official Google ADK integration. It documents the `tinyfish-adk` package, `tinyfish_search` and `tinyfish_fetch` function tools, and `TINYFISH_API_KEY` plus `GOOGLE_API_KEY` configuration.
- Added `agent.py` with a Google ADK `Agent` using the TinyFish Search and Fetch tools. Its instructions request a checkable-claim breakdown, linked source trail with exact wording, comparison, verification gaps, and a careful verdict. It prohibits invented source details and requires tool failures to be disclosed.
- Added `app.py` with a Streamlit interface and ADK `Runner` using `run_async` and an in-memory session. The UI shows tool progress and renders the agent's final Markdown report.
- Added `requirements.txt`, expanded `.env.example` for both API keys and the optional model setting, updated `.gitignore`, and wrote Windows PowerShell setup instructions in `README.md`.
- Removed the earlier `index.html` and `server.mjs`; the Streamlit app is now the only app entry point.
- No dependencies have been installed and the app has not been run or tested. Live research still needs valid Google and TinyFish keys in `.env`.
- Final file review confirmed the Python app/agent, dependency file, environment template, README, and log are present; no remaining code references to the removed Node/HTML entry points were found.

### 2026-12-06 — Implemented the six steps from the problem statement
- User clarified that `WhatsApp Image 2026-12-06 at 11.28.32.jpeg` is the pipeline specification and the paired dark slide is the problem statement. Re-read the requested steps and updated the implementation to follow them in order.
- Checked current TinyFish docs: TinySet supports an explicit dataset spec and asynchronous create/status/rows endpoints; TinyResearch exposes the cited research endpoint and SSE events; TinyFetch can retrieve the collected URLs. Checked Langfuse's official Google ADK OpenTelemetry instrumentation instructions.
- Reworked `agent.py`: separate Gemini/ADK agents now split a claim into structured checkable statements and assign the final verdict from source data plus Python checks.
- Added `pipeline.py`: TinySet creates one row per page with URL, publisher, publication date, and exact wording; TinyResearch Deep traces citations and returns its report; TinyFetch retrieves ledger/citation pages; deterministic Python checks quote presence (whitespace-normalized), page fetch success, and chronology. Missing dates, failed fetches, quote mismatches, and out-of-order rows are flagged/excluded from verdict evidence.
- Reworked `app.py` into the six-stage Streamlit timeline. It shows split statements, the TinySet ledger, cited brief, verification flags, Gemini verdict, and Langfuse dashboard link. ADK calls are instrumented with OpenInference/Langfuse; TinyFish stages have Langfuse spans.
- Added required Langfuse credentials to `.env.example`; updated `requirements.txt` for Google ADK 2.x, Langfuse, ADK OpenInference instrumentation, HTTPX, Pydantic, Streamlit, and dotenv. Updated README with Python 3.11 setup, the six-stage pipeline, data handling, and cost notes.
- Added an explicit in-app cost estimate and confirmation before the TinyFish run: TinySet maximum rows are limited to 20 and TinyResearch mode is fixed to Deep. Current estimates shown are $0.10 per TinySet row plus $2 per completed TinyResearch Deep run; Gemini/Langfuse charges may be separate.
- Reviewed file names and references after the changes. No dependencies were installed, no keys were read, and no live TinyFish/Langfuse calls or app tests were run.
- Follow-up review changed the verdict response to a structured Pydantic schema so the timeline can display explicit verdict and change-flag badges. The UI filters supporting verdict URLs to Python-verified ledger pages and caps the claim at 1,800 characters to fit TinySet retrieval hints.
- Final review confirmed the legacy Node/HTML files are absent, the new pipeline modules are present, and only current entry points are used. No Python syntax/runtime checks were executed.
- Final reference scan confirmed the current requirements and environment template include Google ADK, TinyFish API credentials, and Langfuse; the old `tinyfish-adk` path remains only in the earlier history above. No packages or API calls were run.

### 2026-12-06 — User requested app launch
- Checked `.env` without printing any values: Google and TinyFish entries are present; Langfuse public and secret entries are still example placeholders.
- Found Python 3.10.11 installed and no existing `.venv`. Created `.venv` and attempted dependency installation; the first attempt was blocked by the sandbox's network policy, then the user-approved elevated pip install completed successfully (Google ADK 2.11.0, Streamlit 1.65.0, Langfuse 4.15.6 and required packages resolved for Python 3.10).
- Corrected `app.py` so empty or example placeholder credentials are not treated as valid and cannot enable a paid research run. This lets Streamlit launch into setup-needed state while Langfuse keys are pending.
- First launch exited at Streamlit's interactive email prompt. Restarted with headless mode and usage statistics disabled.
- Started the app at `http://127.0.0.1:8501` and confirmed Streamlit's local `/_stcore/health` endpoint returned `ok`.
- No key values were displayed or written to the log. No external Gemini, TinyFish, or Langfuse run was started because the Langfuse entries are placeholders.

### 2026-12-06 — Committed and pushed to GitHub
- User requested publishing the project to `https://github.com/Indhu27/tasker` and supplied a GitHub token in chat. Did not copy or use that token; used the already-configured GitHub CLI/Git credential helper instead. Recommended revoking the pasted token because it should be treated as exposed.
- Confirmed the destination is public and empty. The workspace was not previously a Git repository, so initialized a new `main` branch and added the requested GitHub remote.
- Staged the app, docs, requirements, log, and three source slides. Verified `.env` is ignored and not staged, `.venv` is ignored, and no GitHub-token pattern appears in staged text.
- Created commit `15543c1` (`Build Reality Check six-step research pipeline`) and pushed `main` to `origin/main` successfully.
- Initial Git metadata writes were blocked by workspace permissions and Git's safe-directory check; completed them with the approved elevated Git operation using a per-command safe-directory setting.

### 2026-12-06 — Recorded platform walkthrough
- Confirmed the local Streamlit server was healthy, Chrome was installed, and no screen-recording dependencies were available.
- Installed Playwright and imageio-ffmpeg into `.venv`; downloaded Playwright's 1.6 MB ffmpeg helper after browser video recording reported it missing.
- Added `record_demo.py`, optional `requirements-video.txt`, and README instructions. Added `recordings/` to `.gitignore` so the generated video is not committed accidentally.
- Recorded the actual Streamlit UI at 1440×900 and exported `recordings/RealityCheck-Demo.mp4` in H.264, 17.28 seconds. Reviewed a captured frame to confirm the six-step UI, cost notice, and setup state are visible.
- The recording types a non-factual sample string into the input only; it does not submit the form, start Gemini/TinyFish/Langfuse calls, expose `.env`, or incur research charges.

### 2026-12-06 — Actual claim test requested
- Rechecked `.env` without printing values: Google and TinyFish keys are configured, but Langfuse public/secret keys remain placeholders; Streamlit is not currently running.
- No claim was submitted and no external API calls or charges were initiated. Asked the user to fill Langfuse credentials locally, choose/provide a factual claim, and authorize one full-mode run (estimated up to $3 TinyFish plus possible Gemini charges) before testing.

### 2026-12-06 — Produced 50-second annotated walkthrough
- Reworked `record_demo.py` to capture a timed 50-second walkthrough of the running Streamlit app at 1440x900.
- Added a persistent progress HUD, animated active-stage card and progress bar, smooth page scrolling, and readable captions that explain all six pipeline stages.
- Used an explicitly labeled demo-only claim and did not submit the form or call Google, TinyFish, or Langfuse APIs. The closing caption explains setup and that no live verdict is shown.
- Exported `recordings/RealityCheck-Demo.mp4` as H.264. Inspected a mid-video frame and confirmed the Trace card highlight, explanatory caption, interface, and demo state are visible. The encoded duration is 49.96 seconds.
- Updated README recording instructions to describe the new walkthrough. No credentials were printed or changed.

### 2026-12-06 — Added offline unit tests
- Added `tests/test_pipeline.py` with 13 standard-library `unittest` cases for date parsing, HTTP URL validation, quote verification, fetch failures, missing dates, citation handling, and chronological ordering; also covered claim/verdict schema validation and invalid verdict rejection.
- Ran `.\\.venv\\Scripts\\python.exe -m unittest discover -s tests -v` from the workspace; all 13 tests passed in 0.056 seconds.
- No API calls, network research, or video recording were performed for this test task.
- Added the test command and coverage summary to README.

### 2026-12-06 — Recorded extended walkthrough
- Extended `record_demo.py` to an 85-second guided walkthrough, with longer stage explanations and visible transitions through the six pipeline cards.
- Recorded the local Streamlit UI at 1440x900 with animated active-card emphasis, a moving progress bar, scrolling, and explanatory captions.
- Verified the MP4 is H.264 and 84.96 seconds; inspected a frame showing the animated Trace highlight and matching caption.
- No claim was submitted and no Google, TinyFish, or Langfuse calls were made. Updated README's duration description.

### 2026-12-06 — Updated Gemini model/API after live-run error
- Diagnosed the reported 404: the local `.env` selected `gemini-2.5-flash`, which Google now marks unavailable to this project and recommends replacing with `gemini-3.5-flash-lite`.
- Updated the local `GOOGLE_MODEL`, the code default, and the Streamlit model display to `gemini-3.5-flash-lite`.
- Configured both ADK agents to use the ADK `Gemini` adapter with `use_interactions_api=True`; installed Google ADK 2.11 supports this option. Updated README setup guidance.
- Did not retry the claim pipeline, so no Gemini/TinyFish research calls or additional charges were started. Restart Streamlit before retrying so it reloads `.env` and the changed agents.

### 2026-12-06 — Made claim splitting tolerant of Markdown output
- The user's next run reached Gemini but failed when the Split agent returned a Markdown bullet instead of JSON, causing `ClaimBreakdown` JSON validation to stop the pipeline before TinySet.
- Added `parse_claim_breakdown`: it accepts valid JSON (including fenced JSON) or a Markdown bullet/numbered list, and reports a clear error for unstructured output. Updated `run_split` to use it.
- Added regression cases for bullet output, fenced JSON, and unstructured output. All 16 offline unit tests pass.
- No live model or TinyFish calls were made for this fix. Restart Streamlit and retry the claim; later TinyFish steps may incur the cost shown in the app.

## Next steps
1. Create `.env` from `.env.example` and fill in Google, TinyFish, and Langfuse credentials.
2. Install with the PowerShell commands in `README.md` and start Streamlit.
3. Run a claim, review the agent's linked sources and output, then refine the workflow based on what the APIs return.

## Current limitations
- The agent's source tracing and verdict are model-generated and can be incomplete or mistaken; review the linked pages.
- A search that finds no original source does not establish that a claim is false.
- Keep `.env` private and never put either API key in frontend code or commit the file.
