"""Record a 50-second, non-billable Reality Check product walkthrough."""

from __future__ import annotations

import subprocess
import tempfile
import time
from pathlib import Path

import imageio_ffmpeg
from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parent
OUT = ROOT / "recordings" / "RealityCheck-Demo.mp4"
CHROME = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")
URL = "http://127.0.0.1:8501"
WIDTH, HEIGHT = 1440, 900
DURATION = 50


def main() -> None:
    if not CHROME.exists():
        raise FileNotFoundError(f"Chrome was not found at {CHROME}")
    OUT.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="reality-check-video-") as temp_dir:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True, executable_path=str(CHROME))
            context = browser.new_context(
                viewport={"width": WIDTH, "height": HEIGHT},
                device_scale_factor=1,
                record_video_dir=temp_dir,
                record_video_size={"width": WIDTH, "height": HEIGHT},
            )
            started = time.monotonic()
            page = context.new_page()
            page.goto(URL, wait_until="domcontentloaded", timeout=30_000)
            page.wait_for_function("document.querySelectorAll('.rc-step').length >= 6", timeout=60_000)
            page.wait_for_timeout(1200)
            trim_seconds = max(0, time.monotonic() - started - 0.25)

            page.evaluate("""() => {
              const css = document.createElement('style');
              css.id = 'demo-motion-style';
              css.textContent = `
                #demo-hud { position:fixed; z-index:2147483000; top:0; left:0; width:100%;
                  padding:12px 5.8% 0; box-sizing:border-box; background:linear-gradient(#11110fee,transparent);
                  font:600 12px/1.3 'Segoe UI',sans-serif; color:#e5ff72; pointer-events:none; }
                #demo-top { display:flex; justify-content:space-between; letter-spacing:.15em; text-transform:uppercase; }
                #demo-track { height:4px; margin-top:9px; background:#37372f; overflow:hidden; }
                #demo-progress { height:100%; width:0; background:#ff6b00; transition:width .7s ease; }
                #demo-caption { position:fixed; z-index:2147483001; left:50%; bottom:26px; transform:translateX(-50%);
                  width:min(1000px,88vw); box-sizing:border-box; padding:15px 22px; border-left:4px solid #ff6b00;
                  background:rgba(17,17,15,.96); box-shadow:0 8px 28px #0009; color:#f4f1e8;
                  font:500 17px/1.45 'Segoe UI',sans-serif; text-align:left; pointer-events:none; }
                #demo-caption b { color:#e5ff72; font-family:'Segoe UI',sans-serif; letter-spacing:.04em; }
                .rc-step.demo-focus { position:relative; z-index:2; border-color:#e5ff72 !important;
                  box-shadow:0 0 0 2px #e5ff7255,0 0 28px #e5ff7240; transform:translateY(-5px) scale(1.025);
                  transition:transform .45s ease,box-shadow .45s ease,border-color .45s ease; }
                .rc-step { transition:transform .45s ease,box-shadow .45s ease,border-color .45s ease; }
                @keyframes demoPulse { 0%,100%{opacity:1} 50%{opacity:.45} }
                #demo-live { color:#ff6b00; animation:demoPulse 1.3s ease-in-out infinite; }
              `;
              document.head.appendChild(css);
              const hud = document.createElement('div'); hud.id='demo-hud';
              hud.innerHTML='<div id="demo-top"><span>Reality Check · Source tracing</span><span><i id="demo-live">●</i> Guided demo</span></div><div id="demo-track"><div id="demo-progress"></div></div>';
              const caption = document.createElement('div'); caption.id='demo-caption';
              document.body.append(hud,caption);
            }""")

            cards = page.locator(".rc-step")
            caption = lambda title, explanation: page.evaluate(
                """([title, explanation]) => {
                  document.getElementById('demo-caption').innerHTML = '<b>'+title+'</b><br>'+explanation;
                }""",
                [title, explanation],
            )

            # Timed segments total exactly 50 seconds. Trim the initial app load.
            caption("REALITY CHECK", "Paste a claim. Follow its wording back through the pages that repeated it.")
            page.evaluate("window.scrollTo({top:0,behavior:'smooth'})")
            page.wait_for_timeout(5000)

            caption("START WITH A CLAIM", "This example text is only for the walkthrough. It is not submitted for research.")
            textarea = page.locator("textarea").first
            textarea.scroll_into_view_if_needed()
            textarea.fill("DEMO ONLY — replace this with a real, sourced claim before running a fact check.")
            page.wait_for_timeout(6000)

            titles = [
                ("01 · SPLIT", "Google ADK breaks a long claim into smaller statements that can be checked separately."),
                ("02 · LEDGER", "TinySet gathers repeated pages into a ledger with publisher, date, wording, and link."),
                ("03 · TRACE", "TinyResearch follows citations toward the earliest available primary source."),
                ("04 · VERIFY", "Python checks whether quotes appear, links load, and source dates are in order."),
                ("05 · VERDICT", "Gemini compares the evidence and labels wording that was rounded, changed, or misquoted."),
                ("06 · SHOW", "The timeline is designed to expose evidence and model or tool activity for review."),
            ]
            for index, (title, explanation) in enumerate(titles):
                card = cards.nth(index)
                card.scroll_into_view_if_needed()
                page.evaluate("""(index) => {
                  document.querySelectorAll('.rc-step').forEach((el,i)=>el.classList.toggle('demo-focus',i===index));
                  document.getElementById('demo-progress').style.width=((index+1)/6*100)+'%';
                }""", index)
                caption(title, explanation)
                page.wait_for_timeout(5500)

            page.evaluate("document.querySelectorAll('.rc-step').forEach(el=>el.classList.remove('demo-focus'))")
            page.evaluate("window.scrollTo({top:document.body.scrollHeight,behavior:'smooth'})")
            page.evaluate("document.getElementById('demo-progress').style.width='100%'")
            caption("BEFORE A LIVE RUN", "Review the displayed cost and configure Google, TinyFish, and Langfuse keys. This video runs no APIs and shows no research verdict.")
            page.wait_for_timeout(6000)

            video = page.video
            context.close()
            browser.close()
            webm_path = Path(video.path())

        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
        subprocess.run(
            [ffmpeg, "-y", "-ss", f"{trim_seconds:.2f}", "-i", str(webm_path), "-t", str(DURATION),
             "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "21", "-pix_fmt", "yuv420p",
             "-movflags", "+faststart", str(OUT)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    print(f"Recorded {OUT}")
    print(f"Duration: {DURATION}s | Resolution: {WIDTH}x{HEIGHT} | Size: {OUT.stat().st_size} bytes")


if __name__ == "__main__":
    main()
