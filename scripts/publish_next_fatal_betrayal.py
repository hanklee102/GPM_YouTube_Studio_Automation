#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
Daily auto-publisher for Fatal Betrayal Files 2026 (UCMj6VGrcryfva5qwMmxwsfA).
Picks the next unpublished 40-minute episode from plans/fatal_betrayal_files_2026_seo_plan.json,
on-the-fly concatenates Lead (~20m) + Tail (~20m) directly (no bumper, lossless -c copy)
into C:\Users\hanh\Videos\Fatal_Betrayal_40M_Queue (avoiding D: low-space limit),
switches to Fatal Betrayal Files 2026 in GPM profile bt39@ichhieu.com,
uploads via raw CDP DOM.setFileInputFiles, applies full single-case SEO,
publishes PUBLIC immediately, saves proof + state, and cleans up the temp 40M file.
"""
import argparse
import asyncio
import datetime
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8")

from playwright.async_api import async_playwright
from core.gpm_client import GPMClient
from core.video_uploader import upload_and_publish_video

PLAN_PATH = ROOT / "plans" / "fatal_betrayal_files_2026_seo_plan.json"
STATE_PATH = ROOT / "plans" / "fatal_betrayal_publish_state.json"
PROOFS_DIR = ROOT / "plans" / "proofs_fatal_betrayal"
PROFILE_QUERY = "bt39@ichhieu.com"


def load_state() -> dict:
    if STATE_PATH.exists():
        return json.loads(STATE_PATH.read_text(encoding="utf-8"))
    return {"channel_id": "UCMj6VGrcryfva5qwMmxwsfA", "published": []}


def save_state(state: dict) -> None:
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    STATE_PATH.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")


def probe_duration(path: str) -> float:
    cmd = [
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        path,
    ]
    return float(subprocess.check_output(cmd, text=True).strip())


def ensure_40m_video(lead_mp4: str, tail_mp4: str, out_mp4: str) -> float:
    out_path = Path(out_mp4)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    expected_dur = probe_duration(lead_mp4) + probe_duration(tail_mp4)

    if out_path.exists() and out_path.stat().st_size > 2_000_000_000:
        cur_dur = probe_duration(str(out_path))
        if abs(cur_dur - expected_dur) < 5.0:
            print(f"[Concat] Reusing verified 40m video: {out_path.name} ({cur_dur/60:.2f}m)", flush=True)
            return cur_dur

    print(f"[Concat] Direct joining (no bumper) -> {out_path} ...", flush=True)
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as tf:
        tf.write(f"file '{lead_mp4.replace(chr(92), '/')}'\n")
        tf.write(f"file '{tail_mp4.replace(chr(92), '/')}'\n")
        list_file = tf.name

    try:
        subprocess.check_call([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "concat", "-safe", "0", "-i", list_file,
            "-c", "copy", "-movflags", "+faststart",
            str(out_path),
        ])
    finally:
        if os.path.exists(list_file):
            os.remove(list_file)

    cur_dur = probe_duration(str(out_path))
    if abs(cur_dur - expected_dur) > 5.0:
        raise RuntimeError(f"Concat duration mismatch: got {cur_dur:.1f}s vs expected {expected_dur:.1f}s")
    print(f"[Concat] Ready: {out_path.name} ({cur_dur/60:.2f}m, {out_path.stat().st_size/(1024**3):.2f} GB)", flush=True)
    return cur_dur


def wait_for_other_bt39_uploaders(max_wait_sec: int = 1800) -> None:
    """Wait politely if another Brand Account uploader on the same bt39 GPM profile is running."""
    import time
    my_pid = os.getpid()
    waited = 0
    while waited < max_wait_sec:
        try:
            out = subprocess.check_output(
                [
                    "powershell", "-NoProfile", "-Command",
                    "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Select-Object ProcessId, CommandLine | ConvertTo-Json -Compress"
                ],
                text=True,
                timeout=15,
            ).strip()
            procs = json.loads(out) if out else []
            if isinstance(procs, dict):
                procs = [procs]
            blockers = []
            for pr in procs:
                pid = pr.get("ProcessId")
                cmd = (pr.get("CommandLine") or "").lower()
                if pid and pid != my_pid and any(k in cmd for k in ("deadly_women", "stolen_innocence", "publish_next_fatal_betrayal")):
                    blockers.append(f"PID {pid}")
            if not blockers:
                if waited > 0:
                    print("[Queue] Other bt39 uploaders finished! Proceeding now...", flush=True)
                return
            print(f"[Queue] Waiting for other bt39 uploader(s) to finish ({', '.join(blockers)})... ({waited}s)", flush=True)
        except Exception as e:
            print(f"[Queue] Warning checking processes: {e}", flush=True)
            return
        time.sleep(15)
        waited += 15


async def open_and_bind_brand_account(context, channel_name: str, channel_id: str):
    page = await context.new_page()
    await page.bring_to_front()
    for attempt in range(1, 4):
        await page.goto("https://www.youtube.com/channel_switcher", wait_until="domcontentloaded", timeout=60000)
        await asyncio.sleep(4.0)
        items = page.locator("ytd-account-item-renderer")
        clicked = False
        for i in range(await items.count()):
            txt = (await items.nth(i).inner_text()).strip()
            if channel_name.lower() in txt.lower():
                await items.nth(i).click()
                clicked = True
                print(f"[Switch] Attempt {attempt}: Clicked Brand Account '{channel_name}'", flush=True)
                break
        if not clicked:
            raise RuntimeError(f"Brand Account '{channel_name}' not found on channel_switcher")

        for _ in range(15):
            await asyncio.sleep(1.0)
            if "channel_switcher" not in page.url:
                break
        await asyncio.sleep(3.0)

        # Hard-verify Studio session actually resolves to target channel_id AND renders #entity-name
        await page.goto(f"https://studio.youtube.com/channel/{channel_id}/videos/upload", wait_until="domcontentloaded", timeout=60000)
        await asyncio.sleep(6.0)
        en = page.locator("#entity-name").first
        entity_name = (await en.inner_text()).strip() if await en.count() > 0 else ""
        if channel_id in page.url and entity_name and channel_name.lower() in entity_name.lower():
            print(f"[Switch] Verified Studio bound to {channel_id} ({entity_name!r}): {page.url}", flush=True)
            return page
        print(f"[Switch] Attempt {attempt} not bound yet (url={page.url}, entity={entity_name!r}), retrying...", flush=True)
    raise RuntimeError(f"Failed to bind Studio session to {channel_id} after 3 attempts (last URL: {page.url})")


async def run_publish(dry_run: bool = False, keep_temp: bool = False) -> dict:
    plan = json.loads(PLAN_PATH.read_text(encoding="utf-8"))
    state = load_state()
    done_orders = {item["order"] for item in state.get("published", []) if item.get("status") == "PUBLISHED_PUBLIC"}

    next_ep = None
    for ep in sorted(plan["episodes"], key=lambda x: x["order"]):
        if ep["order"] not in done_orders:
            next_ep = ep
            break

    if not next_ep:
        print("[Done] All 9 episodes of Fatal Betrayal Files 2026 have already been published!", flush=True)
        return {"status": "ALL_DONE", "published_count": len(done_orders)}

    ch = plan["channel"]
    order = next_ep["order"]
    eid = next_ep["episode_id"]
    lead_mp4 = next_ep["lead_source_mp4"]
    tail_mp4 = next_ep["tail_source_mp4"]
    video_path = next_ep["video_path"]
    thumb_path = next_ep["thumbnail_path"]

    print(f"=== Next Scheduled Episode #{order}/9: {eid} + {next_ep['tail_episode_id']} ({next_ep['case_label']}) ===", flush=True)
    print(f"  Channel : {ch['name']} ({ch['channel_id']})", flush=True)
    print(f"  Lead    : {lead_mp4} (exists={os.path.isfile(lead_mp4)})", flush=True)
    print(f"  Tail    : {tail_mp4} (exists={os.path.isfile(tail_mp4)})", flush=True)
    print(f"  Out 40m : {video_path}", flush=True)
    print(f"  Thumb   : {thumb_path} (exists={os.path.isfile(thumb_path)})", flush=True)
    print(f"  Title   : {next_ep['title']} ({len(next_ep['title'])} chars)", flush=True)
    print(f"  Tags    : {len(next_ep['tags'])} tags ({len(','.join(next_ep['tags']))} chars)", flush=True)

    if not os.path.isfile(lead_mp4) or not os.path.isfile(tail_mp4):
        raise FileNotFoundError(f"Source MP4 missing: lead={lead_mp4}, tail={tail_mp4}")
    if not os.path.isfile(thumb_path):
        raise FileNotFoundError(f"Thumbnail missing: {thumb_path}")

    dur_sec = ensure_40m_video(lead_mp4, tail_mp4, video_path)

    if dry_run:
        print("[DRY-RUN] 40-minute MP4 built & verified. No browser or upload triggered.", flush=True)
        return {"status": "DRY_RUN_OK", "next_order": order, "episode_id": eid, "duration_min": round(dur_sec / 60, 2), "video_path": video_path}

    wait_for_other_bt39_uploaders()

    gpm = GPMClient()
    prof = gpm.find_profile_by_name_or_email(PROFILE_QUERY)
    if not prof:
        raise RuntimeError(f"GPM profile not found for query: {PROFILE_QUERY}")

    ok, cdp_addr, raw = gpm.start_profile(prof["id"])
    if not ok or not cdp_addr:
        raise RuntimeError(f"Failed to start GPM profile {prof['id']}: {raw}")

    cdp_url = cdp_addr if cdp_addr.startswith("http") else f"http://{cdp_addr}"
    print(f"[GPM] Connected profile '{prof['name']}' at {cdp_url}", flush=True)

    PROOFS_DIR.mkdir(parents=True, exist_ok=True)
    proof_img = str(PROOFS_DIR / f"Fatal_Betrayal_{order:02d}_{eid}_published_public.png")

    async with async_playwright() as p:
        try:
            browser = await p.chromium.connect_over_cdp(cdp_url, timeout=20000)
        except Exception as e:
            print(f"[GPM] CDP connect hung/failed ({e}). Restarting GPM profile cleanly...", flush=True)
            gpm.close_profile(prof["id"])
            await asyncio.sleep(4.0)
            ok2, cdp_addr2, raw2 = gpm.start_profile(prof["id"])
            if not ok2 or not cdp_addr2:
                raise RuntimeError(f"Failed to restart GPM profile {prof['id']}: {raw2}")
            cdp_url = cdp_addr2 if cdp_addr2.startswith("http") else f"http://{cdp_addr2}"
            print(f"[GPM] Restarted profile '{prof['name']}' at {cdp_url}", flush=True)
            await asyncio.sleep(3.0)
            browser = await p.chromium.connect_over_cdp(cdp_url, timeout=30000)
        context = browser.contexts[0]
        dedicated_page = await open_and_bind_brand_account(context, ch["name"], ch["channel_id"])
        try:
            res = await upload_and_publish_video(
                context=context,
                video_path=video_path,
                title=next_ep["title"],
                description=next_ep["description"],
                thumbnail_path=thumb_path,
                tags=next_ep["tags"],
                visibility="PUBLIC",
                channel_id=ch["channel_id"],
                screenshot_path=proof_img,
                max_wait_cycles=240,
                page=dedicated_page,
            )
        finally:
            await dedicated_page.close()

    record = {
        "order": order,
        "episode_id": eid,
        "tail_episode_id": next_ep["tail_episode_id"],
        "duration_min": round(dur_sec / 60, 2),
        "title": next_ep["title"],
        "video_url": res.get("video_url", ""),
        "proof_screenshot": proof_img,
        "published_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "status": "PUBLISHED_PUBLIC",
    }
    state.setdefault("published", []).append(record)
    save_state(state)

    if not keep_temp and os.path.isfile(video_path):
        os.remove(video_path)
        print(f"[Cleanup] Removed temporary 40m file: {video_path}", flush=True)

    print(f"[SUCCESS] Published #{order}/9 ({eid}) -> {record['video_url']}", flush=True)
    return record


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true", help="Build & verify next 40m video without uploading")
    parser.add_argument("--keep-temp", action="store_true", help="Keep the 40m MP4 after publishing")
    args = parser.parse_args()
    out = asyncio.run(run_publish(dry_run=args.dry_run, keep_temp=args.keep_temp))
    print(json.dumps(out, indent=2, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
