#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Auto-publisher for Stolen Innocence Files TV (UCGs3bvUsaNxdTy08IlfN6xA).
Reads the next 'pending' item from queue.json, connects to GPM Login (bt39@ichhieu.com),
switches Brand Account explicitly via /channel_switcher, uploads the 40M video via raw CDP
DOM.setFileInputFiles, fills Lead-only SEO metadata + custom thumbnail + 22 tags, waits for
Checks complete, publishes PUBLIC immediately, saves proof screenshot, and updates queue.json.
"""
import argparse
import asyncio
import datetime
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8")

from playwright.async_api import async_playwright
from core.gpm_client import GPMClient
from core.cdp_helper import get_safe_page
from core.video_uploader import upload_and_publish_video

DEFAULT_QUEUE = r"d:\True_Crime_Documentary_Full_Package\channels\Stolen_Innocence_Files_TV\queue.json"
PROOF_DIR = r"d:\True_Crime_Documentary_Full_Package\channels\Stolen_Innocence_Files_TV\proofs"
BUMPER_MP4 = r"d:\True_Crime_Documentary_Full_Package\channels\Cold_Case_Detective_TV\videos\next_case_bumper.mp4"
EPISODES_DIR = r"d:\True_Crime_Documentary_Full_Package\episodes"


def ensure_40m_video(item: dict) -> str:
    """Builds the 40M paired MP4 on demand via ffmpeg -c copy if not already on disk."""
    out_mp4 = item["video_path"]
    if os.path.isfile(out_mp4) and os.path.getsize(out_mp4) > 1_000_000_000:
        return out_mp4
    lead = item["lead_episode"]
    second = item["second_episode"]
    f1 = os.path.join(EPISODES_DIR, lead, "video_xuat", f"Forensic_Files_{lead}_Remotion_NVENC.mp4")
    f2 = os.path.join(EPISODES_DIR, second, "video_xuat", f"Forensic_Files_{second}_Remotion_NVENC.mp4")
    for p in (f1, BUMPER_MP4, f2):
        if not os.path.isfile(p):
            raise FileNotFoundError(f"Missing source for 40M concat: {p}")
    os.makedirs(os.path.dirname(out_mp4), exist_ok=True)
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as tf:
        for p in (f1, BUMPER_MP4, f2):
            tf.write(f"file '{p.replace(os.sep, '/')}'\n")
        list_path = tf.name
    try:
        print(f"[Concat] Building {os.path.basename(out_mp4)} on-demand ({lead} + {second})...", flush=True)
        cmd = ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", list_path, "-c", "copy", out_mp4]
        subprocess.run(cmd, check=True)
        print(f"[Concat] Built {os.path.getsize(out_mp4)/(1024*1024):.1f} MB -> {out_mp4}", flush=True)
    finally:
        if os.path.exists(list_path):
            os.unlink(list_path)
    return out_mp4


async def switch_to_brand_channel(context, channel_name: str, channel_id: str) -> None:
    page = await get_safe_page(context)
    await page.bring_to_front()
    for attempt in range(1, 4):
        print(f"[Switch] Attempt {attempt}: Binding Brand Account session: {channel_name} ({channel_id})...", flush=True)
        await page.goto("https://www.youtube.com/channel_switcher", wait_until="domcontentloaded", timeout=60000)
        await asyncio.sleep(4.0)
        items = page.locator("ytd-account-item-renderer")
        cnt = await items.count()
        clicked = False
        for i in range(cnt):
            txt = (await items.nth(i).inner_text()).strip()
            if channel_name.lower() in txt.lower():
                await items.nth(i).click()
                clicked = True
                try:
                    await page.wait_for_url(lambda u: "channel_switcher" not in u, timeout=20000)
                except Exception:
                    pass
                await asyncio.sleep(5.0)
                print(f"[Switch] Clicked Brand Account '{channel_name}' -> {page.url}", flush=True)
                break
        if not clicked:
            print(f"[Switch] Warning: '{channel_name}' not found on channel_switcher (count={cnt}).", flush=True)

        # Verify Studio actually loads the target channel before handing off to uploader
        await page.goto(f"https://studio.youtube.com/channel/{channel_id}", wait_until="domcontentloaded", timeout=60000)
        await asyncio.sleep(6.0)
        en = page.locator("#entity-name").first
        if await en.count() > 0:
            entity_txt = (await en.inner_text()).strip()
            if channel_name.lower() in entity_txt.lower():
                print(f"[Switch] Verified Studio active channel: {entity_txt!r}", flush=True)
                return
        print(f"[Switch] Studio did not confirm '{channel_name}' yet (url={page.url}); retrying...", flush=True)
    raise RuntimeError(f"Failed to bind Studio session to {channel_name} ({channel_id}) after 3 attempts.")


def wait_for_other_gpm_uploaders(max_wait_sec: int = 3600) -> None:
    """Wait politely if another uploader script is currently using GPM profile bt39@ichhieu.com."""
    my_pid = os.getpid()
    start = time.time()
    while time.time() - start < max_wait_sec:
        try:
            ps_cmd = (
                "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | "
                "Where-Object { $_.ProcessId -ne " + str(my_pid) + " -and ($_.CommandLine -match 'publish_next_|upload_next_') } | "
                "Select-Object -ExpandProperty ProcessId"
            )
            out = subprocess.check_output(["powershell", "-NoProfile", "-Command", ps_cmd], text=True, timeout=15).strip()
            if not out:
                return
            print(f"[Wait] Another GPM uploader is active (PIDs: {out.replace(chr(10), ', ')}). Waiting 20s to avoid Brand Account collision...", flush=True)
        except Exception:
            return
        time.sleep(20)
    print("[Wait] Max wait reached; proceeding anyway.", flush=True)


async def run_next(queue_path: str, dry_run: bool = False) -> int:
    with open(queue_path, "r", encoding="utf-8") as f:
        q = json.load(f)

    next_item = next((it for it in q["items"] if it.get("status") == "pending"), None)
    if not next_item:
        print("[Queue] All 5 videos for Stolen Innocence Files TV are already published!", flush=True)
        return 0

    print(f"[Queue] Next pending item: {next_item['id']} | Lead={next_item['lead_episode']}", flush=True)
    print(f"[Queue] Title ({len(next_item['title'])} chars): {next_item['title']}", flush=True)
    print(f"[Queue] Video: {next_item['video_path']}", flush=True)
    print(f"[Queue] Thumb: {next_item['thumbnail_path']}", flush=True)

    if not os.path.isfile(next_item["thumbnail_path"]):
        raise FileNotFoundError(f"Missing thumbnail: {next_item['thumbnail_path']}")

    if dry_run:
        has_vid = os.path.isfile(next_item["video_path"])
        print(f"[DryRun] Validation PASSED (40M on disk={has_vid}, on-demand concat enabled). Ready for live publish.", flush=True)
        return 0

    ensure_40m_video(next_item)
    wait_for_other_gpm_uploaders()

    gpm = GPMClient()
    prof = gpm.find_profile_by_name_or_email(q["gpm_profile_query"])
    if not prof:
        raise RuntimeError(f"GPM profile not found for query: {q['gpm_profile_query']}")

    ok, cdp_addr, info = gpm.start_profile(prof["id"])
    if not ok or not cdp_addr:
        raise RuntimeError(f"Failed to start GPM profile {prof['id']}: {info}")
    cdp_url = cdp_addr if cdp_addr.startswith("http") else f"http://{cdp_addr}"
    print(f"[GPM] Connected profile {prof['name']} ({prof['id']}) at {cdp_url}", flush=True)

    os.makedirs(PROOF_DIR, exist_ok=True)
    proof_png = os.path.join(PROOF_DIR, f"{next_item['id']}_published_proof.png")

    async with async_playwright() as p:
        browser = await p.chromium.connect_over_cdp(cdp_url)
        context = browser.contexts[0]
        await switch_to_brand_channel(context, q["channel_name"], q["channel_id"])

        res = await upload_and_publish_video(
            context=context,
            video_path=next_item["video_path"],
            title=next_item["title"],
            description=next_item["description"],
            thumbnail_path=next_item["thumbnail_path"],
            tags=next_item["tags"],
            visibility=q.get("visibility", "PUBLIC"),
            channel_id=q["channel_id"],
            screenshot_path=proof_png,
            max_wait_cycles=240,
        )

    next_item["status"] = "published"
    next_item["video_url"] = res.get("video_url", "")
    next_item["published_at"] = datetime.datetime.now().isoformat(timespec="seconds")
    next_item["proof_png"] = proof_png

    with open(queue_path, "w", encoding="utf-8") as f:
        json.dump(q, f, ensure_ascii=False, indent=2)

    # Free ~3.8 GB on D: by removing the temporary 40M concat after confirmed Publish
    try:
        if os.path.isfile(next_item["video_path"]):
            os.remove(next_item["video_path"])
            print(f"[Cleanup] Removed published temp 40M file to preserve D: space: {next_item['video_path']}", flush=True)
    except Exception as e:
        print(f"[Cleanup] Non-fatal warning removing temp 40M file: {e}", flush=True)

    print(f"[DONE] Published {next_item['id']} -> {next_item['video_url']} | Proof: {proof_png}", flush=True)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--queue", default=DEFAULT_QUEUE)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    return asyncio.run(run_next(args.queue, dry_run=args.dry_run))


if __name__ == "__main__":
    raise SystemExit(main())
