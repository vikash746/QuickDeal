"""Capture genuine Salesforce UI screenshots for the QuickDeal A1-A12 evidence pack.

YOU sign in yourself in the Edge window this script opens. The script never reads,
asks for or stores passwords or tokens. It only navigates and takes screenshots.
It never clicks Save: the guided steps that show validation errors use blocked saves
on NEW (unsaved) records and are then cancelled.

Usage (from the project root, in the VS Code terminal):
    python -m pip install playwright pypdf          # once
    python scripts/capture_ui_screenshots.py         # auto + guided shots
    python scripts/capture_ui_screenshots.py --auto-only
    python scripts/capture_ui_screenshots.py --only A4_06,A4_07
    python scripts/capture_ui_screenshots.py --cleanup   # delete the browser profile

Then rebuild the PDFs:
    python scripts/build_submission_pdfs.py

Each capture is appended to evidence/capture_log.csv. A shot only counts as captured
when its PNG file exists (the PDF builder checks the file itself).
"""
from __future__ import annotations

import argparse
import csv
import os
import shutil
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from evidence_catalog import SHOTS  # noqa: E402

EVIDENCE = ROOT / "evidence"
LOG = EVIDENCE / "capture_log.csv"
PROFILE = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "QuickDeal_capture_profile"
LOGIN_URL = "https://login.salesforce.com/"


def wait_for_login(page) -> str:
    print("\n>>> Sign in to the QuickDeal org in the Edge window (MFA if asked).")
    print(">>> Waiting up to 10 minutes for Lightning to load...")
    deadline = time.time() + 600
    while time.time() < deadline:
        url = page.url
        if ".lightning.force.com/lightning/" in url:
            base = url.split("/lightning/")[0]
            print(f">>> Signed in. Lightning base: {base}")
            return base
        time.sleep(2)
    raise SystemExit("Timed out waiting for sign-in.")


def settle(page, seconds: float):
    try:
        page.wait_for_load_state("networkidle", timeout=45000)
    except Exception:
        pass
    time.sleep(seconds)


def log(row: dict):
    new = not LOG.exists()
    with LOG.open("a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["timestamp", "id", "file", "mode", "result"])
        if new:
            w.writeheader()
        w.writerow(row)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--auto-only", action="store_true")
    ap.add_argument("--guided-only", action="store_true")
    ap.add_argument("--only", default="")
    ap.add_argument("--skip-existing", action="store_true")
    ap.add_argument("--cleanup", action="store_true")
    a = ap.parse_args()

    if a.cleanup:
        shutil.rmtree(PROFILE, ignore_errors=True)
        print(f"Deleted browser profile {PROFILE}")
        return

    from playwright.sync_api import sync_playwright

    only = {s.strip() for s in a.only.split(",") if s.strip()}
    shots = [s for s in SHOTS if (not only or s["id"] in only)]
    if a.auto_only:
        shots = [s for s in shots if s["mode"] == "auto"]
    if a.guided_only:
        shots = [s for s in shots if s["mode"] == "guided"]
    if a.skip_existing:
        shots = [s for s in shots if not (EVIDENCE / s["section"] / s["file"]).exists()]
    # auto shots first, guided after, so the unattended part finishes quickly
    shots.sort(key=lambda s: s["mode"] != "auto")

    with sync_playwright() as pw:
        ctx = pw.chromium.launch_persistent_context(
            str(PROFILE), channel="msedge", headless=False,
            viewport={"width": 1600, "height": 950},
        )
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        page.goto(LOGIN_URL)
        base = wait_for_login(page)

        done = 0
        for s in shots:
            out = EVIDENCE / s["section"] / s["file"]
            out.parent.mkdir(parents=True, exist_ok=True)
            print(f"\n[{s['id']}] {s['caption']}")
            try:
                if s.get("path"):
                    page.goto(base + s["path"], timeout=120000)
                    settle(page, s.get("wait", 6))
                if s["mode"] == "guided":
                    print("    STEPS: " + s["steps"])
                    ans = input("    Press Enter to capture, 's' to skip: ").strip().lower()
                    if ans == "s":
                        log({"timestamp": datetime.now().isoformat(timespec="seconds"),
                             "id": s["id"], "file": str(out.relative_to(ROOT)),
                             "mode": s["mode"], "result": "skipped"})
                        continue
                    time.sleep(1)
                page.screenshot(path=str(out), full_page=False)
                ok = out.exists() and out.stat().st_size > 5000
                print(f"    saved {out.relative_to(ROOT)} ({out.stat().st_size} bytes)")
                done += ok
                log({"timestamp": datetime.now().isoformat(timespec="seconds"), "id": s["id"],
                     "file": str(out.relative_to(ROOT)), "mode": s["mode"],
                     "result": "captured" if ok else "suspect-small"})
            except Exception as e:  # keep going; report honestly
                print(f"    FAILED: {e}")
                log({"timestamp": datetime.now().isoformat(timespec="seconds"), "id": s["id"],
                     "file": str(out.relative_to(ROOT)), "mode": s["mode"], "result": f"failed: {e}"[:200]})
        ctx.close()
    print(f"\nCaptured {done} of {len(shots)} requested screenshots. Review each PNG before submitting.")
    print("Next: python scripts/build_submission_pdfs.py")


if __name__ == "__main__":
    main()
