#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Auto-publisher for Deadly Women Vault 2026 (UCELg_XYnrkj-2i7WcyYtWMA).
Reads upload_queue_6_episodes.json, picks the next 'pending' 40-minute episode,
connects to GPM profile bt40@ichhieu.com, switches to Deadly Women Vault 2026 if needed,
uploads via raw CDP DOM.setFileInputFiles, applies full SEO + Thumbnail, publishes PUBLIC,
and marks the episode 'published' in upload_queue_6_episodes.json.
"""
import asyncio
import datetime
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8")

from core.gpm_client import GPMClient
from core.cdp_helper import get_safe_page
from core.video_uploader import upload_and_publish_video

QUEUE_JSON = ROOT / "branding_proposals" / "niche_1_deadly_women" / "upload_queue_6_episodes.json"
SCREENSHOT_DIR = ROOT / "branding_proposals" / "niche_1_deadly_women" / "publish_proofs"


def wait_for_other_bt39_publishers(max_wait_sec: int = 1800):
    """Wait until no other publish_next_*.py script is using bt39@ichhieu.com."""
    my_pid = os.getpid()
    waited = 0
    while waited < max_wait_sec:
        res = subprocess.run(
            [
                "powershell", "-NoProfile", "-Command",
                "Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | "
                "Where-Object { $_.CommandLine -match 'publish_next_' } | "
                "Select-Object -ExpandProperty ProcessId",
            ],
            capture_output=True,
            text=True,
        )
        other_pids = [
            int(line.strip())
            for line in res.stdout.splitlines()
            if line.strip().isdigit() and int(line.strip()) != my_pid
        ]
        if not other_pids:
            return
        print(f"[Lock] Waiting for other bt39 publisher(s) {other_pids} to finish... ({waited}s)", flush=True)
        time.sleep(10)
        waited += 10
    raise TimeoutError("Timed out waiting for other bt39@ichhieu.com publishers to finish")


def resolve_cdp_url(profile_email: str) -> str:
    client = GPMClient()
    prof = client.find_profile_by_name_or_email(profile_email)
    if not prof:
        raise RuntimeError(f"GPM profile not found for query: {profile_email}")
    pid = prof["id"]
    print(f"[GPM] Resolved profile: {prof['name']} ({pid})", flush=True)

    # Check if already started with a live remote_debugging_address
    started = client.list_started_profiles()
    if started.get("success") and isinstance(started.get("data"), list):
        for item in started["data"]:
            if item.get("id") == pid and item.get("remote_debugging_address"):
                cdp = item["remote_debugging_address"]
                print(f"[GPM] Reusing running profile CDP: {cdp}", flush=True)
                return cdp if cdp.startswith("http") else f"http://{cdp}"

    ok, cdp, raw = client.start_profile(pid)
    if not ok or not cdp:
        raise RuntimeError(f"Failed to start GPM profile {pid}: {raw}")
    print(f"[GPM] Started profile CDP: {cdp}", flush=True)
    return cdp if cdp.startswith("http") else f"http://{cdp}"


async def ensure_channel_session(context, channel_id: str, channel_name: str):
    page = await get_safe_page(context)
    studio_url = f"https://studio.youtube.com/channel/{channel_id}/videos/upload"
    await page.goto(studio_url, wait_until="domcontentloaded", timeout=60000)
    await page.wait_for_timeout(4000)
    create_btn = page.locator("#create-icon, ytcp-button#create-icon, button[aria-label='Create'], button[aria-label='Tạo']").first
    if channel_id in page.url and await create_btn.count() > 0 and await create_btn.is_visible():
        print(f"[Channel] Active session verified on {channel_id}", flush=True)
        return

    print(f"[Channel] Switching via /channel_switcher to {channel_name} ({channel_id})...", flush=True)
    await page.goto("https://www.youtube.com/channel_switcher", wait_until="domcontentloaded", timeout=60000)
    await page.wait_for_timeout(4500)
    items = page.locator("ytd-account-item-renderer")
    clicked = False
    for i in range(await items.count()):
        txt = (await items.nth(i).inner_text()).strip()
        if channel_name.lower() in txt.lower():
            print(f"[Channel] Clicking account item #{i}: {txt.splitlines()[0]}", flush=True)
            await items.nth(i).locator("a, tp-yt-paper-icon-item, #content-icon").first.click(force=True)
            clicked = True
            await page.wait_for_timeout(6000)
            break
    if not clicked:
        raise RuntimeError(f"Could not find '{channel_name}' on /channel_switcher (found {await items.count()} items)")
    await page.goto("https://studio.youtube.com", wait_until="domcontentloaded", timeout=60000)
    await page.wait_for_timeout(6000)
    await page.goto(studio_url, wait_until="domcontentloaded", timeout=60000)
    await page.wait_for_timeout(5000)
    en = page.locator("#entity-name").first
    ename = (await en.inner_text()).strip() if await en.count() > 0 else ""
    if channel_id not in page.url or channel_name.lower() not in ename.lower():
        raise RuntimeError(f"Failed to switch Studio session to {channel_id}; URL={page.url}, entity={ename!r}")
    print(f"[Channel] Switched & verified {channel_id} ({ename})", flush=True)


async def main():
    if not QUEUE_JSON.exists():
        raise FileNotFoundError(f"Queue manifest not found: {QUEUE_JSON}")

    data = json.loads(QUEUE_JSON.read_text(encoding="utf-8"))
    pending = [ep for ep in data["episodes"] if ep.get("status") != "published"]
    if not pending:
        print("ALL_6_EPISODES_PUBLISHED", flush=True)
        return

    ep = pending[0]
    channel_id = data["channel_id"]
    channel_name = data["channel_name"]
    profile_email = data["gpm_profile_email"]
    visibility = data.get("visibility", "PUBLIC")

    print(f"=== PUBLISHING [{ep['order']}/6] {ep['episode_id']} ({ep['episode_name']}) ===", flush=True)
    print(f"Video: {ep['video_path']}", flush=True)
    print(f"Thumb: {ep['thumbnail_path']}", flush=True)
    print(f"Title: {ep['title']}", flush=True)

    SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
    proof_png = str(SCREENSHOT_DIR / f"published_0{ep['order']}_{ep['episode_id']}.png")

    wait_for_other_bt39_publishers()
    cdp_url = resolve_cdp_url(profile_email)
    async with async_playwright() as p:
        browser = await p.chromium.connect_over_cdp(cdp_url)
        context = browser.contexts[0]
        await ensure_channel_session(context, channel_id, channel_name)

        result = await upload_and_publish_video(
            context=context,
            video_path=ep["video_path"],
            title=ep["title"],
            description=ep["description"],
            thumbnail_path=ep["thumbnail_path"],
            tags=ep["tags"],
            visibility=visibility,
            channel_id=channel_id,
            screenshot_path=proof_png,
            max_wait_cycles=240,
        )

    ep["status"] = "published"
    ep["published_url"] = result.get("video_url", "")
    ep["published_at"] = datetime.datetime.now().isoformat(timespec="seconds")
    ep["proof_screenshot"] = proof_png

    QUEUE_JSON.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[DONE] Published {ep['episode_id']} -> {ep['published_url']}", flush=True)


if __name__ == "__main__":
    asyncio.run(main())
